# Architecture

The implemented application captures invoice data, persists snapshots, renders
LaTeX/PDF output, and archives finalized invoices. The architecture keeps the
validated domain model as the source of truth so PDF output, storage, UI, CLI,
and future e-invoice exports stay separated.

## Module Boundaries

### UI Layer

Package: `app/ui/`

Current role:

- collect form input through PyQt6 widgets,
- convert UI state into plain Python data,
- call `InvoiceService`,
- display validation and workflow errors,
- keep business rules, SQL, and LaTeX details outside the UI.

### Application Services

Package: `app/services/`

Current role:

- create and save draft invoices,
- load editable drafts,
- render draft previews,
- allocate invoice numbers during finalization,
- render final PDFs,
- archive final artifacts,
- save final snapshot records,
- re-render PDFs from final snapshots.

Main classes:

- `InvoiceService`
- `RenderService`
- `ArchiveService`

### Domain Layer

Package: `app/domain/`

Current role:

- Pydantic v2 models,
- `Decimal` money handling,
- float rejection for money fields,
- VAT and totals calculation,
- invoice status model,
- invoice number formatting.

The domain layer has no PyQt, SQLite, Jinja2, or subprocess dependencies.

### Storage Layer

Package: `app/storage/`

Current role:

- SQLite connection setup,
- schema initialization,
- lightweight schema migration for archive columns,
- invoice snapshot persistence,
- invoice record listing/loading,
- yearly invoice sequence allocation.

SQL access is kept in this layer.

### Rendering Layer

Package: `app/rendering/`

Current role:

- configure Jinja2 for LaTeX templates,
- escape user-controlled text for LaTeX,
- format dates, decimals, money, and VAT rates,
- render `app/templates/invoice.tex.j2`,
- call `latexmk -xelatex`,
- surface compiler errors with log excerpts.

### E-Invoice Scaffold

Package: `app/einvoice/`

Current role:

- map `Invoice` into a neutral `EinvoiceContext`,
- expose likely missing EN16931 inputs for future work,
- keep the domain model as the source of truth.

It does not generate XML, attach XML to PDF/A-3, run Schematron validation, or
claim XRechnung/ZUGFeRD/Factur-X/EN16931 compliance.

## Finalization Flow

```text
Draft Invoice
  -> validate service preconditions
  -> allocate invoice number
  -> create FINAL invoice snapshot
  -> render invoice.tex
  -> compile invoice.pdf
  -> archive pdf, tex, snapshot, manifest, optional compile.log
  -> persist final record in SQLite
```

If rendering, compilation, archiving, or persistence fails, the service raises
`InvoiceServiceError` and does not silently mark the invoice as finalized.

## Source of Truth

The PDF is only an output artifact. The durable source of truth is:

```text
InvoiceSnapshot JSON + schema_version
```

The archive stores:

- `invoice.pdf`
- `invoice.tex`
- `invoice.json`
- `manifest.json`
- `compile.log` when available

## Status Model

```text
DRAFT       editable, no final invoice number
FINAL       immutable service-level snapshot, invoice number assigned
CANCELLED   domain status reserved for cancellation workflows
```

Sending, payment tracking, overdue state, and cancellation workflows are not
implemented yet.
