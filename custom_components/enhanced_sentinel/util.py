"""Hilfsfunktionen."""
from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .const import MAX_DELAY, MIN_DELAY


def display_name(hass: HomeAssistant, entity_id: str | None) -> str:
    """Anzeigename einer Entität ohne Doppelung.

    Home Assistant setzt friendly_name aus Gerät und Entität zusammen
    ("Sensor Wohnungstür" + "Tür" = "Sensor Wohnungstür Tür"). Gehört die Entität zu
    einem Gerät und hat keinen eigenen, vom Nutzer vergebenen Namen, nehmen wir den
    Gerätenamen. Sonst bleibt es beim bisherigen Namen.
    """
    if not entity_id:
        return "unbekannt"
    st = hass.states.get(entity_id)
    fallback = (st.attributes.get("friendly_name") if st else None) or entity_id
    entry = er.async_get(hass).async_get(entity_id)
    if entry is None or entry.name or not entry.device_id:
        return fallback
    device = dr.async_get(hass).async_get(entry.device_id)
    if device is None:
        return fallback
    return device.name_by_user or device.name or fallback


def area_name(hass: HomeAssistant, entity_id: str | None) -> str | None:
    """Raum der Entität (eigener Bereich, sonst der des Geräts) oder None."""
    if not entity_id:
        return None
    entry = er.async_get(hass).async_get(entity_id)
    if entry is None:
        return None
    area_id = entry.area_id
    if not area_id and entry.device_id:
        device = dr.async_get(hass).async_get(entry.device_id)
        area_id = device.area_id if device else None
    if not area_id:
        return None
    area = ar.async_get(hass).async_get_area(area_id)
    return area.name if area else None


def sensor_kind(device_class: str | None) -> str:
    """Art des Sensors für Meldungen und Dashboards: window, door, garage_door oder opening."""
    return device_class if device_class in ("window", "door", "garage_door") else "opening"


def duration_to_seconds(value: Any, default: int) -> int:
    """Wandelt einen DurationSelector-Wert (dict) oder eine Zahl in Sekunden um."""
    if value is None:
        return default
    if isinstance(value, (int, float)):
        seconds = int(value)
    elif isinstance(value, dict):
        seconds = (
            int(value.get("hours", 0)) * 3600
            + int(value.get("minutes", 0)) * 60
            + int(value.get("seconds", 0))
        )
    else:
        return default
    return max(MIN_DELAY, min(MAX_DELAY, seconds))


def seconds_to_duration(seconds: int) -> dict[str, int]:
    """Sekunden als dict für den DurationSelector."""
    seconds = max(0, int(seconds))
    return {
        "hours": seconds // 3600,
        "minutes": (seconds % 3600) // 60,
        "seconds": seconds % 60,
    }
