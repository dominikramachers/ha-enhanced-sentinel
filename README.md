# Enhanced Sentinel

Alarmanlage für Home Assistant: Kontaktsensoren an Türen und Fenstern, automatisches Scharfschalten bei Abwesenheit, Entschärfen per Authenticator-App (TOTP) oder fester PIN, Push-Meldungen über [Enhanced Notify](https://github.com/dominikramachers/ha-enhanced-notify).

> **Status: in Entwicklung (0.6.0), noch nicht im Echtbetrieb getestet.** Zustandsautomat, Sensoren, Anwesenheit, Code-Prüfung, Push, Code-Popup, Karte und Konfig-Panel sind da.

> Komfort- und Warnlösung, keine zertifizierte Einbruchmeldeanlage. Fällt HA oder das Funknetz aus, schlägt sie nicht an.

## Ablauf

1. Sind alle Personen mit Handy weg (GPS und/oder UniFi-WLAN), wartet die Anlage die Karenzzeit ab (Standard 5 min) und schaltet nach der Ausgangsverzögerung (60 s) scharf. Bei unklarem Zustand (unknown/unavailable) wird nicht scharf geschaltet.
2. Geht ein Eingangssensor auf, startet die Eingangsverzögerung (60 s, pro Sensor änderbar). Danach löst der Alarm aus, auch wenn die Tür wieder zu ist. Sofort-Sensoren (Fenster) lösen ohne Verzögerung aus.
3. Ankunft einer Person entschärft in `arming`, `armed_away` und `pending` ohne Code. Bei ausgelöstem Alarm nur per Code.
4. Wurde die Anlage bei Abwesenheit von Hand entschärft, schaltet sie nicht sofort wieder automatisch scharf, sondern erst nach der nächsten Abwesenheit.

## Konfig-Panel

In der Seitenleiste erscheint für Admins der Eintrag **Sentinel**:

- **Status:** Zustand, wer zuhause ist, aktuelle Zeiten, Link zu den Einstellungen.
- **Sensoren:** Rolle und Eingangsverzögerung je Sensor; weitere `binary_sensor` lassen sich hinzufügen.
- **Codes:** Authenticator-Einträge je Person mit QR-Code (bestätigen mit einem Code aus der App), feste PIN erzeugen, selbst setzen oder deaktivieren.
- **Protokoll:** die letzten 100 Ereignisse.

Zeiten, Tracker, Ausgabegeräte und „Nur für Admins anzeigen“ stellst du unter Einstellungen > Geräte & Dienste > Enhanced Sentinel > Konfigurieren ein.

## Code-Popup und Karte

Das Modul `enhanced-sentinel.js` wird automatisch geladen. `window.enhancedSentinel.openKeypad()` öffnet das Popup von jedem Dashboard oder Kiosk aus; bei Vorwarnung und Alarm öffnet es sich von selbst. Die Karte `custom:enhanced-sentinel-card` zeigt Status und Knopf. Farben lassen sich über `--es-*` anpassen.

## Codes

- **Authenticator (TOTP):** pro Person mit Handy beliebig viele Einträge (z. B. Google Authenticator, Aegis). Jeder Eintrag hat ein eigenes Secret und wird erst aktiv, wenn ein gültiger Code bestätigt wurde. Jeder Code gilt nur einmal.
- **Feste PIN (optional, standardmäßig aus):** 4 bis 8 Ziffern, selbst gewählt oder erzeugt (nur einmal sichtbar), nur als Hash gespeichert.
- **Sperre:** nach 5 falschen Codes ist die Eingabe 5 Minuten gesperrt.
- **Scharfschalten** ist erst möglich, wenn mindestens ein Authenticator-Eintrag oder die feste PIN existiert, sonst wäre man nach einem Alarm ausgesperrt.
- Das TOTP-Secret liegt im Klartext in `.storage` (bei TOTP nicht anders möglich). Wer das Entschärfen darf, regelt die Rechteverwaltung.

Entschärfen: Entität `alarm_control_panel.enhanced_sentinel` (Ziffernblock in der HA-Karte), Dienst `enhanced_sentinel.disarm` mit `code`, oder Websocket `enhanced_sentinel/disarm`. Die Verwaltung läuft über Websocket-Befehle (nur Admins): `overview`, `set_sensor`, `codes`, `totp_create`, `totp_confirm`, `totp_delete`, `pin_set`, `pin_disable`.

## Sensoren

Alle `binary_sensor` mit der Geräteklasse door, window, opening oder garage_door werden automatisch erkannt (auch später hinzugekommene). Standardrolle: Fenster = Sofort, alles andere = Eingang. Rollen: `entry`, `instant`, `notify`, `ignore`. Die Rollen stellst du im Panel ein, alternativ per Dienst:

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
| Meldung "offen bei Abwesenheit" nach | 10 min |
| Nur für Admins anzeigen (Popup und Karte) | aus |
| Ausgabegeräte (media_player, siren) | keine |

Lautsprecher bekommen bei Alarm eine Ansage per `tts.speak` (alle 30 s, höchstens 5 min), Sirenen werden eingeschaltet.

## Installation (HACS)

Benutzerdefiniertes Repository `https://github.com/dominikramachers/ha-enhanced-sentinel` (Kategorie Integration) hinzufügen, installieren, HA neu starten, dann unter Einstellungen > Geräte & Dienste hinzufügen. Danach den Browser hart neu laden (Strg+Umschalt+R).

## Roadmap

- [x] Etappe 1: Grundgerüst, Config Flow, Optionen
- [x] Etappe 2: Zustandsautomat, Sensoren, Anwesenheit
- [x] Etappe 3: TOTP und feste PIN, Sperre, Websocket-API
- [x] Etappe 4: Push-Typen (Kategorie "Sicherheit")
- [x] Etappe 5: Frontend (Code-Popup, Karte, Konfig-Panel mit QR-Einrichtung, Kiosk-Anschluss)
- [ ] Etappe 6: Test im Echtbetrieb und Release

Lizenz: MIT
