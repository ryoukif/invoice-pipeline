# Quality Guidelines

These rules describe current engineering constraints for the invoice pipeline.

## Domain and Serialization

- Use Pydantic v2 models for domain data.
- Keep `app/domain` free of UI, SQLite, rendering, and external e-invoice
  library dependencies.
- Store invoice snapshots as JSON.
- Serialize Decimal values as strings.

## Money Rules

- Use `Decimal` for money and tax calculations.
- Reject float inputs for money-related domain fields.
- Round money output through `app/domain/money.py`.

## UI Rules

- PyQt widgets adapt form data to service calls.
- UI code must not contain business calculations, SQL, Jinja2, LaTeX compiler
  calls, or archive rules.
- Business behavior belongs in `app/domain` and `app/services`.

## Rendering Rules

- User-controlled text must pass through LaTeX escaping before it is written
  into the template.
- Tests must not require a real TeX installation.
- Full TeX integration remains optional and should be skipped when `latexmk` is
  missing.

## Storage Rules

- SQL stays in `app/storage`.
- Finalized invoice records store an immutable JSON snapshot and archive paths.
- Existing final archive directories are not silently overwritten.

## E-Invoice Rules

- `app/einvoice` is a neutral mapping scaffold only.
- Do not describe its output as XRechnung-, ZUGFeRD-, Factur-X-, or
  EN16931-compliant until real generation and validator-backed checks exist.

## Current Assumptions

- Language and formatting: German invoice output.
- Currency default: `EUR`.
- Runtime model: single-user local SQLite.
- No authentication or authorization layer.
