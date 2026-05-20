from __future__ import annotations

import os
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from pydantic import ValidationError
from PyQt6.QtCore import QSettings, Qt
from PyQt6.QtWidgets import QApplication, QMessageBox

from app import __version__
from app.domain.models import Invoice, InvoiceStatus
from app.domain.presets import DEFAULT_ITEM_TEMPLATES, ItemTemplate
from app.services.invoice_service import InvoiceServiceError
from app.ui.invoice_form import InvoiceForm
from app.ui.item_table_model import InvoiceItemTableModel, normalize_decimal_input
from app.ui.main_window import InvoiceBrowserDialog, MainWindow, _messages_from_exception
from app.ui.presets import note_snippet_by_key, payment_snippet_by_key, tax_preset_by_key
from app.ui.settings import UiSettings

TEST_SETTINGS_DIR = Path("data") / "test-ui-settings"


@pytest.fixture(scope="session")
def qt_app() -> QApplication:
    application = QApplication.instance()
    if application is None:
        application = QApplication([])
    assert isinstance(application, QApplication)
    return application


def make_ui_settings() -> UiSettings:
    TEST_SETTINGS_DIR.mkdir(parents=True, exist_ok=True)
    settings = QSettings(
        str(TEST_SETTINGS_DIR / f"{uuid4()}.ini"),
        QSettings.Format.IniFormat,
    )
    settings.clear()
    return UiSettings(settings)


def test_item_table_model_adds_edits_and_removes_rows(qt_app: QApplication) -> None:
    model = InvoiceItemTableModel()

    model.add_empty_row()
    assert model.rowCount() == 1
    assert model.headerData(0, Qt.Orientation.Horizontal) == "Art"

    assert model.data(model.index(0, 0), Qt.ItemDataRole.DisplayRole) == "Dienstleistung"
    assert model.setData(model.index(0, 0), "Ware")
    assert model.setData(model.index(0, 1), "Notebook")
    assert model.setData(model.index(0, 2), "2.0")
    assert model.setData(model.index(0, 4), "75.00")

    assert model.data(model.index(0, 0), Qt.ItemDataRole.DisplayRole) == "Ware"
    assert model.data(model.index(0, 6), Qt.ItemDataRole.DisplayRole) == "150.00"
    assert model.data(model.index(0, 7), Qt.ItemDataRole.DisplayRole) == "178.50"
    assert model.items_as_dicts()[0]["item_type"] == "goods"
    assert model.items_as_dicts()[0]["description"] == "Notebook"

    model.set_vat_rate_for_all_rows("0.07")
    assert model.data(model.index(0, 5), Qt.ItemDataRole.DisplayRole) == "0.07"
    assert model.data(model.index(0, 7), Qt.ItemDataRole.DisplayRole) == "160.50"

    model.remove_row(0)
    assert model.rowCount() == 0

    model.set_vat_rate_for_all_rows("0.00")
    model.add_empty_row()
    assert model.data(model.index(0, 5), Qt.ItemDataRole.DisplayRole) == "0.00"


def test_item_table_model_calculates_totals_before_description(qt_app: QApplication) -> None:
    model = InvoiceItemTableModel()
    model.add_empty_row()

    model.setData(model.index(0, 2), "3")
    model.setData(model.index(0, 4), "100.00")

    assert model.data(model.index(0, 6), Qt.ItemDataRole.DisplayRole) == "300.00"
    assert model.data(model.index(0, 7), Qt.ItemDataRole.DisplayRole) == "357.00"


def test_item_table_model_accepts_comma_decimal_inputs(qt_app: QApplication) -> None:
    model = InvoiceItemTableModel()
    model.add_empty_row()

    model.setData(model.index(0, 1), "Beratung")
    model.setData(model.index(0, 2), "1,5")
    model.setData(model.index(0, 4), "10,50")
    model.setData(model.index(0, 5), "0,19")

    assert model.data(model.index(0, 6), Qt.ItemDataRole.DisplayRole) == "15.75"
    assert model.data(model.index(0, 7), Qt.ItemDataRole.DisplayRole) == "18.74"
    assert model.items_as_dicts()[0]["quantity"] == "1.5"
    assert model.items_as_dicts()[0]["unit_price"] == "10.50"
    assert model.items_as_dicts()[0]["vat_rate"] == "0.19"


