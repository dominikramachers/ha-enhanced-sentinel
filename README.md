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
  <a href="#türen-und-fenster-verlauf-und-daten-für-dashboards">Dashboards</a> ·
  <a href="#einstellungen">Einstellungen</a> ·
  <a href="CHANGELOG.md">Changelog</a>
</p>

---

## Funktionen

- **Automatisch scharf:** Sind alle Personen mit Handy weg (GPS und/oder UniFi-WLAN), schaltet die Anlage nach einer Karenzzeit scharf. Bei Ankunft entschärft sie sich selbst.
- **Türen und Fenster:** Kontaktsensoren werden automatisch erkannt, mit Rollen (Eingang, Sofort, Nur Meldung, Ignorieren) und einstellbaren Verzögerungen.
- **Verlauf:** Jedes Öffnen und Schließen wird mit Raum festgehalten und im Panel als Zeitleiste dargestellt. Die Daten stehen auch für eigene Dashboards, Karten und den Kiosk bereit.
- **Entschärfen mit Code:** Authenticator-App (TOTP, mehrere Einträge je Person) oder feste PIN, mit Sperre nach Fehlversuchen.
- **Popup und Karte im Kiosk-Design:** runder Button mit Animation, Ziffernblock mit Punkten, fester Größe und automatischem Öffnen bei Vorwarnung und Alarm.
- **Konfig-Panel:** Sensoren, Codes mit QR-Einrichtung, Türen-&-Fenster-Zeitleiste und Protokoll in der Seitenleiste.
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
- **Türen & Fenster:** Zeitleiste mit einem Balken je Sensor (wann war er offen), dazu Art, Raum und aktueller Zustand. Zeitraum wählbar: 6 Stunden, 24 Stunden, 7 oder 30 Tage.
- **Codes:** Authenticator-Einträge je Person mit QR-Code (bestätigen mit einem Code aus der App), feste PIN erzeugen, selbst setzen oder deaktivieren.
- **Protokoll:** die letzten 100 Ereignisse, darunter jedes Öffnen und Schließen, z. B. „Sensor Wohnungstür (Flur) wurde geöffnet“.

Zeiten, Tracker, Ausgabegeräte und „Nur für Admins anzeigen“ stellst du unter Einstellungen > Geräte & Dienste > Enhanced Sentinel > Konfigurieren ein.

## Popup und Karte

Das Modul `enhanced-sentinel.js` wird automatisch geladen. `window.enhancedSentinel.openKeypad()` öffnet das Popup von jedem Dashboard oder Kiosk aus. Die Karte `custom:enhanced-sentinel-card` zeigt Status und Knopf. Farben lassen sich über `--es-*` anpassen.

Das Popup hat eine feste Größe (480 × 540 px, auf kleinen Bildschirmen 94 % × 92 %) und passt zum Kiosk-Design:

- **Unscharf:** runder Amber-Button „Scharf schalten“ mit Schild-Symbol. Er startet die Ausgangsverzögerung.
- **Scharf:** runder roter Button „Entschärfen“. Erst nach dem Tippen erscheint die Code-Eingabe.
- **Vorwarnung und Alarm:** die Code-Eingabe öffnet sich von selbst, mit Countdown. Bei Alarm sind Titel und Rand rot.
- **Eingabe:** Ziffernblock mit Punkten statt Ziffern (4 bis 8 Stellen). Langes Drücken auf die Rücktaste leert das Feld.
- **Animation:** Der runde Button „atmet“, zwei Ringe wandern nach außen, beim Darüberfahren leuchtet er stärker, beim Tippen läuft eine Welle. Bei der Systemeinstellung „Bewegung reduzieren“ entfallen die Dauer-Animationen.

## Türen und Fenster: Verlauf und Daten für Dashboards

Sentinel erkennt für jeden überwachten Sensor die **Art** (`window`, `door`, `garage_door`, `opening`) und den **Raum** (aus der Zuordnung des Geräts oder der Entität in Home Assistant). Als Name dient der Gerätename („Sensor Wohnungstür“), nicht „Gerät Entität“. Sensoren mit der Rolle *Ignorieren* tauchen nicht auf.

Diese Daten kannst du an vier Stellen abgreifen. Für Fenster-Bilder im Kiosk oder auf „mein-zuhause“ eignet sich das Attribut am besten.

### 1. Attribut `openings` an der Alarm-Entität

`alarm_control_panel.enhanced_sentinel` trägt zwei Attribute:

| Attribut | Inhalt |
|---|---|
| `open_count` | Anzahl der gerade offenen überwachten Türen/Fenster |
| `openings` | Liste mit einem Eintrag je Sensor |

