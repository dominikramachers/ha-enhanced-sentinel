# Changelog

## Unreleased

- Neue Option "Personen mit Zugriff auf das Sentinel-Panel" (`panel_persons`): Das Panel "Sentinel" ist weiter nur für Admins, solange die Liste leer ist (Standard). Sind Personen gewählt, sperrt Home Assistant das Panel nicht mehr für Nicht-Admins, und die Verwaltungsbefehle (`overview`, `set_sensor`, `codes`, `totp_*`, `pin_*`) akzeptieren Admins und diese Personen. Alle anderen Nicht-Admins bekommen weiter "unauthorized". Wer das Panel in der Seitenleiste sieht, lässt sich zusätzlich z. B. über die Panel-Liste einer Warden-Gruppe steuern.

## 0.7.0

- Popup: Scharf schalten und Entschärfen sind jetzt ein runder, animierter Button (Schild-Symbol, Ø 148 px). Im Ruhezustand atmet der Kreis leicht und zwei Ringe wandern nach außen, beim Darüberfahren wird der Glow stärker, beim Tippen läuft eine Welle und das Symbol hüpft. Bei "Bewegung reduzieren" im System entfallen die Dauer-Animationen.
- Im Zustand scharf zeigt das Popup zuerst den roten Kreis "Entschärfen"; erst nach dem Tippen öffnet sich die Code-Eingabe. Bei Vorwarnung und Alarm erscheint die Code-Eingabe weiter sofort.
- Fehler beim Scharfschalten stehen jetzt unter dem Kreis (vorher blieben sie unsichtbar).
- Der Titel im Zustand scharf lautet "Alarmanlage scharf" (vorher "Alarmanlage entschärfen").

## 0.6.4

- Fix: Popup und Panel blieben nach einem Update im Browser-Cache hängen (der Cache-Parameter stand fest auf 0.6.0). Er folgt jetzt der Version aus `manifest.json`, neue Fassungen werden ab dem nächsten Release nach HA-Neustart und Neuladen der Seite geholt.

## 0.6.3

- Popup im Kiosk-Format: feste Größe S (480 × 540 px, wie Licht, Heizmodus und Hausthür im Kiosk), Radius 26, dunkler Scrim mit Blur, Kopf mit Titel und Untertitel, kleiner Schließen-Button, Inhalt mittig und scrollbar. Ziffernblock, Anzeige und Buttons sind kompakter und passen in die Fläche. Der Statuspunkt im Popup entfällt (die Karte behält ihn).
- Fix: Im Alarmzustand wurde der Statuspunkt im Popup zu einem breiten rosa Balken gedehnt (Klasse `t` kollidierte mit dem Textblock). Im Alarm sind jetzt Titel und Rand der Karte rot.
- Push-Texte: keine doppelten Klammern mehr. Beispiele: "Entschärft von Dominik (iPhone 15) per Authenticator", "Scharf geschaltet · Automatisch, alle abwesend".

## 0.6.2

- Fix: Die Einrichtung brach mit "Event filter ... is not a callback" ab (Push-Modul). Der Filter ist jetzt ein Callback. Dadurch starten auch Entität und Seitenleisten-Panel "Sentinel" wieder.

## 0.6.1

- Brand-Icon (`brand/icon.png`) für Home Assistant und HACS, die HACS-Prüfung läuft wieder vollständig.
- `SECURITY.md` mit Meldeweg für Sicherheitslücken und Hinweis zur Ablage der TOTP-Secrets.
- Dependabot für GitHub Actions.
- Release-Workflow: Tag, ZIP und Release-Notizen aus dem CHANGELOG werden per Knopfdruck erstellt (Actions, Release, Run workflow).
- Keine Änderungen am Verhalten der Integration.

## 0.6.0

- Konfig-Panel "Sentinel" in der Seitenleiste (nur Admins): Status und Anwesenheit, Sensoren mit Rolle und Eingangsverzögerung je Sensor (auch weitere `binary_sensor` hinzufügbar), Authenticator-Einträge je Person mit QR-Code (ohne externe Bibliothek), feste PIN (erzeugen, selbst setzen, deaktivieren), Protokoll.
- Neue Websocket-Befehle für Admins: `overview` und `set_sensor`.
- Kiosk-Anschluss: Die Alarm-Karte im Kiosk zeigt den Zustand der Anlage und öffnet beim Tippen das Code-Popup (`window.enhancedSentinel.openKeypad()`).

## 0.5.0

- Frontend-Modul `enhanced-sentinel.js`, wird von der Integration automatisch in Home Assistant geladen (keine Ressource nötig).
- Code-Popup im Kiosk-Design: Ziffernblock 4 bis 8 Stellen, Punkte statt Ziffern, Rücktaste mit langem Druck (alles löschen), Senden-Taste, Tastatureingabe, Countdown bei Vorwarnung, Hinweis bei Alarm. Es öffnet sich bei Vorwarnung und Alarm von selbst (einmal je Zustand).
- Aufruf aus jedem Dashboard oder Kiosk: `window.enhancedSentinel.openKeypad()`. Farben lassen sich über CSS-Variablen `--es-*` anpassen.
- Karte `custom:enhanced-sentinel-card` (Status, Scharf schalten / Entschärfen).
- Option "Nur für Admins anzeigen" blendet Popup und Karte für Nicht-Admins aus (Attribut `admin_only`).

## 0.4.0

- Push über Enhanced Notify, Kategorie "Sicherheit" (Typen: Alarm ausgelöst, Alarm-Vorwarnung, Code-Eingabe gesperrt, Offen bei Abwesenheit, Sensor-Problem, scharf, unscharf). Wer welchen Push bekommt, stellst du in Enhanced Notify je Typ ein.
- "Offen bei Abwesenheit": neue Option (Standard 10 min, 0 = sofort).
- Sensor-Probleme: Sensor 15 Minuten nicht erreichbar oder Manipulationskontakt (Tamper). Batteriemeldungen kommen bewusst nur über Zabbix.
- Meldungen ohne Tag, damit jeder Alarm neu erscheint.

## 0.3.0

- Codes: TOTP nach RFC 6238 (6 Stellen, 30 s), mehrere Authenticator-Einträge je Person. Neue Einträge gelten erst nach Bestätigung. Jeder Code ist nur einmal verwendbar.
- Feste PIN (4 bis 8 Ziffern), standardmäßig aus, nur als PBKDF2-Hash gespeichert.
- Sperre nach 5 Fehlversuchen für 5 min.
- Entschärfen von Hand nur mit Code; Ankunft entschärft ohne Code, nicht in triggered.
- Scharfschalten erst, wenn ein Code existiert.
- Websocket-API für Popup und Konfig-Panel.

## 0.2.0

- Zustandsautomat, `alarm_control_panel`-Entität, automatische Sensorerkennung mit Rollen, Anwesenheit über GPS und/oder UniFi, Ausgabe bei Alarm, Ereignis `enhanced_sentinel_event`.

## 0.1.0

- Grundgerüst: HACS-Struktur, Manifest, Config Flow und Optionen.
