"""Módulo extensible para resolución de CAPTCHAs (Demo, Manual y Anti-Captcha)."""

from __future__ import annotations

import asyncio
import logging
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

import httpx
from playwright.async_api import Page

from src.config import AppConfig
from src.models import BotError, ErrorCategory

logger = logging.getLogger(__name__)


class CaptchaSolver(ABC):
    """Clase abstracta base para todos los resolvedores de CAPTCHA."""

    @abstractmethod
    async def solve(self, page: Page) -> bool:
        """
        Retorna True si el CAPTCHA fue resuelto e inyectado con éxito.
        """
        pass


class AntiCaptchaSolver(CaptchaSolver):
    """
    Resolvedor real integrado con la API de Anti-Captcha.
    Extrae la sitekey de Google reCAPTCHA v2 e inyecta el token de bypass.
    """
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.api_key = config.captcha.api_key
        self.base_url = "https://api.anti-captcha.com"
        self.timeout_seconds = 60

        if not self.api_key:
            logger.error("AntiCaptchaSolver instanciado sin una API Key válida en config.yaml.")

    async def solve(self, page: Page) -> bool:
        logger.info("Iniciando bypass automatizado de reCAPTCHA v2 vía Anti-Captcha...")
        
        # Selector estándar del iframe del reCAPTCHA de Google
        recaptcha_anchor = "iframe[src*='google.com/recaptcha/api2/anchor']"
        
        try:
            # 1. Extraer la sitekey dinámicamente desde el DOM de la embajada
            iframe_element = page.locator(recaptcha_anchor)
            iframe_src = await iframe_element.get_attribute("src")
            
            if not iframe_src or "k=" not in iframe_src:
                logger.error("No se pudo extraer el parámetro 'sitekey' (k=) del iframe de Google.")
                return False
                
            site_key = iframe_src.split("k=")[1].split("&")[0]
            logger.info(f"Sitekey identificada con éxito: {site_key}")

            # 2. Crear la tarea en la API remota de Anti-Captcha
            create_task_payload = {
                "clientKey": self.api_key,
                "task": {
                    "type": "NoCaptchaTaskProxyless",
                    "websiteURL": page.url,
                    "websiteKey": site_key
                }
            }

            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(f"{self.base_url}/createTask", json=create_task_payload)
                response.raise_for_status()
                result = response.json()
                
                if result.get("errorId", 0) > 0:
                    logger.error(f"Error de Anti-Captcha al crear tarea: {result.get('errorDescription')}")
                    return False
                
                task_id = result.get("taskId")
                logger.info(f"Tarea asignada en la nube. Task ID: {task_id}. Esperando resolución humana externa...")

                # 3. Bucle de sondeo asíncrono (Polling) sin congelar el VPS/Servidor
                elapsed_time = 0
                poll_interval = 3
                get_result_payload = {"clientKey": self.api_key, "taskId": task_id}

                while elapsed_time < self.timeout_seconds:
                    await asyncio.sleep(poll_interval)
                    elapsed_time += poll_interval
                    
                    res_status = await client.post(f"{self.base_url}/getTaskResult", json=get_result_payload)
                    res_status.raise_for_status()
                    status_result = res_status.json()
                    
                    if status_result.get("errorId", 0) > 0:
                        logger.error(f"Error de Anti-Captcha en consulta: {status_result.get('errorDescription')}")
                        return False
                        
                    if status_result.get("status") == "ready":
                        captcha_token = status_result.get("solution", {}).get("gRecaptchaResponse")
                        logger.info(f"¡CAPTCHA resuelto con éxito externamente en {elapsed_time} segundos!")
                        
                        # 4. Inyectar el token resultante directamente en el DOM oculto de la página
                        await page.evaluate(
                            f"""() => {{
                                document.getElementById('g-recaptcha-response').innerHTML = '{captcha_token}';
                                if (typeof verifyCallback === 'function') {{ verifyCallback('{captcha_token}'); }}
                            }}"""
                        )
                        return True
                
                logger.error("Se agotó el tiempo de espera (Timeout) en el servicio de resolución de CAPTCHA.")
                return False

        except Exception as exc:
            logger.error(f"Fallo crítico inesperado durante el bypass del CAPTCHA: {str(exc)}")
            return False


class DemoCaptchaSolver(CaptchaSolver):
    """Mantiene compatibilidad con el entorno de pruebas local (Fase 1)."""
    def __init__(self, config: AppConfig, human=None) -> None:
        self._answer = config.captcha.demo_answer
        self._input_selector = config.selectors.form.captcha_input
        self._human = human

    async def solve(self, page: Page) -> bool:
        if self._human and self._human.enabled:
            await self._human.human_type(self._input_selector, self._answer)
        else:
            await page.fill(self._input_selector, self._answer)
        logger.info("CAPTCHA de simulación local resuelto instantáneamente.")
        return True


class ManualCaptchaSolver(CaptchaSolver):
    """Pausa el bot para permitir resolución manual por el operador."""
    def __init__(self, config: AppConfig, timeout_seconds: float = 120.0) -> None:
        self._input_selector = config.selectors.form.captcha_input
        self.timeout_seconds = timeout_seconds

    async def solve(self, page: Page) -> bool:
        logger.info(f"Esperando resolución manual en ventana (Máx {self.timeout_seconds}s)...")
        try:
            await page.wait_for_function(
                f"""() => {{
                    const el = document.querySelector('{self._input_selector}');
                    return el && el.value.trim().length >= 4;
                }}""",
                timeout=self.timeout_seconds * 1000,
            )
            return True
        except Exception:
            logger.error("Timeout excedido esperando resolución manual del CAPTCHA.")
            return False


def build_captcha_solver(config: AppConfig, human: Optional[Any] = None) -> CaptchaSolver:
    """
    Factory que instancia el resolvedor correcto según las llaves de config.yaml.
    """
    # Si la configuración global exige el servicio de Anti-Captcha real
    if config.captcha.service == "anti-captcha":
        return AntiCaptchaSolver(config)
        
    # Caída por defecto (Fallback) si es "demo" o si está vacío
    return DemoCaptchaSolver(config, human=human)