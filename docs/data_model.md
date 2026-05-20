# Data Model

The current domain model lives in `app/domain/models.py` and uses Pydantic v2.
It is the source of truth for UI, CLI, PDF rendering, SQLite snapshots, and the
future e-invoice mapping scaffold.

## Core Models

- `Address`
- `Party`
- `InvoiceItem`
- `VatBreakdown`
- `InvoiceTotals`
- `Invoice`
- `InvoiceSnapshot`
- `InvoiceStatus`

SQLite also stores UI-editable business presets:

- party presets for sellers and customers,
- line-item templates for recurring goods or services.

`Party` contains name and address data plus optional contact and business
metadata: phone, email, tax number, VAT ID, IBAN, BIC, and a local seller logo
path used by the PDF renderer. Address countries can be left blank; blank
countries are omitted from rendered address blocks.

## Invoice Fields

`Invoice` currently contains:

- `schema_version`
- `status`
- `currency`
- `seller`
- `customer`
- `issue_date`
- `service_date`
- `payment_due_date`
- `invoice_number`
- `items`
- `payment_terms`
- `notes`
- `buyer_reference`

Computed fields:

- `totals`
- `vat_breakdown`

## Money Handling

Money-related values use `Decimal`, not `float`.

Accepted payload style:

```json
{
  "item_type": "service",
  "quantity": "2.0",
  "unit_price": "75.00",
  "vat_rate": "0.19"
}
```

Float inputs for quantities, unit prices, VAT rates, and totals are rejected.
JSON serialization emits Decimal values as strings to avoid binary rounding
artifacts.

Rounding is centralized in `app/domain/money.py`:

```python
MONEY_QUANT = Decimal("0.01")
```

## VAT and Totals

Per item:

```text
net_total = quantity * unit_price
vat_amount = net_total * vat_rate
gross_total = net_total + vat_amount
```

Line items support `item_type` values of `service` and `goods`. The type is
descriptive metadata for UI/PDF presentation; VAT and totals are calculated the
same way for both goods and services.

The invoice groups VAT totals by `vat_rate` and exposes the result through
`invoice.vat_breakdown`.

## Small-Business Invoice Rule

The service layer treats EUR invoices up to and including EUR 250 as small
invoices for the seller tax-number requirement. For EUR invoices above EUR 250,
`seller.tax_id` is required before a draft can be created. `seller.vat_id`
remains optional because the UI is optimized for German small businesses that
often work with a tax number rather than a VAT ID.

The built-in small-business tax preset uses 0% VAT and the note:

```text
Die Lieferung/Leistung ist nach § 19 UStG als Kleinunternehmerleistung steuerfrei. Es wird keine Umsatzsteuer ausgewiesen.
```

## Snapshot Versioning

`InvoiceSnapshot` stores:

- `schema_version`
- `invoice`
- `calculated_totals`

When `calculated_totals` is omitted, it is filled from the invoice totals during
validation.

## Persistence Split

Local `QSettings` is reserved for machine/user preferences such as UI language,
finalization confirmation, selected database path, last file dialog path, and
the last selected line-item template. Customers, seller profiles, line-item
templates, invoices, invoice numbers, snapshots, and statuses are stored in
SQLite.

## E-Invoice Readiness

The current model already includes many fields needed by later e-invoice work:

- seller and customer address data,
- seller/customer tax or VAT identifiers,
- seller phone and bank data,
- invoice number,
- issue date,
- service date,
- payment due date,
- currency,
- IBAN and BIC,
- item quantity/unit/price/VAT rate,
- totals,
- notes,
- buyer reference.

Known future gaps are tracked in `app/einvoice/README.md` and surfaced by
`map_invoice_to_einvoice_context(...).missing_en16931_inputs`.

## Deliberate Non-Coupling

Domain models must remain free of UI, SQLite, rendering, and external e-invoice
library dependencies.
