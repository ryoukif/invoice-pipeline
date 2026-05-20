# Implementation Status Notes

This file replaces the old developer prompt notes with current implementation
constraints. For the full state snapshot, see `docs/current_state.md`.

## Pydantic and Serialization

The domain and e-invoice scaffold use Pydantic v2 models. Invoice snapshots are
stored as JSON, and Decimal values serialize as strings.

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

- All user-controlled text must pass through LaTeX escaping before it is written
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

## Current Local Assumptions

- Language and formatting: German invoice output.
- Currency default: `EUR`.
- Single-user local SQLite runtime.
- No authentication or authorization layer.
