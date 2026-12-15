"""Frontend-Module (Popup/Karte und Konfig-Panel) ausliefern und in Home Assistant laden."""
from __future__ import annotations

from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

from .const import DOMAIN

JS_URL = f"/{DOMAIN}_static/enhanced-sentinel.js"
PANEL_JS_URL = f"/{DOMAIN}_static/enhanced-sentinel-panel.js"
PANEL_PATH = "enhanced-sentinel"


async def _version(hass: HomeAssistant) -> str:
    """Version aus manifest.json: ändert sich bei jedem Release, damit der Browser neu lädt."""
    integration = await async_get_integration(hass, DOMAIN)
    return str(integration.version or "0")


async def async_register_frontend(hass: HomeAssistant) -> None:
    """Statische Dateien freigeben und das Popup-Modul bei jedem Frontend automatisch laden."""
    if hass.data.setdefault(DOMAIN, {}).get("_frontend"):
        return
    base = Path(__file__).parent / "frontend"
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(JS_URL, str(base / "enhanced-sentinel.js"), False),
            StaticPathConfig(PANEL_JS_URL, str(base / "enhanced-sentinel-panel.js"), False),
        ]
    )
    add_extra_js_url(hass, f"{JS_URL}?v={await _version(hass)}")
    hass.data[DOMAIN]["_frontend"] = True


async def async_register_panel(hass: HomeAssistant, require_admin: bool = True) -> None:
    """Konfig-Panel in der Seitenleiste.

    Standard: nur Admins. Sind in den Optionen Personen freigegeben, ist das Panel nicht mehr
    von Home Assistant gesperrt; die Verwaltungsbefehle prüfen dann Admin oder freigegebene Person.
    """
    store = hass.data.setdefault(DOMAIN, {})
    if store.get("_panel"):
        return
    await panel_custom.async_register_panel(
        hass,
        webcomponent_name="enhanced-sentinel-panel",
        frontend_url_path=PANEL_PATH,
        module_url=f"{PANEL_JS_URL}?v={await _version(hass)}",
        sidebar_title="Sentinel",
        sidebar_icon="mdi:shield-home",
        require_admin=require_admin,
        config={},
    )
    store["_panel"] = True


def async_unregister_panel(hass: HomeAssistant) -> None:
    """Panel entfernen, wenn die Integration entladen wird."""
    if hass.data.get(DOMAIN, {}).pop("_panel", None):
        frontend.async_remove_panel(hass, PANEL_PATH)
