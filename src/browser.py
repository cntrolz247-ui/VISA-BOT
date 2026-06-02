"""Sesión de navegador Playwright async."""

from __future__ import annotations

from dataclasses import dataclass, field

from playwright.async_api import Browser, BrowserContext, Page, Playwright, async_playwright

from playwright_stealth import stealth_async
from src.config import AppConfig
from src.human_simulator import HumanSimulator
from src.stealth_scripts import inject_browser_consistency_scripts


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
       launch_args = [
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox",
            "--disable-infobars",
            "--window-position=0,0",
            "--ignore-certificate-errors",
        ]
        
        browser = await pw.chromium.launch(
            headless=use_headless,
            args=launch_args,
        )

       context_kwargs = {
            "viewport": {"width": config.viewport_width, "height": config.viewport_height},
            "locale": config.browser_locale,
            "timezone_id": config.browser_timezone_id,
            "extra_http_headers": {
                "Accept-Language": config.browser_accept_language,
                "Upgrade-Insecure-Requests": "1",
            },
        }
        if config.browser_user_agent:
            context_kwargs["user_agent"] = config.browser_user_agent

        context = await browser.new_context(**context_kwargs)
        page = await context.new_page()

        if config.stealth.enabled:
            await stealth_async(page)
            logger.info("Camuflaje avanzado (playwright-stealth) aplicado correctamente a la página.")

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
