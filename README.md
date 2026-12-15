<p align="center">
  <img src="custom_components/enhanced_sentinel/brand/icon@2x.png" alt="Enhanced Sentinel" width="160">
</p>

<h1 align="center">Enhanced Sentinel</h1>

<p align="center">
  <b>Alarmanlage für Home Assistant</b><br>
  Kontaktsensoren, automatisches Scharfschalten bei Abwesenheit, Entschärfen per Authenticator oder PIN, Push-Meldungen.
</p>

<p align="center">
  <a href="https://github.com/dominikramachers/ha-enhanced-sentinel/releases"><img src="https://img.shields.io/github/v/release/dominikramachers/ha-enhanced-sentinel?include_prereleases&style=flat-square&color=f5b942" alt="Release"></a>
  <a href="https://hacs.xyz"><img src="https://img.shields.io/badge/HACS-Custom-f5b942?style=flat-square" alt="HACS Custom"></a>
  <a href="https://github.com/dominikramachers/ha-enhanced-sentinel/actions/workflows/validate.yml"><img src="https://img.shields.io/github/actions/workflow/status/dominikramachers/ha-enhanced-sentinel/validate.yml?branch=main&style=flat-square&label=Pr%C3%BCfung" alt="Prüfung"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/dominikramachers/ha-enhanced-sentinel?style=flat-square" alt="Lizenz MIT"></a>
  <img src="https://img.shields.io/badge/Status-Beta-orange?style=flat-square" alt="Status Beta">
</p>

<p align="center">
  <a href="#installation-hacs">Installation</a> ·
  <a href="#ablauf">Ablauf</a> ·
  <a href="#popup-und-karte">Popup</a> ·
  <a href="#codes">Codes</a> ·
  <a href="#einstellungen">Einstellungen</a> ·
  <a href="CHANGELOG.md">Changelog</a>
</p>

---

## Funktionen

