"""Persistent UI settings wrappers."""

from __future__ import annotations

import json
from typing import Any

from PyQt6.QtCore import QSettings

from app.ui.i18n import DEFAULT_LANGUAGE, normalize_language
from app.ui.presets import DEFAULT_ITEM_TEMPLATES, ItemTemplate

ORGANIZATION_NAME = "RyoukiF"
APPLICATION_NAME = "Invoice Pipeline"
LANGUAGE_KEY = "ui/language"
CONFIRM_FINALIZE_KEY = "workflow/confirm_finalize"
SELLER_PRESETS_KEY = "presets/sellers"
CUSTOMER_PRESETS_KEY = "presets/customers"
ITEM_TEMPLATES_KEY = "presets/item_templates"


class UiSettings:
    def __init__(self, settings: QSettings | None = None) -> None:
        self._settings = settings or QSettings(ORGANIZATION_NAME, APPLICATION_NAME)

    def language(self) -> str:
        value = self._settings.value(LANGUAGE_KEY, DEFAULT_LANGUAGE)
        return normalize_language(str(value))

    def set_language(self, language: str) -> None:
        self._settings.setValue(LANGUAGE_KEY, normalize_language(language))

    def confirm_finalize(self) -> bool:
        value = self._settings.value(CONFIRM_FINALIZE_KEY, True)
        if isinstance(value, bool):
            return value
        return str(value).lower() not in {"0", "false", "no", "off"}

    def set_confirm_finalize(self, enabled: bool) -> None:
        self._settings.setValue(CONFIRM_FINALIZE_KEY, enabled)

    def seller_presets(self) -> list[dict[str, Any]]:
        return self._read_list(SELLER_PRESETS_KEY)

    def customer_presets(self) -> list[dict[str, Any]]:
        return self._read_list(CUSTOMER_PRESETS_KEY)

    def save_seller_preset(self, party: dict[str, Any]) -> None:
        self._upsert_named(SELLER_PRESETS_KEY, party)

    def save_customer_preset(self, party: dict[str, Any]) -> None:
        self._upsert_named(CUSTOMER_PRESETS_KEY, party)

    def item_templates(self) -> list[ItemTemplate]:
        custom_templates = [
            _item_template_from_dict(data)
            for data in self._read_list(ITEM_TEMPLATES_KEY)
        ]
        return DEFAULT_ITEM_TEMPLATES + custom_templates

    def save_item_template(self, template: ItemTemplate) -> None:
        custom = [
            item
            for item in self._read_list(ITEM_TEMPLATES_KEY)
            if item.get("key") != template.key
        ]
        custom.append(_item_template_to_dict(template))
        self._write_list(ITEM_TEMPLATES_KEY, custom)

    def delete_item_template(self, key: str) -> None:
        custom = [
            item
            for item in self._read_list(ITEM_TEMPLATES_KEY)
            if item.get("key") != key
        ]
        self._write_list(ITEM_TEMPLATES_KEY, custom)

    def _upsert_named(self, key: str, party: dict[str, Any]) -> None:
        name = str(party.get("name", "")).strip()
        if not name:
            return
        values = [
            item
            for item in self._read_list(key)
            if str(item.get("name", "")).strip() != name
        ]
        values.append(party)
        self._write_list(key, values)

    def _read_list(self, key: str) -> list[dict[str, Any]]:
        raw_value = self._settings.value(key, "[]")
        try:
            value = json.loads(str(raw_value))
        except json.JSONDecodeError:
            return []
        if not isinstance(value, list):
            return []
        return [item for item in value if isinstance(item, dict)]

    def _write_list(self, key: str, values: list[dict[str, Any]]) -> None:
        self._settings.setValue(key, json.dumps(values, ensure_ascii=False))


def _item_template_from_dict(data: dict[str, Any]) -> ItemTemplate:
    return ItemTemplate(
        key=str(data.get("key", "")),
        label=str(data.get("label", "")),
        item_type=str(data.get("item_type", "service")),
        description=str(data.get("description", "")),
        quantity=str(data.get("quantity", "1.0")),
        unit=str(data.get("unit", "h")),
        unit_price=str(data.get("unit_price", "0.00")),
        vat_rate=str(data.get("vat_rate", "0.19")),
    )


def _item_template_to_dict(template: ItemTemplate) -> dict[str, str]:
    return {
        "key": template.key,
        "label": template.label,
        "item_type": template.item_type,
        "description": template.description,
        "quantity": template.quantity,
        "unit": template.unit,
        "unit_price": template.unit_price,
        "vat_rate": template.vat_rate,
    }
