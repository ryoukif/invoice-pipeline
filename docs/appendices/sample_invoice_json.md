# Appendix – Sample Invoice JSON

Diese Beispielrechnung kann als Fixture verwendet werden.

```json
{
  "schema_version": "1.0",
  "status": "DRAFT",
  "currency": "EUR",
  "seller": {
    "name": "Beispiel Studio",
    "address": {
      "street": "Musterstraße 1",
      "postal_code": "12345",
      "city": "Musterstadt",
      "country": "DE"
    },
    "email": "rechnung@example.com",
    "vat_id": "DE123456789"
  },
  "customer": {
    "name": "Muster GmbH & Co. KG",
    "address": {
      "street": "Kundenweg 5",
      "postal_code": "54321",
      "city": "Kundenstadt",
      "country": "DE"
    }
  },
  "issue_date": "2026-05-20",
  "service_date": "2026-05-20",
  "items": [
    {
      "description": "Beratung & Konzeption",
      "quantity": "2.0",
      "unit": "h",
      "unit_price": "75.00",
      "vat_rate": "0.19"
    },
    {
      "description": "Dokumentation",
      "quantity": "1.0",
      "unit": "pauschal",
      "unit_price": "120.00",
      "vat_rate": "0.19"
    }
  ],
  "payment_terms": "Bitte überweisen Sie den Rechnungsbetrag innerhalb von 14 Tagen."
}
```
