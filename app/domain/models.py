"""Pydantic domain models for invoices."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Any

from pydantic import BaseModel, Field, PlainSerializer, computed_field, field_validator, model_validator

from app.domain.money import quantize_money

SerializedDecimal = Annotated[
    Decimal,
    PlainSerializer(lambda value: str(value), return_type=str, when_used="json"),
]


class DomainModel(BaseModel):
    """Base model for stable JSON serialization."""


class InvoiceStatus(StrEnum):
    DRAFT = "DRAFT"
    FINAL = "FINAL"
    CANCELLED = "CANCELLED"


class Address(DomainModel):
    street: str = Field(min_length=1)
    postal_code: str = Field(min_length=1)
    city: str = Field(min_length=1)
    country: str | None = Field(default="DE", min_length=2, max_length=2)

    @field_validator("country", mode="before")
    @classmethod
    def normalize_country(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized.upper() if normalized else None


class Party(DomainModel):
    name: str = Field(min_length=1)
    address: Address
    phone: str | None = None
    email: str | None = None
    tax_id: str | None = None
    vat_id: str | None = None
    iban: str | None = None
    bic: str | None = None
    logo_path: str | None = None


def _reject_float(value: Any, field_name: str) -> Any:
    if isinstance(value, float):
        raise ValueError(f"{field_name} must be provided as Decimal or string, not float")
    return value


class InvoiceItem(DomainModel):
    item_type: str = "service"
    description: str = Field(min_length=1)
    quantity: SerializedDecimal = Field(gt=Decimal("0"))
    unit: str = Field(min_length=1)
    unit_price: SerializedDecimal = Field(ge=Decimal("0"))
    vat_rate: SerializedDecimal = Field(ge=Decimal("0"))

    @field_validator("item_type")
    @classmethod
    def normalize_item_type(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in {"goods", "service"}:
            raise ValueError("item_type must be goods or service")
        return normalized

    @field_validator("quantity", "unit_price", "vat_rate", mode="before")
    @classmethod
    def reject_float_inputs(cls, value: Any, info: Any) -> Any:
        return _reject_float(value, info.field_name)

    @computed_field
    @property
    def net_total(self) -> SerializedDecimal:
        return quantize_money(self.quantity * self.unit_price)

    @computed_field
    @property
    def vat_amount(self) -> SerializedDecimal:
        return quantize_money(self.net_total * self.vat_rate)

    @computed_field
    @property
    def gross_total(self) -> SerializedDecimal:
        return quantize_money(self.net_total + self.vat_amount)

    @computed_field
    @property
    def vat_rate_percent(self) -> SerializedDecimal:
        return self.vat_rate * Decimal("100")


class VatBreakdown(DomainModel):
    vat_rate: SerializedDecimal = Field(ge=Decimal("0"))
    net: SerializedDecimal = Field(ge=Decimal("0"))
    vat: SerializedDecimal = Field(ge=Decimal("0"))
    gross: SerializedDecimal = Field(ge=Decimal("0"))

    @field_validator("vat_rate", "net", "vat", "gross", mode="before")
    @classmethod
    def reject_float_inputs(cls, value: Any, info: Any) -> Any:
        return _reject_float(value, info.field_name)


class InvoiceTotals(DomainModel):
    net: SerializedDecimal = Field(ge=Decimal("0"))
    vat: SerializedDecimal = Field(ge=Decimal("0"))
    gross: SerializedDecimal = Field(ge=Decimal("0"))

    @field_validator("net", "vat", "gross", mode="before")
    @classmethod
    def reject_float_inputs(cls, value: Any, info: Any) -> Any:
        return _reject_float(value, info.field_name)


class Invoice(DomainModel):
    schema_version: str = "1.0"
    status: InvoiceStatus = InvoiceStatus.DRAFT
    currency: str = "EUR"
    seller: Party
    customer: Party
    issue_date: date
    service_date: date | None = None
    payment_due_date: date | None = None
    invoice_number: str | None = None
    items: list[InvoiceItem] = Field(default_factory=list)
    payment_terms: str | None = None
    notes: str | None = None
    buyer_reference: str | None = None

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        normalized = value.upper()
        if len(normalized) != 3:
            raise ValueError("currency must be a three-letter ISO code")
        return normalized

    @model_validator(mode="after")
    def validate_final_invoice(self) -> Invoice:
        if self.status is InvoiceStatus.FINAL and not self.items:
            raise ValueError("final invoices require at least one item")
        return self

    @computed_field
    @property
    def totals(self) -> InvoiceTotals:
        net = quantize_money(sum((item.net_total for item in self.items), Decimal("0")))
        vat = quantize_money(sum((item.vat_amount for item in self.items), Decimal("0")))
        gross = quantize_money(net + vat)
        return InvoiceTotals(net=net, vat=vat, gross=gross)

    @computed_field
    @property
    def vat_breakdown(self) -> list[VatBreakdown]:
        grouped: dict[Decimal, dict[str, Decimal]] = {}
        for item in self.items:
            bucket = grouped.setdefault(
                item.vat_rate,
                {"net": Decimal("0"), "vat": Decimal("0"), "gross": Decimal("0")},
            )
            bucket["net"] += item.net_total
            bucket["vat"] += item.vat_amount
            bucket["gross"] += item.gross_total

        return [
            VatBreakdown(
                vat_rate=vat_rate,
                net=quantize_money(values["net"]),
                vat=quantize_money(values["vat"]),
                gross=quantize_money(values["gross"]),
            )
            for vat_rate, values in sorted(grouped.items())
        ]


class InvoiceSnapshot(DomainModel):
    schema_version: str = "1.0"
    invoice: Invoice
    calculated_totals: InvoiceTotals | None = None

    @model_validator(mode="after")
    def fill_calculated_totals(self) -> InvoiceSnapshot:
        if self.calculated_totals is None:
            self.calculated_totals = self.invoice.totals
        return self
