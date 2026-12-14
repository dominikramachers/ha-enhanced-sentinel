# Changelog

## 0.2.0 (in Arbeit)

- Zustandsautomat: disarmed, arming, armed_away, pending, triggered (Frist in pending läuft auch bei geschlossener Tür ab).
- `alarm_control_panel`-Entität "Enhanced Sentinel" mit Attributen (Frist, offene Sensoren, Anwesenheit, Protokoll).
- Automatische Sensorerkennung (door, window, opening, garage_door) mit Rollen Eingang, Sofort, Nur Meldung, Ignorieren; Dienst `enhanced_sentinel.set_sensor`.
- Anwesenheit über GPS (Personen mit Handy) und/oder UniFi-Tracker; Karenzzeit, automatisch scharf, Ankunft entschärft in arming/armed/pending.
- Ausgabe bei Alarm: Sirenen ein, Ansage (TTS) auf gewählten Lautsprechern.
- Ereignis `enhanced_sentinel_event` auf dem HA-Bus (Grundlage für Push in Etappe 4).
- Noch ohne Code-Prüfung (TOTP/PIN folgt in Etappe 3).

## 0.1.0

- Grundgerüst: HACS-Struktur, Manifest, Config Flow und Optionen.
- Einstellungen: GPS/UniFi-Tracker, Karenzzeit, Ausgangs- und Eingangsverzögerung, "Nur für Admins anzeigen", Ausgabegeräte.
