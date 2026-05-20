"""Invoice entry form widgets."""

from __future__ import annotations

from datetime import date
from typing import Any

from PyQt6.QtCore import QDate
from PyQt6.QtWidgets import (
    QCheckBox,
    QDateEdit,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QLayout,
    QPushButton,
    QPlainTextEdit,
    QSizePolicy,
    QStackedWidget,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from app.domain.models import Invoice
from app.ui.i18n import DEFAULT_LANGUAGE, normalize_language, translate
from app.ui.item_table_model import InvoiceItemTableModel
from app.ui.presets import InvoicePreset, TextSnippet


class InvoiceForm(QWidget):
    PAGE_KEYS = [
        "page_seller",
        "page_customer",
        "page_invoice",
        "page_items",
        "page_payment",
    ]

    def __init__(self, language: str = DEFAULT_LANGUAGE) -> None:
        super().__init__()
        self.language = normalize_language(language)
        self.item_model = InvoiceItemTableModel(language=language)
        self._build_ui()
        self.add_item()

    def collect_invoice_data(self) -> dict[str, Any]:
        service_date = None
        if self.service_date_enabled.isChecked():
            service_date = self.service_date_edit.date().toPyDate().isoformat()

        return {
            "seller": {
                "name": self.seller_name.text().strip(),
                "address": {
                    "street": self.seller_street.text().strip(),
                    "postal_code": self.seller_postal_code.text().strip(),
                    "city": self.seller_city.text().strip(),
                    "country": self.seller_country.text().strip() or "DE",
                },
                "email": self.seller_email.text().strip() or None,
                "vat_id": self.seller_vat_id.text().strip() or None,
                "iban": self.seller_iban.text().strip() or None,
            },
            "customer": {
                "name": self.customer_name.text().strip(),
                "address": {
                    "street": self.customer_street.text().strip(),
                    "postal_code": self.customer_postal_code.text().strip(),
                    "city": self.customer_city.text().strip(),
                    "country": self.customer_country.text().strip() or "DE",
                },
                "email": self.customer_email.text().strip() or None,
                "vat_id": self.customer_vat_id.text().strip() or None,
            },
            "issue_date": self.issue_date_edit.date().toPyDate().isoformat(),
            "service_date": service_date,
            "items": self.item_model.items_as_dicts(),
            "payment_terms": self.payment_terms_edit.toPlainText().strip() or None,
            "notes": self.notes_edit.toPlainText().strip() or None,
            "buyer_reference": self.buyer_reference.text().strip() or None,
            "currency": "EUR",
        }

    def set_invoice(self, invoice: Invoice) -> None:
        self.seller_name.setText(invoice.seller.name)
        self.seller_street.setText(invoice.seller.address.street)
        self.seller_postal_code.setText(invoice.seller.address.postal_code)
        self.seller_city.setText(invoice.seller.address.city)
        self.seller_country.setText(invoice.seller.address.country)
        self.seller_email.setText(invoice.seller.email or "")
        self.seller_vat_id.setText(invoice.seller.vat_id or "")
        self.seller_iban.setText(invoice.seller.iban or "")

        self.customer_name.setText(invoice.customer.name)
        self.customer_street.setText(invoice.customer.address.street)
        self.customer_postal_code.setText(invoice.customer.address.postal_code)
        self.customer_city.setText(invoice.customer.address.city)
        self.customer_country.setText(invoice.customer.address.country)
        self.customer_email.setText(invoice.customer.email or "")
        self.customer_vat_id.setText(invoice.customer.vat_id or "")

        self.issue_date_edit.setDate(_qdate(invoice.issue_date))
        self.service_date_enabled.setChecked(invoice.service_date is not None)
        if invoice.service_date is not None:
            self.service_date_edit.setDate(_qdate(invoice.service_date))
        self.buyer_reference.setText(invoice.buyer_reference or "")
        self.payment_terms_edit.setPlainText(invoice.payment_terms or "")
        self.notes_edit.setPlainText(invoice.notes or "")
        self.item_model.set_items(invoice.items)

    def add_item(self) -> None:
        self.item_model.add_empty_row()

    def remove_selected_item(self) -> None:
        selection = self.items_view.selectionModel()
        if selection is None or not selection.hasSelection():
            return
        row = selection.selectedRows()[0].row()
        self.item_model.remove_row(row)

    def show_errors(self, messages: list[str]) -> None:
        self.errors.setPlainText("\n".join(messages))

    def clear_errors(self) -> None:
        self.errors.clear()

    def apply_invoice_preset(self, preset: InvoicePreset) -> None:
        self.item_model.set_vat_rate_for_all_rows(preset.vat_rate)
        self.payment_terms_edit.setPlainText(preset.payment_terms)
        self.notes_edit.setPlainText(preset.notes)

    def apply_text_snippet(self, snippet: TextSnippet) -> None:
        if snippet.target == "payment_terms":
            self.payment_terms_edit.setPlainText(snippet.text)
        else:
            self.notes_edit.setPlainText(snippet.text)

    def page_titles(self) -> list[str]:
        return [
            self.navigation.item(index).text()
            for index in range(self.navigation.count())
        ]

    def set_language(self, language: str) -> None:
        self.language = normalize_language(language)
        self.retranslate()

    def retranslate(self) -> None:
        for index, key in enumerate(self.PAGE_KEYS):
            self.navigation.item(index).setText(self.tr_ui(key))

        self.service_date_enabled.setText(self.tr_ui("service_date_enabled"))
        self.item_model.set_language(self.language)
        self.add_item_button.setText(self.tr_ui("item_add"))
        self.remove_item_button.setText(self.tr_ui("item_remove"))
        self.items_title.setText(self.tr_ui("section_items"))
        self.payment_terms_label.setText(self.tr_ui("section_payment_terms"))
        self.notes_label.setText(self.tr_ui("section_notes"))
        self.validation_group.setTitle(self.tr_ui("section_validation"))

        for label, key in self._field_labels:
            label.setText(self.tr_ui(key))

    def tr_ui(self, key: str) -> str:
        return translate(self.language, key)

    def _build_ui(self) -> None:
        self.seller_name = QLineEdit("Beispiel Studio")
        self.seller_street = QLineEdit("Musterstrasse 1")
        self.seller_postal_code = QLineEdit("12345")
        self.seller_city = QLineEdit("Musterstadt")
        self.seller_country = QLineEdit("DE")
        self.seller_email = QLineEdit("rechnung@example.com")
        self.seller_vat_id = QLineEdit("DE123456789")
        self.seller_iban = QLineEdit("")

        self.customer_name = QLineEdit()
        self.customer_street = QLineEdit()
        self.customer_postal_code = QLineEdit()
        self.customer_city = QLineEdit()
        self.customer_country = QLineEdit("DE")
        self.customer_email = QLineEdit()
        self.customer_vat_id = QLineEdit()

        self.issue_date_edit = QDateEdit(QDate.currentDate())
        self.issue_date_edit.setCalendarPopup(True)
        self.service_date_enabled = QCheckBox("Leistungsdatum setzen")
        self.service_date_edit = QDateEdit(QDate.currentDate())
        self.service_date_edit.setCalendarPopup(True)
        self.service_date_edit.setEnabled(False)
        self.service_date_enabled.toggled.connect(self.service_date_edit.setEnabled)
        self.buyer_reference = QLineEdit()

        self.payment_terms_edit = QPlainTextEdit()
        self.payment_terms_edit.setPlainText(
            "Bitte ueberweisen Sie den Rechnungsbetrag innerhalb von 14 Tagen."
        )
        self.notes_edit = QPlainTextEdit()
        self.errors = QPlainTextEdit()
        self.errors.setReadOnly(True)
        self.errors.setMaximumHeight(90)

        self.items_view = QTableView()
        self.items_view.setModel(self.item_model)
        self.items_view.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.items_view.horizontalHeader().setStretchLastSection(True)
        self.add_item_button = QPushButton("Position hinzufuegen")
        self.remove_item_button = QPushButton("Position entfernen")
        self.add_item_button.clicked.connect(self.add_item)
        self.remove_item_button.clicked.connect(self.remove_selected_item)

        self.navigation = QListWidget()
        self.navigation.addItems([self.tr_ui(key) for key in self.PAGE_KEYS])
        self.navigation.setFixedWidth(170)
        self.navigation.setCurrentRow(0)

        self.pages = QStackedWidget()
        self.pages.addWidget(_page(self._seller_layout()))
        self.pages.addWidget(_page(self._customer_layout()))
        self.pages.addWidget(_page(self._invoice_layout()))
        self.pages.addWidget(self._items_page())
        self.pages.addWidget(self._payment_page())
        self.pages.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.navigation.currentRowChanged.connect(self.pages.setCurrentIndex)

        layout = QVBoxLayout(self)
        content_layout = QHBoxLayout()
        content_layout.addWidget(self.navigation)
        content_layout.addWidget(self.pages, stretch=1)
        layout.addLayout(content_layout, stretch=1)
        self.validation_group = _group(self.tr_ui("section_validation"), _widget_layout(self.errors))
        layout.addWidget(self.validation_group)
        self.retranslate()

    def _seller_layout(self) -> QFormLayout:
        layout = QFormLayout()
        self._field_labels: list[tuple[QLabel, str]] = []
        self._add_form_row(layout, "field_name", self.seller_name)
        self._add_form_row(layout, "field_street", self.seller_street)
        self._add_form_row(layout, "field_postal_code", self.seller_postal_code)
        self._add_form_row(layout, "field_city", self.seller_city)
        self._add_form_row(layout, "field_country", self.seller_country)
        self._add_form_row(layout, "field_email", self.seller_email)
        self._add_form_row(layout, "field_vat_id", self.seller_vat_id)
        self._add_form_row(layout, "field_iban", self.seller_iban)
        return layout

    def _customer_layout(self) -> QFormLayout:
        layout = QFormLayout()
        self._add_form_row(layout, "field_name", self.customer_name)
        self._add_form_row(layout, "field_street", self.customer_street)
        self._add_form_row(layout, "field_postal_code", self.customer_postal_code)
        self._add_form_row(layout, "field_city", self.customer_city)
        self._add_form_row(layout, "field_country", self.customer_country)
        self._add_form_row(layout, "field_email", self.customer_email)
        self._add_form_row(layout, "field_vat_id", self.customer_vat_id)
        return layout

    def _invoice_layout(self) -> QFormLayout:
        layout = QFormLayout()
        self._add_form_row(layout, "field_issue_date", self.issue_date_edit)
        service_date_row = QHBoxLayout()
        service_date_row.addWidget(self.service_date_enabled)
        service_date_row.addWidget(self.service_date_edit)
        self._add_form_row(layout, "field_service", service_date_row)
        self._add_form_row(layout, "field_buyer_reference", self.buyer_reference)
        return layout

    def _items_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        self.items_title = QLabel()
        layout.addWidget(self.items_title)
        layout.addWidget(self.items_view, stretch=1)
        item_buttons = QHBoxLayout()
        item_buttons.addWidget(self.add_item_button)
        item_buttons.addWidget(self.remove_item_button)
        item_buttons.addStretch()
        layout.addLayout(item_buttons)
        return page

    def _payment_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        self.payment_terms_label = QLabel()
        layout.addWidget(self.payment_terms_label)
        layout.addWidget(self.payment_terms_edit)
        self.notes_label = QLabel()
        layout.addWidget(self.notes_label)
        layout.addWidget(self.notes_edit)
        return page

    def _add_form_row(self, layout: QFormLayout, key: str, field: QWidget | QLayout) -> None:
        label = QLabel()
        self._field_labels.append((label, key))
        layout.addRow(label, field)


def _group(title: str, layout: QLayout) -> QGroupBox:
    group = QGroupBox(title)
    group.setLayout(layout)
    return group


def _page(layout: QFormLayout) -> QWidget:
    page = QWidget()
    page.setLayout(layout)
    return page


def _widget_layout(widget: QWidget) -> QVBoxLayout:
    layout = QVBoxLayout()
    layout.addWidget(widget)
    return layout


def _qdate(value: date) -> QDate:
    return QDate(value.year, value.month, value.day)
