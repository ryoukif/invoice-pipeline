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

## Windows Launcher

On Windows, the app can be started with:

```cmd
start_invoice_app.cmd
```

The launcher checks for Python 3.12+, `latexmk`, and `xelatex`. If Python
packages are missing, it installs the project dependencies with `pip install -e
.` before starting the PyQt app. If Python or LaTeX tooling is missing, it stops
with a readable message and waits for a key press.

## Tests

```bash
python -m pytest
```

The CLI smoke check is available with:

```bash
python -m app.cli --help
```

## Local PDF Generation

The CLI can render a sample invoice. With a local LaTeX toolchain installed
(`latexmk` plus XeLaTeX), it creates a PDF. Without a TeX installation, it
writes the rendered `.tex` file and reports the failed PDF step.

```bash
python -m app.cli render-sample
```

For a stored invoice:

```bash
python -m app.cli create-sample
python -m app.cli list-invoices
python -m app.cli render-invoice 1
```

Default paths:

- SQLite: `data/invoice_pipeline.sqlite3`
- Build artifacts: `build/`
- Final archives: `output/`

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

## Known Limits

- PDF generation requires a working local LaTeX installation.
- The e-invoice layer is only a neutral mapping scaffold and does not validate
  XRechnung, ZUGFeRD, Factur-X, or EN16931 compliance.
- The PyQt frontend is intentionally compact and does not yet cover full master
  data management.
- There is no user or permissions management.
