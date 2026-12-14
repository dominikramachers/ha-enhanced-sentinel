"""Push-Meldungen über Enhanced Notify (Kategorie "Sicherheit").

Hört auf das Ereignis ``enhanced_sentinel_event`` und auf die Kontaktsensoren und
reicht Meldungen an ``enhanced_notify.send`` weiter. Wer welche Meldung als Push
bekommt, stellst du in Enhanced Notify je Typ ein. Batteriemeldungen kommen
bewusst nicht von hier, sondern über Zabbix.
"""
from __future__ import annotations

import logging
import re
from datetime import datetime
from typing import Any

import voluptuous as vol

from homeassistant.const import EVENT_STATE_CHANGED, STATE_ON, STATE_UNAVAILABLE
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later

from .const import (
    CONF_OPEN_NOTIFY_DELAY,
    EVENT_SENTINEL,
    NOTIFY_CATEGORY,
    NOTIFY_DOMAIN,
    NOTIFY_SERVICE,
    PROBLEM_DELAY,
    ROLE_IGNORE,
    S_PENDING,
    S_TRIGGERED,
)

_LOGGER = logging.getLogger(__name__)

# Typ-ID -> (Anzeigename, Hoch priorisiert). Die Typen stehen auch im Katalog von
# Enhanced Notify; ohne Katalogeintrag werden sie beim ersten Senden angelegt.
TYPES: dict[str, tuple[str, bool]] = {
    "alarm_ausgeloest": ("Alarm ausgelöst", True),
    "alarm_vorwarnung": ("Alarm-Vorwarnung", True),
    "alarm_code_gesperrt": ("Code-Eingabe gesperrt", True),
    "alarm_offen_abwesend": ("Offen bei Abwesenheit", False),
    "alarm_sensor_problem": ("Sensor-Problem", False),
    "alarm_scharf": ("Alarmanlage scharf", False),
    "alarm_unscharf": ("Alarmanlage unscharf", False),
}

_METHODS = {"totp": "Authenticator", "pin": "PIN"}
_REASON_RE = re.compile(r"^(?:Scharf|Unscharf) \((.*)\)$")
_TAIL_RE = re.compile(r"^(.*?) \(([^()]*)\)$")


def _reason(text: str) -> str:
    """Grund aus dem Protokolltext holen: "Unscharf (Manuell)" -> "Manuell"."""
    m = _REASON_RE.match(text.strip())
    return m.group(1) if m else text.strip()


def _arm_message(text: str) -> str:
    """"Scharf (Automatisch (alle abwesend))" -> "Scharf geschaltet · Automatisch, alle abwesend"."""
    reason = _reason(text)
    m = _TAIL_RE.match(reason)
    if m:
        reason = f"{m.group(1)}, {m.group(2)}"
    return f"Scharf geschaltet · {reason}" if reason else "Scharf geschaltet"


def _disarm_message(text: str) -> str:
    """"Unscharf (Code: Dominik (iPhone 15) (totp))" -> "Entschärft von Dominik (iPhone 15) per Authenticator"."""
    reason = _reason(text)
    if reason.startswith("Code: "):
        who = reason[len("Code: "):]
        m = _TAIL_RE.match(who)
        if m and m.group(2) in _METHODS:
            return f"Entschärft von {m.group(1)} per {_METHODS[m.group(2)]}"
        return f"Entschärft von {who}"
    if reason.startswith("Ankunft: "):
        return f"Entschärft durch Ankunft von {reason[len('Ankunft: '):]}"
    return f"Entschärft · {reason}" if reason else "Entschärft"


@callback
def _is_binary_sensor_event(data: dict[str, Any]) -> bool:
    """Event-Filter (muss ein Callback sein): nur Änderungen von binary_sensor."""
    return str(data.get("entity_id", "")).startswith("binary_sensor.")


