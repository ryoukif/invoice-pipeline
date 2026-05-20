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
