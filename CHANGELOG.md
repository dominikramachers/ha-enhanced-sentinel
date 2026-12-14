# Changelog

## 0.3.0 (in Arbeit)

- Codes: TOTP nach RFC 6238 (6 Stellen, 30 s), mehrere Authenticator-Einträge je Person, jeder mit eigenem Secret. Neue Einträge gelten erst, wenn ein gültiger Code bestätigt wurde. Jeder Code ist nur einmal verwendbar.
- Feste PIN (4 bis 8 Ziffern), standardmäßig aus; selbst setzen oder erzeugen (nur einmal sichtbar), nur als PBKDF2-Hash gespeichert.
- Sperre: nach 5 Fehlversuchen 5 min gesperrt; Ereignisse `code_failed`, `code_locked`, `code_added`, `code_removed`.
- Entschärfen von Hand nur mit Code (Entität mit Ziffernblock, Dienst `enhanced_sentinel.disarm`, Websocket). Ankunft entschärft weiter ohne Code, nicht in triggered.
- Scharfschalten (auch automatisch) erst, wenn mindestens ein Authenticator-Eintrag oder die feste PIN existiert (Ereignis `arm_blocked`).
- Websocket-API für Popup und Konfig-Panel: `enhanced_sentinel/disarm`, `arm`, `codes`, `totp_create`, `totp_confirm`, `totp_delete`, `pin_set`, `pin_disable` (Verwaltung nur Admins).

## 0.2.0

- Zustandsautomat: disarmed, arming, armed_away, pending, triggered (Frist in pending läuft auch bei geschlossener Tür ab).
- `alarm_control_panel`-Entität "Enhanced Sentinel" mit Attributen (Frist, offene Sensoren, Anwesenheit, Protokoll).
- Automatische Sensorerkennung (door, window, opening, garage_door) mit Rollen Eingang, Sofort, Nur Meldung, Ignorieren; Dienst `enhanced_sentinel.set_sensor`.
- Anwesenheit über GPS (Personen mit Handy) und/oder UniFi-Tracker; Karenzzeit, automatisch scharf, Ankunft entschärft in arming/armed/pending.
- Ausgabe bei Alarm: Sirenen ein, Ansage (TTS) auf gewählten Lautsprechern.
- Ereignis `enhanced_sentinel_event` auf dem HA-Bus (Grundlage für Push in Etappe 4).

## 0.1.0

- Grundgerüst: HACS-Struktur, Manifest, Config Flow und Optionen.
- Einstellungen: GPS/UniFi-Tracker, Karenzzeit, Ausgangs- und Eingangsverzögerung, "Nur für Admins anzeigen", Ausgabegeräte.
