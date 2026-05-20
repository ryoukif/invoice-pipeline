"""Neutral data structures for future e-invoice mappings."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, PlainSerializer

SerializedDecimal = Annotated[
    Decimal,
    PlainSerializer(lambda value: str(value), return_type=str, when_used="json"),
]


class EinvoiceAddress(BaseModel):
    street: str
    postal_code: str
    city: str
    country: str | None = None


class EinvoiceParty(BaseModel):
    name: str
    address: EinvoiceAddress
    email: str | None = None
    tax_id: str | None = None
    vat_id: str | None = None
    iban: str | None = None
    bic: str | None = None


class EinvoiceLine(BaseModel):
    description: str
    quantity: SerializedDecimal
    unit: str
    unit_price: SerializedDecimal
    vat_rate: SerializedDecimal
    net_total: SerializedDecimal
    vat_amount: SerializedDecimal
    gross_total: SerializedDecimal


class EinvoiceTaxBreakdown(BaseModel):
    vat_rate: SerializedDecimal
    net: SerializedDecimal
    vat: SerializedDecimal
    gross: SerializedDecimal


class EinvoiceTotals(BaseModel):
    net: SerializedDecimal
    vat: SerializedDecimal
    gross: SerializedDecimal


class EinvoiceContext(BaseModel):
    schema_version: str
    invoice_number: str | None
    issue_date: date
    service_date: date | None = None
    payment_due_date: date | None = None
    currency: str
    seller: EinvoiceParty
    customer: EinvoiceParty
    lines: list[EinvoiceLine]
    tax_breakdown: list[EinvoiceTaxBreakdown]
    totals: EinvoiceTotals
    payment_terms: str | None = None
    notes: str | None = None
    buyer_reference: str | None = None
    missing_en16931_inputs: list[str]
    validation_profile: str = "not_validated"
