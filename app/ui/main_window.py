"""Main PyQt window for invoice entry."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtGui import QAction, QActionGroup
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QInputDialog,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from pydantic import ValidationError

from app.services.invoice_service import InvoiceService, InvoiceServiceError
from app.ui.about import APP_NAME, about_metadata
from app.ui.invoice_form import InvoiceForm
from app.ui.i18n import normalize_language, translate
from app.ui.presets import (
    INVOICE_PRESETS,
    TEXT_SNIPPETS,
    invoice_preset_by_key,
    text_snippet_by_key,
)
from app.ui.settings import UiSettings


class MainWindow(QMainWindow):
    def __init__(
        self,
        service: InvoiceService | None = None,
        ui_settings: UiSettings | None = None,
    ) -> None:
        super().__init__()
        self.service = service or InvoiceService.from_paths()
        self.ui_settings = ui_settings or UiSettings()
        self.language = self.ui_settings.language()
        self.form = InvoiceForm(language=self.language)
        self.load_draft_button = QPushButton()
        self.save_draft_button = QPushButton()
        self.preview_button = QPushButton()
        self.finalize_button = QPushButton()
        self._build_menus()
        self.setCentralWidget(self._central_widget())
        self.resize(1120, 760)
        self._connect_actions()
        self.retranslate()

    def save_draft(self) -> None:
        try:
            draft = self.service.create_draft(self.form.collect_invoice_data())
            invoice_id = self.service.save_draft(draft)
        except (InvoiceServiceError, ValidationError) as exc:
            self._show_error(exc)
            return
        self.form.clear_errors()
        QMessageBox.information(
            self,
            self.tr_ui("dialog_save_success"),
            self.tr_ui("dialog_save_success_message").format(invoice_id=invoice_id),
        )

    def preview_pdf(self) -> None:
        try:
            draft = self.service.create_draft(self.form.collect_invoice_data())
            pdf_path = self.service.render_preview_pdf(draft)
        except (InvoiceServiceError, ValidationError) as exc:
            self._show_error(exc)
            return
        self.form.clear_errors()
        QMessageBox.information(
            self,
            self.tr_ui("dialog_preview_success"),
            self.tr_ui("dialog_preview_success_message").format(pdf_path=pdf_path),
        )

    def finalize_invoice(self) -> None:
        try:
            draft = self.service.create_draft(self.form.collect_invoice_data())
            if not self._confirm_finalize():
                return
            result = self.service.finalize_invoice(draft)
        except (InvoiceServiceError, ValidationError) as exc:
            self._show_error(exc)
            return
        self.form.clear_errors()
        QMessageBox.information(
            self,
            self.tr_ui("dialog_finalize_success"),
            f"{result.snapshot.invoice.invoice_number}\n{result.pdf_path}",
        )

    def load_draft(self) -> None:
        invoice_id, accepted = QInputDialog.getInt(
            self,
            self.tr_ui("dialog_load_draft_title"),
            self.tr_ui("dialog_load_draft_prompt"),
            min=1,
        )
        if not accepted:
            return
        try:
            draft = self.service.load_draft(invoice_id)
        except InvoiceServiceError as exc:
            self._show_error(exc)
            return
        self.form.set_invoice(draft)
        self.form.clear_errors()

    def _connect_actions(self) -> None:
        self.save_draft_button.clicked.connect(self.save_draft)
        self.preview_button.clicked.connect(self.preview_pdf)
        self.finalize_button.clicked.connect(self.finalize_invoice)
        self.load_draft_button.clicked.connect(self.load_draft)
        self.confirm_finalize_action.toggled.connect(self.ui_settings.set_confirm_finalize)

    def _show_error(self, exc: Exception) -> None:
        messages = _messages_from_exception(exc)
        self.form.show_errors(messages)
        QMessageBox.warning(self, self.tr_ui("dialog_error"), "\n".join(messages))

    def _central_widget(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.addWidget(self.form, stretch=1)
        layout.addLayout(self._action_bar())
        return widget

    def _action_bar(self) -> QHBoxLayout:
        layout = QHBoxLayout()
        layout.addWidget(self.load_draft_button)
        layout.addWidget(self.save_draft_button)
        layout.addWidget(self.preview_button)
        layout.addStretch()
        layout.addWidget(self.finalize_button)
        return layout

    def _build_menus(self) -> None:
        self.options_menu = self.menuBar().addMenu("")
        self.language_menu = self.options_menu.addMenu("")
        self.language_action_group = QActionGroup(self)
        self.language_action_group.setExclusive(True)

        self.german_action = QAction("", self, checkable=True)
        self.german_action.setData("de")
        self.english_action = QAction("", self, checkable=True)
        self.english_action.setData("en")
        for action in (self.german_action, self.english_action):
            self.language_action_group.addAction(action)
            self.language_menu.addAction(action)
            action.triggered.connect(self._language_action_triggered)

        self.confirm_finalize_action = QAction("", self, checkable=True)
        self.confirm_finalize_action.setChecked(self.ui_settings.confirm_finalize())
        self.options_menu.addAction(self.confirm_finalize_action)

        self.presets_menu = self.menuBar().addMenu("")
        self.invoice_presets_menu = self.presets_menu.addMenu("")
        self.text_snippets_menu = self.presets_menu.addMenu("")
        self.invoice_preset_actions: dict[str, QAction] = {}
        self.text_snippet_actions: dict[str, QAction] = {}
        for preset in INVOICE_PRESETS:
            action = QAction("", self)
            action.triggered.connect(
                lambda checked=False, key=preset.key: self.apply_invoice_preset(key)
            )
            self.invoice_preset_actions[preset.key] = action
            self.invoice_presets_menu.addAction(action)
        for snippet in TEXT_SNIPPETS:
            action = QAction("", self)
            action.triggered.connect(
                lambda checked=False, key=snippet.key: self.apply_text_snippet(key)
            )
            self.text_snippet_actions[snippet.key] = action
            self.text_snippets_menu.addAction(action)

        self.help_menu = self.menuBar().addMenu("")
        self.about_action = QAction("", self)
        self.about_action.triggered.connect(self.show_about_dialog)
        self.help_menu.addAction(self.about_action)

    def _language_action_triggered(self) -> None:
        action = self.sender()
        if isinstance(action, QAction):
            self.set_language(str(action.data()))

    def set_language(self, language: str) -> None:
        self.language = normalize_language(language)
        self.ui_settings.set_language(self.language)
        self.form.set_language(self.language)
        self.retranslate()

    def retranslate(self) -> None:
        self.setWindowTitle(self.tr_ui("window_title"))
        self.load_draft_button.setText(self.tr_ui("action_load_draft"))
        self.save_draft_button.setText(self.tr_ui("action_save_draft"))
        self.preview_button.setText(self.tr_ui("action_preview_pdf"))
        self.finalize_button.setText(self.tr_ui("action_finalize"))
        self.options_menu.setTitle(self.tr_ui("options_menu"))
        self.language_menu.setTitle(self.tr_ui("language_menu"))
        self.german_action.setText(self.tr_ui("language_german"))
        self.english_action.setText(self.tr_ui("language_english"))
        self.confirm_finalize_action.setText(self.tr_ui("confirm_finalize"))
        self.presets_menu.setTitle(self.tr_ui("presets_menu"))
        self.invoice_presets_menu.setTitle(self.tr_ui("presets_invoice_menu"))
        self.text_snippets_menu.setTitle(self.tr_ui("presets_text_menu"))
        for preset in INVOICE_PRESETS:
            self.invoice_preset_actions[preset.key].setText(preset.label(self.language))
        for snippet in TEXT_SNIPPETS:
            self.text_snippet_actions[snippet.key].setText(snippet.label(self.language))
        self.help_menu.setTitle(self.tr_ui("help_menu"))
        self.about_action.setText(self.tr_ui("menu_about"))
        self.german_action.setChecked(self.language == "de")
        self.english_action.setChecked(self.language == "en")

    def tr_ui(self, key: str) -> str:
        return translate(self.language, key)

    def _confirm_finalize(self) -> bool:
        if not self.ui_settings.confirm_finalize():
            return True
        answer = QMessageBox.question(
            self,
            self.tr_ui("confirm_finalize_title"),
            self.tr_ui("confirm_finalize_message"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        return answer == QMessageBox.StandardButton.Yes

    def apply_invoice_preset(self, key: str) -> None:
        self.form.apply_invoice_preset(invoice_preset_by_key(key))

    def apply_text_snippet(self, key: str) -> None:
        self.form.apply_text_snippet(text_snippet_by_key(key))

    def show_about_dialog(self) -> None:
        QMessageBox.about(self, self.tr_ui("about_title"), self.about_text())

    def about_text(self) -> str:
        metadata = about_metadata()
        return "\n".join(
            [
                APP_NAME,
                f"{self.tr_ui('about_author')}: {metadata['author']}",
                f"{self.tr_ui('about_build')}: {metadata['version']}",
                f"{self.tr_ui('about_python')}: {metadata['python']}",
                f"{self.tr_ui('about_qt')}: {metadata['qt']} / PyQt {metadata['pyqt']}",
            ]
        )


def _messages_from_exception(exc: Exception) -> list[str]:
    if isinstance(exc, ValidationError):
        return [
            f"{'.'.join(str(part) for part in error['loc'])}: {error['msg']}"
            for error in exc.errors()
        ]
    return [str(exc)]


def create_main_window(db_path: Path | None = None) -> MainWindow:
    service = (
        InvoiceService.from_paths(db_path=db_path)
        if db_path is not None
        else InvoiceService.from_paths()
    )
    return MainWindow(service=service)
