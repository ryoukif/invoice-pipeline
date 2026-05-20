"""Invoice entry form widgets."""

from __future__ import annotations

from datetime import date
from typing import Any

from PyQt6.QtCore import QAbstractItemModel, QDate, QModelIndex, Qt
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QFileDialog,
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
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from app.domain.models import Invoice
from app.ui.i18n import DEFAULT_LANGUAGE, normalize_language, translate
from app.ui.item_table_model import InvoiceItemTableModel
from app.ui.presets import (
    DEFAULT_ITEM_TEMPLATES,
    ItemTemplate,
    NOTE_SNIPPETS,
    PAYMENT_SNIPPETS,
    TAX_PRESETS,
    TaxPreset,
    TextSnippet,
    note_snippet_by_key,
    payment_snippet_by_key,
)
from app.ui.settings import UiSettings


class InvoiceForm(QWidget):
    DEFAULT_TAX_PRESET_KEY = "small_business"
    PAGE_KEYS = [
        "page_seller",
        "page_customer",
        "page_invoice",
        "page_items",
        "page_payment",
    ]

    def __init__(
        self,
        language: str = DEFAULT_LANGUAGE,
        ui_settings: UiSettings | None = None,
        preset_store: object | None = None,
    ) -> None:
        super().__init__()
        self.language = normalize_language(language)
        self.ui_settings = ui_settings or UiSettings()
        self.preset_store = preset_store
        self.item_model = InvoiceItemTableModel(language=language)
        self._build_ui()
        self.add_item()
        self._select_tax_preset(self.DEFAULT_TAX_PRESET_KEY)

    def collect_invoice_data(self) -> dict[str, Any]:
        service_date = None
        if self.service_date_enabled.isChecked():
            service_date = self.service_date_edit.date().toPyDate().isoformat()

        return {
            "seller": self.seller_data(),
            "customer": self.customer_data(),
            "issue_date": self.issue_date_edit.date().toPyDate().isoformat(),
            "service_date": service_date,
            "items": self.item_model.items_as_dicts(),
            "payment_terms": self.payment_terms_edit.toPlainText().strip() or None,
            "notes": self.notes_edit.toPlainText().strip() or None,
            "buyer_reference": self.buyer_reference.text().strip() or None,
            "currency": self.currency_combo.currentText(),
        }

    def seller_data(self) -> dict[str, Any]:
        return {
            "name": self.seller_name.text().strip(),
            "address": {
                "street": self.seller_street.text().strip(),
                "postal_code": self.seller_postal_code.text().strip(),
                "city": self.seller_city.text().strip(),
                "country": self.seller_country.text().strip() or None,
            },
            "phone": self.seller_phone.text().strip() or None,
            "email": self.seller_email.text().strip() or None,
            "tax_id": self.seller_tax_id.text().strip() or None,
            "vat_id": self.seller_vat_id.text().strip() or None,
            "iban": self.seller_iban.text().strip() or None,
            "bic": self.seller_bic.text().strip() or None,
            "logo_path": self.seller_logo_path.text().strip() or None,
        }

    def customer_data(self) -> dict[str, Any]:
        return {
            "name": self.customer_name.text().strip(),
            "address": {
                "street": self.customer_street.text().strip(),
                "postal_code": self.customer_postal_code.text().strip(),
                "city": self.customer_city.text().strip(),
                "country": self.customer_country.text().strip() or None,
            },
            "email": self.customer_email.text().strip() or None,
            "vat_id": self.customer_vat_id.text().strip() or None,
        }

    def set_invoice(self, invoice: Invoice) -> None:
        self.seller_name.setText(invoice.seller.name)
        self.seller_street.setText(invoice.seller.address.street)
        self.seller_postal_code.setText(invoice.seller.address.postal_code)
        self.seller_city.setText(invoice.seller.address.city)
        self.seller_country.setText(invoice.seller.address.country or "")
        self.seller_phone.setText(invoice.seller.phone or "")
        self.seller_email.setText(invoice.seller.email or "")
        self.seller_tax_id.setText(invoice.seller.tax_id or "")
        self.seller_vat_id.setText(invoice.seller.vat_id or "")
        self.seller_iban.setText(invoice.seller.iban or "")
        self.seller_bic.setText(invoice.seller.bic or "")
        self.seller_logo_path.setText(invoice.seller.logo_path or "")

        self.customer_name.setText(invoice.customer.name)
        self.customer_street.setText(invoice.customer.address.street)
        self.customer_postal_code.setText(invoice.customer.address.postal_code)
        self.customer_city.setText(invoice.customer.address.city)
        self.customer_country.setText(invoice.customer.address.country or "")
        self.customer_email.setText(invoice.customer.email or "")
        self.customer_vat_id.setText(invoice.customer.vat_id or "")

        self.issue_date_edit.setDate(_qdate(invoice.issue_date))
        self.service_date_enabled.setChecked(invoice.service_date is not None)
        if invoice.service_date is not None:
            self.service_date_edit.setDate(_qdate(invoice.service_date))
        self.buyer_reference.setText(invoice.buyer_reference or "")
        if self.currency_combo.findText(invoice.currency) == -1:
            self.currency_combo.addItem(invoice.currency)
        self.currency_combo.setCurrentText(invoice.currency)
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

    def apply_tax_preset(self, preset: TaxPreset) -> None:
        self.item_model.set_vat_rate_for_all_rows(preset.vat_rate)
        self._replace_tax_note(preset.note)

    def apply_payment_snippet(self, snippet: TextSnippet) -> None:
        self.payment_terms_edit.setPlainText(snippet.text)

    def apply_note_snippet(self, snippet: TextSnippet) -> None:
        self._append_note_once(snippet.text)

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
        self.load_seller_button.setText(self.tr_ui("preset_load"))
        self.save_seller_button.setText(self.tr_ui("preset_save"))
        self.delete_seller_button.setText(self.tr_ui("preset_delete"))
        self.seller_logo_browse_button.setText(self.tr_ui("logo_browse"))
        self.load_customer_button.setText(self.tr_ui("preset_load"))
        self.save_customer_button.setText(self.tr_ui("preset_save"))
        self.delete_customer_button.setText(self.tr_ui("preset_delete"))
        self.apply_item_template_button.setText(self.tr_ui("template_apply"))
        self.save_item_template_button.setText(self.tr_ui("template_save"))
        self.delete_item_template_button.setText(self.tr_ui("template_delete"))
        self.item_template_label.setText(self.tr_ui("item_template"))
        self.add_item_button.setText(self.tr_ui("item_add"))
        self.remove_item_button.setText(self.tr_ui("item_remove"))
        self.items_title.setText(self.tr_ui("section_items"))
        self.payment_terms_label.setText(self.tr_ui("section_payment_terms"))
        self.notes_label.setText(self.tr_ui("section_notes"))
        self.validation_group.setTitle(self.tr_ui("section_validation"))
        self.payment_snippet_label.setText(self.tr_ui("snippet_payment"))
        self.note_snippet_label.setText(self.tr_ui("snippet_note"))
        self.apply_payment_snippet_button.setText(self.tr_ui("snippet_apply"))
        self.apply_note_snippet_button.setText(self.tr_ui("snippet_apply"))
        self._refresh_combo_labels()
        self._refresh_party_presets()
        self._refresh_item_templates()

        for label, key, tooltip_key, tooltip_widget in self._field_labels:
            label.setText(self.tr_ui(key))
            tooltip = self.tr_ui(tooltip_key) if tooltip_key else ""
            label.setToolTip(tooltip)
            if tooltip_widget is not None:
                tooltip_widget.setToolTip(tooltip)

    def tr_ui(self, key: str) -> str:
        return translate(self.language, key)

    def _build_ui(self) -> None:
        self.seller_name = QLineEdit("Beispiel Studio")
        self.seller_street = QLineEdit("Musterstrasse 1")
        self.seller_postal_code = QLineEdit("12345")
        self.seller_city = QLineEdit("Musterstadt")
        self.seller_country = QLineEdit("")
        self.seller_phone = QLineEdit("")
        self.seller_email = QLineEdit("rechnung@example.com")
        self.seller_tax_id = QLineEdit("")
        self.seller_vat_id = QLineEdit("")
        self.seller_iban = QLineEdit("")
        self.seller_bic = QLineEdit("")
        self.seller_logo_path = QLineEdit("")
        self.seller_logo_browse_button = QPushButton()
        self.seller_logo_browse_button.clicked.connect(self._select_seller_logo)
        self.seller_preset_combo = QComboBox()
        self.load_seller_button = QPushButton()
        self.save_seller_button = QPushButton()
        self.delete_seller_button = QPushButton()
        self.load_seller_button.clicked.connect(self._load_selected_seller)
        self.save_seller_button.clicked.connect(self._save_current_seller)
        self.delete_seller_button.clicked.connect(self._delete_selected_seller)

        self.customer_name = QLineEdit()
        self.customer_street = QLineEdit()
        self.customer_postal_code = QLineEdit()
        self.customer_city = QLineEdit()
        self.customer_country = QLineEdit("")
        self.customer_email = QLineEdit()
        self.customer_vat_id = QLineEdit()
        self.customer_preset_combo = QComboBox()
        self.load_customer_button = QPushButton()
        self.save_customer_button = QPushButton()
        self.delete_customer_button = QPushButton()
        self.load_customer_button.clicked.connect(self._load_selected_customer)
        self.save_customer_button.clicked.connect(self._save_current_customer)
        self.delete_customer_button.clicked.connect(self._delete_selected_customer)

        self.issue_date_edit = QDateEdit(QDate.currentDate())
        self.issue_date_edit.setCalendarPopup(True)
        self.service_date_enabled = QCheckBox("Leistungsdatum setzen")
        self.service_date_edit = QDateEdit(QDate.currentDate())
        self.service_date_edit.setCalendarPopup(True)
        self.service_date_edit.setEnabled(False)
        self.service_date_enabled.toggled.connect(self.service_date_edit.setEnabled)
        self.buyer_reference = QLineEdit()
        self.currency_combo = QComboBox()
        self.currency_combo.addItems(["EUR", "USD", "GBP", "CHF"])
        self.tax_preset_combo = QComboBox()
        self._populate_combo(self.tax_preset_combo, [preset.key for preset in TAX_PRESETS])
        self.tax_preset_combo.currentIndexChanged.connect(self._tax_preset_selected)

        self.payment_terms_edit = QPlainTextEdit()
        self.payment_terms_edit.setPlainText(
            "Bitte überweisen Sie den Rechnungsbetrag innerhalb von 14 Tagen."
        )
        self.notes_edit = QPlainTextEdit()
        self.payment_snippet_combo = QComboBox()
        self.note_snippet_combo = QComboBox()
        self._populate_combo(
            self.payment_snippet_combo,
            [snippet.key for snippet in PAYMENT_SNIPPETS],
        )
        self._populate_combo(
            self.note_snippet_combo,
            [snippet.key for snippet in NOTE_SNIPPETS],
        )
        self.apply_payment_snippet_button = QPushButton()
        self.apply_note_snippet_button = QPushButton()
        self.apply_payment_snippet_button.clicked.connect(self._apply_selected_payment_snippet)
        self.apply_note_snippet_button.clicked.connect(self._apply_selected_note_snippet)
        self.errors = QPlainTextEdit()
        self.errors.setReadOnly(True)
        self.errors.setMaximumHeight(90)

        self.items_view = QTableView()
        self.items_view.setModel(self.item_model)
        self.item_type_delegate = _ItemTypeDelegate(self)
        self.items_view.setItemDelegateForColumn(0, self.item_type_delegate)
        self.items_view.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.items_view.horizontalHeader().setStretchLastSection(True)
        self.item_template_combo = QComboBox()
        self.apply_item_template_button = QPushButton()
        self.save_item_template_button = QPushButton()
        self.delete_item_template_button = QPushButton()
        self.item_template_combo.currentIndexChanged.connect(self._item_template_selected)
        self.apply_item_template_button.clicked.connect(self._apply_selected_item_template)
        self.save_item_template_button.clicked.connect(self._save_selected_item_template)
        self.delete_item_template_button.clicked.connect(self._delete_selected_item_template)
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
        self._field_labels: list[tuple[QLabel, str, str | None, QWidget | None]] = []
        preset_row = QHBoxLayout()
        preset_row.addWidget(self.seller_preset_combo, stretch=1)
        preset_row.addWidget(self.load_seller_button)
        preset_row.addWidget(self.save_seller_button)
        preset_row.addWidget(self.delete_seller_button)
        self._add_form_row(layout, "field_preset", preset_row)
        self._add_form_row(layout, "field_name", self.seller_name)
        self._add_form_row(layout, "field_street", self.seller_street)
        self._add_form_row(layout, "field_postal_code", self.seller_postal_code)
        self._add_form_row(layout, "field_city", self.seller_city)
        self._add_form_row(layout, "field_country", self.seller_country)
        self._add_form_row(layout, "field_phone", self.seller_phone)
        self._add_form_row(layout, "field_email", self.seller_email)
        self._add_form_row(layout, "field_tax_id", self.seller_tax_id, "tooltip_tax_id")
        self._add_form_row(layout, "field_vat_id", self.seller_vat_id, "tooltip_vat_id")
        self._add_form_row(layout, "field_iban", self.seller_iban)
        self._add_form_row(layout, "field_bic", self.seller_bic)
        logo_row = QHBoxLayout()
        logo_row.addWidget(self.seller_logo_path, stretch=1)
        logo_row.addWidget(self.seller_logo_browse_button)
        self._add_form_row(layout, "field_logo", logo_row)
        return layout

    def _customer_layout(self) -> QFormLayout:
        layout = QFormLayout()
        preset_row = QHBoxLayout()
        preset_row.addWidget(self.customer_preset_combo, stretch=1)
        preset_row.addWidget(self.load_customer_button)
        preset_row.addWidget(self.save_customer_button)
        preset_row.addWidget(self.delete_customer_button)
        self._add_form_row(layout, "field_preset", preset_row)
        self._add_form_row(layout, "field_name", self.customer_name)
        self._add_form_row(layout, "field_street", self.customer_street)
        self._add_form_row(layout, "field_postal_code", self.customer_postal_code)
        self._add_form_row(layout, "field_city", self.customer_city)
        self._add_form_row(layout, "field_country", self.customer_country)
        self._add_form_row(layout, "field_email", self.customer_email)
        self._add_form_row(layout, "field_vat_id", self.customer_vat_id, "tooltip_vat_id")
        return layout

    def _invoice_layout(self) -> QFormLayout:
        layout = QFormLayout()
        self._add_form_row(layout, "field_issue_date", self.issue_date_edit)
        service_date_row = QHBoxLayout()
        service_date_row.addWidget(self.service_date_enabled)
        service_date_row.addWidget(self.service_date_edit)
        self._add_form_row(layout, "field_service", service_date_row)
        self._add_form_row(layout, "field_buyer_reference", self.buyer_reference)
        self._add_form_row(layout, "field_currency", self.currency_combo)
        self._add_form_row(layout, "field_tax", self.tax_preset_combo)
        return layout

    def _items_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        self.items_title = QLabel()
        layout.addWidget(self.items_title)
        template_row = QHBoxLayout()
        self.item_template_label = QLabel()
        template_row.addWidget(self.item_template_label)
        template_row.addWidget(self.item_template_combo, stretch=1)
        template_row.addWidget(self.apply_item_template_button)
        template_row.addWidget(self.save_item_template_button)
        template_row.addWidget(self.delete_item_template_button)
        layout.addLayout(template_row)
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
        payment_snippet_row = QHBoxLayout()
        self.payment_snippet_label = QLabel()
        payment_snippet_row.addWidget(self.payment_snippet_label)
        payment_snippet_row.addWidget(self.payment_snippet_combo, stretch=1)
        payment_snippet_row.addWidget(self.apply_payment_snippet_button)
        layout.addLayout(payment_snippet_row)
        self.payment_terms_label = QLabel()
        layout.addWidget(self.payment_terms_label)
        layout.addWidget(self.payment_terms_edit)
        note_snippet_row = QHBoxLayout()
        self.note_snippet_label = QLabel()
        note_snippet_row.addWidget(self.note_snippet_label)
        note_snippet_row.addWidget(self.note_snippet_combo, stretch=1)
        note_snippet_row.addWidget(self.apply_note_snippet_button)
        layout.addLayout(note_snippet_row)
        self.notes_label = QLabel()
        layout.addWidget(self.notes_label)
        layout.addWidget(self.notes_edit)
        return page

    def _add_form_row(
        self,
        layout: QFormLayout,
        key: str,
        field: QWidget | QLayout,
        tooltip_key: str | None = None,
    ) -> None:
        label = QLabel()
        tooltip_widget = field if isinstance(field, QWidget) else None
        self._field_labels.append((label, key, tooltip_key, tooltip_widget))
        layout.addRow(label, field)

    def _tax_preset_selected(self) -> None:
        key = self.tax_preset_combo.currentData()
        if isinstance(key, str):
            for preset in TAX_PRESETS:
                if preset.key == key:
                    self.apply_tax_preset(preset)
                    return

    def _select_tax_preset(self, key: str) -> None:
        index = self.tax_preset_combo.findData(key)
        if index >= 0:
            self.tax_preset_combo.setCurrentIndex(index)

    def _apply_selected_payment_snippet(self) -> None:
        key = self.payment_snippet_combo.currentData()
        if isinstance(key, str):
            self.apply_payment_snippet(payment_snippet_by_key(key))

    def _apply_selected_note_snippet(self) -> None:
        key = self.note_snippet_combo.currentData()
        if isinstance(key, str):
            self.apply_note_snippet(note_snippet_by_key(key))

    def _item_template_selected(self) -> None:
        key = self.item_template_combo.currentData()
        if isinstance(key, str):
            self.ui_settings.set_last_item_template_key(key)

    def _save_current_seller(self) -> None:
        if hasattr(self.preset_store, "save_seller_preset"):
            self.preset_store.save_seller_preset(self.seller_data())
        self._refresh_party_presets()

    def _load_selected_seller(self) -> None:
        data = self.seller_preset_combo.currentData()
        if isinstance(data, dict):
            self._apply_seller_data(data)

    def _delete_selected_seller(self) -> None:
        data = self.seller_preset_combo.currentData()
        if not isinstance(data, dict):
            return
        name = str(data.get("name", "")).strip()
        if name and hasattr(self.preset_store, "delete_seller_preset"):
            self.preset_store.delete_seller_preset(name)
            self._refresh_party_presets()

    def _select_seller_logo(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            self.tr_ui("field_logo"),
            self.seller_logo_path.text().strip(),
            "Images (*.png *.jpg *.jpeg *.pdf);;All Files (*)",
        )
        if path:
            self.seller_logo_path.setText(path)

    def _save_current_customer(self) -> None:
        if hasattr(self.preset_store, "save_customer_preset"):
            self.preset_store.save_customer_preset(self.customer_data())
        self._refresh_party_presets()

    def _load_selected_customer(self) -> None:
        data = self.customer_preset_combo.currentData()
        if isinstance(data, dict):
            self._apply_customer_data(data)

    def _delete_selected_customer(self) -> None:
        data = self.customer_preset_combo.currentData()
        if not isinstance(data, dict):
            return
        name = str(data.get("name", "")).strip()
        if name and hasattr(self.preset_store, "delete_customer_preset"):
            self.preset_store.delete_customer_preset(name)
            self._refresh_party_presets()

    def _apply_selected_item_template(self) -> None:
        template = self._selected_item_template()
        if template is None:
            return
        self.item_model.set_row_values(self._target_item_row(), _item_template_values(template))

    def _save_selected_item_template(self) -> None:
        values = self.item_model.row_as_dict(self._target_item_row())
        if values is None or not values["description"].strip():
            return
        template = ItemTemplate(
            key=f"custom_{_slug(values['description'])}",
            label=f"{values['description']} {values['unit_price']} {self.currency_combo.currentText()}",
            item_type=values["item_type"],
            description=values["description"],
            quantity=values["quantity"],
            unit=values["unit"],
            unit_price=values["unit_price"],
            vat_rate=values["vat_rate"],
        )
        if hasattr(self.preset_store, "save_item_template"):
            self.preset_store.save_item_template(template)
        self._refresh_item_templates(template.key)

    def _delete_selected_item_template(self) -> None:
        key = self.item_template_combo.currentData()
        if isinstance(key, str) and hasattr(self.preset_store, "delete_item_template"):
            self.preset_store.delete_item_template(key)
            self._refresh_item_templates()

    def _apply_seller_data(self, data: dict[str, Any]) -> None:
        address = data.get("address", {})
        self.seller_name.setText(str(data.get("name", "")))
        if isinstance(address, dict):
            self.seller_street.setText(str(address.get("street", "")))
            self.seller_postal_code.setText(str(address.get("postal_code", "")))
            self.seller_city.setText(str(address.get("city", "")))
            self.seller_country.setText(str(address.get("country") or ""))
        self.seller_phone.setText(str(data.get("phone") or ""))
        self.seller_email.setText(str(data.get("email") or ""))
        self.seller_tax_id.setText(str(data.get("tax_id") or ""))
        self.seller_vat_id.setText(str(data.get("vat_id") or ""))
        self.seller_iban.setText(str(data.get("iban") or ""))
        self.seller_bic.setText(str(data.get("bic") or ""))
        self.seller_logo_path.setText(str(data.get("logo_path") or ""))

    def _apply_customer_data(self, data: dict[str, Any]) -> None:
        address = data.get("address", {})
        self.customer_name.setText(str(data.get("name", "")))
        if isinstance(address, dict):
            self.customer_street.setText(str(address.get("street", "")))
            self.customer_postal_code.setText(str(address.get("postal_code", "")))
            self.customer_city.setText(str(address.get("city", "")))
            self.customer_country.setText(str(address.get("country") or ""))
        self.customer_email.setText(str(data.get("email") or ""))
        self.customer_vat_id.setText(str(data.get("vat_id") or ""))

    def _target_item_row(self) -> int:
        selection = self.items_view.selectionModel()
        if selection is not None and selection.hasSelection():
            return selection.selectedRows()[0].row()
        if self.item_model.rowCount() == 0:
            self.add_item()
        return max(self.item_model.rowCount() - 1, 0)

    def _selected_item_template(self) -> ItemTemplate | None:
        key = self.item_template_combo.currentData()
        if not isinstance(key, str):
            return None
        for template in self._item_templates():
            if template.key == key:
                return template
        return None

    def _append_note_once(self, text: str) -> None:
        existing = self.notes_edit.toPlainText().strip()
        if text in existing:
            return
        self.notes_edit.setPlainText(f"{existing}\n{text}".strip())

    def _replace_tax_note(self, note: str) -> None:
        notes = self.notes_edit.toPlainText()
        for preset in TAX_PRESETS:
            if preset.note:
                notes = notes.replace(preset.note, "")
        cleaned = "\n".join(line.strip() for line in notes.splitlines() if line.strip())
        self.notes_edit.setPlainText(f"{cleaned}\n{note}".strip() if note else cleaned)

    def _populate_combo(self, combo: QComboBox, keys: list[str]) -> None:
        for key in keys:
            combo.addItem(key, key)

    def _refresh_combo_labels(self) -> None:
        self._set_combo_labels(self.tax_preset_combo, TAX_PRESETS)
        self._set_combo_labels(self.payment_snippet_combo, PAYMENT_SNIPPETS)
        self._set_combo_labels(self.note_snippet_combo, NOTE_SNIPPETS)

    def _refresh_party_presets(self) -> None:
        self._set_party_combo(self.seller_preset_combo, self._seller_presets())
        self._set_party_combo(self.customer_preset_combo, self._customer_presets())

    def _refresh_item_templates(self, current_key: str | None = None) -> None:
        current_key = current_key or self.ui_settings.last_item_template_key() or self.item_template_combo.currentData()
        self.item_template_combo.blockSignals(True)
        self.item_template_combo.clear()
        current_index = 0
        for index, template in enumerate(self._item_templates()):
            self.item_template_combo.addItem(template.label, template.key)
            if template.key == current_key:
                current_index = index
        self.item_template_combo.setCurrentIndex(current_index)
        selected_key = self.item_template_combo.currentData()
        if isinstance(selected_key, str):
            self.ui_settings.set_last_item_template_key(selected_key)
        self.item_template_combo.blockSignals(False)

    def _seller_presets(self) -> list[dict[str, Any]]:
        if hasattr(self.preset_store, "list_seller_presets"):
            return self.preset_store.list_seller_presets()
        return []

    def _customer_presets(self) -> list[dict[str, Any]]:
        if hasattr(self.preset_store, "list_customer_presets"):
            return self.preset_store.list_customer_presets()
        return []

    def _item_templates(self) -> list[ItemTemplate]:
        if hasattr(self.preset_store, "list_item_templates"):
            return self.preset_store.list_item_templates()
        return DEFAULT_ITEM_TEMPLATES

    def _set_combo_labels(self, combo: QComboBox, values: list[TaxPreset] | list[TextSnippet]) -> None:
        current_key = combo.currentData()
        combo.blockSignals(True)
        combo.clear()
        current_index = 0
        for index, value in enumerate(values):
            combo.addItem(value.label(self.language), value.key)
            if value.key == current_key:
                current_index = index
        combo.setCurrentIndex(current_index)
        combo.blockSignals(False)

    def _set_party_combo(self, combo: QComboBox, values: list[dict[str, Any]]) -> None:
        current_name = ""
        current_data = combo.currentData()
        if isinstance(current_data, dict):
            current_name = str(current_data.get("name", ""))
        combo.blockSignals(True)
        combo.clear()
        current_index = 0
        for index, value in enumerate(values):
            name = str(value.get("name", "")).strip()
            if not name:
                continue
            combo.addItem(name, value)
            if name == current_name:
                current_index = index
        combo.setCurrentIndex(current_index if combo.count() else -1)
        combo.blockSignals(False)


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


