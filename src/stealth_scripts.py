"""
Scripts de consistencia del navegador para el portal demo local.

NOTA IMPORTANTE:
  No incluye técnicas anti-detección (ocultar webdriver, ruido en canvas,
  spoofing WebGL, etc.). Esas técnicas están pensadas para evadir sistemas
  anti-bot y no forman parte de este proyecto.

  Si ``inject_consistency_scripts`` está activo en config.yaml, solo alinea
  propiedades de idioma con la configuración del bot.
"""

from __future__ import annotations

from playwright.async_api import Page

LOCALE_CONSISTENCY_SCRIPT = """
Object.defineProperty(navigator, 'languages', {
    get: () => ['es-ES', 'es', 'en-US', 'en']
});
Object.defineProperty(navigator, 'language', {
    get: () => 'es-ES'
});
"""


async def inject_browser_consistency_scripts(page: Page, *, enabled: bool = True) -> None:
    """
    Inyecta scripts de consistencia (no evasión) antes y durante la navegación.

    Args:
        page: Página Playwright activa.
        enabled: Si es False, no hace nada.
    """
    if not enabled:
        return
    await page.add_init_script(LOCALE_CONSISTENCY_SCRIPT)
