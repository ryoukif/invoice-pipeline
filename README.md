# Invoice Pipeline

Invoice Pipeline is a local Python desktop app for creating, rendering,
storing, and archiving customer invoices.

The app currently creates classic PDF invoices from a validated Pydantic domain
model. The same domain model also feeds a neutral e-invoice mapping scaffold,
but the project does not yet generate or validate compliant XRechnung,
ZUGFeRD, Factur-X, or EN16931 output.

## Features

- PyQt6 invoice editor with focused pages for seller, customer, invoice data,
  line items, and payment notes.
- German small-business defaults for invoices under Section 19 UStG.
- Seller/customer presets and editable line-item templates stored in SQLite.
- Decimal-based totals, VAT calculation, and transactional invoice numbering.
- DIN-5008-oriented PDF layout rendered through Jinja2 and XeLaTeX.
- Immutable archive output for finalized invoices.
- Windows launcher that checks Python, LaTeX tools, and Python dependencies.

## Screenshots

Screenshots are not bundled in this source release yet. The app starts directly
into the invoice editor with a sidebar-based workflow.

## Requirements

- Python 3.12 or newer
- A LaTeX distribution with `latexmk` and `xelatex` on `PATH` for PDF output
- Windows for `start_invoice_app.cmd`; the Python CLI and tests are portable

MiKTeX or TeX Live are suitable LaTeX distributions.

## Installation

Create a virtual environment and install the app:

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install -e .
```

For development and tests, install the optional dev dependencies:

```bash
python -m pip install -e ".[dev]"
```

## Windows Launcher

On Windows, start the app with:

```cmd
start_invoice_app.cmd
```

The launcher checks for Python 3.12+, `latexmk`, and `xelatex`. If Python
packages are missing, it installs the project dependencies with `pip install -e
.` before starting the PyQt app. If Python or LaTeX tooling is missing, it stops
with a readable message and waits for a key press.

## CLI

Show available commands:

```bash
python -m app.cli --help
```

Initialize the local database:

```bash
python -m app.cli init-db
```

Render a transient sample invoice:

```bash
python -m app.cli render-sample
```

Create and render a stored sample invoice:

```bash
python -m app.cli create-sample
python -m app.cli list-invoices
python -m app.cli render-invoice 1
```

## Runtime Data

Default paths:

- SQLite database: `data/invoice_pipeline.sqlite3`
- Build artifacts: `build/`
- Final archives: `output/`

These paths are ignored by Git. Do not commit real invoice databases, PDFs,
TeX builds, archive manifests, tax data, bank data, or customer data.

## Tests

Install dev dependencies, then run:

```bash
python -m pytest
```

GitHub Actions runs the same test suite on Windows.

## Documentation

Current project documentation starts in `docs/README.md` and
`docs/current_state.md`. Release preparation is tracked in
`docs/release_checklist.md`.

## Known Limits

- PDF generation requires a working local LaTeX installation.
- The e-invoice layer is only a neutral mapping scaffold and does not validate
  XRechnung, ZUGFeRD, Factur-X, or EN16931 compliance.
- The PyQt frontend is intentionally compact and does not yet cover full master
  data, sending, payment tracking, or cancellation workflows.
- There is no user, permissions, or multi-user concurrency model.

## License

Invoice Pipeline is released under the MIT License. See `LICENSE`.
