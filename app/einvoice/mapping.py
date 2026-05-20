"""Mapping from the domain invoice model to a neutral e-invoice context."""

from __future__ import annotations

from app.domain.models import Address, Invoice, Party
from app.einvoice.models import (
    EinvoiceAddress,
    EinvoiceContext,
    EinvoiceLine,
    EinvoiceParty,
    EinvoiceTaxBreakdown,
    EinvoiceTotals,
)


def map_invoice_to_einvoice_context(invoice: Invoice) -> EinvoiceContext:
    """Map a domain invoice to a future e-invoice context.

    The result is not XML and is not validated against EN16931. It is a stable
    adapter boundary for later profile-specific generators and validators.
    """
    return EinvoiceContext(
        schema_version=invoice.schema_version,
        invoice_number=invoice.invoice_number,
        issue_date=invoice.issue_date,
        service_date=invoice.service_date,
        payment_due_date=invoice.payment_due_date,
        currency=invoice.currency,
        seller=_map_party(invoice.seller),
        customer=_map_party(invoice.customer),
        lines=[
            EinvoiceLine(
                description=item.description,
                quantity=item.quantity,
                unit=item.unit,
                unit_price=item.unit_price,
                vat_rate=item.vat_rate,
                net_total=item.net_total,
                vat_amount=item.vat_amount,
                gross_total=item.gross_total,
            )
            for item in invoice.items
        ],
        tax_breakdown=[
            EinvoiceTaxBreakdown(
                vat_rate=breakdown.vat_rate,
                net=breakdown.net,
                vat=breakdown.vat,
                gross=breakdown.gross,
            )
            for breakdown in invoice.vat_breakdown
        ],
        totals=EinvoiceTotals(
            net=invoice.totals.net,
            vat=invoice.totals.vat,
            gross=invoice.totals.gross,
        ),
        payment_terms=invoice.payment_terms,
        notes=invoice.notes,
        buyer_reference=invoice.buyer_reference,
        missing_en16931_inputs=_missing_en16931_inputs(invoice),
    )


def _map_party(party: Party) -> EinvoiceParty:
    return EinvoiceParty(
        name=party.name,
        address=_map_address(party.address),
        email=party.email,
        tax_id=party.tax_id,
        vat_id=party.vat_id,
        iban=party.iban,
        bic=party.bic,
    )


def _map_address(address: Address) -> EinvoiceAddress:
    return EinvoiceAddress(
        street=address.street,
        postal_code=address.postal_code,
        city=address.city,
        country=address.country,
    )


def _missing_en16931_inputs(invoice: Invoice) -> list[str]:
    missing = []
    if invoice.invoice_number is None:
        missing.append("invoice_number")
    if invoice.seller.tax_id is None and invoice.seller.vat_id is None:
        missing.append("seller.tax_id_or_vat_id")
    if invoice.customer.email is None and invoice.customer.vat_id is None:
        missing.append("customer.electronic_or_tax_identifier")
    if invoice.payment_due_date is None:
        missing.append("payment_due_date")
    if invoice.seller.iban is None:
        missing.append("seller.iban")
    if not invoice.items:
        missing.append("items")
    return missing
