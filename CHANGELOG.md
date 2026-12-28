# Changelog

## Unreleased

- Fix: War beim Scharfschalten schon ein Fenster oder eine Tür offen, startet keine Vorwarnung und kein Alarm mehr. Der Sensor wird bis zum Schließen übergangen und danach wieder normal überwacht; alle anderen Sensoren sind sofort scharf. Die Überbrückung übersteht Neustarts und kurze Ausfälle des Sensors.
- Push bei Abwesenheit: Ist beim Scharfschalten etwas offen, kommt nur eine Meldung ("Fenster noch geöffnet" / "Fenster in der Küche ist noch geöffnet. Die Anlage ist trotzdem scharf.") statt "Alarmanlage scharf".
- Vorwarnung und Alarm nennen Art und Raum, zum Beispiel "Fenster in der Küche wurde geöffnet".
- Art je Sensor: Im Panel unter "Sensoren" lässt sich für jeden Sensor die Art festlegen (Automatisch, Fenster, Tür, Garagentor, Öffnung). Zigbee2MQTT meldet jeden Kontaktsensor als Tür; mit der Einstellung muss die Geräteklasse nicht mehr in Home Assistant geändert werden. Die Art gilt für Push-Texte, Protokoll, Zeitleiste, `openings` und das Ereignis `enhanced_sentinel_event`. "Automatisch" nimmt wie bisher die Geräteklasse. Websocket `set_sensor` kennt dazu das optionale Feld `kind`; ohne Feld bleibt die Einstellung erhalten.
- Anzeigenamen abgesichert: Heißt eine Entität nur wie die Geräteart ("Tür", "Fenster", "Contact" usw.) oder wiederholt sie den Gerätenamen, zeigt Sentinel den Gerätenamen, auch wenn der Name in Home Assistant eingetragen wurde. Doppelungen wie "Sensor Fenster Fenster" entstehen nicht mehr. Ein echter eigener Name (z. B. "Batterie") bleibt erhalten, damit mehrere Entitäten eines Geräts in der Kandidatenliste unterscheidbar sind.
- Fix: Rolle und Verzögerung eines Sensors werden sofort gespeichert (vorher erst beim Beenden von Home Assistant).

## 0.7.3

- Doppelereignisse: Öffnet sich ein Sensor innerhalb von 2 Sekunden nach dem Schließen erneut (Prellen der Zigbee-Kontakte), z. B. auf, zu, auf, zu, steht im Protokoll und in der Zeitleiste nur ein Öffnen und ein Schließen. Der Alarm und das Ereignis `enhanced_sentinel_event` bleiben unberührt.
- Push "Scharfschalten blockiert" (neuer Typ `alarm_scharf_blockiert`): Es kommt, wenn das Scharfschalten nicht möglich ist, z. B. wenn noch kein Code eingerichtet ist. Beim automatischen Scharfschalten (alle abwesend) heißt es "Alle sind weg, die Anlage wurde aber nicht scharf geschaltet. ...". Das Ereignis `arm_blocked` trägt jetzt `reason` und `why`.

## 0.7.2

- Panel: In der Karte "Türen & Fenster" steht kein Status (zu/auf) mehr; sie zeigt Name, Art, Raum und den Balken.
- Panel: In der Liste "Sensoren" stehen unter dem Namen jetzt Art und Raum, zum Beispiel "Tür · Flur". Der Status bleibt.

## 0.7.1

- Push "Offen bei Abwesenheit": eine gesammelte Meldung statt einer je Sensor. Der Titel nennt die Art, zum Beispiel "Fenster noch geöffnet" oder "Einige Fenster & Türen sind noch geöffnet" (ab zwei offenen Sensoren). Der Text nennt die Räume: "Fenster im Schlafzimmer ist noch geöffnet." oder "Schlafzimmer, Bad und Küche.". Geht später noch etwas auf, kommt eine neue Gesamtmeldung; beim Schließen gibt es keine Meldung.
- Protokoll: Jedes Öffnen und Schließen eines überwachten Sensors steht mit Raum im Protokoll, zum Beispiel "Sensor Wohnungstür (Flur) wurde geöffnet" und "... wurde geschlossen". Neues Ereignis `sensor_close`; `sensor_open` und `sensor_close` tragen jetzt `kind` und `area`.
- Verlauf: Öffnen und Schließen werden gesondert gespeichert (die letzten 1500 Ereignisse, übersteht Neustarts).
- Panel: neue Karte "Türen & Fenster" mit dem aktuellen Zustand und einer Zeitleiste je Sensor (6 Stunden bis 30 Tage).
- Daten für Dashboards und Kiosk: Das Attribut `openings` der Entität `alarm_control_panel.enhanced_sentinel` listet alle überwachten Türen und Fenster mit `entity_id`, `name`, `kind` (window, door, garage_door, opening), `area`, `open`, `available`, `since` und `role`; dazu `open_count`. Die Websocket-Befehle `enhanced_sentinel/openings` und `enhanced_sentinel/history` (Stunden, optional `entity_id`) liefern dasselbe und den Verlauf für jeden angemeldeten Nutzer.
- Fix: Sensornamen ohne Doppelung. Statt "Sensor Wohnungstür Tür" (Gerät + Entität) zeigen Panel, Push-Meldungen, Protokoll und Alarm-Ansage den Namen des Geräts ("Sensor Wohnungstür"). Hat die Entität einen eigenen, vom Nutzer vergebenen Namen oder kein Gerät, bleibt der bisherige Name.
- Panel: Der Dropdown-Pfeil sitzt jetzt 16 px vom rechten Rand (eigener Pfeil statt Browser-Standard), rechts ist Innenabstand, damit der Text nicht darunterläuft.

## 0.7.0

- Popup: Scharf schalten und Entschärfen sind jetzt ein runder, animierter Button (Schild-Symbol, Ø 148 px). Im Ruhezustand atmet der Kreis leicht und zwei Ringe wandern nach außen, beim Darüberfahren wird der Glow stärker, beim Tippen läuft eine Welle und das Symbol hüpft. Bei "Bewegung reduzieren" im System entfallen die Dauer-Animationen.
- Im Zustand scharf zeigt das Popup zuerst den roten Kreis "Entschärfen"; erst nach dem Tippen öffnet sich die Code-Eingabe. Bei Vorwarnung und Alarm erscheint die Code-Eingabe weiter sofort.
- Fehler beim Scharfschalten stehen jetzt unter dem Kreis (vorher blieben sie unsichtbar).
- Der Titel im Zustand scharf lautet "Alarmanlage scharf" (vorher "Alarmanlage entschärfen").

## 0.6.4

- Fix: Popup und Panel blieben nach einem Update im Browser-Cache hängen (der Cache-Parameter stand fest auf 0.6.0). Er folgt jetzt der Version aus `manifest.json`, neue Fassungen werden ab dem nächsten Release nach HA-Neustart und Neuladen der Seite geholt.

## 0.6.3

- Popup im Kiosk-Format: feste Größe S (480 × 540 px, wie Licht, Heizmodus und Haustür im Kiosk), Radius 26, dunkler Scrim mit Blur, Kopf mit Titel und Untertitel, kleiner Schließen-Button, Inhalt mittig und scrollbar. Ziffernblock, Anzeige und Buttons sind kompakter und passen in die Fläche. Der Statuspunkt im Popup entfällt (die Karte behält ihn).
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
