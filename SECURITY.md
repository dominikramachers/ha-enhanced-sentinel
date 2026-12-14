# Sicherheitsrichtlinie

Enhanced Sentinel ist eine Komfort- und Warnlösung für Home Assistant, keine zertifizierte Einbruchmeldeanlage.

## Sicherheitslücken melden

Bitte melde Sicherheitslücken **nicht** als öffentliches Issue, sondern privat über GitHub:

**Security → Report a vulnerability** (Private Vulnerability Reporting) in diesem Repository.

Enthalten sein sollten: betroffene Version, Beschreibung, Schritte zur Reproduktion und mögliche Auswirkungen. Ich antworte so schnell wie möglich.

## Unterstützte Versionen

Gepflegt wird jeweils die neueste Version.

## Hinweise zum Betrieb

- TOTP-Secrets liegen im Klartext im Home-Assistant-Speicher (`.storage`), wie bei jeder TOTP-Lösung. Schütze Backups und Zugriff auf `.storage`.
- Die feste PIN wird nur als Hash gespeichert.
- Wer die Anlage entschärfen darf, regelst du zusätzlich über die Benutzerrechte in Home Assistant.
