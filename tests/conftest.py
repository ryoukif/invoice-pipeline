from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest


@pytest.fixture
def sample_invoice_payload() -> dict[str, Any]:
    fixture_path = Path(__file__).parent / "fixtures" / "sample_invoice.json"
    return json.loads(fixture_path.read_text(encoding="utf-8"))
