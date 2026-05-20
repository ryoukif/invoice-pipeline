from __future__ import annotations

import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication

from app.services.invoice_service import InvoiceServiceError
from app.ui.invoice_form import InvoiceForm
from app.ui.item_table_model import InvoiceItemTableModel
from app.ui.main_window import MainWindow


@pytest.fixture(scope="session")
def qt_app() -> QApplication:
    application = QApplication.instance()
    if application is None:
        application = QApplication([])
    assert isinstance(application, QApplication)
    return application


def test_item_table_model_adds_edits_and_removes_rows(qt_app: QApplication) -> None:
    model = InvoiceItemTableModel()

    model.add_empty_row()
    assert model.rowCount() == 1

    assert model.setData(model.index(0, 0), "Beratung")
    assert model.setData(model.index(0, 1), "2.0")
    assert model.setData(model.index(0, 3), "75.00")

    assert model.data(model.index(0, 5), Qt.ItemDataRole.DisplayRole) == "150.00"
    assert model.items_as_dicts()[0]["description"] == "Beratung"

    model.remove_row(0)
    assert model.rowCount() == 0


def test_invoice_form_collects_invoice_data(qt_app: QApplication) -> None:
    form = InvoiceForm()
    form.customer_name.setText("Muster GmbH")
    form.customer_street.setText("Kundenweg 5")
    form.customer_postal_code.setText("54321")
    form.customer_city.setText("Kundenstadt")
    form.item_model.setData(form.item_model.index(0, 0), "Beratung")
    form.item_model.setData(form.item_model.index(0, 1), "2.0")
    form.item_model.setData(form.item_model.index(0, 3), "75.00")

    data = form.collect_invoice_data()

    assert data["seller"]["name"] == "Beispiel Studio"
    assert data["customer"]["name"] == "Muster GmbH"
    assert data["items"][0]["unit_price"] == "75.00"
    assert data["currency"] == "EUR"


def test_invoice_form_ignores_blank_default_item(qt_app: QApplication) -> None:
    form = InvoiceForm()

    data = form.collect_invoice_data()

    assert data["items"] == []


def test_invoice_form_uses_sidebar_pages(qt_app: QApplication) -> None:
    form = InvoiceForm()

    assert form.page_titles() == [
        "Verkaeufer",
        "Kunde",
        "Rechnung",
        "Positionen",
        "Zahlung & Notizen",
    ]
    assert form.pages.count() == 5

    form.navigation.setCurrentRow(3)

    assert form.pages.currentIndex() == 3


def test_main_window_save_preview_and_finalize_call_service(qt_app: QApplication) -> None:
    service = FakeInvoiceService()
    window = MainWindow(service=service)
    window.form.customer_name.setText("Muster GmbH")

    with patch("app.ui.main_window.QMessageBox.information"):
        window.save_draft()
        window.preview_pdf()
        window.finalize_invoice()

    assert service.calls == ["create_draft", "save_draft", "create_draft", "preview", "create_draft", "finalize"]


def test_main_window_owns_workflow_actions(qt_app: QApplication) -> None:
    window = MainWindow(service=FakeInvoiceService())

    assert window.load_draft_button.text() == "Rechnung laden"
    assert window.save_draft_button.text() == "Entwurf speichern"
    assert window.preview_button.text() == "PDF-Vorschau erzeugen"
    assert window.finalize_button.text() == "Finalisieren"
    assert not hasattr(window.form, "save_draft_button")


def test_main_window_shows_service_errors(qt_app: QApplication) -> None:
    service = FakeInvoiceService(raise_on_save=True)
    window = MainWindow(service=service)

    with patch("app.ui.main_window.QMessageBox.warning"):
        window.save_draft()

    assert "save failed" in window.form.errors.toPlainText()


def test_ui_modules_do_not_import_storage_or_rendering_internals() -> None:
    ui_dir = Path("app") / "ui"
    forbidden = ("sqlite3", "jinja2", "subprocess", "app.storage", "app.rendering")

    for path in ui_dir.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert not any(pattern in text for pattern in forbidden), path


class FakeInvoiceService:
    def __init__(self, raise_on_save: bool = False) -> None:
        self.raise_on_save = raise_on_save
        self.calls: list[str] = []

    def create_draft(self, data: dict[str, object]) -> object:
        self.calls.append("create_draft")
        return {"draft": data}

    def save_draft(self, draft: object) -> int:
        self.calls.append("save_draft")
        if self.raise_on_save:
            raise InvoiceServiceError("save failed")
        return 7

    def render_preview_pdf(self, draft: object) -> Path:
        self.calls.append("preview")
        return Path("build") / "preview.pdf"

    def finalize_invoice(self, draft: object) -> object:
        self.calls.append("finalize")
        return SimpleNamespace(
            snapshot=SimpleNamespace(invoice=SimpleNamespace(invoice_number="2026-0001")),
            pdf_path=Path("output") / "2026-0001.pdf",
        )
