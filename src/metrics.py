"""
Métricas de latencia y logging transaccional (tabla de hechos).

Cada evento crítico se persiste en JSONL/CSV para importación a herramientas BI.
"""

from __future__ import annotations

import asyncio
import csv
import json
import logging
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from functools import wraps
from pathlib import Path
from typing import Any, Callable, Optional, TypeVar

logger = logging.getLogger(__name__)

F = TypeVar("F", bound=Callable[..., Any])

_DEFAULT_COLLECTOR: Optional["MetricsCollector"] = None


class EventStatus(str, Enum):
    SUCCESS = "SUCCESS"
    FAILURE = "FAILURE"
    CIRCUIT_OPEN = "CIRCUIT_OPEN"


@dataclass(frozen=True)
class MetricEvent:
    """Registro atómico de la tabla de hechos transaccional."""

    timestamp: str
    module: str
    action: str
    latency_ms: float
    status: EventStatus
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def create(
        cls,
        module: str,
        action: str,
        latency_ms: float,
        status: EventStatus,
        metadata: dict[str, Any] | None = None,
    ) -> "MetricEvent":
        return cls(
            timestamp=datetime.now(timezone.utc).isoformat(),
            module=module,
            action=action,
            latency_ms=round(latency_ms, 2),
            status=status,
            metadata=metadata or {},
        )


def _infer_status(result: Any) -> EventStatus:
    if isinstance(result, bool):
        return EventStatus.SUCCESS if result else EventStatus.FAILURE
    if isinstance(result, tuple) and result:
        return EventStatus.SUCCESS if result[0] else EventStatus.FAILURE
    return EventStatus.SUCCESS


class TransactionFactStore:
    """
    Persiste eventos en JSONL o CSV con rotación por tamaño de archivo.

    JSONL es el formato por defecto (una fila = un hecho, ideal para ETL/BI).
    """

    CSV_HEADERS = ["timestamp", "module", "action", "latency_ms", "status", "metadata"]

    def __init__(
        self,
        output_path: Path,
        fmt: str = "jsonl",
        rotate_max_bytes: int = 10_485_760,
        rotate_backup_count: int = 5,
    ) -> None:
        self.output_path = output_path
        self.fmt = fmt.lower()
        self.rotate_max_bytes = rotate_max_bytes
        self.rotate_backup_count = rotate_backup_count
        self._write_lock = asyncio.Lock()
        self.output_path.parent.mkdir(parents=True, exist_ok=True)

    def _rotate_if_needed(self) -> None:
        if not self.output_path.exists():
            return
        if self.output_path.stat().st_size < self.rotate_max_bytes:
            return

        for index in range(self.rotate_backup_count - 1, 0, -1):
            src = self.output_path.with_suffix(f"{self.output_path.suffix}.{index}")
            dst = self.output_path.with_suffix(f"{self.output_path.suffix}.{index + 1}")
            if src.exists():
                if dst.exists():
                    dst.unlink()
                src.rename(dst)

        backup = self.output_path.with_suffix(f"{self.output_path.suffix}.1")
        if backup.exists():
            backup.unlink()
        self.output_path.rename(backup)
        logger.info("Archivo de métricas rotado: %s", backup.name)

    def _append_csv(self, event: MetricEvent) -> None:
        write_header = not self.output_path.exists() or self.output_path.stat().st_size == 0
        with self.output_path.open("a", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=self.CSV_HEADERS)
            if write_header:
                writer.writeheader()
            writer.writerow(
                {
                    "timestamp": event.timestamp,
                    "module": event.module,
                    "action": event.action,
                    "latency_ms": event.latency_ms,
                    "status": event.status.value,
                    "metadata": json.dumps(event.metadata, ensure_ascii=False),
                }
            )

    def _append_jsonl(self, event: MetricEvent) -> None:
        payload = asdict(event)
        payload["status"] = event.status.value
        line = json.dumps(payload, ensure_ascii=False)
        with self.output_path.open("a", encoding="utf-8") as handle:
            handle.write(line + "\n")

    def append(self, event: MetricEvent) -> None:
        self._rotate_if_needed()
        if self.fmt == "csv":
            self._append_csv(event)
        else:
            self._append_jsonl(event)

    async def append_async(self, event: MetricEvent) -> None:
        async with self._write_lock:
            await asyncio.to_thread(self.append, event)


