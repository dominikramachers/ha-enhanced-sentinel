"""Websocket-API von Enhanced Sentinel (für Popup, Karte und Konfig-Panel).

Entschärfen und Scharfschalten darf jeder angemeldete Nutzer (der Code schützt),
die Verwaltung der Codes nur Admins. Einträge werden über "entry_id" angesprochen
("id" ist die Nachrichten-ID von Home Assistant).
"""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .controller import SentinelController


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


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/codes"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_codes(hass: HomeAssistant, connection: Any, msg: dict) -> None:
    if (ctrl := _need(hass, connection, msg)) is None:
        return
    persons = []
    for pid in ctrl.tracked_persons():
        st = hass.states.get(pid)
        persons.append({"entity_id": pid, "name": (st.attributes.get("friendly_name") if st else None) or pid})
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
        ws_codes,
        ws_totp_create,
        ws_totp_confirm,
        ws_totp_delete,
        ws_pin_set,
        ws_pin_disable,
    ):
        websocket_api.async_register_command(hass, handler)
