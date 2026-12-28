"""Websocket-API von Enhanced Sentinel (für Popup, Karte und Konfig-Panel).

Entschärfen und Scharfschalten darf jeder angemeldete Nutzer (der Code schützt),
die Verwaltung der Codes und Sensoren nur Admins. Die Öffnungen (Türen/Fenster) und
ihr Verlauf sind für jeden angemeldeten Nutzer lesbar, damit Dashboards und Kiosk sie
anzeigen können. Einträge werden über "entry_id" angesprochen ("id" ist die
Nachrichten-ID von Home Assistant).
"""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv

from .const import (
    CONF_ARM_GRACE,
    CONF_AUTO_ARM,
    CONF_ENTRY_DELAY,
    CONF_EXIT_DELAY,
    DOMAIN,
    MAX_DELAY,
    ROLES,
)
from .controller import SentinelController
from .util import KINDS, display_name


def _controller(hass: HomeAssistant) -> SentinelController | None:
    for data in hass.data.get(DOMAIN, {}).values():
        if isinstance(data, dict) and "controller" in data:
            return data["controller"]
    return None


def _need(hass: HomeAssistant, connection: Any, msg: dict) -> SentinelController | None:
    ctrl = _controller(hass)
    if ctrl is None:
        connection.send_error(msg["id"], "not_loaded", "Enhanced Sentinel ist nicht eingerichtet")
    return ctrl


def _friendly(hass: HomeAssistant, entity_id: str) -> str:
    return display_name(hass, entity_id)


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


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/openings"})
@websocket_api.async_response
async def ws_openings(hass: HomeAssistant, connection: Any, msg: dict) -> None:
    """Alle überwachten Türen/Fenster: entity_id, name, kind, area, open, since, role."""
    if (ctrl := _need(hass, connection, msg)) is None:
        return
    connection.send_result(msg["id"], {"openings": ctrl.openings()})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/history",
        vol.Optional("hours", default=24): vol.All(int, vol.Range(min=1, max=720)),
        vol.Optional("entity_id"): cv.entity_id,
    }
)
@websocket_api.async_response
async def ws_history(hass: HomeAssistant, connection: Any, msg: dict) -> None:
    """Öffnen/Schließen der letzten Stunden: Liste aus {t, e, s} (s = open | closed), älteste zuerst."""
    if (ctrl := _need(hass, connection, msg)) is None:
        return
    connection.send_result(
        msg["id"],
        {
            "hours": msg["hours"],
            "history": ctrl.history_since(msg["hours"], msg.get("entity_id")),
            "openings": ctrl.openings(),
        },
    )


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/overview"})
@websocket_api.require_admin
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
                "kind": ctrl.kind_of(eid),
                "kind_set": cfg.get("kind"),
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
        # Art: window, door, garage_door, opening; null = automatisch; weglassen = unverändert
        vol.Optional("kind"): vol.Any(None, vol.In(KINDS)),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_set_sensor(hass: HomeAssistant, connection: Any, msg: dict) -> None:
    if (ctrl := _need(hass, connection, msg)) is None:
        return
    if "kind" in msg:
        ctrl.set_sensor(msg["entity_id"], msg["role"], msg.get("delay"), msg["kind"])
    else:
        ctrl.set_sensor(msg["entity_id"], msg["role"], msg.get("delay"))
    connection.send_result(msg["id"], {"ok": True})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/codes"})
@websocket_api.require_admin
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
@websocket_api.require_admin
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
@websocket_api.require_admin
@websocket_api.async_response
async def ws_totp_confirm(hass: HomeAssistant, connection: Any, msg: dict) -> None:
    if (ctrl := _need(hass, connection, msg)) is None:
        return
    connection.send_result(msg["id"], {"ok": ctrl.codes.confirm_totp(msg["entry_id"], msg["code"])})
    ctrl.notify_changed()


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/totp_delete", vol.Required("entry_id"): str})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_totp_delete(hass: HomeAssistant, connection: Any, msg: dict) -> None:
    if (ctrl := _need(hass, connection, msg)) is None:
        return
    connection.send_result(msg["id"], {"ok": ctrl.codes.delete_totp(msg["entry_id"])})
    ctrl.notify_changed()


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/pin_set", vol.Optional("pin"): str})
@websocket_api.require_admin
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
@websocket_api.require_admin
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
        ws_openings,
        ws_history,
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
