# Contributing

## Setup

Use Python 3.12 or newer.

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install -e ".[dev]"
```

## Development Commands

Run the full test suite:

```bash
python -m pytest
```

Run the CLI smoke check:

```bash
python -m app.cli --help
```

Initialize the local database:

```bash
python -m app.cli init-db
```

Create and render a sample invoice:

```bash
python -m app.cli create-sample
python -m app.cli render-invoice 1
```

Render a transient sample invoice without saving it first:

```bash
python -m app.cli render-sample
```

## Optional Quality Tools

The project does not require these tools yet, but the codebase is structured so
they can be added without changing runtime behavior:

```bash
python -m pip install ruff mypy pre-commit
ruff check app tests
mypy app
pre-commit install
```

## Testing Notes

- Tests must not require a real TeX installation. Mock compiler behavior in
  service tests and keep full TeX/PDF integration checks optional or skippable.
- Keep business logic testable through domain and service modules, independent
  from PyQt widgets.
- Use `Decimal` and string payload values for money. Do not introduce floats for
  prices, quantities, VAT rates, or totals.
- Keep SQL access in the storage layer.
- Route invoice text through the LaTeX renderer and escaping helpers before it
  reaches the template.
- Finalized invoice archives are immutable from the service perspective; do not
  silently overwrite existing finalized invoices.

## Known Limits

- Local PDF output depends on `latexmk` and XeLaTeX being installed and visible
  on `PATH`.
- The e-invoice package only maps invoice data into a neutral context. It does
  not generate or validate XRechnung, ZUGFeRD, Factur-X, or EN16931 output.
- UI workflows are MVP-level and do not yet include full customer, seller, or
  payment master data management.