def test_decimal_input_helper_normalizes_comma_values() -> None:
    assert normalize_decimal_input("12,50") == "12.50"


def test_item_table_model_sets_unit_from_item_type(qt_app: QApplication) -> None:
    model = InvoiceItemTableModel()
    model.add_empty_row()

    model.setData(model.index(0, 0), "Ware")
    assert model.data(model.index(0, 3), Qt.ItemDataRole.DisplayRole) == "Stk."

    model.setData(model.index(0, 0), "Dienstleistung")
    assert model.data(model.index(0, 3), Qt.ItemDataRole.DisplayRole) == "h"


def test_invoice_form_collects_invoice_data(qt_app: QApplication) -> None:
    form = InvoiceForm()
    form.customer_name.setText("Muster GmbH")
    form.customer_street.setText("Kundenweg 5")
    form.customer_postal_code.setText("54321")
    form.customer_city.setText("Kundenstadt")
    form.seller_phone.setText("+49 30 123456")
    form.seller_bic.setText("BYLADEM1001")
    form.seller_logo_path.setText("C:/logos/studio.png")
    form.item_model.setData(form.item_model.index(0, 0), "Dienstleistung")
    form.item_model.setData(form.item_model.index(0, 1), "Beratung")
    form.item_model.setData(form.item_model.index(0, 2), "2.0")
    form.item_model.setData(form.item_model.index(0, 4), "75.00")
    form.currency_combo.setCurrentText("CHF")

    data = form.collect_invoice_data()

    assert data["seller"]["name"] == "Beispiel Studio"
    assert data["seller"]["phone"] == "+49 30 123456"
    assert data["seller"]["bic"] == "BYLADEM1001"
    assert data["seller"]["logo_path"] == "C:/logos/studio.png"
    assert data["customer"]["name"] == "Muster GmbH"
    assert "tax_id" in data["seller"]
    assert data["items"][0]["item_type"] == "service"
    assert data["items"][0]["unit_price"] == "75.00"
    assert data["currency"] == "CHF"


def test_invoice_form_ignores_blank_default_item(qt_app: QApplication) -> None:
    form = InvoiceForm()

    data = form.collect_invoice_data()

    assert data["items"] == []


def test_invoice_form_keeps_blank_country_optional(qt_app: QApplication) -> None:
    form = InvoiceForm()

    data = form.collect_invoice_data()

    assert form.seller_country.text() == ""
    assert form.customer_country.text() == ""
    assert data["seller"]["address"]["country"] is None
    assert data["customer"]["address"]["country"] is None


def test_invoice_form_keeps_partially_filled_item_for_validation(qt_app: QApplication) -> None:
    form = InvoiceForm()
    form.item_model.setData(form.item_model.index(0, 4), "75.00")

    data = form.collect_invoice_data()

    assert len(data["items"]) == 1
    assert data["items"][0]["description"] == ""


def test_invoice_form_uses_sidebar_pages(qt_app: QApplication) -> None:
    form = InvoiceForm()

    assert form.page_titles() == [
        "Verkäufer",
        "Kunde",
        "Rechnung",
        "Positionen",
        "Zahlung & Notizen",
    ]
    assert form.pages.count() == 5

    form.navigation.setCurrentRow(3)

    assert form.pages.currentIndex() == 3


def test_invoice_form_defaults_to_small_business_tax_preset(qt_app: QApplication) -> None:
    form = InvoiceForm()

    assert form.tax_preset_combo.currentData() == "small_business"
    assert form.item_model.data(form.item_model.index(0, 5), Qt.ItemDataRole.DisplayRole) == "0.00"
    assert "Kleinunternehmerleistung steuerfrei" in form.notes_edit.toPlainText()


def test_invoice_form_switches_to_english(qt_app: QApplication) -> None:
    form = InvoiceForm()

    form.set_language("en")

    assert form.page_titles() == [
        "Seller",
        "Customer",
        "Invoice",
        "Line Items",
        "Payment & Notes",
    ]
    assert form.add_item_button.text() == "Add Item"
    assert form.validation_group.title() == "Validation"
    assert form.item_model.headerData(0, Qt.Orientation.Horizontal) == "Type"
    assert form.item_model.headerData(1, Qt.Orientation.Horizontal) == "Description"
    assert form.tax_preset_combo.itemText(1) == "Reduced 7%"
    assert form.payment_snippet_combo.itemText(0) == "Payment due in 14 days"
    visible_labels = [label.text() for label, *_ in form._field_labels]
    assert "Phone" in visible_labels


