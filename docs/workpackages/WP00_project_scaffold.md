# WP00 – Project Scaffold

## Ziel

Lege das Grundgerüst des Projekts an.

## Aufgaben für Codex

1. Erstelle eine Python-Projektstruktur gemäß `README.md`.
2. Erstelle `pyproject.toml`.
3. Richte Abhängigkeiten ein:
   - `pydantic`
   - `jinja2`
   - `PyQt6`
   - `pytest`
4. Erstelle leere Paketdateien `__init__.py`.
5. Lege Platzhalterordner an:
   - `data/`
   - `output/`
   - `build/`
6. Ergänze eine minimale `README.md` im Projekt selbst mit:
   - Installation
   - Testaufruf
   - MVP-Ziel

## Vorgeschlagene Dateien

```text
pyproject.toml
app/__init__.py
app/main.py
app/cli.py
app/config.py
tests/test_smoke.py
```

## Akzeptanzkriterien

- `python -m pytest` läuft grün.
- `python -m app.cli --help` oder ein einfacher Smoke-Call funktioniert.
- Projekt kann importiert werden.
- Keine UI startet automatisch beim Import.

## Hinweise

Noch keine Rechnungslogik implementieren. Dieses WP ist nur das Fundament.
