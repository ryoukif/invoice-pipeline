"""Invoice number formatting rules."""

from __future__ import annotations


def format_invoice_number(year: int, sequence_number: int) -> str:
    """Format invoice numbers as YYYY-NNNN."""
    if year < 1 or year > 9999:
        raise ValueError("year must be between 1 and 9999")
    if sequence_number < 1:
        raise ValueError("sequence_number must be greater than 0")
    if sequence_number > 9999:
        raise ValueError("sequence_number must be at most 9999")
    return f"{year:04d}-{sequence_number:04d}"