class SentinelNotifier:
    """Wandelt Ereignisse und Sensoränderungen in Meldungen um."""

    def __init__(self, hass: HomeAssistant, controller: Any, settings: dict[str, Any]) -> None:
        self.hass = hass
        self.controller = controller
        self.settings = settings
        self._timers: dict[str, CALLBACK_TYPE] = {}
        self._open_sent: set[str] = set()
        self._problem_sent: set[str] = set()
        self._unsubs: list[CALLBACK_TYPE] = []

    # ------------------------------------------------------------------ Lebenszyklus

    @callback
    def async_start(self) -> None:
        self._unsubs.append(self.hass.bus.async_listen(EVENT_SENTINEL, self._on_event))
        self._unsubs.append(
            self.hass.bus.async_listen(
                EVENT_STATE_CHANGED,
                self._on_state,
                event_filter=_is_binary_sensor_event,
            )
        )

    @callback
    def async_stop(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        for name in list(self._timers):
            self._cancel(name)

    # ------------------------------------------------------------------ Timer

    def _cancel(self, name: str) -> None:
        unsub = self._timers.pop(name, None)
        if unsub:
            unsub()

    def _later(self, name: str, seconds: float, action: Any) -> None:
        self._cancel(name)

        @callback
        def fire(_now: datetime) -> None:
            self._timers.pop(name, None)
            action()

        self._timers[name] = async_call_later(self.hass, seconds, fire)

    # ------------------------------------------------------------------ Senden

    @callback
    def _send(self, type_id: str, title: str, message: str) -> None:
        self.hass.async_create_task(self._async_send(type_id, title, message))

    async def _async_send(self, type_id: str, title: str, message: str) -> None:
        if not self.hass.services.has_service(NOTIFY_DOMAIN, NOTIFY_SERVICE):
            _LOGGER.debug("Enhanced Notify fehlt, Meldung '%s' wird nicht gesendet", title)
            return
        name, high = TYPES[type_id]
        base: dict[str, Any] = {"type": type_id, "title": title, "message": message, "push": True}
        if high:
            base["priority"] = "high"
        # Bewusst ohne tag: jede Meldung (z. B. jeder Alarm) soll neu erscheinen.
        full = {**base, "category": NOTIFY_CATEGORY, "type_name": name}
        for index, payload in enumerate((full, base)):
            try:
                await self.hass.services.async_call(
                    NOTIFY_DOMAIN, NOTIFY_SERVICE, payload, blocking=True
                )
            except vol.Invalid:
                if index == 1:
                    _LOGGER.exception("Meldung '%s' konnte nicht gesendet werden", title)
            except Exception:  # noqa: BLE001 - Push darf den Alarm nie stören
                _LOGGER.exception("Meldung '%s' konnte nicht gesendet werden", title)
                return
            else:
                return

    # ------------------------------------------------------------------ Ereignisse der Anlage

    @callback
    def _on_event(self, event: Event) -> None:
        data = event.data
        etype = data.get("type")
        eid = data.get("entity_id")
        name = self.controller._name(eid) if eid else ""  # noqa: SLF001
        text = str(data.get("text", ""))

        if etype == "triggered":
            self._send("alarm_ausgeloest", "ALARM", f"{name or 'Ein Sensor'} hat den Alarm ausgelöst.")
        elif etype == "pending":
            delay = data.get("delay")
            when = f" Alarm in {delay} s." if delay else ""
            self._send(
                "alarm_vorwarnung",
                "Vorwarnung",
                f"{name} wurde geöffnet.{when} Code eingeben oder nach Hause kommen.",
            )
        elif etype == "armed":
            self._send("alarm_scharf", "Alarmanlage scharf", _arm_message(text))
        elif etype == "disarmed":
            self._send("alarm_unscharf", "Alarmanlage unscharf", _disarm_message(text))
        elif etype == "code_locked":
            self._send("alarm_code_gesperrt", "Code-Eingabe gesperrt", text)
        elif etype == "grace":
            # Alle weg: Sensoren, die jetzt schon offen stehen, ebenfalls prüfen
            for sid in self.controller.open_sensors():
                self._schedule_open(sid)
        elif etype == "sensor_open" and data.get("away"):
            self._schedule_open(eid)

    # ------------------------------------------------------------------ Offen bei Abwesenheit

    @callback
    def _schedule_open(self, entity_id: str | None) -> None:
        if not entity_id or entity_id in self._open_sent or f"open:{entity_id}" in self._timers:
            return
        if self.controller.sensors.get(entity_id, {}).get("role") == ROLE_IGNORE:
            return
        delay = int(self.settings.get(CONF_OPEN_NOTIFY_DELAY, 0))
        self._later(f"open:{entity_id}", delay, lambda: self._open_due(entity_id))

    @callback
    def _open_due(self, entity_id: str) -> None:
        st = self.hass.states.get(entity_id)
        if st is None or st.state != STATE_ON:
            return
        if not self.controller.presence()["all_away"]:
            return
        # In pending/triggered meldet schon der Alarm selbst
        if self.controller.state in (S_PENDING, S_TRIGGERED):
            return
        self._open_sent.add(entity_id)
        name = self.controller._name(entity_id)  # noqa: SLF001
        self._send(
            "alarm_offen_abwesend",
            "Offen bei Abwesenheit",
            f"{name} steht offen, obwohl niemand zuhause ist.",
        )

    # ------------------------------------------------------------------ Sensor-Probleme

    @callback
    def _on_state(self, event: Event) -> None:
        eid: str = event.data["entity_id"]
        new = event.data.get("new_state")
        old = event.data.get("old_state")
        if new is None:
            return

        cfg = self.controller.sensors.get(eid)
        if cfg is not None and cfg.get("role") != ROLE_IGNORE:
            if new.state != STATE_ON:
                self._open_sent.discard(eid)
                self._cancel(f"open:{eid}")
            if new.state == STATE_UNAVAILABLE:
                self._later(f"gone:{eid}", PROBLEM_DELAY, lambda: self._gone_due(eid))
            else:
                self._cancel(f"gone:{eid}")
                self._problem_sent.discard(f"gone:{eid}")
            return

        # Manipulationskontakt (Tamper) eines überwachten Geräts
        if (
            new.attributes.get("device_class") == "tamper"
            and new.state == STATE_ON
            and (old is None or old.state != STATE_ON)
        ):
            self._tamper(eid)

    @callback
    def _gone_due(self, entity_id: str) -> None:
        st = self.hass.states.get(entity_id)
        key = f"gone:{entity_id}"
        if st is None or st.state != STATE_UNAVAILABLE or key in self._problem_sent:
            return
        self._problem_sent.add(key)
        minutes = max(1, PROBLEM_DELAY // 60)
        name = self.controller._name(entity_id)  # noqa: SLF001
        self._send(
            "alarm_sensor_problem",
            "Sensor-Problem",
            f"{name} ist seit {minutes} Minuten nicht erreichbar.",
        )

    @callback
    def _tamper(self, tamper_id: str) -> None:
        reg = er.async_get(self.hass)
        entry = reg.async_get(tamper_id)
        if entry is None or not entry.device_id:
            return
        for sid, cfg in self.controller.sensors.items():
            sensor = reg.async_get(sid)
            if sensor and sensor.device_id == entry.device_id and cfg.get("role") != ROLE_IGNORE:
                name = self.controller._name(sid)  # noqa: SLF001
                self._send(
                    "alarm_sensor_problem",
                    "Sensor-Problem",
                    f"{name}: Manipulation gemeldet.",
                )
                return
