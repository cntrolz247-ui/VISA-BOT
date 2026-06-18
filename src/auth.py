"""Autenticación en el portal con soporte para bypass de CAPTCHA real y simulación humana."""

from __future__ import annotations

import asyncio
import logging
from typing import Optional

from playwright.async_api import Page

from src.config import AppConfig
from src.human_simulator import HumanSimulator
from src.metrics import MetricsCollector, measure_latency
from src.models import ClientProfile, BotError, ErrorCategory  # ◄ CORREGIDO: Importaciones válidas

logger = logging.getLogger(__name__)


class AuthManager:
    """Gestiona el inicio de sesión inyectando credenciales y resolviendo CAPTCHAs."""

    def __init__(
        self,
        profile: ClientProfile,
        config: AppConfig,
        metrics_collector: Optional[MetricsCollector] = None,
        human: Optional[HumanSimulator] = None,
        captcha_solver: Optional[Any] = None,  # Acepta el solver inyectado por el orquestador
    ) -> None:
        self.profile = profile
        self.config = config
        self.metrics_collector = metrics_collector
        self.human = human
        self.captcha_solver = captcha_solver
        self.last_latency_ms: float | None = None
        self.last_metric_event = None

    @measure_latency(action="auth.login", module="src.auth")
    async def login(self, page: Page, portal_url: str | None = None) -> bool:
        url = portal_url or self.config.portal_url
        sel = self.config.selectors

        logger.info("Navegando a %s", url)
        # Cambiado a networkidle para asegurar la carga completa de scripts de seguridad perimetral
        await page.goto(url, wait_until="networkidle")

        credentials = self.profile.credentials

        # 1. Escritura de credenciales
        if self.human and self.config.stealth.enabled:
            await self.human.human_type(sel.login.email, credentials["email"])
            await self.human.random_delay(200, 400)
            await self.human.human_type(sel.login.password, credentials["password"])
            await self.human.random_delay(300, 600)
            
            # Soportar el checkbox de políticas si se configura para el portal real
            if hasattr(sel.login, "policy_checkbox") and sel.login.policy_checkbox:
                try:
                    await page.click(sel.login.policy_checkbox)
                    await self.human.random_delay(150, 300)
                except Exception:
                    pass
        else:
            await page.fill(sel.login.email, credentials["email"])
            await page.fill(sel.login.password, credentials["password"])
            if hasattr(sel.login, "policy_checkbox") and sel.login.policy_checkbox:
                try:
                    await page.check(sel.login.policy_checkbox)
                except Exception:
                    pass

        # 2. Detección Inteligente de reCAPTCHA v2 (Entorno Real)
        recaptcha_iframe_selector = "iframe[src*='google.com/recaptcha/api2/anchor']"
        try:
            # Buscamos si Cloudflare o Google desplegaron el captcha (esperamos max 3.5 segundos)
            await page.wait_for_selector(recaptcha_iframe_selector, timeout=3500)
            logger.warning("¡Desafío CAPTCHA detectado en el Login! Activando contramedidas...")

            if not self.captcha_solver:
                raise BotError(
                    message="Se requiere resolución de CAPTCHA pero no se inyectó ningún solver.",
                    category=ErrorCategory.CAPTCHA_ERROR
                )

            # Si el resolvedor inyectado requiere la interacción directa con la página (Manual o API)
            # Delegamos la ejecución de forma asíncrona segura
            captcha_success = await self.captcha_solver.solve(page)
            if not captcha_success:
                logger.error("El resolvedor de CAPTCHA reportó un fallo.")
                return False

        except Exception as e:
            # Si lanza un Timeout, significa que tu IP está limpia y avanzamos directo sin trabar el bot
            if "Timeout" in type(e).__name__ or "timeout" in str(e).lower():
                logger.info("No se presentó ningún desafío CAPTCHA en el login. Continuando...")
            else:
                logger.error(f"Error crítico en la fase de evaluación de CAPTCHA: {str(e)}")
                return False

        # 3. Envío del formulario de autenticación
        logger.info("Haciendo clic en el botón de ingresar...")
        if self.human and self.config.stealth.enabled:
            await self.human.human_click(sel.login.submit)
        else:
            await page.click(sel.login.submit)

        # 4. Verificación del éxito del Login (Buscando la sección del calendario)
        try:
            await page.wait_for_selector(
                sel.calendar.section,
                state="visible",
                timeout=self.config.login_timeout_ms,
            )
            logger.info("Login exitoso — El contenedor del calendario está visible.")
            return True
        except Exception:
            logger.error("Login fallido: El calendario no apareció dentro del timeout establecido.")
            # Tomamos evidencia fotográfica del baneo o error de credenciales
            try:
                await page.screenshot(path="data/metrics/auth_failed_screen.png")
            except Exception:
                pass
            return False