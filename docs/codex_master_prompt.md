# Codex Master Prompt

Verwende diesen Prompt als Startanweisung für Codex.

```text
Du arbeitest in einem Python-Projekt für eine zukunftssichere Kundenrechnungs-Pipeline.

Zielstack:
- Python 3.12+
- PyQt6
- SQLite
- Pydantic v2
- Jinja2
- XeLaTeX / latexmk
- pytest

Architekturprinzipien:
- UI enthält keine Geschäftslogik.
- Domain-Modelle enthalten keine UI- oder DB-Abhängigkeiten.
- Rechnungsberechnung nutzt Decimal, niemals float.
- Rendering ist von Speicherung und UI getrennt.
- Finalisierte Rechnungen sind unveränderliche Snapshots.
- Die Architektur muss spätere E-Rechnungen wie XRechnung/ZUGFeRD ermöglichen.
- Jeder Slice muss Tests oder zumindest klare Smoke-Checks enthalten.

Arbeite immer nur am aktuellen Workpackage.
Verändere keine anderen Bereiche unnötig.
Erkläre am Ende:
1. welche Dateien geändert wurden,
2. wie man die Änderung testet,
3. welche Architekturannahmen gelten,
4. welche offenen Punkte bleiben.
```
