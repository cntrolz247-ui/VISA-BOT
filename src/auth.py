"""Autenticación en el portal real de la embajada con resolución de CAPTCHA."""

from __future__ import annotations

import logging
import asyncio
from typing import Optional

from playwright.async_api import Page

from src.config import AppConfig
from src.human_simulator import HumanSimulator
from src.metrics import MetricsCollector, measure_latency
from src.models import ClientProfile, BotError, ErrorCategory
from src.captcha import AntiCaptchaSolver  # Asegúrate de importar tu resolvedor real

logger = logging.getLogger(__name__)


class AuthManager:
    """Gestiona el inicio de sesión inyectando credenciales y resolviendo CAPTCHAs reales."""

    def __init__(
        self,
        profile: ClientProfile,
        config: AppConfig,
        metrics_collector: Optional[MetricsCollector] = None,
        human: Optional[HumanSimulator] = None,
        captcha_solver: Optional[AntiCaptchaSolver] = None,  # Inyección del resolvedor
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

        logger.info("Navegando a la página de la embajada: %s", url)
        # Usamos networkidle para asegurar que carguen los scripts pesados de Cloudflare/Google reCAPTCHA
        await page.goto(url, wait_until="networkidle")

        credentials = self.profile.credentials

        # 1. Rellenar credenciales con simulación humana si está activa
        logger.info("Inyectando credenciales del perfil...")
        if self.human:
            await self.human.human_type(sel.login.email, credentials["email"])
            await self.human.random_delay(200, 450)
            await self.human.human_type(sel.login.password, credentials["password"])
            await self.human.random_delay(300, 600)
            # Aceptamos los términos y condiciones si el portal real tiene el checkbox
            if hasattr(sel.login, "policy_checkbox") and sel.login.policy_checkbox:
                await page.click(sel.login.policy_checkbox)
        else:
            await page.fill(sel.login.email, credentials["email"])
            await page.fill(sel.login.password, credentials["password"])
            if hasattr(sel.login, "policy_checkbox") and sel.login.policy_checkbox:
                await page.check(sel.login.policy_checkbox)

        # 2. Gestión y resolución del reCAPTCHA v2 de la embajada
        logger.info("Buscando desafíos CAPTCHA en la página de login...")
        
        # Selector común del contenedor del reCAPTCHA v2 de Google
        recaptcha_anchor_selector = "iframe[src*='google.com/recaptcha/api2/anchor']"
        
        try:
            # Esperamos brevemente a ver si el elemento del captcha aparece en el DOM
            await page.wait_for_selector(recaptcha_anchor_selector, timeout=4000)
            logger.warning("¡CAPTCHA detectado! Iniciando proceso de bypass...")
            
            if not self.captcha_solver:
                raise BotError(
                    message="Se detectó un CAPTCHA pero no se ha configurado ningún captcha_solver real.",
                    category=ErrorCategory.CAPTCHA_ERROR
                )

            # Extraemos la clave pública ('sitekey') que usa Google en el portal de la embajada
            # Normalmente se encuentra en el parámetro 'k' de la URL del iframe o en un atributo 'data-sitekey'
            captcha_iframe = page.locator(recaptcha_anchor_selector)
            iframe_src = await captcha_iframe.get_attribute("src")
            
            if not iframe_src or "k=" not in iframe_src:
                raise BotError(
                    message="No se pudo extraer la 'sitekey' desde el iframe de Google",
                    category=ErrorCategory.CAPTCHA_ERROR
                )
                
            # Parseamos la sitekey aislándola de los parámetros URL
            site_key = iframe_src.split("k=")[1].split("&")[0]
            logger.info(f"Sitekey extraída con éxito: {site_key}")

            # Construimos el contexto requerido por nuestro AntiCaptchaSolver
            captcha_context = {
                "site_key": site_key,
                "page_url": page.url
            }

            # Llamamos de forma asíncrona al servicio externo (ej. Anti-Captcha) sin congelar el bot
            # El tipo de captcha mapeado desde tus modelos (ej. CaptchaType.RECAPTCHA_V2)
            from src.models import CaptchaType
            captcha_token = await self.captcha_solver.solve(CaptchaType.RECAPTCHA_V2, captcha_context)
            
            # 3. Inyectar el token de solución directamente en el DOM oculto
            # Google valida el login leyendo el text-area oculto llamado 'g-recaptcha-response'
            logger.info("Inyectando el token de solución recibido del servicio externo...")
            await page.evaluate(
                f"""() => {{
                    document.getElementById('g-recaptcha-response').innerHTML = '{captcha_token}';
                    if (typeof verifyCallback === 'function') {{ verifyCallback('{captcha_token}'); }}
                }}"""
            )
            await asyncio.sleep(1.0) # Pequeña pausa para asentamiento del script

        except Exception as e:
            # Si lanza un TimeoutError significa que la IP está limpia y la embajada no activó el captcha para esta sesión
            if "Timeout" in type(e).__name__ or "timeout" in str(e).lower():
                logger.info("No se presentó ningún desafío CAPTCHA en este intento de Login. Continuando directo.")
            else:
                # Si fue otro fallo (ej: API del servicio caída), lanzamos el error controlado
                logger.error(f"Error crítico en la fase de bypass del CAPTCHA: {str(e)}")
                return False

        # 4. Enviar el formulario
        logger.info("Haciendo clic en el botón de ingresar...")
        if self.human:
            await self.human.human_click(sel.login.submit)
        else:
            await page.click(sel.login.submit)

        # 5. Validar si el login tuvo éxito (Buscando el contenedor del calendario)
        try:
            await page.wait_for_selector(
                sel.calendar.section,
                state="visible",
                timeout=self.config.login_timeout_ms,
            )
            logger.info("¡Login completado con éxito! El panel del calendario es completamente visible.")
            return True
        except Exception:
            logger.error("El proceso de Login falló: El calendario no apareció (credenciales incorrectas o baneo temporal).")
            # Opcional: Tomar una captura de pantalla para auditoría en el panel React
            await page.screenshot(path="data/metrics/failed_login.png")
            return False