Jeder Eintrag in `openings`:

| Feld | Bedeutung |
|---|---|
| `entity_id` | der Kontaktsensor, z. B. `binary_sensor.fenster_schlafzimmer_contact` |
| `name` | Gerätename |
| `kind` | `window`, `door`, `garage_door` oder `opening` |
| `area` | Raum oder `null` |
| `open` | `true`, wenn offen |
| `available` | `false`, wenn der Sensor `unavailable` ist |
| `since` | Zeitpunkt der letzten Änderung (ISO) |
| `role` | `entry`, `instant` oder `notify` |

Die Liste ist nach Raum und Name sortiert. Das Attribut wird bei jedem Öffnen und Schließen aktualisiert. Karten, die auf die Entität schauen, ziehen also von selbst nach.

Beispiele (Vorlagen, in Karten oder Template-Sensoren verwendbar):

```jinja
{# Anzahl offener Fenster #}
{{ state_attr('alarm_control_panel.enhanced_sentinel', 'openings')
   | selectattr('kind', 'eq', 'window') | selectattr('open') | list | count }}

{# Offene Fenster eines Raums #}
{{ state_attr('alarm_control_panel.enhanced_sentinel', 'openings')
   | selectattr('area', 'eq', 'Schlafzimmer') | selectattr('kind', 'eq', 'window')
   | selectattr('open') | list | count > 0 }}
```

Markdown-Karte mit allen offenen Türen und Fenstern:

```yaml
type: markdown
content: >-
  {% set o = state_attr('alarm_control_panel.enhanced_sentinel', 'openings') or [] %}
  {% set offen = o | selectattr('open') | list %}
  {% if offen %}
  **Noch offen:**
  {% for x in offen %}
  - {{ x.name }}{% if x.area %} ({{ x.area }}){% endif %}, seit {{ as_timestamp(x.since) | timestamp_custom('%H:%M') }}
  {% endfor %}
  {% else %}
  Alles geschlossen.
  {% endif %}
```

Template-Binary-Sensor, z. B. als Quelle für ein Fenster-Bild (je Fenster einer):

```yaml
template:
  - binary_sensor:
      - name: "Fenster Schlafzimmer offen"
        device_class: window
        state: >-
          {{ state_attr('alarm_control_panel.enhanced_sentinel', 'openings')
             | selectattr('area', 'eq', 'Schlafzimmer') | selectattr('kind', 'eq', 'window')
             | selectattr('open') | list | count > 0 }}
```

### 2. Websocket-Befehle (für eigene Karten und Skripte)

Beide Befehle darf jeder angemeldete Nutzer aufrufen, nicht nur Admins.

```js
// aktueller Stand aller Türen/Fenster
const r = await hass.callWS({ type: "enhanced_sentinel/openings" });
// r.openings = [{ entity_id, name, kind, area, open, available, since, role }, ...]

// Verlauf der letzten Stunden (1 bis 720), optional für einen Sensor
const h = await hass.callWS({
  type: "enhanced_sentinel/history",
  hours: 24,
  entity_id: "binary_sensor.fenster_schlafzimmer_contact", // optional
});
// h.history  = [{ t: "2026-12-15T20:11:03+01:00", e: "binary_sensor...", s: "open" | "closed" }, ...]  (älteste zuerst)
// h.openings = wie oben, damit Name, Raum und Art gleich dabei sind
```

Der Verlauf umfasst die letzten 1500 Ereignisse und bleibt über Neustarts erhalten. Er füllt sich ab der Version, die diese Funktion enthält.

Balken berechnest du aus der Ereignisliste: Ein `open` startet einen Balken, das nächste `closed` desselben Sensors beendet ihn. Ist ein Sensor am Ende noch offen, läuft der Balken bis jetzt. Als Vorlage dient der Code der Zeitleiste in `frontend/enhanced-sentinel-panel.js`.

### 3. Ereignis `enhanced_sentinel_event`

Jeder Protokolleintrag wird auch als Ereignis ausgelöst. Für Türen und Fenster gibt es zwei Typen:

| `type` | Text (Beispiel) | Zusatzfelder |
|---|---|---|
| `sensor_open` | „Sensor Wohnungstür (Flur) wurde geöffnet“ | `entity_id`, `kind`, `area`, `away`, `alarm_state` |
| `sensor_close` | „Sensor Wohnungstür (Flur) wurde geschlossen“ | `entity_id`, `kind`, `area`, `alarm_state` |

`away` ist `true`, wenn beim Öffnen alle abwesend waren. Beispiel für eine eigene Automation:

