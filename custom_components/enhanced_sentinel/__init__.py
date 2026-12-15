"""Enhanced Sentinel: Alarmanlage für Home Assistant."""
from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv

from . import websocket
from .codes import CodeManager
from .const import (
    CONF_ADMIN_ONLY,
    CONF_ARM_GRACE,
    CONF_AUTO_ARM,
    CONF_ENTRY_DELAY,
    CONF_EXIT_DELAY,
    CONF_OPEN_NOTIFY_DELAY,
    CONF_OUTPUTS,
    CONF_PANEL_PERSONS,
    CONF_UNIFI_TRACKERS,
    CONF_USE_GPS,
    CONF_USE_UNIFI,
    DEFAULT_ADMIN_ONLY,
    DEFAULT_ARM_GRACE,
    DEFAULT_AUTO_ARM,
    DEFAULT_ENTRY_DELAY,
    DEFAULT_EXIT_DELAY,
    DEFAULT_OPEN_NOTIFY_DELAY,
    DEFAULT_OUTPUTS,
    DEFAULT_PANEL_PERSONS,
    DEFAULT_UNIFI_TRACKERS,
    DEFAULT_USE_GPS,
    DEFAULT_USE_UNIFI,
    DOMAIN,
    MAX_DELAY,
    ROLES,
    SERVICE_DISARM,
    SERVICE_SET_SENSOR,
)
from .controller import SentinelController
from .frontend import async_register_frontend, async_register_panel, async_unregister_panel
from .notify import SentinelNotifier
from .util import duration_to_seconds

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.ALARM_CONTROL_PANEL]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

SET_SENSOR_SCHEMA = vol.Schema(
    {
        vol.Required("entity_id"): cv.entity_id,
        vol.Required("role"): vol.In(ROLES),
        vol.Optional("delay"): vol.All(vol.Coerce(int), vol.Range(min=0, max=MAX_DELAY)),
    }
)

DISARM_SCHEMA = vol.Schema({vol.Required("code"): cv.string})


def get_settings(entry: ConfigEntry) -> dict:
    """Wirksame Einstellungen (Optionen mit Standardwerten), Zeiten in Sekunden."""
    opts = entry.options
    return {
        CONF_USE_GPS: opts.get(CONF_USE_GPS, DEFAULT_USE_GPS),
        CONF_USE_UNIFI: opts.get(CONF_USE_UNIFI, DEFAULT_USE_UNIFI),
        CONF_UNIFI_TRACKERS: list(opts.get(CONF_UNIFI_TRACKERS, DEFAULT_UNIFI_TRACKERS)),
        CONF_AUTO_ARM: opts.get(CONF_AUTO_ARM, DEFAULT_AUTO_ARM),
        CONF_ARM_GRACE: duration_to_seconds(opts.get(CONF_ARM_GRACE), DEFAULT_ARM_GRACE),
        CONF_EXIT_DELAY: duration_to_seconds(opts.get(CONF_EXIT_DELAY), DEFAULT_EXIT_DELAY),
        CONF_ENTRY_DELAY: duration_to_seconds(opts.get(CONF_ENTRY_DELAY), DEFAULT_ENTRY_DELAY),
        CONF_OPEN_NOTIFY_DELAY: duration_to_seconds(
            opts.get(CONF_OPEN_NOTIFY_DELAY), DEFAULT_OPEN_NOTIFY_DELAY
        ),
        CONF_ADMIN_ONLY: opts.get(CONF_ADMIN_ONLY, DEFAULT_ADMIN_ONLY),
        CONF_PANEL_PERSONS: list(opts.get(CONF_PANEL_PERSONS, DEFAULT_PANEL_PERSONS)),
        CONF_OUTPUTS: list(opts.get(CONF_OUTPUTS, DEFAULT_OUTPUTS)),
    }


def _controller(hass: HomeAssistant) -> SentinelController:
    for data in hass.data.get(DOMAIN, {}).values():
        if isinstance(data, dict) and "controller" in data:
            return data["controller"]
    raise ServiceValidationError("Enhanced Sentinel ist nicht eingerichtet")


async def async_setup(hass: HomeAssistant, config: dict[str, Any]) -> bool:
    """Websocket-Befehle und Frontend-Modul einmalig registrieren."""
    websocket.async_register(hass)
    await async_register_frontend(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Integration einrichten."""
    settings = get_settings(entry)
    codes = CodeManager(hass)
    await codes.async_load()
    controller = SentinelController(hass, settings, codes)
    await controller.async_start()
    notifier = SentinelNotifier(hass, controller, settings)
    notifier.async_start()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {
        "settings": settings,
        "controller": controller,
        "notifier": notifier,
    }

    async def _set_sensor(call: ServiceCall) -> None:
        _controller(hass).set_sensor(
            call.data["entity_id"], call.data["role"], call.data.get("delay")
        )

    async def _disarm(call: ServiceCall) -> None:
        result = await _controller(hass).async_disarm_with_code(call.data["code"])
        if not result["ok"]:
            if result.get("locked"):
                raise ServiceValidationError(f"Eingabe gesperrt, noch {result['locked']} s")
            raise ServiceValidationError(f"Code falsch, noch {result['remaining']} Versuche")

    if not hass.services.has_service(DOMAIN, SERVICE_SET_SENSOR):
        hass.services.async_register(
            DOMAIN, SERVICE_SET_SENSOR, _set_sensor, schema=SET_SENSOR_SCHEMA
        )
    if not hass.services.has_service(DOMAIN, SERVICE_DISARM):
        hass.services.async_register(DOMAIN, SERVICE_DISARM, _disarm, schema=DISARM_SCHEMA)

    # Panel nur dann für Nicht-Admins zugänglich, wenn Personen freigegeben sind
    await async_register_panel(hass, require_admin=not settings[CONF_PANEL_PERSONS])
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    return True


async def _async_options_updated(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Bei geänderten Optionen neu laden."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Integration entladen."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        data = hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
        if data:
            data["notifier"].async_stop()
            await data["controller"].async_stop()
        if not any(isinstance(v, dict) for v in hass.data.get(DOMAIN, {}).values()):
            hass.services.async_remove(DOMAIN, SERVICE_SET_SENSOR)
            hass.services.async_remove(DOMAIN, SERVICE_DISARM)
            async_unregister_panel(hass)
    return unloaded
