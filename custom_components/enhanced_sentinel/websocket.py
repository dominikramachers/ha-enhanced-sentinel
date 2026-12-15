"""Websocket-API von Enhanced Sentinel (für Popup, Karte und Konfig-Panel).

Entschärfen und Scharfschalten darf jeder angemeldete Nutzer (der Code schützt).
Die Verwaltung der Codes und Sensoren dürfen Admins und die in den Optionen freigegebenen
Personen ("panel_persons"). Einträge werden über "entry_id" angesprochen ("id" ist die
Nachrichten-ID von Home Assistant).
"""
from __future__ import annotations

from collections.abc import Callable
from functools import wraps
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import Unauthorized
from homeassistant.helpers import config_validation as cv

from .const import (
    CONF_ARM_GRACE,
    CONF_AUTO_ARM,
    CONF_ENTRY_DELAY,
    CONF_EXIT_DELAY,
    CONF_PANEL_PERSONS,
    DOMAIN,
    MAX_DELAY,
    ROLES,
)
from .controller import SentinelController


def _controller(hass: HomeAssistant) -> SentinelController | None:
    for data in hass.data.get(DOMAIN, {}).values():
        if isinstance(data, dict) and "controller" in data:
            return data["controller"]
    return None


def _panel_user_ids(hass: HomeAssistant, ctrl: SentinelController | None) -> set[str]:
    """Benutzer-IDs der in den Optionen freigegebenen Personen."""
    if ctrl is None:
        return set()
    ids: set[str] = set()
    for person in ctrl.settings.get(CONF_PANEL_PERSONS) or []:
        state = hass.states.get(person)
        if state and (uid := state.attributes.get("user_id")):
            ids.add(uid)
    return ids


def require_panel_access(func: Callable) -> Callable:
    """Wie require_admin, lässt aber auch freigegebene Personen zu."""

    @wraps(func)
    def check(hass: HomeAssistant, connection: Any, msg: dict) -> Any:
        user = connection.user
        if user is None or not (
            user.is_admin or user.id in _panel_user_ids(hass, _controller(hass))
        ):
            raise Unauthorized()
        return func(hass, connection, msg)

    return check


def _need(hass: HomeAssistant, connection: Any, msg: dict) -> SentinelController | None:
    ctrl = _controller(hass)
    if ctrl is None:
        connection.send_error(msg["id"], "not_loaded", "Enhanced Sentinel ist nicht eingerichtet")
    return ctrl


def _friendly(hass: HomeAssistant, entity_id: str) -> str:
    st = hass.states.get(entity_id)
    return (st.attributes.get("friendly_name") if st else None) or entity_id


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/disarm", vol.Required("code"): str})
@websocket_api.async_response
async def ws_disarm(hass: HomeAssistant, connection: Any, msg: dict) -> None:
    if (ctrl := _need(hass, connection, msg)) is None:
        return
    connection.send_result(msg["id"], await ctrl.async_disarm_with_code(msg["code"]))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/arm"})
@websocket_api.async_response
async def ws_arm(hass: HomeAssistant, connection: Any, msg: dict) -> None:
    if (ctrl := _need(hass, connection, msg)) is None:
        return
    ok, why = ctrl.can_arm()
    if ok:
        ctrl.async_arm_away("Manuell")
    connection.send_result(msg["id"], {"ok": ok, "error": why})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/overview"})
