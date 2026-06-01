"""
autobooking_poc.py — Punto de entrada CLI (Fase 2)
====================================================

Ejecuta el bot refactorizado desde el paquete src/.

Uso:
  python autobooking_poc.py
  python autobooking_poc.py --headless
  python autobooking_poc.py --config ruta/custom.yaml
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from src.config import AppConfig, DEFAULT_CONFIG_PATH
from src.logging_setup import setup_logging, setup_telemetry
from src.orchestrator import AutoBookingBot

import logging

logger = logging.getLogger("autobooking")


def _parse_config_path() -> Path:
    if "--config" in sys.argv:
        idx = sys.argv.index("--config")
        if idx + 1 >= len(sys.argv):
            raise SystemExit("Error: --config requiere una ruta de archivo.")
        return Path(sys.argv[idx + 1]).resolve()
    return DEFAULT_CONFIG_PATH


async def main() -> None:
    setup_logging()
    headless = "--headless" in sys.argv
    config_path = _parse_config_path()
    config = AppConfig.load(config_path)
    metrics_collector = setup_telemetry(config)

    bot = AutoBookingBot(config=config, headless=headless, metrics_collector=metrics_collector)

    logger.info("=== Visa Auto-Booking Bot — Fase 3 ===")
    logger.info("Config: %s", config_path)
    logger.info("Portal demo: %s", config.portal_url)
    await bot.run(max_successful_bookings=1)


if __name__ == "__main__":
    asyncio.run(main())
