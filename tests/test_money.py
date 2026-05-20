from __future__ import annotations

from decimal import Decimal

from app.domain.money import MONEY_QUANT, quantize_money


def test_quantize_money_rounds_half_up() -> None:
    assert MONEY_QUANT == Decimal("0.01")
    assert quantize_money(Decimal("10.005")) == Decimal("10.01")
