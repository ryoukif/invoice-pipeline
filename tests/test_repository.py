from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from uuid import uuid4

import pytest

from app.domain.models import Invoice, InvoiceSnapshot
from app.domain.presets import ItemTemplate
from app.storage.db import connect, initialize_database
from app.storage.repositories import InvoiceRepository

TEST_DB_DIR = Path("data") / "test-dbs"


def sample_invoice_data() -> dict[str, object]:
    return {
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
            "vat_id": "DE123456789",
        },
        "customer": {
            "name": "Muster GmbH & Co. KG",
            "address": {
                "street": "Kundenweg 5",
                "postal_code": "54321",
                "city": "Kundenstadt",
                "country": "DE",
            },
        },
        "issue_date": "2026-05-20",
        "service_date": "2026-05-20",
        "items": [
            {
                "description": "Beratung & Konzeption",
                "quantity": "2.0",
                "unit": "h",
                "unit_price": "75.00",
                "vat_rate": "0.19",
            }
        ],
    }


def make_snapshot(invoice_number: str = "2026-0001") -> InvoiceSnapshot:
    data = sample_invoice_data()
    data["invoice_number"] = invoice_number
    return InvoiceSnapshot(invoice=Invoice.model_validate(data))


def make_test_db_path() -> Path:
    TEST_DB_DIR.mkdir(parents=True, exist_ok=True)
    return TEST_DB_DIR / f"{uuid4()}.sqlite3"


def test_initialize_database_creates_schema() -> None:
    db_path = make_test_db_path()

    initialize_database(db_path)

    assert db_path.exists()
    with connect(db_path) as connection:
        tables = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }

    assert {
        "schema_migrations",
        "invoices",
        "invoice_sequences",
        "party_presets",
        "item_templates",
    } <= tables


def test_party_presets_are_saved_by_role() -> None:
    repository = InvoiceRepository(make_test_db_path())
    party = {
        "name": "Muster GmbH",
        "address": {
            "street": "Kundenweg 5",
            "postal_code": "54321",
            "city": "Kundenstadt",
            "country": "DE",
        },
    }

    repository.save_party_preset("customer", party)

    assert repository.list_party_presets("customer") == [party]
    assert repository.list_party_presets("seller") == []

    repository.delete_party_preset("customer", "Muster GmbH")

    assert repository.list_party_presets("customer") == []


def test_item_templates_are_saved_and_deleted() -> None:
    repository = InvoiceRepository(make_test_db_path())
    template = ItemTemplate(
        key="sketch_sw",
        label="Sketch s/w 15 EUR",
        item_type="service",
        description="Sketch s/w",
        quantity="1.0",
        unit="h",
        unit_price="15.00",
        vat_rate="0.19",
    )

    repository.save_item_template(template)
    assert repository.list_item_templates() == [template]

    repository.delete_item_template("sketch_sw")
    assert repository.list_item_templates() == []


def test_invoice_snapshot_can_be_saved_and_loaded() -> None:
    repository = InvoiceRepository(make_test_db_path())
    snapshot = make_snapshot()

    invoice_id = repository.save(
        snapshot,
        pdf_path="output/2026/2026-0001/invoice.pdf",
        tex_path="output/2026/2026-0001/invoice.tex",
        snapshot_path="output/2026/2026-0001/invoice.json",
        archive_path="output/2026/2026-0001",
        manifest_path="output/2026/2026-0001/manifest.json",
        compile_log_path="output/2026/2026-0001/compile.log",
    )
    record = repository.get(invoice_id)

    assert record is not None
    assert record.invoice_number == "2026-0001"
    assert record.status.value == "FINAL"
    assert record.customer_name == "Muster GmbH & Co. KG"
    assert record.issue_date == "2026-05-20"
    assert record.currency == "EUR"
    assert record.pdf_path == "output/2026/2026-0001/invoice.pdf"
    assert record.tex_path == "output/2026/2026-0001/invoice.tex"
    assert record.snapshot_path == "output/2026/2026-0001/invoice.json"
    assert record.archive_path == "output/2026/2026-0001"
    assert record.manifest_path == "output/2026/2026-0001/manifest.json"
    assert record.compile_log_path == "output/2026/2026-0001/compile.log"
    assert record.finalized_at is not None
    assert record.snapshot.invoice.invoice_number == "2026-0001"


def test_snapshot_json_is_preserved_as_json() -> None:
    repository = InvoiceRepository(make_test_db_path())
    snapshot = make_snapshot()

    invoice_id = repository.save(snapshot)
    record = repository.get(invoice_id)

    assert record is not None
    payload = json.loads(record.snapshot_json)
    assert payload["schema_version"] == "1.0"
    assert payload["invoice"]["customer"]["name"] == "Muster GmbH & Co. KG"
    assert payload["calculated_totals"]["gross"] == "178.50"


def test_invoice_number_must_be_unique() -> None:
    repository = InvoiceRepository(make_test_db_path())

    repository.save(make_snapshot("2026-0001"))

    with pytest.raises(sqlite3.IntegrityError):
        repository.save(make_snapshot("2026-0001"))


def test_drafts_without_invoice_number_do_not_collide() -> None:
    repository = InvoiceRepository(make_test_db_path())
    data = sample_invoice_data()
    data["status"] = "DRAFT"
    data["invoice_number"] = None
    snapshot = InvoiceSnapshot(invoice=Invoice.model_validate(data))

    first_id = repository.save(snapshot)
    second_id = repository.save(snapshot)

    assert repository.get(first_id) is not None
    assert repository.get(second_id) is not None


def test_initialize_database_adds_archive_columns_to_existing_database() -> None:
    db_path = make_test_db_path()
    with connect(db_path) as connection:
        connection.executescript(
            """
            CREATE TABLE invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_number TEXT UNIQUE,
                status TEXT NOT NULL,
                customer_name TEXT NOT NULL,
                issue_date TEXT NOT NULL,
                currency TEXT NOT NULL DEFAULT 'EUR',
                snapshot_json TEXT NOT NULL,
                pdf_path TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                finalized_at TEXT
            );
            """
        )

    initialize_database(db_path)

    with connect(db_path) as connection:
        columns = {
            row["name"]
            for row in connection.execute("PRAGMA table_info(invoices)").fetchall()
        }

    assert {
        "tex_path",
        "snapshot_path",
        "archive_path",
        "manifest_path",
        "compile_log_path",
    } <= columns