- **Automatisch scharf:** Sind alle Personen mit Handy weg (GPS und/oder UniFi-WLAN), schaltet die Anlage nach einer Karenzzeit scharf. Bei Ankunft entschärft sie sich selbst.
- **Türen und Fenster:** Kontaktsensoren werden automatisch erkannt, mit Rollen (Eingang, Sofort, Nur Meldung, Ignorieren) und einstellbaren Verzögerungen.
- **Entschärfen mit Code:** Authenticator-App (TOTP, mehrere Einträge je Person) oder feste PIN, mit Sperre nach Fehlversuchen.
- **Popup und Karte im Kiosk-Design:** runder Button mit Animation, Ziffernblock mit Punkten, fester Größe und automatischem Öffnen bei Vorwarnung und Alarm.
- **Konfig-Panel:** Sensoren, Codes mit QR-Einrichtung und Protokoll in der Seitenleiste.
- **Push-Meldungen** über [Enhanced Notify](https://github.com/dominikramachers/ha-enhanced-notify), Kategorie „Sicherheit“.
- **Sirene und Ansage:** beliebige `siren` und `media_player` als Ausgabe.

> **Status: Beta.** Scharfschalten, Vorwarnung, Alarm und Entschärfen (feste PIN und Authenticator) sind bei Anwesenheit getestet. Automatisches Scharfschalten bei Abwesenheit und das Entschärfen bei Ankunft sind noch nicht im Echtbetrieb geprüft.

> Komfort- und Warnlösung, keine zertifizierte Einbruchmeldeanlage. Fällt HA oder das Funknetz aus, schlägt sie nicht an.

## Voraussetzungen

- Home Assistant mit [HACS](https://hacs.xyz)
- Für die Anwesenheit: `person`-Entitäten mit Handy (Companion App/GPS) oder UniFi
- Für Push: [Enhanced Notify](https://github.com/dominikramachers/ha-enhanced-notify)

## Installation (HACS)

1. HACS > Integrationen > ⋮ > *Benutzerdefinierte Repositories* > `https://github.com/dominikramachers/ha-enhanced-sentinel`, Kategorie *Integration*.
2. **Enhanced Sentinel** installieren und Home Assistant neu starten.
3. Einstellungen > Geräte & Dienste > Integration hinzufügen > **Enhanced Sentinel**.
4. Browser hart neu laden (Strg+Umschalt+R). Die Oberfläche liefert die Integration selbst aus, es ist keine Dashboard-Ressource nötig.
5. Im Panel **Sentinel** unter *Codes* einen Authenticator oder die feste PIN einrichten. Ohne Code lässt sich die Anlage nicht scharf schalten.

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

## Popup und Karte

Das Modul `enhanced-sentinel.js` wird automatisch geladen. `window.enhancedSentinel.openKeypad()` öffnet das Popup von jedem Dashboard oder Kiosk aus. Die Karte `custom:enhanced-sentinel-card` zeigt Status und Knopf. Farben lassen sich über `--es-*` anpassen.

Das Popup hat eine feste Größe (480 × 540 px, auf kleinen Bildschirmen 94 % × 92 %) und passt zum Kiosk-Design:

- **Unscharf:** runder Amber-Button „Scharf schalten“ mit Schild-Symbol. Er startet die Ausgangsverzögerung.
- **Scharf:** runder roter Button „Entschärfen“. Erst nach dem Tippen erscheint die Code-Eingabe.
- **Vorwarnung und Alarm:** die Code-Eingabe öffnet sich von selbst, mit Countdown. Bei Alarm sind Titel und Rand rot.
- **Eingabe:** Ziffernblock mit Punkten statt Ziffern (4 bis 8 Stellen). Langes Drücken auf die Rücktaste leert das Feld.
- **Animation:** Der runde Button „atmet“, zwei Ringe wandern nach außen, beim Darüberfahren leuchtet er stärker, beim Tippen läuft eine Welle. Bei der Systemeinstellung „Bewegung reduzieren“ entfallen die Dauer-Animationen.

## Push-Meldungen

Die Meldungen laufen über Enhanced Notify in der Kategorie „Sicherheit“:

| Meldung | Empfänger (Standard) |
|---|---|
| Alarm, Vorwarnung, Code gesperrt | alle, hohe Priorität |
| Offen bei Abwesenheit | wie eingestellt |
| Sensor-Problem (15 min nicht erreichbar oder Tamper) | wie eingestellt |
| Scharf / Unscharf | niemand |

Die Texte sind kurz gehalten, zum Beispiel „Entschärft von Dominik (iPhone 15) per Authenticator“ oder „Scharf geschaltet · Automatisch, alle abwesend“. Im Protokoll des Panels stehen die ausführlichen Texte. Jede Meldung löst außerdem das Ereignis `enhanced_sentinel_event` aus.

## Codes

- **Authenticator (TOTP):** pro Person mit Handy beliebig viele Einträge (z. B. Google Authenticator, Microsoft Authenticator, Aegis). Jeder Eintrag hat ein eigenes Secret und wird erst aktiv, wenn ein gültiger Code bestätigt wurde. Jeder Code gilt nur einmal.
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

## Entwicklung und Releases

Pull Requests ändern keine Version. Änderungen stehen im `CHANGELOG.md` unter „Unreleased“. Ein Release startest du unter Actions > Release > Run workflow (auf `main`): Der Workflow trägt die Version über `tools/release.py` in `manifest.json` und `CHANGELOG.md` ein, legt den Commit auf `main` ab und erstellt Tag und Release mit ZIP. Die Adresse der Frontend-Datei enthält die Version, nach einem Update lädt der Browser also die neue Datei.

Sicherheitslücken bitte privat melden, siehe [SECURITY.md](SECURITY.md).

## Roadmap

- [x] Etappe 1: Grundgerüst, Config Flow, Optionen
- [x] Etappe 2: Zustandsautomat, Sensoren, Anwesenheit
- [x] Etappe 3: TOTP und feste PIN, Sperre, Websocket-API
- [x] Etappe 4: Push-Typen (Kategorie "Sicherheit")
- [x] Etappe 5: Frontend (Code-Popup, Karte, Konfig-Panel mit QR-Einrichtung, Kiosk-Anschluss)
- [ ] Etappe 6: Test bei Abwesenheit (Auto-Scharf, Entschärfen bei Ankunft)

## Lizenz

[MIT](LICENSE)
