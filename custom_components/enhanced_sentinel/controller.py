"""Zustandsautomat und Logik von Enhanced Sentinel.

Zustände: disarmed -> arming -> armed_away -> pending -> triggered.
Die Frist in pending läuft ab, auch wenn die Tür inzwischen wieder zu ist.
Manuelles Entschärfen nur mit Code (TOTP/feste PIN); die Ankunft entschärft ohne Code,
aber nicht in triggered.
"""
from __future__ import annotations

import logging
from collections import deque
from datetime import datetime, timedelta
from typing import Any, Callable

from homeassistant.const import (
    EVENT_STATE_CHANGED,
    STATE_HOME,
    STATE_OFF,
    STATE_ON,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .codes import CodeManager
from .const import (
    CONF_ARM_GRACE,
    CONF_AUTO_ARM,
    CONF_ENTRY_DELAY,
    CONF_EXIT_DELAY,
    CONF_OUTPUTS,
    CONF_UNIFI_TRACKERS,
    CONF_USE_GPS,
    CONF_USE_UNIFI,
    DOMAIN,
    EVENT_SENTINEL,
    ROLE_ENTRY,
    ROLE_IGNORE,
    ROLE_INSTANT,
    ROLE_NOTIFY_ONLY,
    ROLES,
    SENSOR_DEVICE_CLASSES,
    STORAGE_VERSION,
    S_ARMED,
    S_ARMING,
    S_DISARMED,
    S_PENDING,
    S_TRIGGERED,
    TRIGGER_DURATION,
    TTS_REPEAT,
)
from .util import KINDS, area_name, display_name, sensor_kind

_LOGGER = logging.getLogger(__name__)

_NO_INFO = (STATE_UNKNOWN, STATE_UNAVAILABLE)

# Marker: "Art nicht ändern" (None heißt "automatisch aus der Geräteklasse").
_KEEP: Any = object()

NO_CODE_HINT = "Zuerst einen Authenticator-Eintrag oder eine feste PIN einrichten"

# So viele Öffnen/Schließen-Ereignisse bleiben für den Verlauf gespeichert.
HISTORY_MAX = 1500

# Öffnet sich ein Sensor innerhalb dieser Zeit nach dem Schließen erneut, gilt das
# als ein einziges Öffnen (Prellen der Zigbee-Kontakte): Protokoll und Verlauf zeigen
# dann keine Zwischenschritte.
FLAP_SECONDS = 2


def _default_role(device_class: str | None) -> str:
    """Fenster lösen standardmäßig sofort aus, alles andere mit Verzögerung."""
    return ROLE_INSTANT if device_class == "window" else ROLE_ENTRY


class SentinelController:
    """Hält Zustand, Sensoren und Anwesenheit."""

    def __init__(self, hass: HomeAssistant, settings: dict[str, Any], codes: CodeManager) -> None:
        self.hass = hass
        self.settings = settings
        self.codes = codes
        self.codes.on_event = self._event
        self.state: str = S_DISARMED
        self.reason: str | None = None
        self.deadline: datetime | None = None        # arming / pending
        self.grace_deadline: datetime | None = None  # Karenzzeit läuft
        # entity_id -> {"role", "delay", "kind" (optional: window|door|garage_door|opening)}
        self.sensors: dict[str, dict[str, Any]] = {}
        # Beim Scharfschalten offene Sensoren: ohne Alarm, bis sie geschlossen wurden
        self.bypassed: set[str] = set()
        self.trigger_sensor: str | None = None
        self.log: deque[dict[str, Any]] = deque(maxlen=200)
        # Öffnen/Schließen je Sensor: {"t": ISO-Zeit, "e": entity_id, "s": "open"|"closed"}
        self.history: deque[dict[str, Any]] = deque(maxlen=HISTORY_MAX)
        self._suppress_auto = False   # nach manuellem Entschärfen bei Abwesenheit
        self._prev_presence: dict[str, str] = {}
        self._timers: dict[str, CALLBACK_TYPE] = {}
        self._repeat_unsub: CALLBACK_TYPE | None = None
        self._unsub_events: CALLBACK_TYPE | None = None
        self._listeners: list[Callable[[], None]] = []
        self._store: Store = Store(hass, STORAGE_VERSION, f"{DOMAIN}.state")

    # ------------------------------------------------------------------ Lebenszyklus

    async def async_start(self) -> None:
        data = await self._store.async_load() or {}
        for eid, cfg in (data.get("sensors") or {}).items():
            role = cfg.get("role")
            sensor: dict[str, Any] = {
                "role": role if role in ROLES else ROLE_ENTRY,
                "delay": cfg.get("delay"),
            }
            if cfg.get("kind") in KINDS:
                sensor["kind"] = cfg["kind"]
            self.sensors[eid] = sensor
        self.log.extend(data.get("log") or [])
        self.history.extend(data.get("history") or [])
        self._suppress_auto = bool(data.get("suppress_auto", False))
        saved = data.get("state")
        if saved in (S_ARMED, S_TRIGGERED):
            self.state = saved
            self.reason = data.get("reason")
            self.trigger_sensor = data.get("trigger_sensor")
            # Überbrückung übersteht den Neustart; inzwischen geschlossene fallen heraus
            self.bypassed = {
                eid
                for eid in data.get("bypassed") or []
                if (st := self.hass.states.get(eid)) is None or st.state != STATE_OFF
            }
        self._discover_sensors()
        self._prev_presence = self._source_states()
        self._unsub_events = self.hass.bus.async_listen(
            EVENT_STATE_CHANGED, self._handle_state_changed, event_filter=self._event_filter
        )
        self._presence_changed()

    async def async_stop(self) -> None:
        if self._unsub_events:
            self._unsub_events()
            self._unsub_events = None
        for name in list(self._timers):
            self._cancel(name)
        if self._repeat_unsub:
            self._repeat_unsub()
            self._repeat_unsub = None
        await self._store.async_save(self._data())
        await self.codes.async_save()

    def _data(self) -> dict[str, Any]:
        return {
            "sensors": self.sensors,
            "log": list(self.log),
            "history": list(self.history),
            "suppress_auto": self._suppress_auto,
            "state": self.state,
            "reason": self.reason,
            "trigger_sensor": self.trigger_sensor,
            "bypassed": sorted(self.bypassed),
        }

    def _save(self) -> None:
        self._store.async_delay_save(self._data, 1)

    # ------------------------------------------------------------------ Entität anbinden

    @callback
    def async_add_listener(self, update: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(update)

        @callback
        def remove() -> None:
            if update in self._listeners:
                self._listeners.remove(update)

        return remove

    @callback
    def _notify(self) -> None:
        for update in list(self._listeners):
            update()

    @callback
    def notify_changed(self) -> None:
        """Entität aktualisieren (z. B. nach Änderung der Codes)."""
        self._notify()

    # ------------------------------------------------------------------ Timer

    def _cancel(self, name: str) -> None:
        unsub = self._timers.pop(name, None)
        if unsub:
            unsub()

    def _later(self, name: str, seconds: float, action: Callable[[datetime], None]) -> None:
        self._cancel(name)

        @callback
        def fire(now: datetime) -> None:
            self._timers.pop(name, None)
            action(now)

        self._timers[name] = async_call_later(self.hass, seconds, fire)

    # ------------------------------------------------------------------ Protokoll / Ereignisse

    def _event(
        self,
        etype: str,
        text: str,
        entity_id: str | None = None,
        *,
        record: bool = True,
        **extra: Any,
    ) -> None:
        """Ereignis feuern und ins Protokoll schreiben (record=False: nur feuern)."""
        entry = {"time": dt_util.now().isoformat(), "type": etype, "text": text}
        if entity_id:
            entry["entity_id"] = entity_id
        entry.update(extra)
        if record:
            self.log.append(entry)
        self.hass.bus.async_fire(EVENT_SENTINEL, entry)
        if record:
            self._save()

    def _name(self, entity_id: str | None) -> str:
        """Anzeigename: Gerätename statt "Gerät Entität" (siehe util.display_name)."""
        return display_name(self.hass, entity_id)

    def _label(self, entity_id: str | None) -> str:
        """Name mit Raum: "Sensor Schlafzimmerfenster (Schlafzimmer)".

        Steht der Raum schon im Namen, bleibt der Name allein.
        """
        name = self._name(entity_id)
        area = area_name(self.hass, entity_id)
        if area and area.lower() not in name.lower():
            return f"{name} ({area})"
        return name

    # ------------------------------------------------------------------ Sensoren

    @callback
    def _discover_sensors(self) -> None:
        for st in self.hass.states.async_all("binary_sensor"):
            self._register_sensor(st.entity_id, st.attributes.get("device_class"))

    @callback
    def _register_sensor(self, entity_id: str, device_class: str | None) -> None:
        if device_class not in SENSOR_DEVICE_CLASSES or entity_id in self.sensors:
            return
        self.sensors[entity_id] = {"role": _default_role(device_class), "delay": None}
        self._event("sensor_found", f"Neuer Sensor erkannt: {self._name(entity_id)}", entity_id)
        self._notify()

    @callback
    def set_sensor(
        self, entity_id: str, role: str, delay: int | None, kind: Any = _KEEP
    ) -> None:
        """Rolle, optionale Eingangsverzögerung und Art eines Sensors setzen.

        kind: window, door, garage_door, opening; None = automatisch aus der Geräteklasse;
        nicht angegeben = bisherige Einstellung behalten.
        """
        if role not in ROLES:
            raise ValueError(f"Unbekannte Rolle: {role}")
        if kind is not _KEEP and kind is not None and kind not in KINDS:
            raise ValueError(f"Unbekannte Art: {kind}")
        sensor: dict[str, Any] = {"role": role, "delay": delay}
        if kind is _KEEP:
            kind = self.sensors.get(entity_id, {}).get("kind")
        if kind:
            sensor["kind"] = kind
        self.sensors[entity_id] = sensor
        self.bypassed.discard(entity_id)
        self._event("sensor_config", f"{self._name(entity_id)}: Rolle {role}", entity_id)
        self._save()
        self._notify()

    def open_sensors(self) -> list[str]:
        return [
            eid
            for eid, cfg in self.sensors.items()
            if cfg["role"] != ROLE_IGNORE
            and (st := self.hass.states.get(eid)) is not None
            and st.state == STATE_ON
        ]

    def _device_class(self, entity_id: str) -> str | None:
        """Wirksame Geräteklasse: die vom Nutzer eingestellte Art, sonst die der Entität."""
        override = self.sensors.get(entity_id, {}).get("kind")
        if override:
            return override
        st = self.hass.states.get(entity_id)
        return st.attributes.get("device_class") if st else None

    def kind_of(self, entity_id: str) -> str:
        """Art des Sensors: window, door, garage_door oder opening."""
        return sensor_kind(self._device_class(entity_id))

    def openings(self) -> list[dict[str, Any]]:
        """Alle überwachten Türen/Fenster mit Zustand, Raum und Art.

        Das ist die Datenquelle für Dashboards, Kiosk und Push-Texte (ohne ignorierte Sensoren).
        """
        result: list[dict[str, Any]] = []
        for eid, cfg in self.sensors.items():
            if cfg["role"] == ROLE_IGNORE:
                continue
            st = self.hass.states.get(eid)
            result.append(
                {
                    "entity_id": eid,
                    "name": self._name(eid),
                    "kind": self.kind_of(eid),
                    "area": area_name(self.hass, eid),
                    "open": st is not None and st.state == STATE_ON,
                    "available": st is not None and st.state != STATE_UNAVAILABLE,
                    "since": st.last_changed.isoformat() if st else None,
                    "role": cfg["role"],
                }
            )
        result.sort(key=lambda o: ((o["area"] or "￿").lower(), o["name"].lower()))
        return result

    def history_since(self, hours: int, entity_id: str | None = None) -> list[dict[str, Any]]:
        """Öffnen/Schließen-Ereignisse der letzten Stunden (älteste zuerst)."""
        cutoff = dt_util.now() - timedelta(hours=hours)
        result: list[dict[str, Any]] = []
        for item in self.history:
            if entity_id and item.get("e") != entity_id:
                continue
            when = dt_util.parse_datetime(item.get("t", ""))
            if when is not None and when >= cutoff:
                result.append(item)
        return result

    def _delay_for(self, entity_id: str) -> int:
        override = self.sensors.get(entity_id, {}).get("delay")
        return int(override) if override is not None else self.settings[CONF_ENTRY_DELAY]

    def _merge_reopen(self, entity_id: str, now: datetime) -> bool:
        """Öffnet der Sensor kurz nach dem Schließen erneut, das Schließen streichen.

        Der Sensor gilt dann als durchgehend offen: Das letzte "geschlossen" wird aus
        Verlauf und Protokoll entfernt, das neue "geöffnet" nicht aufgenommen.
        """
        for item in reversed(self.history):
            if item.get("e") != entity_id:
                continue
            if item.get("s") != "closed":
                return False
            when = dt_util.parse_datetime(item.get("t", ""))
            if when is None or (now - when).total_seconds() > FLAP_SECONDS:
                return False
            self.history.remove(item)
            for entry in reversed(self.log):
                if entry.get("type") == "sensor_close" and entry.get("entity_id") == entity_id:
                    self.log.remove(entry)
                    break
            return True
        return False

    @callback
    def _sensor_opened(self, entity_id: str) -> None:
        cfg = self.sensors.get(entity_id)
        if not cfg or cfg["role"] == ROLE_IGNORE:
            return
        role = cfg["role"]
        away = self.presence()["all_away"]
        now = dt_util.now()
        merged = self._merge_reopen(entity_id, now)
        if not merged:
            self.history.append({"t": now.isoformat(), "e": entity_id, "s": "open"})
        # Das Ereignis wird immer gefeuert (Push, Automationen); bei Prellen steht es
        # nur nicht noch einmal im Protokoll.
        self._event(
            "sensor_open",
            f"{self._label(entity_id)} wurde geöffnet",
            entity_id,
            record=not merged,
            kind=self.kind_of(entity_id),
            area=area_name(self.hass, entity_id),
            away=away,
            alarm_state=self.state,
        )
        if entity_id in self.bypassed or role == ROLE_NOTIFY_ONLY:
            return
        if self.state == S_ARMED:
            if role == ROLE_INSTANT:
                self._trigger(entity_id)
            else:
                self._start_pending(entity_id)
        elif self.state == S_PENDING and role == ROLE_INSTANT:
            self._trigger(entity_id)
        # In pending läuft die erste Frist weiter (Eingangssensor), sie wird nicht verlängert.

    @callback
    def _sensor_closed(self, entity_id: str) -> None:
        cfg = self.sensors.get(entity_id)
        if not cfg or cfg["role"] == ROLE_IGNORE:
            return
        self.history.append({"t": dt_util.now().isoformat(), "e": entity_id, "s": "closed"})
        self._event(
            "sensor_close",
            f"{self._label(entity_id)} wurde geschlossen",
            entity_id,
            kind=self.kind_of(entity_id),
            area=area_name(self.hass, entity_id),
            alarm_state=self.state,
        )

    # ------------------------------------------------------------------ Zustandswechsel

    @callback
    def _set_state(self, state: str, reason: str | None, delay: int | None = None) -> None:
        self.state = state
        self.reason = reason
        self.deadline = dt_util.utcnow() + timedelta(seconds=delay) if delay else None
        self._save()
        self._notify()

    def can_arm(self) -> tuple[bool, str | None]:
        """Scharfschalten nur aus unscharf und wenn mindestens ein Code existiert."""
        if self.state != S_DISARMED:
            return False, "Die Anlage ist nicht unscharf"
        if not self.codes.has_any():
            return False, NO_CODE_HINT
        return True, None

    @callback
    def async_arm_away(self, reason: str = "Manuell") -> bool:
        ok, why = self.can_arm()
        if not ok:
            if self.state == S_DISARMED:
                self._event(
                    "arm_blocked",
                    f"Scharfschalten nicht möglich ({reason}): {why}",
                    reason=reason,
                    why=why,
                )
            return False
        self._cancel("grace")
        self.grace_deadline = None
        self._suppress_auto = False
        delay = self.settings[CONF_EXIT_DELAY]
        if delay > 0:
            self._set_state(S_ARMING, reason, delay)
            self._event("arming", f"Wird scharf in {delay} s ({reason})")
            self._later("exit", delay, lambda _now: self._exit_done(reason))
        else:
            self._set_armed(reason)
        return True

    @callback
    def _exit_done(self, reason: str) -> None:
        if self.state == S_ARMING:
            self._set_armed(reason)

    @callback
    def _set_armed(self, reason: str) -> None:
        # Schon offene Sensoren sind keine neue Öffnung: keine Vorwarnung, kein Alarm.
        # Nach dem Schließen werden sie wieder normal überwacht.
        self.bypassed = set(self.open_sensors())
        self.trigger_sensor = None
        self._set_state(S_ARMED, reason)
        self._event("armed", f"Scharf ({reason})", away=self.presence()["all_away"])
        for eid in sorted(self.bypassed):
            self._event(
                "bypass",
                f"{self._label(eid)} war beim Scharfschalten offen, bis zum Schließen ohne Alarm",
                eid,
            )
        self._notify()

    @callback
    def _start_pending(self, entity_id: str) -> None:
        delay = self._delay_for(entity_id)
        if delay <= 0:
            self._trigger(entity_id)
            return
        self.trigger_sensor = entity_id
        self._set_state(S_PENDING, f"Auslöser: {self._name(entity_id)}", delay)
        self._event(
            "pending",
            f"Vorwarnung: {self._label(entity_id)} geöffnet, Alarm in {delay} s",
            entity_id,
            delay=delay,
        )
        self._later("pending", delay, lambda _now: self._pending_expired())

    @callback
    def _pending_expired(self) -> None:
        if self.state == S_PENDING:
            self._trigger(self.trigger_sensor)

    @callback
    def _trigger(self, entity_id: str | None) -> None:
        self._cancel("pending")
        self.trigger_sensor = entity_id
        self._set_state(S_TRIGGERED, f"Auslöser: {self._name(entity_id)}")
        self._event("triggered", f"ALARM: {self._label(entity_id)}", entity_id)
        self._start_outputs()

    @callback
    def async_disarm(self, reason: str = "Manuell", manual: bool = True, who: str | None = None) -> bool:
        """Intern entschärfen (ohne Code-Prüfung). Von außen nur über async_disarm_with_code."""
        if self.state == S_DISARMED:
            return False
        for name in ("exit", "pending"):
            self._cancel(name)
        self._stop_outputs()
        self.bypassed.clear()
        self.trigger_sensor = None
        if manual and self.presence()["all_away"]:
            # Nicht sofort wieder automatisch scharf schalten, bis jemand heimkam
            self._suppress_auto = True
        self._set_state(S_DISARMED, reason)
        self._event("disarmed", f"Unscharf ({reason})", who=who)
        return True

    async def async_disarm_with_code(self, code: str | None) -> dict[str, Any]:
        """Entschärfen mit TOTP oder fester PIN. Liefert das Prüfergebnis (ohne Geheimnisse)."""
        if self.state == S_DISARMED:
            return {"ok": True, "already": True, "remaining": 0, "locked": 0}
        result = await self.codes.async_verify(code)
        if result["ok"]:
            self.async_disarm(f"Code: {result['who']} ({result['method']})", manual=True, who=result["who"])
        return result

    # ------------------------------------------------------------------ Anwesenheit

    def tracked_persons(self) -> list[str]:
        """Personen mit Handy (mobile_app oder GPS-Tracker)."""
        ent_reg = er.async_get(self.hass)
        result: list[str] = []
        for person in self.hass.states.async_all("person"):
            for tid in person.attributes.get("device_trackers") or []:
                entry = ent_reg.async_get(tid)
                tstate = self.hass.states.get(tid)
                is_phone = (entry is not None and entry.platform == "mobile_app") or (
                    tstate is not None and tstate.attributes.get("source_type") == "gps"
                )
                if is_phone:
                    result.append(person.entity_id)
                    break
        return result

    def _source_states(self) -> dict[str, str]:
        res: dict[str, str] = {}
        if self.settings[CONF_USE_GPS]:
            for pid in self.tracked_persons():
                st = self.hass.states.get(pid)
                res[pid] = st.state if st else STATE_UNKNOWN
        if self.settings[CONF_USE_UNIFI]:
            for tid in self.settings[CONF_UNIFI_TRACKERS]:
                st = self.hass.states.get(tid)
                res[tid] = st.state if st else STATE_UNKNOWN
        return res

    def presence(self) -> dict[str, Any]:
        states = self._source_states()
        home = [k for k, v in states.items() if v == STATE_HOME]
        unknown = [k for k, v in states.items() if v in _NO_INFO]
        away = [k for k in states if k not in home and k not in unknown]
        return {
            "home": home,
            "away": away,
            "unknown": unknown,
            "all_away": bool(states) and not home and not unknown,
        }

    @callback
    def _presence_changed(self) -> None:
        cur = self._source_states()
        arrived = [
            k
            for k, v in cur.items()
            if v == STATE_HOME and self._prev_presence.get(k) not in (None, STATE_HOME, *_NO_INFO)
        ]
        self._prev_presence = cur
        status = self.presence()

        if status["home"]:
            self._cancel("grace")
            self.grace_deadline = None
            self._suppress_auto = False
            if arrived:
                names = ", ".join(self._name(a) for a in arrived)
                if self.state in (S_ARMING, S_ARMED, S_PENDING):
                    self.async_disarm(f"Ankunft: {names}", manual=False)
                elif self.state == S_TRIGGERED:
                    self._event(
                        "arrival_ignored",
                        f"Ankunft ({names}) bei ausgelöstem Alarm: nur Code entschärft",
                    )
        elif status["all_away"]:
            if (
                self.settings[CONF_AUTO_ARM]
                and self.state == S_DISARMED
                and not self._suppress_auto
                and "grace" not in self._timers
            ):
                grace = self.settings[CONF_ARM_GRACE]
                self.grace_deadline = dt_util.utcnow() + timedelta(seconds=grace)
                self._event("grace", f"Alle abwesend, scharf in {grace} s")
                self._later("grace", grace, lambda _now: self._grace_done())
        else:
            # Zustand unklar (unknown/unavailable): lieber nicht scharf schalten
            self._cancel("grace")
            self.grace_deadline = None
        self._notify()

    @callback
    def _grace_done(self) -> None:
        self.grace_deadline = None
        if self.state == S_DISARMED and self.presence()["all_away"] and not self._suppress_auto:
            self.async_arm_away("Automatisch (alle abwesend)")
        else:
            self._notify()

    # ------------------------------------------------------------------ Ereignisse aus HA

    @staticmethod
    @callback
    def _event_filter(data: Any) -> bool:
        eid = data.get("entity_id", "")
        return eid.startswith(("binary_sensor.", "person.", "device_tracker."))

    @callback
    def _handle_state_changed(self, event: Event) -> None:
        eid: str = event.data["entity_id"]
        new = event.data.get("new_state")
        old = event.data.get("old_state")
        if new is None:
            return
        if eid.startswith("binary_sensor."):
            self._register_sensor(eid, new.attributes.get("device_class"))
            if eid not in self.sensors:
                return
            if new.state == STATE_ON and (old is None or old.state != STATE_ON):
                self._sensor_opened(eid)
            elif new.state == STATE_OFF:
                if old is not None and old.state == STATE_ON:
                    self._sensor_closed(eid)
                # Nur ein echtes "zu" hebt die Überbrückung auf, nicht "nicht erreichbar"
                if eid in self.bypassed:
                    self.bypassed.discard(eid)
                    self._save()
            self._notify()
        elif old is None or old.state != new.state:
            self._presence_changed()

    # ------------------------------------------------------------------ Ausgabe (Sirene, Ansage)

    def _outputs(self, domain: str) -> list[str]:
        return [e for e in self.settings[CONF_OUTPUTS] if e.startswith(f"{domain}.")]

    async def _call(self, domain: str, service: str, data: dict[str, Any]) -> None:
        try:
            await self.hass.services.async_call(domain, service, data, blocking=False)
        except Exception:  # noqa: BLE001 - ein defektes Gerät darf den Alarm nicht stoppen
            _LOGGER.exception("Ausgabe %s.%s fehlgeschlagen", domain, service)

    async def _async_speak(self) -> None:
        players = self._outputs("media_player")
        tts = self.hass.states.async_entity_ids("tts")
        if not players or not tts:
            return
        message = f"Alarm! {self._name(self.trigger_sensor)} wurde geöffnet."
        for player in players:
            await self._call(
                "tts",
                "speak",
                {
                    "entity_id": tts[0],
                    "media_player_entity_id": player,
                    "message": message,
                    "language": "de",
                },
            )

    @callback
    def _start_outputs(self) -> None:
        if not self.settings[CONF_OUTPUTS]:
            return
        self.hass.async_create_task(self._async_outputs_on())
        if self._repeat_unsub is None:
            self._repeat_unsub = async_track_time_interval(
                self.hass, self._repeat_speak, timedelta(seconds=TTS_REPEAT)
            )
        self._later("outputs_stop", TRIGGER_DURATION, lambda _now: self._stop_outputs())

    async def _async_outputs_on(self) -> None:
        sirens = self._outputs("siren")
        if sirens:
            await self._call("siren", "turn_on", {"entity_id": sirens})
        await self._async_speak()

    async def _repeat_speak(self, _now: datetime) -> None:
        if self.state == S_TRIGGERED:
            await self._async_speak()

    @callback
    def _stop_outputs(self) -> None:
        self._cancel("outputs_stop")
        if self._repeat_unsub:
            self._repeat_unsub()
            self._repeat_unsub = None
        sirens = self._outputs("siren")
        if sirens:
            self.hass.async_create_task(self._call("siren", "turn_off", {"entity_id": sirens}))
