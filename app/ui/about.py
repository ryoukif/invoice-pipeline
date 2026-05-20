"""About dialog metadata for the UI."""

from __future__ import annotations

import sys

from PyQt6.QtCore import QT_VERSION_STR, PYQT_VERSION_STR

from app import __version__

APP_NAME = "Invoice Pipeline"
AUTHOR = "RyoukiF"


def about_metadata() -> dict[str, str]:
    return {
        "app_name": APP_NAME,
        "author": AUTHOR,
        "version": __version__,
        "python": sys.version.split()[0],
        "qt": QT_VERSION_STR,
        "pyqt": PYQT_VERSION_STR,
    }
