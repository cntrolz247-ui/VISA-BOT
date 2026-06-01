"""Hook extensible para resolución de CAPTCHA."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod

from playwright.async_api import Page

from src.config import AppConfig

logger = logging.getLogger(__name__)


class CaptchaSolver(ABC):
    @abstractmethod
    async def solve(self, page: Page) -> bool:
        """Retorna True si el CAPTCHA está listo para confirmar."""


class DemoCaptchaSolver(CaptchaSolver):
    def __init__(self, config: AppConfig, human=None) -> None:
        self._answer = config.captcha.demo_answer
        self._input_selector = config.selectors.form.captcha_input
        self._human = human

    async def solve(self, page: Page) -> bool:
        if self._human and self._human.enabled:
            await self._human.human_type(self._input_selector, self._answer)
        else:
            await page.fill(self._input_selector, self._answer)
        logger.info("CAPTCHA demo resuelto.")
        return True


class ManualCaptchaSolver(CaptchaSolver):
    def __init__(self, config: AppConfig, timeout_seconds: float = 120.0) -> None:
        self._input_selector = config.selectors.form.captcha_input
        self.timeout_seconds = timeout_seconds

    async def solve(self, page: Page) -> bool:
        logger.info(
            "Esperando resolución manual de CAPTCHA (máx %.0fs)...",
            self.timeout_seconds,
        )
        try:
            await page.wait_for_function(
                f"""() => {{
                    const el = document.querySelector('{self._input_selector}');
                    return el && el.value.trim().length >= 4;
                }}""",
                timeout=self.timeout_seconds * 1000,
            )
            return True
        except Exception:
            logger.error("Timeout esperando CAPTCHA manual.")
            return False


def build_captcha_solver(
    config: AppConfig,
    human=None,
) -> CaptchaSolver:
    """
    Factory de solvers según config.yaml.

    Servicios externos (2Captcha, CapSolver, etc.) no están integrados.
    Si captcha.enabled=true con service externo, usa ManualCaptchaSolver
    y registra aviso en logs.
    """
    if config.captcha.enabled and config.captcha.service not in ("demo", ""):
        logger.warning(
            "Servicio CAPTCHA '%s' no soportado. Usando resolución manual.",
            config.captcha.service,
        )
        return ManualCaptchaSolver(config)

    return DemoCaptchaSolver(config, human=human)
