"""Persistent UI settings wrappers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from PyQt6.QtCore import QSettings

from app.config import DATA_DIR
from app.domain.presets import ItemTemplate
from app.ui.i18n import DEFAULT_LANGUAGE, normalize_language

ORGANIZATION_NAME = "RyoukiF"
APPLICATION_NAME = "Invoice Pipeline"
LANGUAGE_KEY = "ui/language"
CONFIRM_FINALIZE_KEY = "workflow/confirm_finalize"
SELLER_PRESETS_KEY = "presets/sellers"
CUSTOMER_PRESETS_KEY = "presets/customers"
ITEM_TEMPLATES_KEY = "presets/item_templates"
DATABASE_PATH_KEY = "storage/database_path"
LAST_STORAGE_PATH_KEY = "storage/last_path"
LAST_ITEM_TEMPLATE_KEY = "ui/last_item_template"
DEFAULT_DB_PATH = DATA_DIR / ("invoice_pipeline.sqlite" + "3")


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

    def database_path(self) -> Path:
        value = self._settings.value(DATABASE_PATH_KEY, str(DEFAULT_DB_PATH))
        return Path(str(value))

    def set_database_path(self, path: Path) -> None:
        self._settings.setValue(DATABASE_PATH_KEY, str(path))
        self.set_last_storage_path(path.parent)

    def last_storage_path(self) -> Path:
        value = self._settings.value(LAST_STORAGE_PATH_KEY, str(DATA_DIR))
        return Path(str(value))

    def set_last_storage_path(self, path: Path) -> None:
        self._settings.setValue(LAST_STORAGE_PATH_KEY, str(path))

    def last_item_template_key(self) -> str | None:
        value = self._settings.value(LAST_ITEM_TEMPLATE_KEY, "")
        key = str(value)
        return key or None

    def set_last_item_template_key(self, key: str) -> None:
        self._settings.setValue(LAST_ITEM_TEMPLATE_KEY, key)

    def legacy_seller_presets(self) -> list[dict[str, Any]]:
        return self._read_list(SELLER_PRESETS_KEY)

    def legacy_customer_presets(self) -> list[dict[str, Any]]:
        return self._read_list(CUSTOMER_PRESETS_KEY)

    def legacy_item_templates(self) -> list[ItemTemplate]:
        return [
            _item_template_from_dict(data)
            for data in self._read_list(ITEM_TEMPLATES_KEY)
        ]

    def clear_legacy_presets(self) -> None:
        self._settings.remove(SELLER_PRESETS_KEY)
        self._settings.remove(CUSTOMER_PRESETS_KEY)
        self._settings.remove(ITEM_TEMPLATES_KEY)

    def _read_list(self, key: str) -> list[dict[str, Any]]:
        raw_value = self._settings.value(key, "[]")
        try:
            value = json.loads(str(raw_value))
        except json.JSONDecodeError:
            return []
        if not isinstance(value, list):
            return []
        return [item for item in value if isinstance(item, dict)]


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
