"""Code-Prüfung: TOTP (RFC 6238, mehrere Einträge je Person) und feste PIN.

Alles läuft serverseitig. Secrets liegen im Klartext in .storage (bei TOTP nicht anders
möglich), die feste PIN nur als PBKDF2-Hash. Jeder TOTP-Code ist nur einmal verwendbar.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import struct
import time
import uuid
from datetime import datetime, timedelta
from typing import Any, Callable
from urllib.parse import quote

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    DOMAIN,
    LOCK_SECONDS,
    MAX_FAILURES,
    PIN_MAX_LEN,
    PIN_MIN_LEN,
    TOTP_DIGITS,
    TOTP_PERIOD,
)

ISSUER = "Enhanced Sentinel"
PBKDF2_ROUNDS = 150_000


def _hotp(secret_b32: str, counter: int) -> str:
    key = base64.b32decode(secret_b32 + "=" * (-len(secret_b32) % 8), casefold=True)
    digest = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    value = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return str(value % 10**TOTP_DIGITS).zfill(TOTP_DIGITS)


def totp_match(secret_b32: str, code: str, last_counter: int = 0, now: float | None = None) -> int | None:
    """Zähler des passenden Zeitfensters (±1 Fenster) oder None. Zähler <= last_counter zählen nicht."""
    base = int((time.time() if now is None else now) // TOTP_PERIOD)
    found: int | None = None
    for counter in (base, base - 1, base + 1):
        if counter > last_counter and hmac.compare_digest(_hotp(secret_b32, counter), code):
            if found is None:
                found = counter
    return found


def totp_uri(secret_b32: str, account: str) -> str:
    label = quote(f"{ISSUER}:{account}")
    return (
        f"otpauth://totp/{label}?secret={secret_b32}&issuer={quote(ISSUER)}"
        f"&algorithm=SHA1&digits={TOTP_DIGITS}&period={TOTP_PERIOD}"
    )


def _hash_pin(pin: str, salt: bytes) -> str:
    return hashlib.pbkdf2_hmac("sha256", pin.encode(), salt, PBKDF2_ROUNDS).hex()


class CodeManager:
    """Verwaltet TOTP-Einträge und die feste PIN, prüft Codes und sperrt bei Fehlversuchen."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.on_event: Callable[..., None] = lambda *a, **k: None  # setzt der Controller
        self._store: Store = Store(hass, 1, f"{DOMAIN}.codes")
        self.totp: dict[str, dict[str, Any]] = {}
        self.pin: dict[str, Any] = {"enabled": False, "salt": None, "hash": None}
        self._failures = 0
        self._locked_until: datetime | None = None

    # ------------------------------------------------------------------ Speicher

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        self.totp = dict(data.get("totp") or {})
        pin = data.get("pin") or {}
        self.pin = {
            "enabled": bool(pin.get("enabled")) and bool(pin.get("hash")),
            "salt": pin.get("salt"),
            "hash": pin.get("hash"),
        }

    def _data(self) -> dict[str, Any]:
        return {"totp": self.totp, "pin": self.pin}

    def _save(self) -> None:
        self._store.async_delay_save(self._data, 1)

    async def async_save(self) -> None:
        await self._store.async_save(self._data())

    # ------------------------------------------------------------------ Status

    def has_any(self) -> bool:
        """Mindestens ein bestätigter TOTP-Eintrag oder eine aktive feste PIN."""
        return self.pin["enabled"] or any(e.get("confirmed") for e in self.totp.values())

    def locked_seconds(self) -> int:
        if self._locked_until is None:
            return 0
        left = (self._locked_until - dt_util.utcnow()).total_seconds()
        if left <= 0:
            self._locked_until = None
            return 0
        return int(left) + 1

    def _person_name(self, person: str) -> str:
        st = self.hass.states.get(person)
        return (st.attributes.get("friendly_name") if st else None) or person

    def info(self) -> dict[str, Any]:
        """Übersicht ohne Secrets."""
        return {
            "entries": [
                {
                    "id": eid,
                    "person": e["person"],
                    "person_name": self._person_name(e["person"]),
                    "label": e["label"],
                    "confirmed": bool(e.get("confirmed")),
                }
                for eid, e in self.totp.items()
            ],
            "pin_enabled": self.pin["enabled"],
            "has_any": self.has_any(),
            "locked_for": self.locked_seconds(),
        }

    # ------------------------------------------------------------------ Prüfung

    async def async_verify(self, code: str | None) -> dict[str, Any]:
        """Code prüfen. Ergebnis: ok, who, method, remaining (Versuche), locked (Sekunden)."""
        code = (code or "").strip()
        wait = self.locked_seconds()
        if wait:
            return {"ok": False, "locked": wait, "remaining": 0}

        who: str | None = None
        method: str | None = None
        if code.isdigit():
            if len(code) == TOTP_DIGITS:
                for e in self.totp.values():
                    if not e.get("confirmed"):
                        continue
                    counter = totp_match(e["secret"], code, int(e.get("last", 0)))
                    if counter is not None:
                        e["last"] = counter
                        who = self._person_name(e["person"])
                        method = f"Authenticator: {e['label']}"
                        break
            if who is None and self.pin["enabled"] and PIN_MIN_LEN <= len(code) <= PIN_MAX_LEN:
                salt = bytes.fromhex(self.pin["salt"])
                digest = await self.hass.async_add_executor_job(_hash_pin, code, salt)
                if hmac.compare_digest(digest, self.pin["hash"]):
                    who = "Feste PIN"
                    method = "Feste PIN"

        if who is not None:
            self._failures = 0
            self._save()
            return {"ok": True, "who": who, "method": method, "remaining": MAX_FAILURES, "locked": 0}

        self._failures += 1
        if self._failures >= MAX_FAILURES:
            self._failures = 0
            self._locked_until = dt_util.utcnow() + timedelta(seconds=LOCK_SECONDS)
            self.on_event(
                "code_locked",
                f"{MAX_FAILURES} falsche Codes: Eingabe für {LOCK_SECONDS // 60} min gesperrt",
            )
            return {"ok": False, "locked": LOCK_SECONDS, "remaining": 0}
        remaining = MAX_FAILURES - self._failures
        self.on_event("code_failed", f"Falscher Code ({remaining} Versuche übrig)", remaining=remaining)
        return {"ok": False, "locked": 0, "remaining": remaining}

    # ------------------------------------------------------------------ Verwaltung (Admin)

    def create_totp(self, person: str, label: str) -> dict[str, Any]:
        """Neuen, noch unbestätigten Eintrag anlegen. Das Secret wird nur hier ausgegeben."""
        label = label.strip()[:40] or "Authenticator"
        secret = base64.b32encode(secrets.token_bytes(20)).decode().rstrip("=")
        eid = uuid.uuid4().hex[:12]
        self.totp[eid] = {"person": person, "label": label, "secret": secret, "confirmed": False, "last": 0}
        self._save()
        account = f"{self._person_name(person)} ({label})"
        return {"id": eid, "secret": secret, "uri": totp_uri(secret, account), "label": label}

    def confirm_totp(self, eid: str, code: str) -> bool:
        """Eintrag aktivieren, sobald die App einen gültigen Code zeigt."""
        e = self.totp.get(eid)
        if not e or e.get("confirmed"):
            return False
        counter = totp_match(e["secret"], (code or "").strip(), int(e.get("last", 0)))
        if counter is None:
            return False
        e["confirmed"] = True
        e["last"] = counter
        self._save()
        self.on_event("code_added", f"Authenticator eingerichtet: {self._person_name(e['person'])} ({e['label']})")
        return True

    def delete_totp(self, eid: str) -> bool:
        e = self.totp.pop(eid, None)
        if e is None:
            return False
        self._save()
        self.on_event("code_removed", f"Authenticator entfernt: {self._person_name(e['person'])} ({e['label']})")
        return True

    async def async_set_pin(self, pin: str | None) -> str:
        """Feste PIN setzen. Ohne Angabe wird eine 6-stellige PIN erzeugt (nur hier sichtbar)."""
        if pin is None:
            pin = "".join(str(secrets.randbelow(10)) for _ in range(6))
        pin = pin.strip()
        if not pin.isdigit() or not PIN_MIN_LEN <= len(pin) <= PIN_MAX_LEN:
            raise ValueError(f"Die PIN muss aus {PIN_MIN_LEN} bis {PIN_MAX_LEN} Ziffern bestehen")
        salt = secrets.token_bytes(16)
        digest = await self.hass.async_add_executor_job(_hash_pin, pin, salt)
        self.pin = {"enabled": True, "salt": salt.hex(), "hash": digest}
        self._save()
        self.on_event("code_added", "Feste PIN gesetzt")
        return pin

    def disable_pin(self) -> None:
        self.pin = {"enabled": False, "salt": None, "hash": None}
        self._save()
        self.on_event("code_removed", "Feste PIN deaktiviert")
