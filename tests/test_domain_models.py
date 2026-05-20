from __future__ import annotations

import json
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.domain.models import Invoice, InvoiceSnapshot, InvoiceStatus


def sample_invoice_data() -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "status": "DRAFT",
        "currency": "EUR",
        "seller": {
            "name": "Beispiel Studio",
            "address": {
                "street": "Musterstrasse 1",
                "postal_code": "12345",
                "city": "Musterstadt",
                "country": "DE",
            },
            "email": "rechnung@example.com",
            "vat_id": "DE123456789",
        },
        "customer": {
            "name": "Muster GmbH & Co. KG",
            "address": {
                "street": "Kundenweg 5",
                "postal_code": "54321",
                "city": "Kundenstadt",
                "country": "DE",
            },
        },
        "issue_date": "2026-05-20",
        "service_date": "2026-05-20",
        "items": [
            {
                "description": "Beratung & Konzeption",
                "quantity": "2.0",
                "unit": "h",
                "unit_price": "75.00",
                "vat_rate": "0.19",
            },
            {
                "description": "Dokumentation",
                "quantity": "1.0",
                "unit": "pauschal",
                "unit_price": "120.00",
                "vat_rate": "0.19",
            },
        ],
        "payment_terms": "Bitte ueberweisen Sie den Rechnungsbetrag innerhalb von 14 Tagen.",
    }


def test_invoice_can_be_created_from_dict() -> None:
    invoice = Invoice.model_validate(sample_invoice_data())

    assert invoice.status is InvoiceStatus.DRAFT
    assert invoice.currency == "EUR"
    assert invoice.items[0].item_type == "service"
    assert invoice.items[0].quantity == Decimal("2.0")
    assert invoice.totals.net == Decimal("270.00")
    assert invoice.totals.vat == Decimal("51.30")
    assert invoice.totals.gross == Decimal("321.30")
    assert invoice.vat_breakdown[0].vat_rate == Decimal("0.19")
    assert invoice.vat_breakdown[0].gross == Decimal("321.30")


def test_invoice_item_accepts_goods_type() -> None:
    data = sample_invoice_data()
    data["items"][0]["item_type"] = "goods"  # type: ignore[index]

    invoice = Invoice.model_validate(data)

    assert invoice.items[0].item_type == "goods"


def test_negative_quantity_is_rejected() -> None:
    data = sample_invoice_data()
    data["items"][0]["quantity"] = "-1"  # type: ignore[index]

    with pytest.raises(ValidationError, match="quantity"):
        Invoice.model_validate(data)


def test_negative_price_is_rejected() -> None:
    data = sample_invoice_data()
    data["items"][0]["unit_price"] = "-0.01"  # type: ignore[index]

    with pytest.raises(ValidationError, match="unit_price"):
        Invoice.model_validate(data)


def test_negative_vat_rate_is_rejected() -> None:
    data = sample_invoice_data()
    data["items"][0]["vat_rate"] = "-0.19"  # type: ignore[index]

    with pytest.raises(ValidationError, match="vat_rate"):
        Invoice.model_validate(data)


def test_final_invoice_requires_at_least_one_item() -> None:
    data = sample_invoice_data()
    data["status"] = "FINAL"
    data["items"] = []

    with pytest.raises(ValidationError, match="at least one item"):
        Invoice.model_validate(data)


def test_money_fields_reject_float_inputs() -> None:
    data = sample_invoice_data()
    data["items"][0]["unit_price"] = 75.00  # type: ignore[index]

    with pytest.raises(ValidationError, match="not float"):
        Invoice.model_validate(data)


def test_invoice_snapshot_json_serializes_decimals_as_strings() -> None:
    invoice = Invoice.model_validate(sample_invoice_data())
    snapshot = InvoiceSnapshot(invoice=invoice)

    payload = json.loads(snapshot.model_dump_json())

    assert payload["schema_version"] == "1.0"
    assert payload["invoice"]["totals"]["gross"] == "321.30"
    assert payload["calculated_totals"]["gross"] == "321.30"
