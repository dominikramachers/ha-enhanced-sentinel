# Enhanced Sentinel

Alarmanlage für Home Assistant: Kontaktsensoren an Türen und Fenstern, automatisches Scharfschalten bei Abwesenheit, Entschärfen per Authenticator-App (TOTP) oder fester PIN, Push-Meldungen über [Enhanced Notify](https://github.com/dominikramachers/ha-enhanced-notify).

> **Status: in Entwicklung (0.2.0).** Zustandsautomat, Sensoren und Anwesenheit laufen. Code-Prüfung (TOTP/PIN), Push und Oberfläche folgen.

> Komfort- und Warnlösung, keine zertifizierte Einbruchmeldeanlage. Fällt HA oder das Funknetz aus, schlägt sie nicht an.

## Ablauf

1. Sind alle Personen mit Handy weg (GPS und/oder UniFi-WLAN), wartet die Anlage die Karenzzeit ab (Standard 5 min) und schaltet nach der Ausgangsverzögerung (60 s) scharf. Bei unklarem Zustand (unknown/unavailable) wird nicht scharf geschaltet.
2. Geht ein Eingangssensor auf, startet die Eingangsverzögerung (60 s, pro Sensor änderbar). Danach löst der Alarm aus, auch wenn die Tür wieder zu ist. Sofort-Sensoren (Fenster) lösen ohne Verzögerung aus.
3. Ankunft einer Person entschärft in `arming`, `armed_away` und `pending`. Bei ausgelöstem Alarm nur per Code (ab Etappe 3).
4. Wurde die Anlage bei Abwesenheit von Hand entschärft, schaltet sie nicht sofort wieder automatisch scharf, sondern erst nach der nächsten Abwesenheit.

## Sensoren

Alle `binary_sensor` mit der Geräteklasse door, window, opening oder garage_door werden automatisch erkannt (auch später hinzugekommene). Standardrolle: Fenster = Sofort, alles andere = Eingang. Rollen: `entry`, `instant`, `notify`, `ignore`.

```yaml
service: enhanced_sentinel.set_sensor
data:
  entity_id: binary_sensor.beispiel_contact
  role: entry
  delay: 90   # optional, Sekunden
```

Sensoren, die beim Scharfschalten schon offen sind: Eingangssensoren starten die Vorwarnung, Sofort-Sensoren werden überbrückt, bis sie einmal geschlossen waren.

## Einstellungen

| Option | Standard |
|---|---|
| GPS für Anwesenheit | an |
| UniFi-WLAN-Tracker (plus Auswahl der Handy-Tracker) | aus |
| Automatisch scharf bei Abwesenheit | an |
| Karenzzeit | 5 min |
| Ausgangsverzögerung | 60 s |
| Eingangsverzögerung | 60 s |
| Nur für Admins anzeigen | aus (wirkt ab Etappe 5) |
| Ausgabegeräte (media_player, siren) | keine |

Lautsprecher bekommen bei Alarm eine Ansage per `tts.speak` (alle 30 s, höchstens 5 min), Sirenen werden eingeschaltet.

## Installation (HACS)

Benutzerdefiniertes Repository `https://github.com/dominikramachers/ha-enhanced-sentinel` (Kategorie Integration) hinzufügen, installieren, HA neu starten, dann unter Einstellungen > Geräte & Dienste hinzufügen.

## Roadmap

- [x] Etappe 1: Grundgerüst, Config Flow, Optionen
- [x] Etappe 2: Zustandsautomat, Sensoren, Anwesenheit
- [ ] Etappe 3: TOTP und feste PIN
- [ ] Etappe 4: Push-Typen (Kategorie "Sicherheit")
- [ ] Etappe 5: Frontend (Code-Popup, Karte, Konfig-Panel)
- [ ] Etappe 6: Test und Release

Lizenz: MIT