def test_tax_identifier_details_are_tooltips(qt_app: QApplication) -> None:
    form = InvoiceForm()

    visible_labels = [label.text() for label, *_ in form._field_labels]

    assert "Steuer-Nr." in visible_labels
    assert "USt-IdNr." in visible_labels
    assert all("über 250" not in text for text in visible_labels)
    assert all("optional" not in text.lower() for text in visible_labels)
    assert form.seller_tax_id.toolTip() == "Für Rechnungen über 250 EUR erforderlich."
    assert form.seller_vat_id.toolTip() == "Optional."

    form.set_language("en")

    visible_labels = [label.text() for label, *_ in form._field_labels]
    assert "Tax number" in visible_labels
    assert "VAT ID" in visible_labels
    assert form.seller_tax_id.toolTip() == "Required for invoices over EUR 250."
    assert form.seller_vat_id.toolTip() == "Optional."


def test_invoice_form_applies_tax_preset(qt_app: QApplication) -> None:
    form = InvoiceForm()
    form.item_model.setData(form.item_model.index(0, 1), "Beratung")

    form.apply_tax_preset(tax_preset_by_key("small_business"))

    assert form.item_model.data(form.item_model.index(0, 5), Qt.ItemDataRole.DisplayRole) == "0.00"
    assert form.item_model.data(form.item_model.index(0, 7), Qt.ItemDataRole.DisplayRole) == "0.00"
    assert "14 Tagen" in form.payment_terms_edit.toPlainText()
    assert "Kleinunternehmerleistung steuerfrei" in form.notes_edit.toPlainText()
    assert "keine Umsatzsteuer ausgewiesen" in form.notes_edit.toPlainText()


def test_invoice_form_applies_payment_and_note_snippets(qt_app: QApplication) -> None:
    form = InvoiceForm()

    form.apply_payment_snippet(payment_snippet_by_key("payment_due_30"))
    form.apply_note_snippet(note_snippet_by_key("note_questions"))

    assert "30 Tagen" in form.payment_terms_edit.toPlainText()
    assert "Rückfragen" in form.notes_edit.toPlainText()

    form.apply_payment_snippet(payment_snippet_by_key("payment_cash"))

    assert "bar erhalten" in form.payment_terms_edit.toPlainText()

    form.apply_payment_snippet(payment_snippet_by_key("payment_paypal_received"))

    assert "PayPal erhalten" in form.payment_terms_edit.toPlainText()


def test_invoice_form_saves_and_loads_party_presets(qt_app: QApplication) -> None:
    settings = make_ui_settings()
    store = FakePresetStore()
    form = InvoiceForm(ui_settings=settings, preset_store=store)
    form.seller_phone.setText("+49 30 123456")
    form.seller_bic.setText("BYLADEM1001")
    form.seller_logo_path.setText("C:/logos/studio.png")
    form.save_seller_button.click()
    form.seller_phone.clear()
    form.seller_bic.clear()
    form.seller_logo_path.clear()
    form.load_seller_button.click()

    assert form.seller_phone.text() == "+49 30 123456"
    assert form.seller_bic.text() == "BYLADEM1001"
    assert form.seller_logo_path.text() == "C:/logos/studio.png"
    form.delete_seller_button.click()
    assert store.sellers == []
    assert form.seller_preset_combo.count() == 0

    form.customer_name.setText("Neue Kundin")
    form.customer_street.setText("Neue Straße 1")
    form.customer_postal_code.setText("10115")
    form.customer_city.setText("Berlin")

    form.save_customer_button.click()
    form.customer_name.clear()
    form.customer_street.clear()
    form.load_customer_button.click()

    assert form.customer_name.text() == "Neue Kundin"
    assert form.customer_street.text() == "Neue Straße 1"
    form.delete_customer_button.click()
    assert store.customers == []
    assert form.customer_preset_combo.count() == 0


def test_invoice_form_selects_seller_logo(qt_app: QApplication) -> None:
    form = InvoiceForm()

    with patch(
        "app.ui.invoice_form.QFileDialog.getOpenFileName",
        return_value=("C:/logos/studio.png", "Images (*.png *.jpg *.jpeg *.pdf)"),
    ):
        form.seller_logo_browse_button.click()

    assert form.seller_logo_path.text() == "C:/logos/studio.png"


