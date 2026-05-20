"""SQLite repositories for invoice persistence."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from pathlib import Path

from app.domain.invoice_numbering import format_invoice_number
from app.domain.models import InvoiceSnapshot, InvoiceStatus
from app.domain.presets import ItemTemplate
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

    def list_party_presets(self, role: str) -> list[dict[str, Any]]:
        _validate_party_role(role)
        with connect(self.db_path) as connection:
            rows = connection.execute(
                """
                SELECT payload_json
                FROM party_presets
                WHERE role = ?
                ORDER BY name COLLATE NOCASE
                """,
                (role,),
            ).fetchall()
        return [json.loads(row["payload_json"]) for row in rows]

    def save_party_preset(self, role: str, party: dict[str, Any]) -> None:
        _validate_party_role(role)
        name = str(party.get("name", "")).strip()
        if not name:
            return
        timestamp = _utc_now()
        payload_json = json.dumps(party, ensure_ascii=False)
        with connect(self.db_path) as connection:
            connection.execute(
                """
                INSERT INTO party_presets (role, name, payload_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(role, name) DO UPDATE SET
                    payload_json = excluded.payload_json,
                    updated_at = excluded.updated_at
                """,
                (role, name, payload_json, timestamp, timestamp),
            )

    def delete_party_preset(self, role: str, name: str) -> None:
        _validate_party_role(role)
        normalized_name = name.strip()
        if not normalized_name:
            return
        with connect(self.db_path) as connection:
            connection.execute(
                "DELETE FROM party_presets WHERE role = ? AND name = ?",
                (role, normalized_name),
            )

    def list_item_templates(self) -> list[ItemTemplate]:
        with connect(self.db_path) as connection:
            rows = connection.execute(
                """
                SELECT key, label, item_type, description, quantity, unit, unit_price, vat_rate
                FROM item_templates
                ORDER BY label COLLATE NOCASE
                """,
            ).fetchall()
        return [_item_template_from_row(row) for row in rows]

    def save_item_template(self, template: ItemTemplate) -> None:
        timestamp = _utc_now()
        with connect(self.db_path) as connection:
            connection.execute(
                """
                INSERT INTO item_templates (
                    key,
                    label,
                    item_type,
                    description,
                    quantity,
                    unit,
                    unit_price,
                    vat_rate,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET
                    label = excluded.label,
                    item_type = excluded.item_type,
                    description = excluded.description,
                    quantity = excluded.quantity,
                    unit = excluded.unit,
                    unit_price = excluded.unit_price,
                    vat_rate = excluded.vat_rate,
                    updated_at = excluded.updated_at
                """,
                (
                    template.key,
                    template.label,
                    template.item_type,
                    template.description,
                    template.quantity,
                    template.unit,
                    template.unit_price,
                    template.vat_rate,
                    timestamp,
                    timestamp,
                ),
            )

    def delete_item_template(self, key: str) -> None:
        with connect(self.db_path) as connection:
            connection.execute("DELETE FROM item_templates WHERE key = ?", (key,))

    def ensure_item_templates(self, templates: list[ItemTemplate]) -> None:
        if self.list_item_templates():
            return
        for template in templates:
            self.save_item_template(template)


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


def _validate_party_role(role: str) -> None:
    if role not in {"seller", "customer"}:
        raise ValueError(f"Unsupported party preset role: {role}")


def _item_template_from_row(row: sqlite3.Row) -> ItemTemplate:
    return ItemTemplate(
        key=row["key"],
        label=row["label"],
        item_type=row["item_type"],
        description=row["description"],
        quantity=row["quantity"],
        unit=row["unit"],
        unit_price=row["unit_price"],
        vat_rate=row["vat_rate"],
    )


def _utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()
