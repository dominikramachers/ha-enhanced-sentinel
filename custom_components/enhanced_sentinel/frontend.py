"""Frontend-Modul (Popup und Karte) ausliefern und in Home Assistant laden."""
from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant

from .const import DOMAIN

FRONTEND_VERSION = "0.5.0"
JS_URL = f"/{DOMAIN}_static/enhanced-sentinel.js"


async def async_register_frontend(hass: HomeAssistant) -> None:
    """Statische Datei freigeben und bei jedem Frontend automatisch laden."""
    if hass.data.setdefault(DOMAIN, {}).get("_frontend"):
        return
    path = Path(__file__).parent / "frontend" / "enhanced-sentinel.js"
    await hass.http.async_register_static_paths([StaticPathConfig(JS_URL, str(path), False)])
    add_extra_js_url(hass, f"{JS_URL}?v={FRONTEND_VERSION}")
    hass.data[DOMAIN]["_frontend"] = True
