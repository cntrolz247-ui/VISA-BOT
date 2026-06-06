"""Motor de ejecución de reservas automáticas con soporte de camuflaje humano."""

from __future__ import annotations

import asyncio
import logging
from typing import Optional, Tuple

from playwright.async_api import Page

from src.config import AppConfig
from src.human_simulator import HumanSimulator
from src.metrics import EventStatus, MetricsCollector, measure_latency
from src.models import BotState, CircuitBreaker, ClientProfile

logger = logging.getLogger(__name__)


class BookingEngine:
    """Ejecuta el flujo interactivo de reserva una vez detectado un slot disponible."""

    def __init__(
        self,
        profile: ClientProfile,
        config: AppConfig,
        captcha_solver: Any,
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

    @measure_latency(action="booking.execute", module="src.booking")
    async def execute(self, page: Page) -> Tuple[bool, str]:
        """
        Hace clic en el slot libre, rellena el formulario de visado e inyecta la solución CAPTCHA.
        """
        sel = self.config.selectors
        
        if self.circuit_breaker.state == BotState.STOPPED:
            return False, "Bot detenido por el Circuit Breaker"

        try:
            logger.info("¡Slot detectado! Iniciando secuencia automatizada de reserva...")
            
            # 1. Hacer clic en el primer espacio disponible en el calendario
            if self.human and self.config.stealth.enabled:
                await self.human.human_click(sel.calendar.available_slot)
            else:
                await page.click(sel.calendar.available_slot)

            # 2. Esperar a que el contenedor del formulario sea interactivo
            await page.wait_for_selector(sel.form.section, state="visible", timeout=self.config.form_timeout_ms)
            
            # 3. Rellenar los datos del solicitante (Sincronizado con client_profile.json)
            applicant = self.profile.applicant
            
            if self.human and self.config.stealth.enabled:
                await self.human.human_type(sel.form.first_name, applicant.get("first_name", ""))
                await self.human.random_delay(100, 250)
                await self.human.human_type(sel.form.last_name, applicant.get("last_name", ""))
                await self.human.random_delay(150, 300)
                await self.human.human_type(sel.form.passport_number, applicant.get("passport_number", ""))
                await self.human.random_delay(100, 200)
                await self.human.human_type(sel.form.date_of_birth, applicant.get("date_of_birth", ""))
                await self.human.random_delay(200, 400)
                await self.human.human_type(sel.form.nationality, applicant.get("nationality", ""))
                await self.human.random_delay(100, 300)
                await self.human.human_type(sel.form.phone, applicant.get("phone", ""))
                await self.human.random_delay(150, 250)
                await self.human.human_type(sel.form.email, applicant.get("email", ""))
                await self.human.random_delay(200, 500)
            else:
                await page.fill(sel.form.first_name, applicant.get("first_name", ""))
                await page.fill(sel.form.last_name, applicant.get("last_name", ""))
                await page.fill(sel.form.passport_number, applicant.get("passport_number", ""))
                await page.fill(sel.form.date_of_birth, applicant.get("date_of_birth", ""))
                await page.fill(sel.form.nationality, applicant.get("nationality", ""))
                await page.fill(sel.form.phone, applicant.get("phone", ""))
                await page.fill(sel.form.email, applicant.get("email", ""))

            # 4. MODIFICACIÓN CRÍTICA: Invocación unificada del Resolvedor de CAPTCHA
            logger.info("Resolviendo captcha del formulario de confirmación...")
            captcha_success = await self.captcha_solver.solve(page)
            if not captcha_success:
                self.circuit_breaker.record_failure("Fallo crítico en la resolución del CAPTCHA del formulario.")
                return False, "Fallo en el bypass de CAPTCHA"

            # 5. Envío del formulario definitivo
            logger.info("Enviando formulario de confirmación de cita...")
            if self.human and self.config.stealth.enabled:
                await self.human.human_click(sel.form.confirm_button)
            else:
                await page.click(sel.form.confirm_button)

            # 6. Evaluar la respuesta del servidor perimetral
            await page.wait_for_selector(sel.status, state="visible", timeout=10000)
            status_text = await page.text_content(sel.status) or ""
            
            if self.config.slot_taken_message.lower() in status_text.lower():
                logger.warning("Lástima: El slot de cita fue tomado por otro usuario milisegundos antes.")
                return False, "Slot tomado por concurrencia externa"

            if any(kw.lower() in status_text.lower() for kw in self.config.success_keywords):
                logger.info("¡ÉXITO ABSOLUTO! Cita agendada y confirmada en la embajada.")
                self.circuit_breaker.reset()
                return True, f"Reserva exitosa: {status_text.strip()}"

            self.circuit_breaker.record_failure(f"Respuesta inesperada del servidor: {status_text}")
            return False, f"Estado desconocido: {status_text.strip()}"

        except Exception as exc:
            reason = f"Error de ejecución en BookingEngine: {str(exc)}"
            logger.error(reason)
            self.circuit_breaker.record_failure(reason)
            return False, reason


class SessionRecovery:
    """Permite regresar al estado seguro del calendario si una transacción falla."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config

    async def return_to_calendar(self, page: Page) -> bool:
        logger.info("Iniciando procedimiento de recuperación automática de sesión...")
        try:
            # Forzamos una recarga limpia directo a la url base para saltar popups atascados
            await page.goto(self.config.portal_url, wait_until="networkidle")
            await page.wait_for_selector(self.config.selectors.calendar.section, timeout=10000)
            logger.info("Sesión restablecida con éxito — Bot de vuelta en el área de monitoreo.")
            return True
        except Exception as e:
            logger.error(f"Fallo crítico en SessionRecovery: El portal no responde de forma estable. {str(e)}")
            return False