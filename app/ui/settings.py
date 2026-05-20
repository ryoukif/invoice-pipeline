"""Persistent UI settings wrappers."""

from __future__ import annotations

from PyQt6.QtCore import QSettings

from app.ui.i18n import DEFAULT_LANGUAGE, normalize_language

ORGANIZATION_NAME = "RyoukiF"
APPLICATION_NAME = "Invoice Pipeline"
LANGUAGE_KEY = "ui/language"
CONFIRM_FINALIZE_KEY = "workflow/confirm_finalize"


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
