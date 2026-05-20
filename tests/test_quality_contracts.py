from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any

from app.domain.models import Invoice

APP_ROOT = Path("app")
ALLOWED_SQL_FILES = {
    Path("app/storage/db.py"),
    Path("app/storage/repositories.py"),
}


def test_sample_invoice_fixture_validates_domain_model(
    sample_invoice_payload: dict[str, Any],
) -> None:
    invoice = Invoice.model_validate(sample_invoice_payload)

    assert invoice.totals.net == Decimal("270.00")
    assert invoice.totals.vat == Decimal("51.30")
    assert invoice.totals.gross == Decimal("321.30")
    assert invoice.vat_breakdown[0].vat_rate == Decimal("0.19")


def test_sample_invoice_fixture_uses_string_money_values(
    sample_invoice_payload: dict[str, Any],
) -> None:
    for item in sample_invoice_payload["items"]:
        assert isinstance(item["quantity"], str)
        assert isinstance(item["unit_price"], str)
        assert isinstance(item["vat_rate"], str)


def test_ui_layer_does_not_import_storage_or_rendering() -> None:
    forbidden = ("app.storage", "app.rendering", "sqlite3", "jinja2", "subprocess")
    for path in Path("app/ui").glob("*.py"):
        source = path.read_text(encoding="utf-8")
        for token in forbidden:
            assert token not in source, f"{path} should not import {token}"


def test_sql_access_stays_in_storage_layer() -> None:
    sql_markers = ("SELECT ", "INSERT ", "UPDATE ", "CREATE TABLE", "PRAGMA ")
    offenders: list[Path] = []
    for path in APP_ROOT.rglob("*.py"):
        if path in ALLOWED_SQL_FILES:
            continue
        source = path.read_text(encoding="utf-8").upper()
        if any(marker in source for marker in sql_markers):
            offenders.append(path)

    assert offenders == []
