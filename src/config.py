"""Configuración de la aplicación cargada desde YAML y Variables de Entorno."""

from __future__ import annotations

import os  # ◄ Añadido para leer configuraciones del sistema operativo
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List

import yaml


@dataclass
class LoginSelectors:
    email: str
    password: str
    submit: str
    policy_checkbox: str = ""


@dataclass
class CalendarSelectors:
    section: str
    slots: str
    body: str


@dataclass
class SelectorsConfig:
    login: LoginSelectors
    calendar: CalendarSelectors
    status: str


@dataclass
class StealthConfig:
    enabled: bool
    human_delay_min_ms: int
    human_delay_max_ms: int
    inject_consistency_scripts: bool


@dataclass
class AppConfig:
    portal_url: str
    client_profile_path: str
    max_consecutive_failures: int
    login_timeout_ms: int
    calendar_poll_interval: float
    success_keywords: List[str]
    
    captcha_provider: str  
    captcha_api_key: str
    
    browser_headless: bool
    viewport_width: int
    viewport_height: int
    browser_locale: str
    browser_timezone_id: str
    browser_accept_language: str
    browser_user_agent: str
    
    selectors: SelectorsConfig
    stealth: StealthConfig

    @classmethod
    def from_yaml(cls, path: str | Path) -> AppConfig:
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)

        sel = data["selectors"]
        selectors_cfg = SelectorsConfig(
            login=LoginSelectors(
                email=sel["login"]["email"],
                password=sel["login"]["password"],
                submit=sel["login"]["submit"],
                policy_checkbox=sel["login"].get("policy_checkbox", ""),
            ),
            calendar=CalendarSelectors(
                section=sel["calendar"]["section"],
                slots=sel["calendar"]["slots"],
                body=sel["calendar"]["body"],
            ),
            status=sel["status"],
        )

        st = data["stealth"]
        stealth_cfg = StealthConfig(
            enabled=st["enabled"],
            human_delay_min_ms=st["human_delay_min_ms"],
            human_delay_max_ms=st["human_delay_max_ms"],
            inject_consistency_scripts=st["inject_consistency_scripts"],
        )

        # ◄ ESTRATEGIA DE FLEXIBILIDAD:
        # Primero busca si definiste la API Key en el sistema operativo (Entorno VPS/Producción).
        # Si no existe, recurre al archivo config.yaml de manera segura.
        api_key = os.environ.get("CAPTCHA_API_KEY") or data.get("captcha_api_key", "")
        provider = os.environ.get("CAPTCHA_PROVIDER") or data.get("captcha_provider", "demo")
        
        # Permite forzar el modo headless desde una variable de entorno si el servidor lo requiere
        env_headless = os.environ.get("BROWSER_HEADLESS")
        if env_headless is not None:
            headless_mode = env_headless.lower() in ("true", "1", "yes")
        else:
            headless_mode = data["browser_headless"]

        return cls(
            portal_url=data["portal_url"],
            client_profile_path=data["client_profile_path"],
            max_consecutive_failures=data["max_consecutive_failures"],
            login_timeout_ms=data["login_timeout_ms"],
            calendar_poll_interval=data["calendar_poll_interval"],
            success_keywords=data["success_keywords"],
            
            captcha_provider=provider,
            captcha_api_key=api_key,
            
            browser_headless=headless_mode,
            viewport_width=data["viewport_width"],
            viewport_height=data["viewport_height"],
            browser_locale=data["browser_locale"],
            browser_timezone_id=data["browser_timezone_id"],
            browser_accept_language=data["browser_accept_language"],
            browser_user_agent=data["browser_user_agent"],
            selectors=selectors_cfg,
            stealth=stealth_cfg,
        )