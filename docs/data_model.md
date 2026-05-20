# Data Model Guidelines

## Ziel

Das Datenmodell muss stabil genug sein, um sowohl PDF-Rechnungen als auch spätere E-Rechnungen zu unterstützen.

## Modellstruktur

Empfohlene Kernmodelle:

```text
Address
Party
Seller
Customer
InvoiceItem
VatBreakdown
InvoiceTotals
Invoice
InvoiceSnapshot
```

## Geldbeträge

Alle Geldwerte müssen mit `Decimal` verarbeitet werden.

Nicht verwenden:

```python
price = 19.99
```

Verwenden:

```python
price = Decimal("19.99")
```

## Rundung

Rundung zentralisieren:

```python
MONEY_QUANT = Decimal("0.01")
```

Alle Ausgaben auf zwei Nachkommastellen runden. Intern möglichst deterministisch bleiben.

## Steuerlogik

Pro Position:

```text
net_total = quantity * unit_price
vat_amount = net_total * vat_rate
gross_total = net_total + vat_amount
```

Zusätzlich Steueraufschlüsselung nach MwSt.-Satz:

```text
19 % → Netto, Steuer, Brutto
7 %  → Netto, Steuer, Brutto
0 %  → Netto, Steuer, Brutto
```

## Wichtige Felder für spätere E-Rechnung

Schon im MVP berücksichtigen:

- seller name
- seller address
- seller tax id / VAT id optional
- customer name
- customer address
- customer VAT id optional
- invoice number
- issue date
- service date oder service period optional
- payment terms
- payment due date
- currency, default `EUR`
- bank account / IBAN optional
- item description
- item quantity
- item unit
- item unit price
- item VAT rate
- totals
- notes
- buyer reference optional

## Versionierung

Jeder Snapshot bekommt:

```python
schema_version: str = "1.0"
```

Damit kann später eine Migration für alte Rechnungen geschrieben werden.

## Keine direkte Kopplung an UI

Pydantic-Modelle dürfen keine Qt-Klassen enthalten.

Falsch:

```python
from PyQt6.QtCore import QDate
```

Richtig:

```python
from datetime import date
```
