# Invoice Pipeline – Codex Workpackage Pack

Ziel: Eine zukunftssichere Pipeline für Kundenrechnungen mit **PyQt + SQLite + Pydantic + Jinja2 + XeLaTeX**.

Die Anwendung soll zuerst zuverlässig **klassische PDF-Rechnungen** erzeugen. Die Architektur muss aber so vorbereitet werden, dass später **ZUGFeRD/Factur-X/XRechnung** ergänzt werden kann, ohne die Kernlogik neu zu schreiben.

## Zielarchitektur

```text
PyQt UI
  ↓
Application Services
  ↓
Pydantic Domain Models
  ↓
SQLite Repository
  ↓
Invoice Snapshot / JSON Export
  ↓
Jinja2-LaTeX Renderer
  ↓
XeLaTeX / latexmk Compiler
  ↓
PDF Output + Archive
  ↓
future: EN16931 XML + ZUGFeRD/Factur-X
```

## Grundprinzipien

1. **Das Datenmodell ist die Wahrheit.**  
   PDF, XML und spätere Exporte werden aus denselben validierten Pydantic-Modellen erzeugt.

2. **Die UI enthält keine Geschäftslogik.**  
   PyQt sammelt Eingaben und ruft Services auf.

3. **Finalisierte Rechnungen sind unveränderliche Snapshots.**  
   Nach Finalisierung werden PDF, JSON-Snapshot und später XML archiviert.

4. **Rechnungsnummern werden transaktional vergeben.**  
   Keine Nummer darf doppelt entstehen. Keine Nummer darf heimlich wiederverwendet werden.

5. **Rendering ist austauschbar.**  
   Heute: LaTeX/PDF. Später: XML, ZUGFeRD, HTML-Vorschau.

6. **Codex arbeitet in kleinen, prüfbaren Slices.**  
   Jeder Workpackage hat klare Dateien, Tests und Akzeptanzkriterien.

## Vorgeschlagene Projektstruktur

```text
invoice_pipeline/
  pyproject.toml
  README.md
  app/
    __init__.py
    main.py
    cli.py
    config.py

    domain/
      __init__.py
      models.py
      money.py
      invoice_calculation.py
      invoice_numbering.py

    services/
      __init__.py
      invoice_service.py
      render_service.py
      archive_service.py

    storage/
      __init__.py
      db.py
      migrations.py
      repositories.py
      schema.sql

    rendering/
      __init__.py
      jinja_env.py
      latex_escape.py
      latex_renderer.py
      tex_compiler.py

    ui/
      __init__.py
      main_window.py
      invoice_form.py
      customer_widgets.py
      item_table_model.py

    templates/
      invoice.tex.j2

    assets/
      logo.pdf

  tests/
    test_money.py
    test_invoice_calculation.py
    test_invoice_numbering.py
    test_latex_escape.py
    test_latex_renderer.py
    test_repository.py

  data/
    .gitkeep

  output/
    .gitkeep

  build/
    .gitkeep
```

## Empfohlene Umsetzung

Arbeite die Workpackages in dieser Reihenfolge ab:

1. `WP00_project_scaffold.md`
2. `WP01_domain_models.md`
3. `WP02_sqlite_storage.md`
4. `WP03_invoice_numbering.md`
5. `WP04_jinja_latex_renderer.md`
6. `WP05_tex_compiler.md`
7. `WP06_invoice_service.md`
8. `WP07_pyqt_ui.md`
9. `WP08_cli_batch_rendering.md`
10. `WP09_archive_and_audit.md`
11. `WP10_future_einvoice_extension.md`
12. `WP11_tests_quality.md`

## Definition of Done

Das Projekt gilt als erster stabiler MVP, wenn:

- eine Rechnung über PyQt angelegt werden kann,
- Positionen mit Menge, Einzelpreis, MwSt. berechnet werden,
- eine fortlaufende Rechnungsnummer vergeben wird,
- ein PDF über XeLaTeX erzeugt wird,
- die Rechnung als finalisierter JSON-Snapshot archiviert wird,
- SQLite die Rechnung dauerhaft speichert,
- zentrale Logik mit Tests abgedeckt ist,
- Rendering und spätere E-Rechnung technisch klar getrennt sind.
