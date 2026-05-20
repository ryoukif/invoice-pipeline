# WP06 – Invoice Service Workflow

## Ziel

Verbinde Domain, Storage, Rendering und Compiler zu einem sauberen Workflow.

## Aufgaben für Codex

1. Erstelle `app/services/invoice_service.py`.
2. Erstelle `app/services/render_service.py`.
3. Implementiere Workflows:
   - Entwurf erstellen
   - Entwurf speichern
   - Entwurf laden
   - Rechnung finalisieren
   - PDF neu rendern aus Snapshot
4. Finalisierung muss:
   - Rechnung validieren
   - Nummer vergeben
   - Snapshot erzeugen
   - `.tex` rendern
   - PDF kompilieren
   - PDF in Output-Verzeichnis kopieren
   - DB-Eintrag final speichern
5. Fehlerfall:
   - keine halb-finalisierte Rechnung
   - klare Fehlermeldung
   - Build-Dateien zur Diagnose erhalten

## Vorgeschlagene Dateien

```text
app/services/invoice_service.py
app/services/render_service.py
app/services/archive_service.py
tests/test_invoice_service.py
```

## Akzeptanzkriterien

- Finalisierung erzeugt Snapshot und PDF-Pfad.
- Rechnungsnummer wird erst bei Finalisierung gesetzt.
- Entwürfe bleiben bearbeitbar.
- Finalisierte Rechnungen werden nicht direkt bearbeitet.
- Tests können Renderer/Compiler mocken.
- Service enthält keine PyQt-Imports.

## Architekturhinweis

Die Services sind der zentrale Ort für Anwendungslogik. UI und CLI sollen beide dieselben Services verwenden.
