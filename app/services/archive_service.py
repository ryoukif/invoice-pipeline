"""Archive finalized invoice artifacts for auditability."""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from app.config import OUTPUT_DIR
from app.domain.models import Invoice, InvoiceSnapshot


class ArchiveError(RuntimeError):
    """Raised when an invoice output file cannot be archived safely."""


@dataclass(frozen=True)
class ArchivedInvoice:
    archive_dir: Path
    pdf_path: Path
    snapshot_path: Path
    tex_path: Path
    manifest_path: Path
    compile_log_path: Path | None = None


class ArchiveService:
    def __init__(self, output_root: Path = OUTPUT_DIR) -> None:
        self.output_root = output_root

    def archive_final_invoice(
        self,
        snapshot: InvoiceSnapshot,
        pdf_path: Path,
        tex_path: Path,
        compile_log_path: Path | None = None,
    ) -> ArchivedInvoice:
        invoice = snapshot.invoice
        if invoice.invoice_number is None:
            raise ArchiveError("Cannot archive a final invoice without an invoice number")
        if not pdf_path.exists():
            raise FileNotFoundError(pdf_path)
        if not tex_path.exists():
            raise FileNotFoundError(tex_path)

        archive_dir = self.archive_dir_for(invoice)
        if archive_dir.exists():
            raise ArchiveError(f"Archive already exists: {archive_dir}")

        archive_dir.parent.mkdir(parents=True, exist_ok=True)
        archive_dir.mkdir()
        archived_pdf = archive_dir / "invoice.pdf"
        archived_snapshot = archive_dir / "invoice.json"
        archived_tex = archive_dir / "invoice.tex"
        archived_manifest = archive_dir / "manifest.json"
        archived_log = archive_dir / "compile.log" if compile_log_path and compile_log_path.exists() else None

        shutil.copy2(pdf_path, archived_pdf)
        shutil.copy2(tex_path, archived_tex)
        if archived_log is not None:
            shutil.copy2(compile_log_path, archived_log)
        archived_snapshot.write_text(snapshot.model_dump_json(indent=2), encoding="utf-8")
        archived_manifest.write_text(
            _manifest_json(snapshot, archived_log is not None),
            encoding="utf-8",
        )

        return ArchivedInvoice(
            archive_dir=archive_dir,
            pdf_path=archived_pdf,
            snapshot_path=archived_snapshot,
            tex_path=archived_tex,
            manifest_path=archived_manifest,
            compile_log_path=archived_log,
        )

    def archive_dir_for(self, invoice: Invoice) -> Path:
        if invoice.invoice_number is None:
            raise ArchiveError("Cannot build archive path without an invoice number")
        return (
            self.output_root
            / str(invoice.issue_date.year)
            / f"{invoice.invoice_number}_{_slugify(invoice.customer.name)}"
        )


def _manifest_json(snapshot: InvoiceSnapshot, has_compile_log: bool) -> str:
    files = {
        "pdf": "invoice.pdf",
        "snapshot": "invoice.json",
        "tex": "invoice.tex",
        "manifest": "manifest.json",
    }
    if has_compile_log:
        files["compile_log"] = "compile.log"

    manifest = {
        "invoice_number": snapshot.invoice.invoice_number,
        "created_at": datetime.now(UTC).replace(microsecond=0).isoformat(),
        "schema_version": snapshot.schema_version,
        "files": files,
    }
    return json.dumps(manifest, indent=2)


def _slugify(value: str) -> str:
    result = []
    previous_was_separator = False
    for character in value.lower():
        if character.isalnum():
            result.append(character)
            previous_was_separator = False
        elif not previous_was_separator:
            result.append("_")
            previous_was_separator = True
    slug = "".join(result).strip("_")
    return slug or "invoice"
