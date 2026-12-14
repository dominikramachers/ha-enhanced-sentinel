# Enhanced Sentinel

Alarmanlage für Home Assistant: Kontaktsensoren an Türen und Fenstern, automatisches Scharfschalten bei Abwesenheit, Entschärfen per Authenticator-App (TOTP) oder fester PIN, Push-Meldungen über [Enhanced Notify](https://github.com/dominikramachers/ha-enhanced-notify).

> **Status: in Entwicklung (0.1.0).** Aktuell nur Grundgerüst und Einstellungen, noch keine Alarmfunktion.

> Komfort- und Warnlösung, keine zertifizierte Einbruchmeldeanlage. Fällt HA oder das Funknetz aus, schlägt sie nicht an.

## Geplanter Ablauf

1. Sind alle Personen weg (GPS und/oder UniFi-WLAN), wartet die Anlage die Karenzzeit ab (Standard 5 min) und schaltet nach der Ausgangsverzögerung (60 s) scharf.
2. Geht ein Eingangssensor auf, startet die Eingangsverzögerung (60 s, pro Sensor änderbar). Danach löst der Alarm aus, auch wenn die Tür wieder zu ist.
3. Ankunft einer Person entschärft in `armed_away` und `pending`. Bei ausgelöstem Alarm nur per Code.

## Einstellungen

| Option | Standard |
|---|---|
| GPS für Anwesenheit | an |
| UniFi-WLAN-Tracker | aus |
| Karenzzeit | 5 min |
| Ausgangsverzögerung | 60 s |
| Eingangsverzögerung | 60 s |
| Nur für Admins anzeigen | aus |
| Ausgabegeräte (media_player, siren) | keine |

## Installation (HACS)

Benutzerdefiniertes Repository `https://github.com/dominikramachers/ha-enhanced-sentinel` (Kategorie Integration) hinzufügen, installieren, HA neu starten, dann unter Einstellungen > Geräte & Dienste hinzufügen.

## Roadmap

- [x] Etappe 1: Grundgerüst, Config Flow, Optionen
- [ ] Etappe 2: Zustandsautomat, Sensoren, Anwesenheit
- [ ] Etappe 3: TOTP und feste PIN
- [ ] Etappe 4: Push-Typen (Kategorie "Sicherheit")
- [ ] Etappe 5: Frontend (Code-Popup, Karte, Konfig-Panel)
- [ ] Etappe 6: Test und Release

Lizenz: MIT
