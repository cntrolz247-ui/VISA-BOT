"""Carga y validación de config.yaml — Listo para producción Dual."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, List

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config.yaml"


@dataclass(frozen=True)
class LoginSelectors:
    email: str
    password: str
    submit: str
    policy_checkbox: str = ""  # Soportado para el portal real


@dataclass(frozen=True)
class CalendarSelectors:
    section: str
    available_slot: str  # Corregido: Mapea directamente con monitor.py


@dataclass(frozen=True)
class FormSelectors:
    section: str
    first_name: str
    last_name: str
    passport_number: str
    date_of_birth: str
    nationality: str
    phone: str
    email: str
    captcha_input: str
    confirm_button: str


@dataclass(frozen=True)
class PortalSelectors:
    login: LoginSelectors
    calendar: CalendarSelectors
    form: FormSelectors
    status: str


@dataclass(frozen=True)
class TelegramConfig:
    enabled: bool
    bot_token: str
    chat_id: str


@dataclass(frozen=True)
class TelemetryConfig:
    enabled: bool
    format: str
    output_dir: Path
    file_prefix: str
    rotate_max_bytes: int
    rotate_backup_count: int


@dataclass(frozen=True)
class StealthConfig:
    enabled: bool
    human_delay_min_ms: int
    human_delay_max_ms: int
    inject_consistency_scripts: bool


@dataclass(frozen=True)
class CaptchaConfig:
    enabled: bool
    demo_answer: str
    service: str
    api_key: str
    auto_detect: bool


@dataclass(frozen=True)
class AppConfig:
    """Configuración centralizada leída desde config.yaml."""

    portal_url: str
    selectors: PortalSelectors
    calendar_poll_interval: float
    max_consecutive_failures: int
    login_timeout_ms: int
    form_timeout_ms: int
    slot_taken_message: str
    success_keywords: List[str]
    browser_headless: bool
    viewport_width: int
    viewport_height: int
    browser_locale: str
    browser_timezone_id: str
    browser_accept_language: str
    browser_user_agent: str
    stealth: StealthConfig
    captcha: CaptchaConfig
    telegram: TelegramConfig
    telemetry: TelemetryConfig
    client_profile_path: Path
    config_path: Path = field(default=DEFAULT_CONFIG_PATH)

    @property
    def captcha_demo_answer(self) -> str:
        return self.captcha.demo_answer

    @classmethod
    def load(cls, config_path: Path | None = None) -> "AppConfig":
        """Reincorporado para compatibilidad absoluta con autobooking_poc.py."""
        path = config_path or DEFAULT_CONFIG_PATH
        raw: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8"))

        # Determinar URL (Local demo o producción real)
        if "portal" in raw and "demo_html" in raw["portal"] and raw["portal"]["demo_html"]:
            demo_html = PROJECT_ROOT / raw["portal"]["demo_html"]
            portal_url = demo_html.as_uri()
        else:
            portal_url = raw.get("portal_url", "https://ais.usvisa-info.com/es-pe/niv/users/sign_in")

        # Mapeo de Selectores
        sel = raw["selectors"]
        selectors = PortalSelectors(
            login=LoginSelectors(
                email=sel["login"]["email"],
                password=sel["login"]["password"],
                submit=sel["login"]["submit"],
                policy_checkbox=sel["login"].get("policy_checkbox", ""),
            ),
            calendar=CalendarSelectors(
                section=sel["calendar"]["section"],
                available_slot=sel["calendar"]["available_slot"], # Enlazado perfectamente
            ),
            form=FormSelectors(**sel["form"]),
            status=sel["status"],
        )

        monitoring = raw["monitoring"]
        messages = raw["messages"]
        browser = raw["browser"]
        
        # Configuración de Telegram (Evita que notifier.py falle)
        telegram_raw = raw.get("telegram", {})
        bot_token = os.getenv("TELEGRAM_BOT_TOKEN") or telegram_raw.get("bot_token", "")
        chat_id = os.getenv("TELEGRAM_CHAT_ID") or telegram_raw.get("chat_id", "")
        telegram_enabled = telegram_raw.get("enabled", False) and bool(bot_token and chat_id)

        # Configuración de CAPTCHA compatible con Entornos Inyectados
        captcha_raw = raw.get("captcha", {})
        captcha_api_key = os.getenv("CAPTCHA_API_KEY") or captcha_raw.get("api_key", "")
        captcha_service = os.getenv("CAPTCHA_PROVIDER") or captcha_raw.get("service", "demo")

        # Configuración Headless Flexible (Entorno-Agnóstico)
        env_headless = os.getenv("BROWSER_HEADLESS")
        if env_headless is not None:
            headless_mode = env_headless.lower() in ("true", "1", "yes")
        else:
            headless_mode = bool(browser.get("headless", False))

        stealth_raw = raw.get("stealth", {})
        telemetry_raw = raw.get("telemetry", {})
        profile_rel = raw.get("paths", {}).get("client_profile", "data/client_profile.json")

        return cls(
            portal_url=portal_url,
            selectors=selectors,
            calendar_poll_interval=float(monitoring["calendar_poll_interval"]),
            max_consecutive_failures=int(monitoring["max_consecutive_failures"]),
            login_timeout_ms=int(monitoring["login_timeout_ms"]),
            form_timeout_ms=int(monitoring["form_timeout_ms"]),
            slot_taken_message=str(messages["slot_taken"]),
            success_keywords=list(messages["success_keywords"]),
            browser_headless=headless_mode,
            viewport_width=int(browser.get("viewport_width", 1280)),
            viewport_height=int(browser.get("viewport_height", 720)),
            browser_locale=str(browser.get("locale", "es-ES")),
            browser_timezone_id=str(browser.get("timezone_id", "Europe/Madrid")),
            browser_accept_language=str(browser.get("accept_language", "es-ES,es;q=0.9,en;q=0.8")),
            browser_user_agent=str(browser.get("user_agent", "")),
            stealth=StealthConfig(
                enabled=bool(stealth_raw.get("enabled", True)),
                human_delay_min_ms=int(stealth_raw.get("human_delay_min_ms", 100)),
                human_delay_max_ms=int(stealth_raw.get("human_delay_max_ms", 400)),
                inject_consistency_scripts=bool(stealth_raw.get("inject_consistency_scripts", False)),
            ),
            captcha=CaptchaConfig(
                enabled=bool(captcha_raw.get("enabled", False)),
                demo_answer=str(captcha_raw.get("demo_answer", "DEMO123")),
                service=str(captcha_service),
                api_key=str(captcha_api_key),
                auto_detect=bool(captcha_raw.get("auto_detect", True)),
            ),
            telegram=TelegramConfig(
                enabled=telegram_enabled,
                bot_token=bot_token,
                chat_id=str(chat_id),
            ),
            telemetry=TelemetryConfig(
                enabled=bool(telemetry_raw.get("enabled", True)),
                format=str(telemetry_raw.get("format", "jsonl")),
                output_dir=PROJECT_ROOT / telemetry_raw.get("output_dir", "data/metrics"),
                file_prefix=str(telemetry_raw.get("file_prefix", "booking_events")),
                rotate_max_bytes=int(telemetry_raw.get("rotate_max_bytes", 10_485_760)),
                rotate_backup_count=int(telemetry_raw.get("rotate_backup_count", 5)),
            ),
            client_profile_path=PROJECT_ROOT / profile_rel,
            config_path=path,
        )