def test_invoice_form_applies_and_saves_item_templates(qt_app: QApplication) -> None:
    settings = make_ui_settings()
    store = FakePresetStore()
    form = InvoiceForm(ui_settings=settings, preset_store=store)

    form.item_template_combo.setCurrentIndex(form.item_template_combo.findData("sketch_sw"))
    form.apply_item_template_button.click()

    assert form.item_model.data(form.item_model.index(0, 1), Qt.ItemDataRole.DisplayRole) == "Sketch s/w"
    assert form.item_model.data(form.item_model.index(0, 4), Qt.ItemDataRole.DisplayRole) == "15.00"

    form.item_model.setData(form.item_model.index(0, 1), "Farbskizze")
    form.item_model.setData(form.item_model.index(0, 4), "25.00")
    form.save_item_template_button.click()

    assert any(template.description == "Farbskizze" for template in store.list_item_templates())


def test_invoice_form_tax_combo_applies_immediately_and_notes_once(qt_app: QApplication) -> None:
    form = InvoiceForm()
    form.item_model.setData(form.item_model.index(0, 1), "Beratung")
    form.notes_edit.setPlainText("Eigene Notiz")

    form.tax_preset_combo.setCurrentIndex(2)
    form.tax_preset_combo.setCurrentIndex(1)
    form.tax_preset_combo.setCurrentIndex(1)

    assert form.item_model.data(form.item_model.index(0, 5), Qt.ItemDataRole.DisplayRole) == "0.07"
    assert "Eigene Notiz" in form.notes_edit.toPlainText()
    assert "Umsatzsteuerfreie Leistung." not in form.notes_edit.toPlainText()
    assert form.notes_edit.toPlainText().count("Ermäßigter Umsatzsteuersatz.") == 1


def test_main_window_save_preview_and_finalize_call_service(qt_app: QApplication) -> None:
    service = FakeInvoiceService()
    settings = make_ui_settings()
    settings.set_confirm_finalize(False)
    window = MainWindow(service=service, ui_settings=settings)
    window.form.customer_name.setText("Muster GmbH")

    with patch("app.ui.main_window.QMessageBox.information"):
        window.save_draft()
        window.preview_pdf()
        window.finalize_invoice()

    assert service.calls == ["create_draft", "save_draft", "create_draft", "preview", "create_draft", "finalize"]


def test_main_window_owns_workflow_actions(qt_app: QApplication) -> None:
    window = MainWindow(service=FakeInvoiceService(), ui_settings=make_ui_settings())

    assert window.load_draft_button.text() == "Rechnungen öffnen"
    assert window.save_draft_button.text() == "Entwurf speichern"
    assert window.preview_button.text() == "PDF-Vorschau erzeugen"
    assert window.finalize_button.text() == "Finalisieren"
    assert window.database_menu.title() == "Datenbank"
    assert window.save_database_action.text() == "Speichern unter"
    assert window.open_database_action.text() == "Laden"
    assert window.new_database_action.text() == "Neu erstellen"
    assert not hasattr(window.form, "save_draft_button")


def test_main_window_switches_language_and_persists_setting(qt_app: QApplication) -> None:
    settings = make_ui_settings()
    window = MainWindow(service=FakeInvoiceService(), ui_settings=settings)

    window.set_language("en")

    assert settings.language() == "en"
    assert window.options_menu.title() == "Options"
    assert window.language_menu.title() == "Language"
    assert window.save_draft_button.text() == "Save Draft"
    assert window.form.page_titles()[0] == "Seller"


def test_main_window_no_longer_uses_global_presets_menu(qt_app: QApplication) -> None:
    window = MainWindow(service=FakeInvoiceService(), ui_settings=make_ui_settings())

    assert not hasattr(window, "presets_menu")


def test_main_window_about_text_contains_metadata(qt_app: QApplication) -> None:
    window = MainWindow(service=FakeInvoiceService(), ui_settings=make_ui_settings())

    about_text = window.about_text()

    assert "Invoice Pipeline" in about_text
    assert "RyoukiF" in about_text
    assert __version__ in about_text
    assert "Python" in about_text
    assert "Qt" in about_text


