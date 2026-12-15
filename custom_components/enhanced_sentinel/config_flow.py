"""Config Flow und Optionen für Enhanced Sentinel."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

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
)
from .util import duration_to_seconds, seconds_to_duration


def _duration() -> selector.DurationSelector:
    return selector.DurationSelector(
        selector.DurationSelectorConfig(enable_day=False)
    )


def _schema(current: dict[str, Any]) -> vol.Schema:
    """Formular für Einrichtung und Optionen (gleiche Felder)."""
    def d(key: str, default: int) -> dict[str, int]:
        return seconds_to_duration(duration_to_seconds(current.get(key), default))

    return vol.Schema(
        {
            vol.Required(
                CONF_USE_GPS, default=current.get(CONF_USE_GPS, DEFAULT_USE_GPS)
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_USE_UNIFI, default=current.get(CONF_USE_UNIFI, DEFAULT_USE_UNIFI)
            ): selector.BooleanSelector(),
            vol.Optional(
                CONF_UNIFI_TRACKERS,
                default=current.get(CONF_UNIFI_TRACKERS, DEFAULT_UNIFI_TRACKERS),
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="device_tracker", multiple=True)
            ),
            vol.Required(
                CONF_AUTO_ARM, default=current.get(CONF_AUTO_ARM, DEFAULT_AUTO_ARM)
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_ARM_GRACE, default=d(CONF_ARM_GRACE, DEFAULT_ARM_GRACE)
            ): _duration(),
            vol.Required(
                CONF_EXIT_DELAY, default=d(CONF_EXIT_DELAY, DEFAULT_EXIT_DELAY)
            ): _duration(),
            vol.Required(
                CONF_ENTRY_DELAY, default=d(CONF_ENTRY_DELAY, DEFAULT_ENTRY_DELAY)
            ): _duration(),
            vol.Required(
                CONF_OPEN_NOTIFY_DELAY,
                default=d(CONF_OPEN_NOTIFY_DELAY, DEFAULT_OPEN_NOTIFY_DELAY),
            ): _duration(),
            vol.Required(
                CONF_ADMIN_ONLY, default=current.get(CONF_ADMIN_ONLY, DEFAULT_ADMIN_ONLY)
            ): selector.BooleanSelector(),
            vol.Optional(
                CONF_PANEL_PERSONS,
                default=current.get(CONF_PANEL_PERSONS, DEFAULT_PANEL_PERSONS),
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="person", multiple=True)
            ),
            vol.Optional(
                CONF_OUTPUTS, default=current.get(CONF_OUTPUTS, DEFAULT_OUTPUTS)
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain=["media_player", "siren"], multiple=True
                )
            ),
        }
    )


def _validate(user_input: dict[str, Any]) -> dict[str, str]:
    """Mindestens ein Tracker muss aktiv sein; UniFi braucht Tracker-Entitäten."""
    if not user_input.get(CONF_USE_GPS) and not user_input.get(CONF_USE_UNIFI):
        return {"base": "no_tracker"}
    if user_input.get(CONF_USE_UNIFI) and not user_input.get(CONF_UNIFI_TRACKERS):
        return {"base": "no_unifi_trackers"}
    return {}


class EnhancedSentinelConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Einrichtung (nur eine Instanz)."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate(user_input)
            if not errors:
                return self.async_create_entry(
                    title="Enhanced Sentinel", data={}, options=user_input
                )
        return self.async_show_form(
            step_id="user", data_schema=_schema(user_input or {}), errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry):
        return EnhancedSentinelOptionsFlow()


class EnhancedSentinelOptionsFlow(config_entries.OptionsFlow):
    """Optionen nachträglich ändern."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate(user_input)
            if not errors:
                return self.async_create_entry(title="", data=user_input)
        current = user_input or dict(self.config_entry.options)
        return self.async_show_form(
            step_id="init", data_schema=_schema(current), errors=errors
        )
