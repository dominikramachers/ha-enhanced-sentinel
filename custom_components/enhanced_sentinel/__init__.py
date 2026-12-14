"""Enhanced Sentinel: Alarmanlage für Home Assistant."""
from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import (
    CONF_ADMIN_ONLY,
    CONF_ARM_GRACE,
    CONF_ENTRY_DELAY,
    CONF_EXIT_DELAY,
    CONF_OUTPUTS,
    CONF_USE_GPS,
    CONF_USE_UNIFI,
    DEFAULT_ADMIN_ONLY,
    DEFAULT_ARM_GRACE,
    DEFAULT_ENTRY_DELAY,
    DEFAULT_EXIT_DELAY,
    DEFAULT_OUTPUTS,
    DEFAULT_USE_GPS,
    DEFAULT_USE_UNIFI,
    DOMAIN,
)
from .util import duration_to_seconds

_LOGGER = logging.getLogger(__name__)


def get_settings(entry: ConfigEntry) -> dict:
    """Wirksame Einstellungen (Optionen mit Standardwerten), Zeiten in Sekunden."""
    opts = entry.options
    return {
        CONF_USE_GPS: opts.get(CONF_USE_GPS, DEFAULT_USE_GPS),
        CONF_USE_UNIFI: opts.get(CONF_USE_UNIFI, DEFAULT_USE_UNIFI),
        CONF_ARM_GRACE: duration_to_seconds(opts.get(CONF_ARM_GRACE), DEFAULT_ARM_GRACE),
        CONF_EXIT_DELAY: duration_to_seconds(opts.get(CONF_EXIT_DELAY), DEFAULT_EXIT_DELAY),
        CONF_ENTRY_DELAY: duration_to_seconds(opts.get(CONF_ENTRY_DELAY), DEFAULT_ENTRY_DELAY),
        CONF_ADMIN_ONLY: opts.get(CONF_ADMIN_ONLY, DEFAULT_ADMIN_ONLY),
        CONF_OUTPUTS: list(opts.get(CONF_OUTPUTS, DEFAULT_OUTPUTS)),
    }


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Integration einrichten.

    Etappe 1: nur Grundgerüst und Einstellungen. Zustandsautomat, Sensoren und
    die alarm_control_panel-Entität folgen in Etappe 2.
    """
    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = {"settings": get_settings(entry)}
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    _LOGGER.debug("Enhanced Sentinel eingerichtet: %s", hass.data[DOMAIN][entry.entry_id])
    return True


async def _async_options_updated(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Bei geänderten Optionen neu laden."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Integration entladen."""
    hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    return True
