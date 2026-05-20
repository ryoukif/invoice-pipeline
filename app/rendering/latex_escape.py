"""Escaping for user-controlled text in LaTeX templates."""

from __future__ import annotations

LATEX_REPLACEMENTS = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}


def escape_latex(value: object) -> str:
    """Escape a value for safe use as plain text in LaTeX."""
    text = "" if value is None else str(value)
    return "".join(LATEX_REPLACEMENTS.get(character, character) for character in text)
