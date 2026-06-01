"""Motor de auto-reserva y recuperación de sesión."""

from __future__ import annotations

import asyncio
import logging
from typing import Optional

from playwright.async_api import Page

from src.captcha import CaptchaSolver
from src.config import AppConfig
from src.human_simulator import HumanSimulator
from src.metrics import MetricsCollector, measure_latency
from src.models import CircuitBreaker, ClientProfile

logger = logging.getLogger(__name__)


class BookingEngine:
    """Ejecuta clic en slot, relleno de formulario, CAPTCHA y confirmación."""

    def __init__(
        self,
        profile: ClientProfile,
        config: AppConfig,
        captcha_solver: CaptchaSolver,
        circuit_breaker: CircuitBreaker,
        metrics_collector: Optional[MetricsCollector] = None,
        human: Optional[HumanSimulator] = None,
    ) -> None:
        self.profile = profile
        self.config = config
        self.captcha_solver = captcha_solver
        self.circuit_breaker = circuit_breaker
        self.metrics_collector = metrics_collector
        self.human = human
        self.last_latency_ms: float | None = None
        self.last_metric_event = None

    async def _fill_form(self, page: Page) -> None:
        applicant = self.profile.applicant
        form = self.config.selectors.form

        await page.wait_for_selector(
            form.section,
            state="visible",
            timeout=self.config.form_timeout_ms,
        )

        fields = [
            (form.first_name, applicant["first_name"]),
            (form.last_name, applicant["last_name"]),
            (form.passport_number, applicant["passport_number"]),
            (form.date_of_birth, applicant["date_of_birth"]),
            (form.nationality, applicant["nationality"]),
            (form.phone, applicant["phone"]),
            (form.email, applicant["email"]),
        ]

        if self.human and self.config.stealth.enabled:
            for selector, value in fields:
                await self.human.human_type(selector, value)
                await self.human.random_delay(80, 180)
        else:
            await asyncio.gather(
                *[page.fill(selector, value) for selector, value in fields]
            )

        logger.info("Formulario rellenado (%d campos).", len(applicant))

    async def _click_available_slot(self, page: Page) -> None:
        selector = self.config.selectors.calendar.available_slot
        if self.human:
            await self.human.click(selector)
        else:
            await page.click(selector)

    async def _confirm_booking(self, page: Page) -> tuple[bool, str]:
        captcha_ok = await self.captcha_solver.solve(page)
        if not captcha_ok:
            return False, ""

        confirm_selector = self.config.selectors.form.confirm_button
        if self.human:
            await self.human.random_delay(150, 350)
            await self.human.click(confirm_selector)
        else:
            await page.click(confirm_selector)

        await page.wait_for_timeout(300)

        status_text = await page.text_content(self.config.selectors.status) or ""
        status_lower = status_text.lower()

        if self.config.slot_taken_message in status_lower:
            logger.warning("Cita tomada por otro usuario durante la confirmación.")
            return False, status_text

        if any(kw in status_lower for kw in self.config.success_keywords):
            logger.info("¡Reserva confirmada exitosamente!")
            return True, status_text

        logger.warning("Resultado de confirmación ambiguo: %s", status_text)
        return False, status_text

    @measure_latency(action="booking.execute", module="src.booking")
    async def execute(self, page: Page) -> tuple[bool, str]:
        self.circuit_breaker.start_booking()
        try:
            await self._click_available_slot(page)
            await self._fill_form(page)
            success, status_text = await self._confirm_booking(page)

            if success:
                self.circuit_breaker.record_success()
                return True, status_text

            self.circuit_breaker.record_failure("cita_no_disponible")
            return False, status_text

        except Exception as exc:
            logger.exception("Error durante auto-reserva: %s", exc)
            self.circuit_breaker.record_failure(str(exc))
            return False, ""


class SessionRecovery:
    """Regresa al calendario tras un fallo para reanudar el monitoreo."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config

    async def return_to_calendar(self, page: Page) -> None:
        logger.info("Recuperando sesión — regresando al calendario...")
        try:
            await page.wait_for_selector(
                self.config.selectors.calendar.section,
                state="visible",
                timeout=self.config.login_timeout_ms,
            )
            logger.info("Calendario restaurado. Reanudando monitoreo.")
        except Exception:
            logger.warning("No se pudo restaurar calendario; recargando página...")
            await page.reload(wait_until="domcontentloaded")
