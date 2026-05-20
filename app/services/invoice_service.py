"""Application workflows for invoices."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from app.config import DATA_DIR
from app.domain.models import Invoice, InvoiceSnapshot, InvoiceStatus
from app.domain.presets import DEFAULT_ITEM_TEMPLATES, ItemTemplate
from app.domain.rules import is_seller_tax_number_required
from app.services.archive_service import ArchiveService
from app.services.render_service import RenderService
from app.storage.repositories import (
    InvoiceRecord,
    InvoiceRepository,
    allocate_next_invoice_number,
)

NumberAllocator = Callable[[Path, int], str]


class InvoiceServiceError(RuntimeError):
    """Raised when an invoice workflow cannot be completed."""


@dataclass(frozen=True)
class FinalizedInvoice:
    invoice_id: int
    snapshot: InvoiceSnapshot
    archive_dir: Path
    tex_path: Path
    pdf_path: Path
    snapshot_path: Path
    manifest_path: Path
    compile_log_path: Path | None = None


class InvoiceService:
    def __init__(
        self,
        repository: InvoiceRepository,
        render_service: RenderService,
        archive_service: ArchiveService,
        number_allocator: NumberAllocator = allocate_next_invoice_number,
    ) -> None:
        self.repository = repository
        self.render_service = render_service
        self.archive_service = archive_service
        self.number_allocator = number_allocator
        self.repository.ensure_item_templates(DEFAULT_ITEM_TEMPLATES)

    @classmethod
    def from_paths(
        cls,
        db_path: Path = DATA_DIR / "invoice_pipeline.sqlite3",
        build_root: Path | None = None,
        output_root: Path | None = None,
    ) -> InvoiceService:
        repository = InvoiceRepository(db_path)
        render_service = RenderService() if build_root is None else RenderService(build_root=build_root)
        archive_service = ArchiveService() if output_root is None else ArchiveService(output_root=output_root)
        return cls(repository, render_service, archive_service)

    def create_draft(self, data: dict[str, Any]) -> Invoice:
        payload = dict(data)
        payload["status"] = InvoiceStatus.DRAFT.value
        payload["invoice_number"] = None
        invoice = Invoice.model_validate(payload)
        _validate_seller_tax_number(invoice)
        return invoice

    def save_draft(self, invoice: Invoice) -> int:
        if invoice.status is not InvoiceStatus.DRAFT:
            raise InvoiceServiceError("Only draft invoices can be saved as drafts")
        if invoice.invoice_number is not None:
            raise InvoiceServiceError("Draft invoices must not have a final invoice number")
        return self.repository.save(InvoiceSnapshot(invoice=invoice))

    def load_draft(self, invoice_id: int) -> Invoice:
        record = self._require_record(invoice_id)
        if record.status is not InvoiceStatus.DRAFT:
            raise InvoiceServiceError("Only draft invoices can be loaded for editing")
        return record.snapshot.invoice

    def load_invoice(self, invoice_id: int) -> Invoice:
        return self._require_record(invoice_id).snapshot.invoice

    def list_invoices(self) -> list[InvoiceRecord]:
        return self.repository.list_all()

    @property
    def db_path(self) -> Path:
        return self.repository.db_path

    def list_seller_presets(self) -> list[dict[str, Any]]:
        return self.repository.list_party_presets("seller")

    def list_customer_presets(self) -> list[dict[str, Any]]:
        return self.repository.list_party_presets("customer")

    def save_seller_preset(self, party: dict[str, Any]) -> None:
        self.repository.save_party_preset("seller", party)

    def save_customer_preset(self, party: dict[str, Any]) -> None:
        self.repository.save_party_preset("customer", party)

    def delete_seller_preset(self, name: str) -> None:
        self.repository.delete_party_preset("seller", name)

    def delete_customer_preset(self, name: str) -> None:
        self.repository.delete_party_preset("customer", name)

    def list_item_templates(self) -> list[ItemTemplate]:
        return self.repository.list_item_templates()

    def save_item_template(self, template: ItemTemplate) -> None:
        self.repository.save_item_template(template)

    def delete_item_template(self, key: str) -> None:
        self.repository.delete_item_template(key)

    def migrate_presets_from_settings(
        self,
        seller_presets: list[dict[str, Any]],
        customer_presets: list[dict[str, Any]],
        item_templates: list[ItemTemplate],
    ) -> None:
        for seller in seller_presets:
            self.save_seller_preset(seller)
        for customer in customer_presets:
            self.save_customer_preset(customer)
        for template in item_templates:
            self.save_item_template(template)

    def finalize_invoice(self, draft_invoice: Invoice) -> FinalizedInvoice:
        if draft_invoice.status is not InvoiceStatus.DRAFT:
            raise InvoiceServiceError("Only draft invoices can be finalized")
        if draft_invoice.invoice_number is not None:
            raise InvoiceServiceError("Draft invoice already has an invoice number")
        if not draft_invoice.items:
            raise InvoiceServiceError(
                "Es ist keine abrechenbare Position vorhanden. Bitte fülle unter "
                "'Positionen' mindestens eine Zeile mit Beschreibung, Menge, "
                "Einheit, Einzelpreis netto und MwSt. aus. Leere Zeilen werden "
                "ignoriert."
            )

        try:
            invoice_number = self.number_allocator(self.repository.db_path, draft_invoice.issue_date.year)
        except Exception as exc:
            raise InvoiceServiceError(f"Could not allocate invoice number: {exc}") from exc

        final_invoice = _replace_invoice_state(
            draft_invoice,
            status=InvoiceStatus.FINAL,
            invoice_number=invoice_number,
        )
        snapshot = InvoiceSnapshot(invoice=final_invoice)

        try:
            pdf_build_path = self.render_service.render_pdf(final_invoice)
            tex_build_path = self.render_service.tex_path_for(final_invoice)
            compile_log_path = tex_build_path.parent / "invoice.log"
            archive = self.archive_service.archive_final_invoice(
                snapshot=snapshot,
                pdf_path=pdf_build_path,
                tex_path=tex_build_path,
                compile_log_path=compile_log_path,
            )
            invoice_id = self.repository.save(
                snapshot,
                pdf_path=archive.pdf_path,
                tex_path=archive.tex_path,
                snapshot_path=archive.snapshot_path,
                archive_path=archive.archive_dir,
                manifest_path=archive.manifest_path,
                compile_log_path=archive.compile_log_path,
            )
        except Exception as exc:
            raise InvoiceServiceError(f"Could not finalize invoice {invoice_number}: {exc}") from exc

        return FinalizedInvoice(
            invoice_id=invoice_id,
            snapshot=snapshot,
            archive_dir=archive.archive_dir,
            tex_path=archive.tex_path,
            pdf_path=archive.pdf_path,
            snapshot_path=archive.snapshot_path,
            manifest_path=archive.manifest_path,
            compile_log_path=archive.compile_log_path,
        )

    def rerender_pdf_from_snapshot(self, snapshot: InvoiceSnapshot) -> Path:
        if snapshot.invoice.status is not InvoiceStatus.FINAL:
            raise InvoiceServiceError("Only finalized snapshots can be re-rendered as PDFs")
        return self.render_service.render_pdf_from_snapshot(snapshot.invoice)

    def render_invoice_pdf(self, invoice_id: int) -> Path:
        record = self._require_record(invoice_id)
        invoice = record.snapshot.invoice
        if record.status is InvoiceStatus.DRAFT:
            return self.render_preview_pdf(invoice)
        if record.status is InvoiceStatus.FINAL:
            return self.rerender_pdf_from_snapshot(record.snapshot)
        raise InvoiceServiceError("Cancelled invoices cannot be rendered")

    def render_preview_pdf(self, invoice: Invoice) -> Path:
        if invoice.status is not InvoiceStatus.DRAFT:
            raise InvoiceServiceError("Only draft invoices can be rendered as previews")
        return self.render_service.render_pdf(invoice)

    def _require_record(self, invoice_id: int) -> InvoiceRecord:
        record = self.repository.get(invoice_id)
        if record is None:
            raise InvoiceServiceError(f"Invoice record not found: {invoice_id}")
        return record


def _replace_invoice_state(
    invoice: Invoice,
    status: InvoiceStatus,
    invoice_number: str | None,
) -> Invoice:
    data = invoice.model_dump(
        mode="python",
        exclude={"totals", "vat_breakdown"},
        exclude_none=True,
    )
    data["status"] = status.value
    data["invoice_number"] = invoice_number
    return Invoice.model_validate(data)


def _validate_seller_tax_number(invoice: Invoice) -> None:
    if not is_seller_tax_number_required(invoice):
        return
    if invoice.seller.tax_id:
        return
    raise InvoiceServiceError(
        "Die Steuer-Nr. des Verkäufers ist für Rechnungen über 250 EUR "
        "erforderlich. Bitte im Verkäufer-Fenster die Steuer-Nr. eintragen."
    )
