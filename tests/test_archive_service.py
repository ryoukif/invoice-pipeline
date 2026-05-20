from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4

import pytest

from app.domain.models import Invoice, InvoiceSnapshot
from app.services.archive_service import ArchiveError, ArchiveService

TEST_ARCHIVE_DIR = Path("data") / "test-archives"


def make_test_dir() -> Path:
    directory = TEST_ARCHIVE_DIR / str(uuid4())
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def sample_snapshot() -> InvoiceSnapshot:
    return InvoiceSnapshot(
        invoice=Invoice.model_validate(
            {
                "schema_version": "1.0",
                "status": "FINAL",
                "currency": "EUR",
                "invoice_number": "2026-0001",
                "seller": {
                    "name": "Beispiel Studio",
                    "address": {
                        "street": "Musterstrasse 1",
                        "postal_code": "12345",
                        "city": "Musterstadt",
                        "country": "DE",
                    },
                },
                "customer": {
                    "name": "Muster GmbH",
                    "address": {
                        "street": "Kundenweg 5",
                        "postal_code": "54321",
                        "city": "Kundenstadt",
                        "country": "DE",
                    },
                },
                "issue_date": "2026-05-20",
                "items": [
                    {
                        "description": "Beratung",
                        "quantity": "1.0",
                        "unit": "h",
                        "unit_price": "100.00",
                        "vat_rate": "0.19",
                    }
                ],
            }
        )
    )


def write_artifacts(root: Path) -> tuple[Path, Path, Path]:
    pdf_path = root / "build" / "invoice.pdf"
    tex_path = root / "build" / "invoice.tex"
    log_path = root / "build" / "invoice.log"
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    pdf_path.write_bytes(b"%PDF-1.7\n")
    tex_path.write_text("tex source", encoding="utf-8")
    log_path.write_text("compiler log", encoding="utf-8")
    return pdf_path, tex_path, log_path


def test_archive_final_invoice_creates_complete_archive() -> None:
    root = make_test_dir()
    snapshot = sample_snapshot()
    pdf_path, tex_path, log_path = write_artifacts(root)
    service = ArchiveService(output_root=root / "output")

    archived = service.archive_final_invoice(snapshot, pdf_path, tex_path, log_path)

    assert archived.archive_dir == root / "output" / "2026" / "2026-0001_muster_gmbh"
    assert archived.pdf_path.read_bytes().startswith(b"%PDF")
    assert archived.tex_path.read_text(encoding="utf-8") == "tex source"
    assert archived.compile_log_path is not None
    assert archived.compile_log_path.read_text(encoding="utf-8") == "compiler log"

    payload = json.loads(archived.snapshot_path.read_text(encoding="utf-8"))
    assert payload["invoice"]["invoice_number"] == "2026-0001"
    assert payload["calculated_totals"]["gross"] == "119.00"

    manifest = json.loads(archived.manifest_path.read_text(encoding="utf-8"))
    assert manifest["invoice_number"] == "2026-0001"
    assert manifest["schema_version"] == "1.0"
    assert manifest["files"] == {
        "pdf": "invoice.pdf",
        "snapshot": "invoice.json",
        "tex": "invoice.tex",
        "manifest": "manifest.json",
        "compile_log": "compile.log",
    }


def test_archive_final_invoice_does_not_overwrite_existing_archive() -> None:
    root = make_test_dir()
    snapshot = sample_snapshot()
    pdf_path, tex_path, log_path = write_artifacts(root)
    service = ArchiveService(output_root=root / "output")

    service.archive_final_invoice(snapshot, pdf_path, tex_path, log_path)

    with pytest.raises(ArchiveError, match="already exists"):
        service.archive_final_invoice(snapshot, pdf_path, tex_path, log_path)


def test_archive_final_invoice_accepts_missing_compile_log() -> None:
    root = make_test_dir()
    snapshot = sample_snapshot()
    pdf_path, tex_path, _log_path = write_artifacts(root)
    service = ArchiveService(output_root=root / "output")

    archived = service.archive_final_invoice(snapshot, pdf_path, tex_path)

    assert archived.compile_log_path is None
    manifest = json.loads(archived.manifest_path.read_text(encoding="utf-8"))
    assert "compile_log" not in manifest["files"]
