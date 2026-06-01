"""Modelos de dominio compartidos."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from enum import Enum, auto
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class ClientProfile:
    """Perfil pre-cargado del solicitante para inyección instantánea en formularios."""

    credentials: dict[str, str]
    applicant: dict[str, str]
    booking_preferences: dict[str, Any]

    @classmethod
    def from_json(cls, path: Path) -> "ClientProfile":
        raw = json.loads(path.read_text(encoding="utf-8"))
        required_applicant_keys = {
            "first_name",
            "last_name",
            "passport_number",
            "date_of_birth",
            "nationality",
            "phone",
            "email",
        }
        missing = required_applicant_keys - set(raw.get("applicant", {}))
        if missing:
            raise ValueError(f"Faltan campos obligatorios en applicant: {missing}")
        return cls(
            credentials=raw["credentials"],
            applicant=raw["applicant"],
            booking_preferences=raw.get("booking_preferences", {}),
        )


class BotState(Enum):
    IDLE = auto()
    MONITORING = auto()
    BOOKING = auto()
    RECOVERING = auto()
    STOPPED = auto()


@dataclass
class CircuitBreaker:
    """Detiene el bot solo tras superar el umbral de fallos consecutivos."""

    max_consecutive_failures: int = 10
    consecutive_failures: int = 0
    state: BotState = BotState.IDLE
    last_failure_reason: str = ""

    def record_success(self) -> None:
        self.consecutive_failures = 0
        self.last_failure_reason = ""
        self.state = BotState.MONITORING

    def record_failure(self, reason: str) -> bool:
        self.consecutive_failures += 1
        self.last_failure_reason = reason
        logger.warning(
            "Fallo crítico (%s). Consecutivos: %d/%d",
            reason,
            self.consecutive_failures,
            self.max_consecutive_failures,
        )
        if self.consecutive_failures >= self.max_consecutive_failures:
            self.state = BotState.STOPPED
            logger.error("Circuit breaker abierto: demasiados fallos consecutivos.")
            return False
        self.state = BotState.RECOVERING
        return True

    def is_open(self) -> bool:
        return self.consecutive_failures >= self.max_consecutive_failures

    def start_monitoring(self) -> None:
        self.state = BotState.MONITORING

    def start_booking(self) -> None:
        self.state = BotState.BOOKING
