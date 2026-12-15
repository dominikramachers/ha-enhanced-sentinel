"""alarm_control_panel-Entität von Enhanced Sentinel."""
from __future__ import annotations

from typing import Any

from homeassistant.components.alarm_control_panel import (
    AlarmControlPanelEntity,
    AlarmControlPanelEntityFeature,
    AlarmControlPanelState,
    CodeFormat,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CONF_ADMIN_ONLY,
    DEFAULT_ADMIN_ONLY,
    DOMAIN,
    S_ARMED,
    S_ARMING,
    S_DISARMED,
    S_PENDING,
    S_TRIGGERED,
)
from .controller import SentinelController

_STATE_MAP = {
    S_DISARMED: AlarmControlPanelState.DISARMED,
    S_ARMING: AlarmControlPanelState.ARMING,
    S_ARMED: AlarmControlPanelState.ARMED_AWAY,
    S_PENDING: AlarmControlPanelState.PENDING,
    S_TRIGGERED: AlarmControlPanelState.TRIGGERED,
}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    controller: SentinelController = hass.data[DOMAIN][entry.entry_id]["controller"]
    async_add_entities([SentinelAlarmPanel(entry, controller)])


class SentinelAlarmPanel(AlarmControlPanelEntity):
    """Die Alarmanlage."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_should_poll = False
    _attr_supported_features = AlarmControlPanelEntityFeature.ARM_AWAY
    _attr_code_arm_required = False   # Scharfschalten braucht keinen Code
    _attr_code_format = CodeFormat.NUMBER  # Entschärfen: Ziffernblock in HA-Karte/App

    def __init__(self, entry: ConfigEntry, controller: SentinelController) -> None:
        self._controller = controller
        self._admin_only = bool(entry.options.get(CONF_ADMIN_ONLY, DEFAULT_ADMIN_ONLY))
        self._attr_unique_id = f"{entry.entry_id}_alarm"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Enhanced Sentinel",
            manufacturer="Enhanced",
            model="Alarmanlage",
        )

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self._controller.async_add_listener(self._handle_update))

    @callback
    def _handle_update(self) -> None:
        self.async_write_ha_state()

    @property
    def alarm_state(self) -> AlarmControlPanelState:
        return _STATE_MAP[self._controller.state]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        c = self._controller
        openings = c.openings()
        return {
            "reason": c.reason,
            "deadline": c.deadline.isoformat() if c.deadline else None,
            "grace_deadline": c.grace_deadline.isoformat() if c.grace_deadline else None,
            "trigger_sensor": c.trigger_sensor,
            "open_sensors": c.open_sensors(),
            # Für Dashboards: alle überwachten Türen/Fenster mit Art (kind), Raum (area),
            # Zustand (open) und Zeitpunkt der letzten Änderung (since)
            "openings": openings,
            "open_count": sum(1 for o in openings if o["open"]),
            "bypassed": sorted(c.bypassed),
            "sensors": c.sensors,
            "presence": c.presence(),
            "code_set": c.codes.has_any(),
            "pin_enabled": c.codes.pin["enabled"],
            "totp_entries": sum(1 for e in c.codes.totp.values() if e.get("confirmed")),
            "locked_for": c.codes.locked_seconds(),
            "admin_only": self._admin_only,
            "log": list(c.log)[-20:],
        }

    async def async_alarm_arm_away(self, code: str | None = None) -> None:
        ok, why = self._controller.can_arm()
        if not ok:
            raise ServiceValidationError(f"Scharfschalten nicht möglich: {why}")
        self._controller.async_arm_away("Manuell")

    async def async_alarm_disarm(self, code: str | None = None) -> None:
        result = await self._controller.async_disarm_with_code(code)
        if result["ok"]:
            return
        if result.get("locked"):
            raise ServiceValidationError(f"Eingabe gesperrt, noch {result['locked']} s")
        raise ServiceValidationError(f"Code falsch, noch {result['remaining']} Versuche")
