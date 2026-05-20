"""Future e-invoice extension scaffold.

This package contains neutral mapping models only. It does not generate or
validate XRechnung, ZUGFeRD, Factur-X, or EN16931 XML.
"""

from app.einvoice.mapping import map_invoice_to_einvoice_context
from app.einvoice.models import (
    EinvoiceAddress,
    EinvoiceContext,
    EinvoiceLine,
    EinvoiceParty,
    EinvoiceTaxBreakdown,
    EinvoiceTotals,
)

__all__ = [
    "EinvoiceAddress",
    "EinvoiceContext",
    "EinvoiceLine",
    "EinvoiceParty",
    "EinvoiceTaxBreakdown",
    "EinvoiceTotals",
    "map_invoice_to_einvoice_context",
]
