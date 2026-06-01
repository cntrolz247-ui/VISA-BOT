"""Notificaciones externas vía Telegram Bot API."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Optional

import aiohttp

from src.config import AppConfig, TelegramConfig

logger = logging.getLogger(__name__)

TELEGRAM_API_BASE = "https://api.telegram.org/bot{token}/sendMessage"


class Notifier(ABC):
    """Interfaz base para canales de notificación."""

    @abstractmethod
    async def notify_booking_success(
        self,
        message: str,
        applicant_name: str,
        latency_ms: float | None = None,
    ) -> None:
        ...

    @abstractmethod
    async def notify_circuit_breaker_open(
        self,
        failures: int,
        max_failures: int,
        last_reason: str,
    ) -> None:
        ...


class NullNotifier(Notifier):
    """No-op cuando Telegram está deshabilitado."""

    async def notify_booking_success(
        self,
        message: str,
        applicant_name: str,
        latency_ms: float | None = None,
    ) -> None:
        logger.debug("Notificaciones deshabilitadas (éxito omitido).")

    async def notify_circuit_breaker_open(
        self,
        failures: int,
        max_failures: int,
        last_reason: str,
    ) -> None:
        logger.debug("Notificaciones deshabilitadas (alerta circuit breaker omitida).")


class TelegramNotifier(Notifier):
    """
    Envía mensajes usando la API HTTP de Telegram con aiohttp (async nativo).

    Requiere bot_token y chat_id en config.yaml o variables de entorno:
      - TELEGRAM_BOT_TOKEN
      - TELEGRAM_CHAT_ID
    """

    def __init__(self, telegram_config: TelegramConfig) -> None:
        self.config = telegram_config
        self._session: Optional[aiohttp.ClientSession] = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=15),
            )
        return self._session

    async def close(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()

    async def _send(self, text: str) -> bool:
        url = TELEGRAM_API_BASE.format(token=self.config.bot_token)
        payload = {
            "chat_id": self.config.chat_id,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }

        try:
            session = await self._get_session()
            async with session.post(url, json=payload) as response:
                if response.status == 200:
                    logger.info("Notificación Telegram enviada.")
                    return True
                body = await response.text()
                logger.error("Telegram API error %s: %s", response.status, body)
                return False
        except aiohttp.ClientError as exc:
            logger.error("Error de red enviando a Telegram: %s", exc)
            return False

    async def notify_booking_success(
        self,
        message: str,
        applicant_name: str,
        latency_ms: float | None = None,
    ) -> None:
        latency_line = ""
        if latency_ms is not None:
            latency_line = (
                f"\n<b>Tiempo de ejecución de reserva:</b> {latency_ms:.0f}ms"
            )

        text = (
            "✅ <b>Cita confirmada</b>"
            f"{latency_line}\n\n"
            f"<b>Solicitante:</b> {applicant_name}\n"
            f"<b>Detalle:</b> {message}"
        )
        await self._send(text)

    async def notify_circuit_breaker_open(
        self,
        failures: int,
        max_failures: int,
        last_reason: str,
    ) -> None:
        text = (
            "🚨 <b>Alerta: Circuit Breaker abierto</b>\n\n"
            f"Fallos consecutivos: <b>{failures}/{max_failures}</b>\n"
            f"Último motivo: <code>{last_reason or 'desconocido'}</code>\n\n"
            "El bot se detuvo. Revisa logs y reinicia manualmente."
        )
        await self._send(text)


def build_notifier(config: AppConfig) -> Notifier:
    """Factory: Telegram si está habilitado, NullNotifier en caso contrario."""
    if config.telegram.enabled:
        logger.info("Notificaciones Telegram habilitadas.")
        return TelegramNotifier(config.telegram)
    logger.info("Notificaciones Telegram deshabilitadas (config o credenciales vacías).")
    return NullNotifier()
