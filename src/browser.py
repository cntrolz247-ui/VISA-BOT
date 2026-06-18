"""Sesión de navegador Playwright async con camuflaje avanzado."""

from __future__ import annotations

import logging  # ◄ CORREGIDO: Importación agregada
import os
from dataclasses import dataclass, field

from playwright.async_api import Browser, BrowserContext, Page, Playwright, async_playwright
from playwright_stealth import stealth_async

from src.config import AppConfig
from src.human_simulator import HumanSimulator
from src.stealth_scripts import inject_browser_consistency_scripts

# ◄ CORREGIDO: Declaración del logger para evitar NameError
logger = logging.getLogger(__name__)


@dataclass
class BrowserSession:
    playwright: Playwright
    browser: Browser
    context: BrowserContext
    page: Page
    human: HumanSimulator
    config: AppConfig = field(repr=False)

    @classmethod
    async def create(cls, config: AppConfig, headless: bool | None = None) -> "BrowserSession":
        use_headless = config.browser_headless if headless is None else headless
        pw = await async_playwright().start()
        
        # ◄ CORREGIDO: Indentación alineada a 4 espacios estándar de Python
        launch_args = [
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox",
            "--disable-infobars",
            "--window-position=0,0",
            "--ignore-certificate-errors",
            "--disable-extensions",
        ]
        
        # Parámetros de lanzamiento flexibles (Agnósticos al entorno)
        browser_kwargs = {
            "headless": use_headless,
            "args": launch_args,
        }
        
        # Si decides meter proxies en el entorno, Playwright los absorbe aquí
        proxy_server = os.environ.get("PROXY_SERVER")
        if proxy_server:
            browser_kwargs["proxy"] = {
                "server": proxy_server,
                "username": os.environ.get("PROXY_USERNAME", ""),
                "password": os.environ.get("PROXY_PASSWORD", ""),
            }
            logger.info("Encaminando tráfico del bot a través de un proxy externo.")

        browser = await pw.chromium.launch(**browser_kwargs)

        context_kwargs = {
            "viewport": {"width": config.viewport_width, "height": config.viewport_height},
            "locale": config.browser_locale,
            "timezone_id": config.browser_timezone_id,
            "extra_http_headers": {
                "Accept-Language": config.browser_accept_language,
                "Upgrade-Insecure-Requests": "1",
            },
        }
        
        # Evasión de bandera Headless en el User Agent
        if config.browser_user_agent:
            context_kwargs["user_agent"] = config.browser_user_agent
        elif use_headless:
            context_kwargs["user_agent"] = (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )

        context = await browser.new_context(**context_kwargs)
        page = await context.new_page()

        # Inyección de scripts de consistencia locales (idioma, etc.)
        if config.stealth.inject_consistency_scripts:
            await inject_browser_consistency_scripts(page, enabled=True)

        # ◄ CORREGIDO: Aplicación de playwright-stealth real si está activo
        if config.stealth.enabled:
            await stealth_async(page)
            logger.info("Camuflaje avanzado (playwright-stealth) aplicado correctamente.")

        human = HumanSimulator(
            page=page,
            delay_min_ms=config.stealth.human_delay_min_ms,
            delay_max_ms=config.stealth.human_delay_max_ms,
            enabled=config.stealth.enabled,
        )

        return cls(
            playwright=pw,
            browser=browser,
            context=context,
            page=page,
            human=human,
            config=config,
        )

    async def close(self) -> None:
        await self.context.close()
        await self.browser.close()
        await self.playwright.stop()