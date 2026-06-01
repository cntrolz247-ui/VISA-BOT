"""Autenticación en el portal de pruebas."""

from __future__ import annotations

import logging
from typing import Optional

from playwright.async_api import Page

from src.config import AppConfig
from src.human_simulator import HumanSimulator
from src.metrics import MetricsCollector, measure_latency
from src.models import ClientProfile

logger = logging.getLogger(__name__)


class AuthManager:
    """Gestiona el inicio de sesión inyectando credenciales del JSON del cliente."""

    def __init__(
        self,
        profile: ClientProfile,
        config: AppConfig,
        metrics_collector: Optional[MetricsCollector] = None,
        human: Optional[HumanSimulator] = None,
    ) -> None:
        self.profile = profile
        self.config = config
        self.metrics_collector = metrics_collector
        self.human = human
        self.last_latency_ms: float | None = None
        self.last_metric_event = None

    @measure_latency(action="auth.login", module="src.auth")
    async def login(self, page: Page, portal_url: str | None = None) -> bool:
        url = portal_url or self.config.portal_url
        sel = self.config.selectors

        logger.info("Navegando a %s", url)
        await page.goto(url, wait_until="domcontentloaded")

        credentials = self.profile.credentials

        if self.human:
            await self.human.human_type(sel.login.email, credentials["email"])
            await self.human.random_delay(200, 400)
            await self.human.human_type(sel.login.password, credentials["password"])
            await self.human.random_delay(300, 600)
            await self.human.human_click(sel.login.submit)
        else:
            await page.fill(sel.login.email, credentials["email"])
            await page.fill(sel.login.password, credentials["password"])
            await page.click(sel.login.submit)

        try:
            await page.wait_for_selector(
                sel.calendar.section,
                state="visible",
                timeout=self.config.login_timeout_ms,
            )
            logger.info("Login completado — calendario visible.")
            return True
        except Exception:
            logger.error("Login fallido: calendario no apareció.")
            return False
