# Invoice Pipeline

Python scaffold for a future-ready invoice pipeline.

The MVP will create classic PDF invoices first. The architecture keeps the
validated domain model as the source of truth so later XRechnung, ZUGFeRD, or
Factur-X exports can be added without rewriting UI or core workflows.

## Installation

Use Python 3.12 or newer.

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install -e .
```

## Tests

```bash
python -m pytest
```

The CLI smoke check is available with:

```bash
python -m app.cli --help
```

## Lokale PDF-Erzeugung

Die CLI kann eine Beispielrechnung rendern. Mit installierter LaTeX-Toolchain
(`latexmk` plus XeLaTeX) entsteht eine PDF; ohne TeX-Installation schreibt der
Befehl die gerenderte `.tex`-Datei und meldet den fehlgeschlagenen PDF-Schritt.

```bash
python -m app.cli render-sample
```

Fuer eine gespeicherte Rechnung:

```bash
python -m app.cli create-sample
python -m app.cli list-invoices
python -m app.cli render-invoice 1
```

Standardpfade:

- SQLite: `data/invoice_pipeline.sqlite3`
- Build-Artefakte: `build/`
- finalisierte Archive: `output/`

## MVP Goal

The first stable MVP should support:

- entering an invoice through PyQt,
- calculating line items, VAT, and totals with `Decimal`,
- assigning a transactional invoice number,
- rendering a PDF through Jinja2, LaTeX, and XeLaTeX,
- archiving the finalized JSON snapshot and PDF,
- persisting invoice data in SQLite,
- keeping UI, domain, storage, services, and rendering separated.

## Documentation

The detailed workpackage plan and architecture notes live in `docs/`.
Implementation should follow the workpackages in order, starting with
`docs/workpackages/WP00_project_scaffold.md`.

## Bekannte Grenzen

- PDF-Erzeugung benoetigt lokal eine funktionsfaehige LaTeX-Installation.
- Die E-Invoice-Schicht ist nur ein neutrales Mapping-Scaffold und validiert
  keine XRechnung-, ZUGFeRD-, Factur-X- oder EN16931-Konformitaet.
- Das PyQt-Frontend ist bewusst schlank und deckt noch keine komplette
  Stammdatenverwaltung ab.
- Es gibt keine Nutzer- oder Rechteverwaltung.