```yaml
trigger:
  - platform: event
    event_type: enhanced_sentinel_event
    event_data:
      type: sensor_open
condition:
  - condition: template
    value_template: "{{ trigger.event.data.kind == 'window' and trigger.event.data.away }}"
action:
  - service: persistent_notification.create
    data:
      message: "{{ trigger.event.data.text }}"
```

### 4. Protokoll im Panel

Das Panel zeigt dieselben Einträge als Liste (die letzten 100) und als Zeitleiste (aus dem Verlauf). Beides ist nur für Admins sichtbar. Für andere Nutzer gibt es die Wege 1 bis 3.

## Push-Meldungen

Die Meldungen laufen über Enhanced Notify in der Kategorie „Sicherheit“:

| Meldung | Empfänger (Standard) |
|---|---|
| Alarm, Vorwarnung, Code gesperrt | alle, hohe Priorität |
| Offen bei Abwesenheit | wie eingestellt |
| Sensor-Problem (15 min nicht erreichbar oder Tamper) | wie eingestellt |
| Scharf / Unscharf | niemand |

Die Texte sind kurz gehalten, zum Beispiel „Entschärft von Dominik (iPhone 15) per Authenticator“ oder „Scharf geschaltet · Automatisch, alle abwesend“. Im Protokoll des Panels stehen die ausführlichen Texte. Jede Meldung löst außerdem das Ereignis `enhanced_sentinel_event` aus.

### Offen bei Abwesenheit

Nach der eingestellten Zeit (Standard 10 min) kommt **eine gesammelte Meldung**, nur bei Abwesenheit. Titel und Text richten sich nach Art und Anzahl:

| Lage | Titel | Text |
|---|---|---|
| 1 Fenster | Fenster noch geöffnet | Fenster im Schlafzimmer ist noch geöffnet. |
| 1 Tür | Tür noch geöffnet | Tür im Flur ist noch geöffnet. |
| ab 2 Fenster | Einige Fenster sind noch geöffnet | Schlafzimmer, Bad und Küche. |
| ab 2 Türen | Einige Türen sind noch geöffnet | Flur und Balkon. |
| Fenster und Türen | Einige Fenster & Türen sind noch geöffnet | Schlafzimmer (Fenster), Flur (Tür). |

Geht später noch etwas auf, kommt eine neue Meldung mit allem, was gerade offen ist. Beim Schließen kommt keine Meldung, dokumentiert ist es im Protokoll. Hat ein Sensor keinen Raum, steht der Gerätename im Text.

## Codes

- **Authenticator (TOTP):** pro Person mit Handy beliebig viele Einträge (z. B. Google Authenticator, Microsoft Authenticator, Aegis). Jeder Eintrag hat ein eigenes Secret und wird erst aktiv, wenn ein gültiger Code bestätigt wurde. Jeder Code gilt nur einmal.
- **Feste PIN (optional, standardmäßig aus):** 4 bis 8 Ziffern, selbst gewählt oder erzeugt (nur einmal sichtbar), nur als Hash gespeichert.
- **Sperre:** nach 5 falschen Codes ist die Eingabe 5 Minuten gesperrt.
- **Scharfschalten** ist erst möglich, wenn mindestens ein Authenticator-Eintrag oder die feste PIN existiert, sonst wäre man nach einem Alarm ausgesperrt.
- Das TOTP-Secret liegt im Klartext in `.storage` (bei TOTP nicht anders möglich). Wer das Entschärfen darf, regelt die Rechteverwaltung.

Entschärfen: Entität `alarm_control_panel.enhanced_sentinel` (Ziffernblock in der HA-Karte), Dienst `enhanced_sentinel.disarm` mit `code`, oder Websocket `enhanced_sentinel/disarm`.

## Websocket-API im Überblick

| Befehl | Zugriff | Zweck |
|---|---|---|
| `enhanced_sentinel/arm`, `disarm` | angemeldete Nutzer (Entschärfen nur mit Code) | Scharf schalten, Entschärfen |
| `enhanced_sentinel/openings` | angemeldete Nutzer | Stand der Türen und Fenster |
| `enhanced_sentinel/history` | angemeldete Nutzer | Öffnen/Schließen-Verlauf |
| `overview`, `set_sensor`, `codes`, `totp_create`, `totp_confirm`, `totp_delete`, `pin_set`, `pin_disable` | nur Admins | Verwaltung im Panel |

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
- [x] Verlauf und Daten für Türen/Fenster (Zeitleiste, Attribut, Websocket)
- [ ] Fenster-Bilder im Kiosk und auf „mein-zuhause“ (separat)
- [ ] Etappe 6: Test bei Abwesenheit (Auto-Scharf, Entschärfen bei Ankunft)

## Lizenz

[MIT](LICENSE)
