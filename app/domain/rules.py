"""Shared invoice business rules."""

from __future__ import annotations

from decimal import Decimal

from app.domain.models import Invoice

SMALL_INVOICE_LIMIT = Decimal("250.00")


def is_seller_tax_number_required(invoice: Invoice) -> bool:
    return invoice.currency == "EUR" and invoice.totals.gross > SMALL_INVOICE_LIMIT
