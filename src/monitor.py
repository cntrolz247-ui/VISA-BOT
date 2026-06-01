"""Monitoreo asíncrono del calendario de citas."""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Callable, Optional

from playwright.async_api import Page

from src.config import AppConfig

logger = logging.getLogger(__name__)


class CalendarMonitor:
    """
    Bucle de alta frecuencia que detecta slots disponibles sin bloquear el event loop.
    """

    def __init__(
        self,
        page: Page,
        config: AppConfig,
        on_slot_found: Optional[Callable[[], Any]] = None,
    ) -> None:
        self.page = page
        self.config = config
        self.poll_interval = config.calendar_poll_interval
        self.on_slot_found = on_slot_found
        self._stop_event = asyncio.Event()

    def stop(self) -> None:
        self._stop_event.set()

    async def wait_for_availability(self) -> bool:
        slot_selector = self.config.selectors.calendar.available_slot
        logger.info("Iniciando monitoreo del calendario (poll=%.2fs)...", self.poll_interval)

        while not self._stop_event.is_set():
            try:
                slot = await self.page.wait_for_selector(
                    slot_selector,
                    state="visible",
                    timeout=int(self.poll_interval * 1000),
                )
                if slot:
                    logger.info("¡Disponibilidad detectada! Disparando auto-reserva...")
                    if self.on_slot_found:
                        result = self.on_slot_found()
                        if asyncio.iscoroutine(result):
                            await result
                    return True
            except Exception:
                await asyncio.sleep(self.poll_interval)

        return False