@require_panel_access
@websocket_api.async_response
async def ws_overview(hass: HomeAssistant, connection: Any, msg: dict) -> None:
    """Zustand, Anwesenheit, Sensoren und Protokoll für das Konfig-Panel."""
    if (ctrl := _need(hass, connection, msg)) is None:
        return
    sensors = []
    for eid, cfg in ctrl.sensors.items():
        st = hass.states.get(eid)
        sensors.append(
            {
                "entity_id": eid,
                "name": _friendly(hass, eid),
                "role": cfg["role"],
                "delay": cfg.get("delay"),
                "state": st.state if st else "unavailable",
            }
        )
    sensors.sort(key=lambda s: s["name"].lower())
    candidates = [
        {"entity_id": st.entity_id, "name": _friendly(hass, st.entity_id)}
        for st in hass.states.async_all("binary_sensor")
        if st.entity_id not in ctrl.sensors
    ]
    candidates.sort(key=lambda s: s["name"].lower())
    presence = ctrl.presence()
    connection.send_result(
        msg["id"],
        {
            "state": ctrl.state,
            "presence": {
                key: [_friendly(hass, e) for e in presence[key]] for key in ("home", "away", "unknown")
            },
            "sensors": sensors,
            "candidates": candidates[:500],
            "log": list(ctrl.log)[-100:][::-1],
            "settings": {
                "entry_delay": ctrl.settings[CONF_ENTRY_DELAY],
                "exit_delay": ctrl.settings[CONF_EXIT_DELAY],
                "arm_grace": ctrl.settings[CONF_ARM_GRACE],
                "auto_arm": ctrl.settings[CONF_AUTO_ARM],
            },
        },
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/set_sensor",
        vol.Required("entity_id"): cv.entity_id,
        vol.Required("role"): vol.In(ROLES),
        vol.Optional("delay"): vol.Any(None, vol.All(int, vol.Range(min=0, max=MAX_DELAY))),
    }
)
@require_panel_access
@websocket_api.async_response
async def ws_set_sensor(hass: HomeAssistant, connection: Any, msg: dict) -> None:
    if (ctrl := _need(hass, connection, msg)) is None:
        return
    ctrl.set_sensor(msg["entity_id"], msg["role"], msg.get("delay"))
    connection.send_result(msg["id"], {"ok": True})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/codes"})
@require_panel_access
@websocket_api.async_response
async def ws_codes(hass: HomeAssistant, connection: Any, msg: dict) -> None:
    if (ctrl := _need(hass, connection, msg)) is None:
        return
    persons = []
    for pid in ctrl.tracked_persons():
        persons.append({"entity_id": pid, "name": _friendly(hass, pid)})
    connection.send_result(msg["id"], {**ctrl.codes.info(), "persons": persons})


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/totp_create", vol.Required("person"): str, vol.Required("label"): str}
)
@require_panel_access
@websocket_api.async_response
async def ws_totp_create(hass: HomeAssistant, connection: Any, msg: dict) -> None:
    if (ctrl := _need(hass, connection, msg)) is None:
        return
    if msg["person"] not in ctrl.tracked_persons():
        connection.send_error(msg["id"], "invalid_person", "Person hat kein Handy (Mobile-App)")
        return
    connection.send_result(msg["id"], ctrl.codes.create_totp(msg["person"], msg["label"]))


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/totp_confirm", vol.Required("entry_id"): str, vol.Required("code"): str}
)
@require_panel_access
@websocket_api.async_response
async def ws_totp_confirm(hass: HomeAssistant, connection: Any, msg: dict) -> None:
    if (ctrl := _need(hass, connection, msg)) is None:
        return
    connection.send_result(msg["id"], {"ok": ctrl.codes.confirm_totp(msg["entry_id"], msg["code"])})
    ctrl.notify_changed()


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/totp_delete", vol.Required("entry_id"): str})
@require_panel_access
@websocket_api.async_response
async def ws_totp_delete(hass: HomeAssistant, connection: Any, msg: dict) -> None:
    if (ctrl := _need(hass, connection, msg)) is None:
        return
    connection.send_result(msg["id"], {"ok": ctrl.codes.delete_totp(msg["entry_id"])})
    ctrl.notify_changed()


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/pin_set", vol.Optional("pin"): str})
@require_panel_access
@websocket_api.async_response
async def ws_pin_set(hass: HomeAssistant, connection: Any, msg: dict) -> None:
    """Ohne "pin" wird eine PIN erzeugt; sie steht nur in dieser Antwort."""
    if (ctrl := _need(hass, connection, msg)) is None:
        return
    try:
        pin = await ctrl.codes.async_set_pin(msg.get("pin"))
    except ValueError as err:
        connection.send_error(msg["id"], "invalid_pin", str(err))
        return
    connection.send_result(msg["id"], {"ok": True, "pin": pin, "generated": "pin" not in msg})
    ctrl.notify_changed()


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/pin_disable"})
@require_panel_access
@websocket_api.async_response
async def ws_pin_disable(hass: HomeAssistant, connection: Any, msg: dict) -> None:
    if (ctrl := _need(hass, connection, msg)) is None:
        return
    ctrl.codes.disable_pin()
    connection.send_result(msg["id"], {"ok": True})
    ctrl.notify_changed()


def async_register(hass: HomeAssistant) -> None:
    for handler in (
        ws_disarm,
        ws_arm,
        ws_overview,
        ws_set_sensor,
        ws_codes,
        ws_totp_create,
        ws_totp_confirm,
        ws_totp_delete,
        ws_pin_set,
        ws_pin_disable,
    ):
        websocket_api.async_register_command(hass, handler)
