from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

from app.domain.models import Invoice
from app.einvoice import EinvoiceContext, map_invoice_to_einvoice_context


def sample_invoice_data() -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "status": "FINAL",
        "currency": "EUR",
        "invoice_number": "2026-0001",
        "seller": {
            "name": "Beispiel Studio",
            "address": {
                "street": "Musterstrasse 1",
                "postal_code": "12345",
                "city": "Musterstadt",
                "country": "DE",
            },
            "vat_id": "DE123456789",
            "iban": "DE02120300000000202051",
            "bic": "BYLADEM1001",
        },
        "customer": {
            "name": "Muster GmbH",
            "address": {
                "street": "Kundenweg 5",
                "postal_code": "54321",
                "city": "Kundenstadt",
                "country": "DE",
            },
            "email": "rechnung@muster.example",
        },
        "issue_date": "2026-05-20",
        "service_date": "2026-05-20",
        "payment_due_date": "2026-06-03",
        "buyer_reference": "BR-42",
        "items": [
            {
                "description": "Beratung",
                "quantity": "2.0",
                "unit": "h",
                "unit_price": "75.00",
                "vat_rate": "0.19",
            }
        ],
        "payment_terms": "Bitte innerhalb von 14 Tagen zahlen.",
    }


def test_invoice_maps_to_neutral_einvoice_context() -> None:
    invoice = Invoice.model_validate(sample_invoice_data())

    context = map_invoice_to_einvoice_context(invoice)

    assert isinstance(context, EinvoiceContext)
    assert context.invoice_number == "2026-0001"
    assert context.seller.vat_id == "DE123456789"
    assert context.seller.bic == "BYLADEM1001"
    assert context.customer.email == "rechnung@muster.example"
    assert context.lines[0].net_total == Decimal("150.00")
    assert context.tax_breakdown[0].vat_rate == Decimal("0.19")
    assert context.totals.gross == Decimal("178.50")
    assert context.validation_profile == "not_validated"
    assert context.missing_en16931_inputs == []


def test_mapping_reports_missing_future_en16931_inputs() -> None:
    data = sample_invoice_data()
    data["invoice_number"] = None
    data["payment_due_date"] = None
    data["seller"] = {
        "name": "Beispiel Studio",
        "address": {
            "street": "Musterstrasse 1",
            "postal_code": "12345",
            "city": "Musterstadt",
            "country": "DE",
        },
    }
    data["customer"] = {
        "name": "Muster GmbH",
        "address": {
            "street": "Kundenweg 5",
            "postal_code": "54321",
            "city": "Kundenstadt",
            "country": "DE",
        },
    }
    invoice = Invoice.model_validate(data)

    context = map_invoice_to_einvoice_context(invoice)

    assert context.missing_en16931_inputs == [
        "invoice_number",
        "seller.tax_id_or_vat_id",
        "customer.electronic_or_tax_identifier",
        "payment_due_date",
        "seller.iban",
    ]


def test_einvoice_context_serializes_decimals_as_strings() -> None:
    invoice = Invoice.model_validate(sample_invoice_data())
    context = map_invoice_to_einvoice_context(invoice)

    payload = json.loads(context.model_dump_json())

    assert payload["lines"][0]["unit_price"] == "75.00"
    assert payload["totals"]["gross"] == "178.50"


def test_einvoice_mapping_has_no_ui_db_or_rendering_dependencies() -> None:
    einvoice_dir = Path("app") / "einvoice"
    forbidden = (
        "PyQt6",
        "sqlite3",
        "jinja2",
        "subprocess",
        "app.ui",
        "app.storage",
        "app.rendering",
    )

    for path in einvoice_dir.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert not any(pattern in text for pattern in forbidden), path


def test_readme_does_not_claim_einvoice_compliance() -> None:
    readme = (Path("app") / "einvoice" / "README.md").read_text(encoding="utf-8").lower()

    assert "claim compliance" in readme
    assert "not a validator" in readme