def _item_template_values(template: ItemTemplate) -> dict[str, str]:
    return {
        "item_type": template.item_type,
        "description": template.description,
        "quantity": template.quantity,
        "unit": template.unit,
        "unit_price": template.unit_price,
        "vat_rate": template.vat_rate,
    }


def _slug(value: str) -> str:
    return "_".join(value.lower().split()) or "item"


class _ItemTypeDelegate(QStyledItemDelegate):
    def __init__(self, form: InvoiceForm) -> None:
        super().__init__(form)
        self.form = form

    def createEditor(
        self,
        parent: QWidget,
        option: QStyleOptionViewItem,
        index: QModelIndex,
    ) -> QComboBox:
        combo = QComboBox(parent)
        combo.addItem(self.form.tr_ui("item_type_service"), "service")
        combo.addItem(self.form.tr_ui("item_type_goods"), "goods")
        return combo

    def setEditorData(self, editor: QWidget, index: QModelIndex) -> None:
        if not isinstance(editor, QComboBox):
            return
        current = index.data(Qt.ItemDataRole.UserRole)
        position = editor.findData(current)
        editor.setCurrentIndex(max(position, 0))

    def setModelData(
        self,
        editor: QWidget,
        model: QAbstractItemModel,
        index: QModelIndex,
    ) -> None:
        if not isinstance(editor, QComboBox):
            return
        model.setData(index, editor.currentData())
