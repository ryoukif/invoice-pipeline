# Invoice Pipeline

Local Python application for creating, rendering, storing, and archiving
customer invoices.

The current implementation creates classic PDF invoices from a validated
Pydantic domain model. The same domain model also feeds a neutral e-invoice
mapping scaffold, but the project does not yet generate or validate compliant
XRechnung, ZUGFeRD, Factur-X, or EN16931 output.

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

## Implemented Scope

The current application supports:

- entering an invoice through PyQt6,
- calculating line items, VAT, and totals with `Decimal`,
- assigning a transactional invoice number during finalization,
- rendering TeX/PDF through Jinja2, LaTeX, and `latexmk`,
- archiving finalized PDF, TeX, JSON snapshot, manifest, and compile log,
- persisting invoice snapshots and archive paths in SQLite,
- keeping UI, domain, storage, services, rendering, and e-invoice mapping
  separated.

## Documentation

Current project documentation starts in `docs/README.md` and
`docs/current_state.md`.

The completed workpackage files in `docs/workpackages/` are implementation
history, not the active source of truth.

## Bekannte Grenzen

- PDF-Erzeugung benoetigt lokal eine funktionsfaehige LaTeX-Installation.
- Die E-Invoice-Schicht ist nur ein neutrales Mapping-Scaffold und validiert
  keine XRechnung-, ZUGFeRD-, Factur-X- oder EN16931-Konformitaet.
- Das PyQt-Frontend ist bewusst schlank und deckt noch keine komplette
  Stammdatenverwaltung ab.
- Es gibt keine Nutzer- oder Rechteverwaltung.
