# WP11 – Tests, Quality, and Hardening

## Ziel

Stabilisiere das Projekt und verhindere Regressionsfehler.

## Aufgaben für Codex

1. Ergänze pytest-Tests für:
   - Geldberechnung
   - MwSt.-Aufschlüsselung
   - Pydantic-Validierung
   - Rechnungsnummern
   - SQLite Repository
   - LaTeX-Escaping
   - Jinja2-Rendering
   - Service-Finalisierung mit gemocktem Compiler
2. Ergänze optional:
   - `ruff`
   - `mypy`
   - `pre-commit`
3. Schreibe eine `CONTRIBUTING.md` mit Entwicklungsbefehlen.
4. Ergänze eine Beispielrechnung als Testfixture.
5. Dokumentiere bekannte Grenzen.

## Vorgeschlagene Dateien

```text
tests/conftest.py
tests/fixtures/sample_invoice.json
CONTRIBUTING.md
```

## Akzeptanzkriterien

- `pytest` läuft grün.
- Tests benötigen keine echte TeX-Installation.
- Integrationstest mit TeX ist optional/skippable.
- Kritische Geschäftslogik ist unabhängig von UI testbar.
- README erklärt, wie man lokal eine PDF-Rechnung erzeugt.

## Qualitätsregeln

- Keine floats für Geld.
- Keine Geschäftslogik in PyQt-Klassen.
- Keine SQL-Strings quer über das Projekt verteilen.
- Keine Nutzereingaben ungeescaped in LaTeX schreiben.
- Keine finalisierten Rechnungen still überschreiben.
