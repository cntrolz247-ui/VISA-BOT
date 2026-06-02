"""Orquestador principal del ciclo login → monitor → book → recover."""

from __future__ import annotations

import asyncio
import logging
from typing import Optional

from src.auth import AuthManager
from src.booking import BookingEngine, SessionRecovery
from src.browser import BrowserSession
from src.captcha import CaptchaSolver, build_captcha_solver
from src.config import AppConfig
from src.metrics import EventStatus, MetricsCollector
from src.models import BotState, CircuitBreaker, ClientProfile
from src.monitor import CalendarMonitor
from src.notifier import Notifier, build_notifier

logger = logging.getLogger(__name__)


class AutoBookingBot:
    """Coordina todos los módulos en un ciclo continuo de auto-reserva."""

    def __init__(
        self,
        config: AppConfig,
        headless: bool | None = None,
        captcha_solver: Optional[CaptchaSolver] = None,
        notifier: Optional[Notifier] = None,
        metrics_collector: Optional[MetricsCollector] = None,
    ) -> None:
        self.config = config
        self.headless = headless
        self.profile = ClientProfile.from_json(config.client_profile_path)
        self.captcha_solver = captcha_solver
        self.circuit_breaker = CircuitBreaker(
            max_consecutive_failures=config.max_consecutive_failures,
        )
        self.notifier = notifier or build_notifier(config)
        self.metrics_collector = metrics_collector
        self.recovery = SessionRecovery(config)
        self.session: Optional[BrowserSession] = None
        self._booking_lock = asyncio.Lock()
        self._notifier_owns_session = notifier is None

    def _applicant_display_name(self) -> str:
        applicant = self.profile.applicant
        return f"{applicant.get('first_name', '')} {applicant.get('last_name', '')}".strip()

    async def _record_circuit_open(self) -> None:
        if not self.metrics_collector:
            return
        await self.metrics_collector.record(
            module="src.orchestrator",
            action="circuit_breaker.open",
            latency_ms=0.0,
            status=EventStatus.CIRCUIT_OPEN,
            metadata={
                "failures": self.circuit_breaker.consecutive_failures,
                "max_failures": self.circuit_breaker.max_consecutive_failures,
                "last_reason": self.circuit_breaker.last_failure_reason,
            },
        )

    async def _attempt_booking(self, page) -> None:
        async with self._booking_lock:
            if self.circuit_breaker.state == BotState.STOPPED:
                return

            engine = BookingEngine(
                profile=self.profile,
                config=self.config,
                captcha_solver=self._get_captcha_solver(),
                circuit_breaker=self.circuit_breaker,
                metrics_collector=self.metrics_collector,
                human=self.session.human if self.session else None,
            )
            success, status_text = await engine.execute(page)

            if success:
                await self.notifier.notify_booking_success(
                    message=status_text,
                    applicant_name=self._applicant_display_name(),
                    latency_ms=engine.last_latency_ms,
                )
                return

            if self.circuit_breaker.is_open():
                await self._record_circuit_open()
                await self.notifier.notify_circuit_breaker_open(
                    failures=self.circuit_breaker.consecutive_failures,
                    max_failures=self.circuit_breaker.max_consecutive_failures,
                    last_reason=self.circuit_breaker.last_failure_reason,
                )
                return

            await self.recovery.return_to_calendar(page)
            self.circuit_breaker.start_monitoring()

    def _get_captcha_solver(self) -> CaptchaSolver:
        if self.captcha_solver:
            return self.captcha_solver
        human = self.session.human if self.session else None
        return build_captcha_solver(self.config, human=human)

    async def run(self, max_successful_bookings: int = 1) -> None:
        # 1. Inicializar la sesión del navegador camuflada
        self.session = await BrowserSession.create(self.config, headless=self.headless)
        page = self.session.page

        # 2. Inicializar o construir el resolvedor de CAPTCHAs antes de intentar el login
        if self.captcha_solver is None:
            self.captcha_solver = build_captcha_solver(self.config, human=self.session.human)

        # 3. MODIFICACIÓN CRÍTICA: Inyectamos el `captcha_solver` dentro de AuthManager
        auth = AuthManager(
            profile=self.profile,
            config=self.config,
            metrics_collector=self.metrics_collector,
            human=self.session.human,
            captcha_solver=self.captcha_solver,  # ◄ Inyección añadida para bypass en login
        )
        
        # 4. Intentar autenticación en la embajada
        if not await auth.login(page):
            await self._shutdown()
            return

        if auth.last_latency_ms is not None:
            logger.info("Latencia de login: %.2fms", auth.last_latency_ms)

        self.circuit_breaker.start_monitoring()
        bookings_done = 0

        try:
            while (
                self.circuit_breaker.state != BotState.STOPPED
                and bookings_done < max_successful_bookings
            ):
                monitor = CalendarMonitor(
                    page=page,
                    config=self.config,
                    on_slot_found=lambda: self._attempt_booking(page),
                )

                found = await monitor.wait_for_availability()
                if not found or self.circuit_breaker.state == BotState.STOPPED:
                    break

                await asyncio.sleep(0.5)

                status_text = (
                    await page.text_content(self.config.selectors.status) or ""
                ).lower()
                if any(kw in status_text for kw in self.config.success_keywords):
                    bookings_done += 1
                    logger.info(
                        "Reservas completadas: %d/%d",
                        bookings_done,
                        max_successful_bookings,
                    )
                    if bookings_done >= max_successful_bookings:
                        break
                    monitor.stop()

        finally:
            await self._shutdown()

    async def _shutdown(self) -> None:
        logger.info("Cerrando sesión del navegador...")
        if self.session:
            await self.session.close()
        if self._notifier_owns_session and hasattr(self.notifier, "close"):
            await self.notifier.close()
        self.circuit_breaker.state = BotState.STOPPED