"""PyQt application entry point."""

from __future__ import annotations

import sys

from PyQt6.QtWidgets import QApplication

from app.ui.main_window import create_main_window


def main() -> int:
    application = QApplication(sys.argv)
    window = create_main_window()
    window.show()
    return application.exec()


if __name__ == "__main__":
    raise SystemExit(main())
