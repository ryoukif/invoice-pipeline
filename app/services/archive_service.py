"""Minimal file archival helpers used during invoice finalization."""

from __future__ import annotations

import shutil
from pathlib import Path

from app.config import OUTPUT_DIR
from app.domain.models import Invoice


class ArchiveError(RuntimeError):
    """Raised when an invoice output file cannot be archived safely."""


class ArchiveService:
    def __init__(self, output_root: Path = OUTPUT_DIR) -> None:
        self.output_root = output_root

    def store_final_pdf(self, invoice: Invoice, pdf_path: Path) -> Path:
        if invoice.invoice_number is None:
            raise ArchiveError("Cannot archive a final PDF without an invoice number")
        if not pdf_path.exists():
            raise FileNotFoundError(pdf_path)

        year_dir = self.output_root / str(invoice.issue_date.year)
        year_dir.mkdir(parents=True, exist_ok=True)
        destination = year_dir / _pdf_filename(invoice)
        if destination.exists():
            raise ArchiveError(f"Archive PDF already exists: {destination}")

        shutil.copy2(pdf_path, destination)
        return destination


def _pdf_filename(invoice: Invoice) -> str:
    assert invoice.invoice_number is not None
    customer_slug = _slugify(invoice.customer.name)
    return f"{invoice.invoice_number}_{customer_slug}.pdf"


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
