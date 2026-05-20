"""Shared preset value objects."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ItemTemplate:
    key: str
    label: str
    item_type: str
    description: str
    quantity: str
    unit: str
    unit_price: str
    vat_rate: str


DEFAULT_ITEM_TEMPLATES = [
    ItemTemplate(
        key="sketch_sw",
        label="Sketch s/w 15 EUR",
        item_type="service",
        description="Sketch s/w",
        quantity="1.0",
        unit="h",
        unit_price="15.00",
        vat_rate="0.19",
    ),
    ItemTemplate(
        key="consulting_hour",
        label="Beratung 75 EUR/h",
        item_type="service",
        description="Beratung",
        quantity="1.0",
        unit="h",
        unit_price="75.00",
        vat_rate="0.19",
    ),
]
