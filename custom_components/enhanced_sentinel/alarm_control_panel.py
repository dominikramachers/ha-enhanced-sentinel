"""alarm_control_panel-Entität von Enhanced Sentinel."""
from __future__ import annotations

from typing import Any

from homeassistant.components.alarm_control_panel import (
    AlarmControlPanelEntity,
    AlarmControlPanelEntityFeature,
    AlarmControlPanelState,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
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
    _attr_code_arm_required = False
    _attr_code_format = None  # Etappe 3: Code-Prüfung

    def __init__(self, entry: ConfigEntry, controller: SentinelController) -> None:
        self._controller = controller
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
        return {
            "reason": c.reason,
            "deadline": c.deadline.isoformat() if c.deadline else None,
            "grace_deadline": c.grace_deadline.isoformat() if c.grace_deadline else None,
            "trigger_sensor": c.trigger_sensor,
            "open_sensors": c.open_sensors(),
            "bypassed": sorted(c.bypassed),
            "sensors": c.sensors,
            "presence": c.presence(),
            "log": list(c.log)[-20:],
        }

    async def async_alarm_arm_away(self, code: str | None = None) -> None:
        self._controller.async_arm_away("Manuell")

    async def async_alarm_disarm(self, code: str | None = None) -> None:
        self._controller.async_disarm("Manuell", manual=True)