class MetricsCollector:
    """Orquesta medición, logging estructurado y persistencia transaccional."""

    def __init__(self, store: TransactionFactStore, enabled: bool = True) -> None:
        self.store = store
        self.enabled = enabled

    @classmethod
    def from_settings(
        cls,
        output_dir: Path,
        file_prefix: str = "booking_events",
        fmt: str = "jsonl",
        enabled: bool = True,
        rotate_max_bytes: int = 10_485_760,
        rotate_backup_count: int = 5,
    ) -> "MetricsCollector":
        extension = "csv" if fmt.lower() == "csv" else "jsonl"
        output_path = output_dir / f"{file_prefix}.{extension}"
        store = TransactionFactStore(
            output_path=output_path,
            fmt=fmt,
            rotate_max_bytes=rotate_max_bytes,
            rotate_backup_count=rotate_backup_count,
        )
        return cls(store=store, enabled=enabled)

    async def record(
        self,
        module: str,
        action: str,
        latency_ms: float,
        status: EventStatus,
        metadata: dict[str, Any] | None = None,
    ) -> MetricEvent:
        event = MetricEvent.create(
            module=module,
            action=action,
            latency_ms=latency_ms,
            status=status,
            metadata=metadata,
        )

        logger.info(
            "METRIC | %s | %s | %.2fms | %s",
            event.module,
            event.action,
            event.latency_ms,
            event.status.value,
        )

        if self.enabled:
            await self.store.append_async(event)

        return event


def init_metrics_collector(collector: MetricsCollector) -> None:
    global _DEFAULT_COLLECTOR
    _DEFAULT_COLLECTOR = collector


def get_metrics_collector() -> MetricsCollector:
    if _DEFAULT_COLLECTOR is None:
        raise RuntimeError(
            "MetricsCollector no inicializado. Llama a setup_telemetry() al arrancar."
        )
    return _DEFAULT_COLLECTOR


def measure_latency(
    action: str,
    module: str | None = None,
) -> Callable[[F], F]:
    """
    Decorador async que mide latencia en ms y persiste un hecho transaccional.

    El collector se obtiene de `self.metrics_collector` (DI) o del singleton global.
    Tras la ejecución, guarda `self.last_latency_ms` y `self.last_metric_event`.
    """

    def decorator(func: F) -> F:
        @wraps(func)
        async def wrapper(self, *args, **kwargs):
            collector: MetricsCollector = getattr(self, "metrics_collector", None) or get_metrics_collector()
            mod = module or getattr(self, "__class__", type(self)).__module__
            action_name = action

            start = time.perf_counter()
            status = EventStatus.SUCCESS
            result: Any = None

            try:
                result = await func(self, *args, **kwargs)
                status = _infer_status(result)
                return result
            except Exception as exc:
                status = EventStatus.FAILURE
                result = exc
                raise
            finally:
                latency_ms = (time.perf_counter() - start) * 1000
                metadata: dict[str, Any] = {}

                if status == EventStatus.FAILURE and isinstance(result, Exception):
                    metadata["error"] = type(result).__name__
                elif isinstance(result, tuple) and len(result) > 1 and isinstance(result[1], str):
                    metadata["detail"] = result[1][:200]

                event = await collector.record(
                    module=mod,
                    action=action_name,
                    latency_ms=latency_ms,
                    status=status,
                    metadata=metadata,
                )
                self.last_latency_ms = event.latency_ms
                self.last_metric_event = event

        return wrapper  # type: ignore[return-value]

    return decorator
