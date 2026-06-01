"""Simulación de interacción humana para formularios (portal demo local)."""

from __future__ import annotations

import asyncio
import logging
import random
from math import cos, pi
from typing import Optional

from playwright.async_api import Page

logger = logging.getLogger(__name__)


class HumanSimulator:
    """
    Movimientos de ratón, escritura y clics con variación temporal.

    Pensado para pruebas E2E realistas en demo/booking_portal.html.
    """

    def __init__(
        self,
        page: Page,
        delay_min_ms: int = 100,
        delay_max_ms: int = 400,
        enabled: bool = True,
    ) -> None:
        self.page = page
        self.delay_min_ms = delay_min_ms
        self.delay_max_ms = delay_max_ms
        self.enabled = enabled

    async def random_delay(
        self,
        min_ms: Optional[int] = None,
        max_ms: Optional[int] = None,
    ) -> None:
        low = self.delay_min_ms if min_ms is None else min_ms
        high = self.delay_max_ms if max_ms is None else max_ms
        if not self.enabled:
            return
        await asyncio.sleep(random.uniform(low / 1000, high / 1000))

    async def _bezier_move(self, target_x: float, target_y: float) -> None:
        start = await self.page.evaluate(
            "() => ({ x: window.innerWidth / 2, y: window.innerHeight / 2 })"
        )
        steps = random.randint(20, 35)
        for i in range(steps):
            t = i / steps
            t_eased = 0.5 - 0.5 * cos(pi * t)
            current_x = start["x"] + (target_x - start["x"]) * t_eased + random.gauss(0, 2)
            current_y = start["y"] + (target_y - start["y"]) * t_eased + random.gauss(0, 2)
            await self.page.mouse.move(current_x, current_y)
            await asyncio.sleep(random.uniform(0.005, 0.015))

    async def human_click(self, selector: str) -> None:
        if not self.enabled:
            await self.page.click(selector)
            return

        await self.random_delay(200, 500)
        locator = self.page.locator(selector)
        await locator.scroll_into_view_if_needed()
        element = await self.page.query_selector(selector)
        if element is None:
            raise ValueError(f"Elemento no encontrado: {selector}")

        box = await element.bounding_box()
        if box is None:
            await locator.click()
            return

        x = box["x"] + box["width"] * random.uniform(0.3, 0.7)
        y = box["y"] + box["height"] * random.uniform(0.3, 0.7)
        await self._bezier_move(x, y)
        await self.random_delay(80, 200)
        await locator.click()

    async def human_type(self, selector: str, text: str) -> None:
        if not self.enabled:
            await self.page.fill(selector, text)
            return

        await self.human_click(selector)
        await self.random_delay(100, 250)
        await self.page.fill(selector, "")

        for i, char in enumerate(text):
            delay = random.uniform(0.03, 0.12)
            if random.random() < 0.03:
                await self.random_delay(300, 600)
            if random.random() < 0.01 and 0 < i < len(text) - 2:
                wrong = random.choice("abcdefghijklmnopqrstuvwxyz")
                await self.page.type(selector, wrong, delay=delay)
                await self.random_delay(100, 200)
                await self.page.press(selector, "Backspace")
                await self.random_delay(50, 100)
            await self.page.type(selector, char, delay=delay)

    async def fill(self, selector: str, text: str) -> None:
        """Atajo: human_type si enabled, fill directo si no."""
        if self.enabled:
            await self.human_type(selector, text)
        else:
            await self.page.fill(selector, text)

    async def click(self, selector: str) -> None:
        """Atajo: human_click si enabled, click directo si no."""
        if self.enabled:
            await self.human_click(selector)
        else:
            await self.page.click(selector)
