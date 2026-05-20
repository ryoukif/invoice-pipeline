# Current State

This document is the active snapshot of the repository.

## Implemented Capabilities

- Pydantic v2 domain model for invoices, parties, addresses, items, VAT
  breakdowns, totals, and immutable invoice snapshots.
- Decimal-based money handling with explicit rejection of float inputs for
  money-related fields.
- SQLite storage with schema initialization, lightweight migration for archive
  columns, invoice snapshot persistence, yearly invoice number sequences,
  party presets, and line-item templates.
- Transactional invoice number allocation in `YYYY-NNNN` format.
- Jinja2-based LaTeX rendering with custom LaTeX-friendly delimiters and
  escaping helpers.
- `latexmk`/XeLaTeX compiler wrapper with clear unavailable/failure errors.
- Application services for draft creation, draft persistence, preview rendering,
  finalization, archive creation, and re-rendering from final snapshots.
- Immutable archive layout for finalized invoices under `output/<year>/...`.
- Minimal PyQt6 UI for entering and finalizing invoices through the same service
  layer used by the CLI.
- Seller profiles support optional phone, IBAN, BIC, tax identifiers, and a
  local logo file path for PDF rendering.
- Minimal PyQt6 options menu with DE/EN UI localization, an About dialog, and a
  persisted finalize-confirmation preference.
- Built-in tax settings on the invoice page and local payment/note snippets on
  the payment page.
- The invoice workflow is tuned for German small-business invoices under
  Section 19 UStG: the small-business tax preset applies 0% VAT and inserts a
  clear exemption note, VAT IDs are optional, and a seller tax number is
  required for EUR invoices above the EUR 250 small-invoice threshold.
- Line-item entry supports service and goods positions, shows net and gross
  line totals, and uses a currency dropdown for the invoice currency.
- The PDF template uses an empty page header, DIN-5008-oriented Form B zones
  for return address, recipient address, seller/invoice information, and
  optional seller logo, plus numbered line items, a highlighted invoice total,
  and a multi-column seller footer with bank and tax details.
- The UI can persist seller/customer presets and editable line-item templates
  in SQLite, browse saved invoices with visible invoice numbers instead of
  relying on manual invoice IDs only, and switch, create, or back up database
  files from the menu.
- CLI workflows for database initialization, sample draft creation, rendering,
  rendering fallback to TeX, and invoice listing.
- Neutral e-invoice mapping scaffold in `app/einvoice`.
- pytest suite covering domain logic, repositories, numbering, rendering,
  compiler behavior, services, CLI, UI contracts, archive behavior, e-invoice
  mapping, and quality boundaries.

## Runtime Entry Points

- CLI: `python -m app.cli --help`
- UI: `python -m app.main`
- Windows launcher: `start_invoice_app.cmd`
- Tests: `python -m pytest`

Default runtime paths:

- SQLite database: `data/invoice_pipeline.sqlite3`
- Build artifacts: `build/`
- Final archives: `output/`

## Current Boundaries

- `app/domain` is the source of truth for invoice data and calculations.
- `app/services` coordinates workflows and owns application rules.
- `app/storage` owns SQLite access and schema details.
- `app/rendering` owns Jinja2, LaTeX escaping, and TeX compilation.
- `app/ui` adapts PyQt widgets to service calls and must not contain business
  logic, SQL access, or direct rendering internals.
- `app/einvoice` maps domain invoices into a neutral context only. It does not
  generate or validate compliant e-invoice payloads.
- `QSettings` stores local UI/application preferences such as language,
  finalize confirmation, last database path, last storage path, and the last
  selected line-item template. Business data belongs in SQLite.

## Known Limits

- PDF generation requires `latexmk` and XeLaTeX on `PATH`; tests do not require
  a real TeX installation.
- The UI is MVP-level and does not yet provide full customer, seller, product,
  payment, cancellation, sending, or payment tracking workflows.
- Finalized invoices are archived immutably, but there is no full legal audit
  ledger for reserved/voided numbers.
- E-invoice support is intentionally only a scaffold. There is no XRechnung,
  ZUGFeRD, Factur-X, PDF/A-3 attachment, EN16931 validation, or compliance
  claim.
- No authentication, authorization, multi-user concurrency model, or production
  packaging is implemented.
