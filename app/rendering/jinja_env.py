"""Jinja2 environment for LaTeX templates."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from app.domain.money import quantize_money
from app.rendering.latex_escape import escape_latex

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates"


def create_latex_environment(template_dir: Path = TEMPLATE_DIR) -> Environment:
    """Create a Jinja2 environment with LaTeX-friendly delimiters."""
    environment = Environment(
        loader=FileSystemLoader(template_dir),
        block_start_string=r"\BLOCK{",
        block_end_string="}",
        variable_start_string=r"\VAR{",
        variable_end_string="}",
        comment_start_string=r"\#{",
        comment_end_string="}",
        autoescape=select_autoescape(default=False),
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    environment.filters.update(
        {
            "date_de": format_date_de,
            "decimal_de": format_decimal_de,
            "latex": escape_latex,
            "latex_path": format_latex_path,
            "money": format_money_de,
        }
    )
    return environment


def format_date_de(value: date | None) -> str:
    if value is None:
        return ""
    return value.strftime("%d.%m.%Y")


def format_decimal_de(value: Decimal | int | str) -> str:
    decimal_value = Decimal(str(value))
    text = format(decimal_value.normalize(), "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text.replace(".", ",")


def format_money_de(value: Decimal | int | str, currency: str = "EUR") -> str:
    decimal_value = quantize_money(Decimal(str(value)))
    integer, fraction = f"{decimal_value:.2f}".split(".")
    grouped = _group_thousands(integer)
    return f"{grouped},{fraction} {currency}"


def format_latex_path(value: str | Path) -> str:
    path = Path(value).as_posix().replace("}", "")
    return rf"\detokenize{{{path}}}"


def _group_thousands(integer: str) -> str:
    sign = ""
    if integer.startswith("-"):
        sign = "-"
        integer = integer[1:]
    groups = []
    while integer:
        groups.append(integer[-3:])
        integer = integer[:-3]
    return sign + ".".join(reversed(groups))
