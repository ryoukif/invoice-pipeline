from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from uuid import uuid4

from app.domain.models import Invoice
from app.rendering.jinja_env import format_decimal_de, format_latex_path, format_money_de
from app.rendering.latex_renderer import build_invoice_context, render_invoice_tex, write_invoice_tex

TEST_TEX_DIR = Path("data") / "test-tex"


def sample_invoice() -> Invoice:
    return Invoice.model_validate(
        {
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
                "phone": "+49 30 123456",
                "email": "rechnung@example.com",
                "tax_id": "12/345/67890",
                "vat_id": "DE123456789",
                "iban": "DE02120300000000202051",
                "bic": "BYLADEM1001",
            },
            "customer": {
                "name": "Muster GmbH & Co. KG_#{}",
                "address": {
                    "street": "Kundenweg 5",
                    "postal_code": "54321",
                    "city": "Kundenstadt",
                    "country": "DE",
                },
            },
            "issue_date": "2026-05-20",
            "service_date": "2026-05-20",
            "buyer_reference": "BR-42",
            "items": [
                {
                    "item_type": "service",
                    "description": "Beratung & Konzeption 50%_#{}",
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
            "payment_terms": "Bitte innerhalb von 14 Tagen ueberweisen.",
            "notes": "Danke & bis bald.",
        }
    )


def test_german_number_formatting() -> None:
    assert format_decimal_de(Decimal("2.0")) == "2"
    assert format_decimal_de(Decimal("19.50")) == "19,5"
    assert format_money_de(Decimal("1234.5")) == "1.234,50 EUR"
    assert format_latex_path(Path("C:/logos/studio logo.png")) == r"\detokenize{C:/logos/studio logo.png}"


def test_build_invoice_context_contains_plain_template_data() -> None:
    context = build_invoice_context(sample_invoice())

    invoice = context["invoice"]
    assert invoice["number"] == "2026-0001"
    assert invoice["seller"]["address_lines"] == ["Musterstrasse 1", "12345 Musterstadt", "DE"]
    assert invoice["seller"]["return_address"] == "Beispiel Studio · Musterstrasse 1 · 12345 Musterstadt · DE"
    assert invoice["seller"]["phone"] == "+49 30 123456"
    assert invoice["seller"]["bic"] == "BYLADEM1001"
    assert invoice["seller_tax_id_required"] is True
    assert invoice["line_items"][0]["position"] == 1
    assert invoice["line_items"][0]["item_type"] == "Dienstleistung"
    assert invoice["line_items"][0]["net_total"] == Decimal("150.00")
    assert invoice["line_items"][0]["gross_total"] == Decimal("178.50")
    assert set(invoice) >= {"customer", "line_items", "totals", "vat_breakdown"}


def test_blank_country_is_omitted_from_address_lines() -> None:
    data = sample_invoice().model_dump(mode="json")
    data["seller"]["address"]["country"] = ""  # type: ignore[index]
    data["customer"]["address"]["country"] = None  # type: ignore[index]
    invoice = Invoice.model_validate(data)

    context = build_invoice_context(invoice)

    assert context["invoice"]["seller"]["address_lines"] == ["Musterstrasse 1", "12345 Musterstadt"]
    assert context["invoice"]["customer"]["address_lines"] == ["Kundenweg 5", "54321 Kundenstadt"]


def test_invoice_renders_to_tex_with_escaped_customer_text() -> None:
    rendered = render_invoice_tex(sample_invoice())

    assert r"\documentclass" in rendered
    assert r"\usepackage[a4paper,left=25mm,right=20mm,top=20mm,bottom=20mm]{geometry}" in rendered
    assert r"\usepackage[absolute,overlay]{textpos}" in rendered
    assert r"\begin{textblock*}{85mm}(25mm,45mm)" in rendered
    assert r"\begin{textblock*}{75mm}(125mm,50mm)" in rendered
    assert "Beispiel Studio · Musterstrasse 1 · 12345 Musterstadt · DE" in rendered
    assert "Rechnungsnr.:" in rendered
    assert "2026-0001" in rendered
    assert r"Muster GmbH \& Co. KG\_\#\{\}" in rendered
    assert r"Beratung \& Konzeption 50\%\_\#\{\}" in rendered
    assert "Pos. & Beschreibung" in rendered
    assert "1 &" in rendered
    assert "Art & Beschreibung" not in rendered
    assert "321,30 EUR" in rendered
    assert "20.05.2026" in rendered
    assert "Steuer-Nr.: 12/345/67890" in rendered
    assert "USt-IdNr.: DE123456789" not in rendered
    assert "BIC: BYLADEM1001" in rendered
    assert "Rechnungsbetrag:" in rendered
    assert "Tel.: & +49 30 123456" in rendered
    assert r"\noindent Tel.:" not in rendered
    assert r"\hspace" not in rendered
    assert "MwSt. & Netto & Steuer & Brutto" not in rendered
    assert r"\VAR{" not in rendered
    assert r"\BLOCK{" not in rendered


def test_small_business_invoice_suppresses_seller_vat_identifier() -> None:
    data = sample_invoice().model_dump(mode="json")
    data["items"][0]["vat_rate"] = "0.00"
    data["items"][1]["vat_rate"] = "0.00"
    data["notes"] = (
        "Die Lieferung/Leistung ist nach § 19 UStG als "
        "Kleinunternehmerleistung steuerfrei. Es wird keine Umsatzsteuer ausgewiesen."
    )
    invoice = Invoice.model_validate(data)

    rendered = render_invoice_tex(invoice)

    assert "USt-IdNr.: DE123456789" not in rendered
    assert "Steuer-Nr.: 12/345/67890" in rendered
    assert "keine Umsatzsteuer" in rendered


def test_seller_tax_number_is_hidden_when_not_required() -> None:
    data = sample_invoice().model_dump(mode="json")
    data["items"] = [
        {
            "description": "Kleinbetragsleistung",
            "quantity": "1.0",
            "unit": "pauschal",
            "unit_price": "100.00",
            "vat_rate": "0.00",
        }
    ]
    invoice = Invoice.model_validate(data)

    rendered = render_invoice_tex(invoice)

    assert "Steuer-Nr.: 12/345/67890" not in rendered


def test_existing_seller_logo_path_renders_includegraphics() -> None:
    TEST_TEX_DIR.mkdir(parents=True, exist_ok=True)
    logo_path = TEST_TEX_DIR / f"{uuid4()}.png"
    logo_path.write_bytes(b"not a real png but enough for template rendering")
    data = sample_invoice().model_dump(mode="json")
    data["seller"]["logo_path"] = str(logo_path)  # type: ignore[index]
    invoice = Invoice.model_validate(data)

    rendered = render_invoice_tex(invoice)

    assert r"\includegraphics" in rendered
    assert r"\begin{textblock*}{35mm}(165mm,20mm)" in rendered
    assert r"\includegraphics[width=35mm,height=22mm,keepaspectratio]" in rendered
    assert format_latex_path(logo_path) in rendered


def test_empty_customer_optional_fields_do_not_render_empty_labels() -> None:
    rendered = render_invoice_tex(sample_invoice())

    assert "USt-IdNr.:  " not in rendered
    assert r"\VAR{ invoice.customer" not in rendered


def test_write_invoice_tex_writes_rendered_file() -> None:
    TEST_TEX_DIR.mkdir(parents=True, exist_ok=True)
    output_path = TEST_TEX_DIR / f"{uuid4()}.tex"

    result = write_invoice_tex(sample_invoice(), output_path)

    assert result == output_path
    assert output_path.read_text(encoding="utf-8").startswith("% !TeX program = xelatex")
