from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import pytest

from app.domain.invoice_numbering import format_invoice_number
from app.storage.db import connect, initialize_database
from app.storage.repositories import allocate_next_invoice_number

TEST_DB_DIR = Path("data") / "test-dbs"


def make_test_db_path() -> Path:
    TEST_DB_DIR.mkdir(parents=True, exist_ok=True)
    return TEST_DB_DIR / f"{uuid4()}.sqlite3"


def test_format_invoice_number_uses_year_and_four_digit_sequence() -> None:
    assert format_invoice_number(2026, 1) == "2026-0001"
    assert format_invoice_number(2026, 42) == "2026-0042"


def test_format_invoice_number_rejects_invalid_values() -> None:
    with pytest.raises(ValueError, match="year"):
        format_invoice_number(0, 1)

    with pytest.raises(ValueError, match="sequence_number"):
        format_invoice_number(2026, 0)

    with pytest.raises(ValueError, match="sequence_number"):
        format_invoice_number(2026, 10000)


def test_first_invoice_number_for_year_starts_at_one() -> None:
    db_path = make_test_db_path()

    assert allocate_next_invoice_number(db_path, 2026) == "2026-0001"


def test_second_invoice_number_increments_sequence() -> None:
    db_path = make_test_db_path()

    assert allocate_next_invoice_number(db_path, 2026) == "2026-0001"
    assert allocate_next_invoice_number(db_path, 2026) == "2026-0002"


def test_new_year_starts_a_new_sequence() -> None:
    db_path = make_test_db_path()

    assert allocate_next_invoice_number(db_path, 2026) == "2026-0001"
    assert allocate_next_invoice_number(db_path, 2027) == "2027-0001"


def test_sequence_is_persisted_in_repository_table() -> None:
    db_path = make_test_db_path()

    allocate_next_invoice_number(db_path, 2026)
    allocate_next_invoice_number(db_path, 2026)

    with connect(db_path) as connection:
        row = connection.execute(
            "SELECT last_number FROM invoice_sequences WHERE year = ?",
            (2026,),
        ).fetchone()

    assert row["last_number"] == 2


def test_invalid_year_does_not_create_sequence_row() -> None:
    db_path = make_test_db_path()

    with pytest.raises(ValueError, match="year"):
        allocate_next_invoice_number(db_path, 0)

    assert not db_path.exists()


def test_sequence_overflow_does_not_update_last_number() -> None:
    db_path = make_test_db_path()
    initialize_database(db_path)
    with connect(db_path) as connection:
        connection.execute(
            "INSERT INTO invoice_sequences (year, last_number) VALUES (?, ?)",
            (2026, 9999),
        )

    with pytest.raises(ValueError, match="sequence_number"):
        allocate_next_invoice_number(db_path, 2026)

    with connect(db_path) as connection:
        row = connection.execute(
            "SELECT last_number FROM invoice_sequences WHERE year = ?",
            (2026,),
        ).fetchone()

    assert row["last_number"] == 9999
