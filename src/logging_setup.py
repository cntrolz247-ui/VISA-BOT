"""Configuración de logging y telemetría transaccional."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.config import AppConfig

from src.metrics import MetricsCollector, init_metrics_collector

logger = logging.getLogger(__name__)


def setup_logging(level: int = logging.INFO) -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )


def setup_telemetry(config: "AppConfig") -> MetricsCollector:
    """
    Inicializa el collector global a partir de config.yaml.

    Debe llamarse una vez al arrancar el bot, antes de AuthManager/BookingEngine.
    """
    telemetry = config.telemetry
    collector = MetricsCollector.from_settings(
        output_dir=telemetry.output_dir,
        file_prefix=telemetry.file_prefix,
        fmt=telemetry.format,
        enabled=telemetry.enabled,
        rotate_max_bytes=telemetry.rotate_max_bytes,
        rotate_backup_count=telemetry.rotate_backup_count,
    )
    init_metrics_collector(collector)

    if telemetry.enabled:
        logger.info(
            "Telemetría habilitada → %s (%s)",
            collector.store.output_path,
            telemetry.format.upper(),
        )
    else:
        logger.info("Telemetría deshabilitada (solo logging en consola).")

    return collector
