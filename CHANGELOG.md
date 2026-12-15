# Changelog

## Unreleased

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
