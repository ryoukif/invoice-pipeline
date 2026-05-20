"""Main PyQt window for invoice entry."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtWidgets import QInputDialog, QMainWindow, QMessageBox, QScrollArea
from pydantic import ValidationError

from app.services.invoice_service import InvoiceService, InvoiceServiceError
from app.ui.invoice_form import InvoiceForm


class MainWindow(QMainWindow):
    def __init__(self, service: InvoiceService | None = None) -> None:
        super().__init__()
        self.service = service or InvoiceService.from_paths()
        self.form = InvoiceForm()
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setWidget(self.form)
        self.setCentralWidget(scroll_area)
        self.setWindowTitle("Invoice Pipeline")
        self.resize(980, 820)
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
        self.form.save_draft_button.clicked.connect(self.save_draft)
        self.form.preview_button.clicked.connect(self.preview_pdf)
        self.form.finalize_button.clicked.connect(self.finalize_invoice)
        self.form.load_draft_button.clicked.connect(self.load_draft)

    def _show_error(self, exc: Exception) -> None:
        messages = _messages_from_exception(exc)
        self.form.show_errors(messages)
        QMessageBox.warning(self, "Fehler", "\n".join(messages))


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
