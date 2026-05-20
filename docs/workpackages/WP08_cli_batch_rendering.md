# WP08 – CLI and Batch Rendering

## Ziel

Ergänze eine kleine CLI, damit die Pipeline unabhängig von der PyQt-Oberfläche nutzbar ist.

## Warum?

Eine CLI ist nützlich für:

- Tests
- Stapelverarbeitung
- Debugging
- Codex-Entwicklung
- spätere Automatisierung

## Aufgaben für Codex

1. Erstelle oder erweitere `app/cli.py`.
2. Implementiere Befehle:
   - `init-db`
   - `create-sample`
   - `render-sample`
   - `render-invoice <id>`
   - `list-invoices`
3. Nutze dieselben Services wie die UI.
4. Keine doppelte Logik zwischen CLI und UI.

## Vorgeschlagene Dateien

```text
app/cli.py
tests/test_cli.py
```

## Akzeptanzkriterien

- `python -m app.cli init-db` erzeugt DB.
- `python -m app.cli create-sample` erzeugt Beispielrechnung.
- `python -m app.cli render-sample` erzeugt PDF oder zumindest `.tex`, wenn LaTeX nicht vorhanden ist.
- CLI gibt sinnvolle Fehlermeldungen.
- Tests können ohne echte TeX-Installation laufen.

## Architekturhinweis

Die CLI ist nicht der Kern. Sie ist nur ein dünner Adapter über den Services.