def test_finalize_confirmation_cancel_prevents_service_call(qt_app: QApplication) -> None:
    service = FakeInvoiceService()
    settings = make_ui_settings()
    settings.set_confirm_finalize(True)
    window = MainWindow(service=service, ui_settings=settings)

    with patch(
        "app.ui.main_window.QMessageBox.question",
        return_value=QMessageBox.StandardButton.No,
    ):
        window.finalize_invoice()

    assert service.calls == ["create_draft"]


def test_finalize_without_confirmation_calls_service(qt_app: QApplication) -> None:
    service = FakeInvoiceService()
    settings = make_ui_settings()
    settings.set_confirm_finalize(False)
    window = MainWindow(service=service, ui_settings=settings)

    with patch("app.ui.main_window.QMessageBox.information"):
        window.finalize_invoice()

    assert service.calls == ["create_draft", "finalize"]


def test_main_window_shows_service_errors(qt_app: QApplication) -> None:
    service = FakeInvoiceService(raise_on_save=True)
    window = MainWindow(service=service, ui_settings=make_ui_settings())

    with patch("app.ui.main_window.QMessageBox.warning"):
        window.save_draft()

    assert "save failed" in window.form.errors.toPlainText()


def test_main_window_explains_missing_line_item_description(qt_app: QApplication) -> None:
    form = InvoiceForm()
    form.customer_name.setText("Muster GmbH")
    form.customer_street.setText("Kundenweg 5")
    form.customer_postal_code.setText("54321")
    form.customer_city.setText("Kundenstadt")
    form.item_model.setData(form.item_model.index(0, 4), "75.00")

    payload = form.collect_invoice_data()
    payload["status"] = InvoiceStatus.DRAFT.value
    payload["invoice_number"] = None

    with pytest.raises(ValidationError) as exc_info:
        Invoice.model_validate(payload)

    messages = _messages_from_exception(exc_info.value)
    assert messages == ["Position 1: Beschreibung fehlt."]


def test_invoice_browser_lists_invoice_numbers(qt_app: QApplication) -> None:
    record = SimpleNamespace(
        id=5,
        invoice_number="2026-0001",
        status=InvoiceStatus.FINAL,
        customer_name="Muster GmbH",
        issue_date="2026-05-20",
        currency="EUR",
        archive_path="output/2026/2026-0001_muster_gmbh",
    )
    dialog = InvoiceBrowserDialog([record], "de")

    assert dialog.table.item(0, 1).text() == "2026-0001"
    assert dialog.selected_invoice_id() == 5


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

    def list_invoices(self) -> list[object]:
        self.calls.append("list_invoices")
        return []

    def load_invoice(self, invoice_id: int) -> object:
        self.calls.append("load_invoice")
        return {"invoice_id": invoice_id}

    def list_seller_presets(self) -> list[dict[str, object]]:
        return []

    def list_customer_presets(self) -> list[dict[str, object]]:
        return []

    def list_item_templates(self) -> list[ItemTemplate]:
        return list(DEFAULT_ITEM_TEMPLATES)


class FakePresetStore:
    def __init__(self) -> None:
        self.sellers: list[dict[str, object]] = []
        self.customers: list[dict[str, object]] = []
        self.templates = list(DEFAULT_ITEM_TEMPLATES)

    def list_seller_presets(self) -> list[dict[str, object]]:
        return self.sellers

    def list_customer_presets(self) -> list[dict[str, object]]:
        return self.customers

    def save_seller_preset(self, party: dict[str, object]) -> None:
        self.sellers = [item for item in self.sellers if item.get("name") != party.get("name")]
        self.sellers.append(party)

    def save_customer_preset(self, party: dict[str, object]) -> None:
        self.customers = [item for item in self.customers if item.get("name") != party.get("name")]
        self.customers.append(party)

    def delete_seller_preset(self, name: str) -> None:
        self.sellers = [item for item in self.sellers if item.get("name") != name]

    def delete_customer_preset(self, name: str) -> None:
        self.customers = [item for item in self.customers if item.get("name") != name]

    def list_item_templates(self) -> list[ItemTemplate]:
        return self.templates

    def save_item_template(self, template: ItemTemplate) -> None:
        self.templates = [item for item in self.templates if item.key != template.key]
        self.templates.append(template)

    def delete_item_template(self, key: str) -> None:
        self.templates = [item for item in self.templates if item.key != key]
