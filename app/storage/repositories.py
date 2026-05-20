"""SQLite repositories for invoice persistence."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from app.domain.invoice_numbering import format_invoice_number
from app.domain.models import InvoiceSnapshot, InvoiceStatus
from app.storage.db import connect, initialize_database


@dataclass(frozen=True)
class InvoiceRecord:
    id: int
    invoice_number: str | None
    status: InvoiceStatus
    customer_name: str
    issue_date: str
    currency: str
    snapshot_json: str
    pdf_path: str | None
    tex_path: str | None
    snapshot_path: str | None
    archive_path: str | None
    manifest_path: str | None
    compile_log_path: str | None
    created_at: str
    updated_at: str
    finalized_at: str | None

    @property
    def snapshot(self) -> InvoiceSnapshot:
        return InvoiceSnapshot.model_validate_json(self.snapshot_json)


class InvoiceRepository:
    """Persist invoice snapshots and searchable invoice metadata."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        initialize_database(db_path)

    def save(
        self,
        snapshot: InvoiceSnapshot,
        pdf_path: Path | str | None = None,
        tex_path: Path | str | None = None,
        snapshot_path: Path | str | None = None,
        archive_path: Path | str | None = None,
        manifest_path: Path | str | None = None,
        compile_log_path: Path | str | None = None,
    ) -> int:
        invoice = snapshot.invoice
        snapshot_json = snapshot.model_dump_json(indent=2)
        timestamp = _utc_now()
        finalized_at = timestamp if invoice.status is InvoiceStatus.FINAL else None

        with connect(self.db_path) as connection:
            cursor = connection.execute(
                """
                INSERT INTO invoices (
                    invoice_number,
                    status,
                    customer_name,
                    issue_date,
                    currency,
                    snapshot_json,
                    pdf_path,
                    tex_path,
                    snapshot_path,
                    archive_path,
                    manifest_path,
                    compile_log_path,
                    created_at,
                    updated_at,
                    finalized_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    invoice.invoice_number,
                    invoice.status.value,
                    invoice.customer.name,
                    invoice.issue_date.isoformat(),
                    invoice.currency,
                    snapshot_json,
                    str(pdf_path) if pdf_path is not None else None,
                    str(tex_path) if tex_path is not None else None,
                    str(snapshot_path) if snapshot_path is not None else None,
                    str(archive_path) if archive_path is not None else None,
                    str(manifest_path) if manifest_path is not None else None,
                    str(compile_log_path) if compile_log_path is not None else None,
                    timestamp,
                    timestamp,
                    finalized_at,
                ),
            )
            invoice_id = cursor.lastrowid

        if invoice_id is None:
            raise RuntimeError("SQLite did not return an invoice id")
        return int(invoice_id)

    def get(self, invoice_id: int) -> InvoiceRecord | None:
        with connect(self.db_path) as connection:
            row = connection.execute(
                "SELECT * FROM invoices WHERE id = ?",
                (invoice_id,),
            ).fetchone()

        return _record_from_row(row) if row is not None else None

    def get_by_invoice_number(self, invoice_number: str) -> InvoiceRecord | None:
        with connect(self.db_path) as connection:
            row = connection.execute(
                "SELECT * FROM invoices WHERE invoice_number = ?",
                (invoice_number,),
            ).fetchone()

        return _record_from_row(row) if row is not None else None

    def list_all(self) -> list[InvoiceRecord]:
        with connect(self.db_path) as connection:
            rows = connection.execute(
                "SELECT * FROM invoices ORDER BY issue_date DESC, id DESC",
            ).fetchall()

        return [_record_from_row(row) for row in rows]


def save_invoice_snapshot(
    db_path: Path,
    snapshot: InvoiceSnapshot,
    pdf_path: Path | str | None = None,
    tex_path: Path | str | None = None,
    snapshot_path: Path | str | None = None,
    archive_path: Path | str | None = None,
    manifest_path: Path | str | None = None,
    compile_log_path: Path | str | None = None,
) -> int:
    """Convenience wrapper for small scripts and tests."""
    return InvoiceRepository(db_path).save(
        snapshot,
        pdf_path=pdf_path,
        tex_path=tex_path,
        snapshot_path=snapshot_path,
        archive_path=archive_path,
        manifest_path=manifest_path,
        compile_log_path=compile_log_path,
    )


def allocate_next_invoice_number(db_path: Path, year: int) -> str:
    """Atomically increment and return the next invoice number for a year."""
    format_invoice_number(year, 1)
    initialize_database(db_path)
    with connect(db_path) as connection:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute(
            "SELECT last_number FROM invoice_sequences WHERE year = ?",
            (year,),
        ).fetchone()
        next_number = 1 if row is None else int(row["last_number"]) + 1
        invoice_number = format_invoice_number(year, next_number)
        connection.execute(
            """
            INSERT INTO invoice_sequences (year, last_number)
            VALUES (?, ?)
            ON CONFLICT(year) DO UPDATE SET last_number = excluded.last_number
            """,
            (year, next_number),
        )

    return invoice_number


def _record_from_row(row: sqlite3.Row) -> InvoiceRecord:
    return InvoiceRecord(
        id=row["id"],
        invoice_number=row["invoice_number"],
        status=InvoiceStatus(row["status"]),
        customer_name=row["customer_name"],
        issue_date=row["issue_date"],
        currency=row["currency"],
        snapshot_json=row["snapshot_json"],
        pdf_path=row["pdf_path"],
        tex_path=row["tex_path"],
        snapshot_path=row["snapshot_path"],
        archive_path=row["archive_path"],
        manifest_path=row["manifest_path"],
        compile_log_path=row["compile_log_path"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        finalized_at=row["finalized_at"],
    )


def _utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()
