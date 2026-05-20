"""Render invoices to LaTeX with Jinja2."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.domain.models import Address, Invoice, Party
from app.rendering.jinja_env import create_latex_environment

DEFAULT_TEMPLATE_NAME = "invoice.tex.j2"


def build_invoice_context(invoice: Invoice) -> dict[str, Any]:
    """Build a template context without exposing Pydantic internals."""
    return {
        "invoice": {
            "number": invoice.invoice_number or "ENTWURF",
            "currency": invoice.currency,
            "seller": _party_context(
                invoice.seller,
                suppress_tax_identifiers=_is_small_business_invoice(invoice),
            ),
            "customer": _party_context(invoice.customer),
            "issue_date": invoice.issue_date,
            "service_date": invoice.service_date,
            "payment_due_date": invoice.payment_due_date,
            "line_items": [
                {
                    "description": item.description,
                    "item_type": _item_type_label_de(item.item_type),
                    "quantity": item.quantity,
                    "unit": item.unit,
                    "unit_price": item.unit_price,
                    "vat_rate_percent": item.vat_rate_percent,
                    "net_total": item.net_total,
                    "gross_total": item.gross_total,
                }
                for item in invoice.items
            ],
            "totals": {
                "net": invoice.totals.net,
                "vat": invoice.totals.vat,
                "gross": invoice.totals.gross,
            },
            "vat_breakdown": [
                {
                    "vat_rate_percent": breakdown.vat_rate * 100,
                    "net": breakdown.net,
                    "vat": breakdown.vat,
                    "gross": breakdown.gross,
                }
                for breakdown in invoice.vat_breakdown
            ],
            "payment_terms": invoice.payment_terms,
            "notes": invoice.notes,
            "buyer_reference": invoice.buyer_reference,
        }
    }


def render_invoice_tex(
    invoice: Invoice,
    template_name: str = DEFAULT_TEMPLATE_NAME,
    template_dir: Path | None = None,
) -> str:
    environment = create_latex_environment() if template_dir is None else create_latex_environment(template_dir)
    template = environment.get_template(template_name)
    return template.render(build_invoice_context(invoice))


def write_invoice_tex(
    invoice: Invoice,
    output_path: Path,
    template_name: str = DEFAULT_TEMPLATE_NAME,
    template_dir: Path | None = None,
) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    rendered = render_invoice_tex(invoice, template_name=template_name, template_dir=template_dir)
    output_path.write_text(rendered, encoding="utf-8")
    return output_path


def _party_context(
    party: Party,
    suppress_tax_identifiers: bool = False,
) -> dict[str, Any]:
    return {
        "name": party.name,
        "address_lines": _address_lines(party.address),
        "email": party.email,
        "tax_id": None if suppress_tax_identifiers else party.tax_id,
        "vat_id": None if suppress_tax_identifiers else party.vat_id,
        "iban": party.iban,
    }


def _address_lines(address: Address) -> list[str]:
    return [
        address.street,
        f"{address.postal_code} {address.city}",
        address.country,
    ]


def _item_type_label_de(item_type: str) -> str:
    return "Ware" if item_type == "goods" else "Dienstleistung"


def _is_small_business_invoice(invoice: Invoice) -> bool:
    notes = (invoice.notes or "").lower()
    has_small_business_note = "§ 19" in notes or "19 ustg" in notes
    return has_small_business_note and all(item.vat_rate == 0 for item in invoice.items)
