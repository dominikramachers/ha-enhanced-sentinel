"""Enhanced Sentinel: Alarmanlage für Home Assistant."""
from __future__ import annotations

import logging

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv

from .const import (
    CONF_ADMIN_ONLY,
    CONF_ARM_GRACE,
    CONF_AUTO_ARM,
    CONF_ENTRY_DELAY,
    CONF_EXIT_DELAY,
    CONF_OUTPUTS,
    CONF_UNIFI_TRACKERS,
    CONF_USE_GPS,
    CONF_USE_UNIFI,
    DEFAULT_ADMIN_ONLY,
    DEFAULT_ARM_GRACE,
    DEFAULT_AUTO_ARM,
    DEFAULT_ENTRY_DELAY,
    DEFAULT_EXIT_DELAY,
    DEFAULT_OUTPUTS,
    DEFAULT_UNIFI_TRACKERS,
    DEFAULT_USE_GPS,
    DEFAULT_USE_UNIFI,
    DOMAIN,
    MAX_DELAY,
    ROLES,
    SERVICE_SET_SENSOR,
)
from .controller import SentinelController
from .util import duration_to_seconds

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.ALARM_CONTROL_PANEL]

SET_SENSOR_SCHEMA = vol.Schema(
    {
        vol.Required("entity_id"): cv.entity_id,
        vol.Required("role"): vol.In(ROLES),
        vol.Optional("delay"): vol.All(vol.Coerce(int), vol.Range(min=0, max=MAX_DELAY)),
    }
)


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
        CONF_ADMIN_ONLY: opts.get(CONF_ADMIN_ONLY, DEFAULT_ADMIN_ONLY),
        CONF_OUTPUTS: list(opts.get(CONF_OUTPUTS, DEFAULT_OUTPUTS)),
    }


def _controller(hass: HomeAssistant) -> SentinelController:
    for data in hass.data.get(DOMAIN, {}).values():
        if "controller" in data:
            return data["controller"]
    raise ServiceValidationError("Enhanced Sentinel ist nicht eingerichtet")


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Integration einrichten."""
    settings = get_settings(entry)
    controller = SentinelController(hass, settings)
    await controller.async_start()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {
        "settings": settings,
        "controller": controller,
    }

    async def _set_sensor(call: ServiceCall) -> None:
        _controller(hass).set_sensor(
            call.data["entity_id"], call.data["role"], call.data.get("delay")
        )

    if not hass.services.has_service(DOMAIN, SERVICE_SET_SENSOR):
        hass.services.async_register(
            DOMAIN, SERVICE_SET_SENSOR, _set_sensor, schema=SET_SENSOR_SCHEMA
        )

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
            await data["controller"].async_stop()
        if not hass.data.get(DOMAIN):
            hass.services.async_remove(DOMAIN, SERVICE_SET_SENSOR)
    return unloaded
