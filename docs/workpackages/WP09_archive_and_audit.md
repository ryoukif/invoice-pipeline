# WP09 – Archive and Audit

## Ziel

Finalisierte Rechnungen nachvollziehbar und stabil archivieren.

## Aufgaben für Codex

1. Erstelle `app/services/archive_service.py`.
2. Definiere Archivstruktur:

```text
output/
  2026/
    2026-0001_muster_gmbh/
      invoice.pdf
      invoice.json
      invoice.tex
      compile.log
```

3. Speichere bei Finalisierung:
   - PDF
   - JSON-Snapshot
   - gerenderte `.tex`
   - optional Compilerlog
4. Erstelle eine kleine Manifestdatei:

```json
{
  "invoice_number": "2026-0001",
  "created_at": "...",
  "schema_version": "1.0",
  "files": {
    "pdf": "invoice.pdf",
    "snapshot": "invoice.json",
    "tex": "invoice.tex"
  }
}
```

5. Verhindere versehentliches Überschreiben finaler Archive.

## Vorgeschlagene Dateien

```text
app/services/archive_service.py
tests/test_archive_service.py
```

## Akzeptanzkriterien

- Finales Archiv wird erzeugt.
- Bestehendes Archiv wird nicht still überschrieben.
- Snapshot ist lesbares JSON.
- Pfade werden in SQLite gespeichert.
- Tests verwenden temporäre Verzeichnisse.

## Zukunftshinweis

Später können ergänzt werden:

```text
invoice.xml
zugferd.pdf
xrechnung.xml
```
