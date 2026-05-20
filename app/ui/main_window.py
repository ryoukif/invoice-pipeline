"""Main PyQt window for invoice entry."""

from __future__ import annotations

from pathlib import Path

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
from app.ui.invoice_form import InvoiceForm


class MainWindow(QMainWindow):
    def __init__(self, service: InvoiceService | None = None) -> None:
        super().__init__()
        self.service = service or InvoiceService.from_paths()
        self.form = InvoiceForm()
        self.load_draft_button = QPushButton("Rechnung laden")
        self.save_draft_button = QPushButton("Entwurf speichern")
        self.preview_button = QPushButton("PDF-Vorschau erzeugen")
        self.finalize_button = QPushButton("Finalisieren")
        self.setCentralWidget(self._central_widget())
        self.setWindowTitle("Invoice Pipeline")
        self.resize(1120, 760)
        self._connect_actions()

    def save_draft(self) -> None:
        try:
            draft = self.service.create_draft(self.form.collect_invoice_data())
            invoice_id = self.service.save_draft(draft)
        except (InvoiceServiceError, ValidationError) as exc:
            self._show_error(exc)
            return
        self.form.clear_errors()
        QMessageBox.information(self, "Entwurf gespeichert", f"Rechnung #{invoice_id} gespeichert.")

    def preview_pdf(self) -> None:
        try:
            draft = self.service.create_draft(self.form.collect_invoice_data())
            pdf_path = self.service.render_preview_pdf(draft)
        except (InvoiceServiceError, ValidationError) as exc:
            self._show_error(exc)
            return
        self.form.clear_errors()
        QMessageBox.information(self, "PDF-Vorschau", f"PDF erzeugt:\n{pdf_path}")

    def finalize_invoice(self) -> None:
        try:
            draft = self.service.create_draft(self.form.collect_invoice_data())
            result = self.service.finalize_invoice(draft)
        except (InvoiceServiceError, ValidationError) as exc:
            self._show_error(exc)
            return
        self.form.clear_errors()
        QMessageBox.information(
            self,
            "Rechnung finalisiert",
            f"{result.snapshot.invoice.invoice_number}\n{result.pdf_path}",
        )

    def load_draft(self) -> None:
        invoice_id, accepted = QInputDialog.getInt(
            self,
            "Rechnung laden",
            "Rechnungs-ID",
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

    def _show_error(self, exc: Exception) -> None:
        messages = _messages_from_exception(exc)
        self.form.show_errors(messages)
        QMessageBox.warning(self, "Fehler", "\n".join(messages))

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
