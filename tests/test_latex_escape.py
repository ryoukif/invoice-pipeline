from __future__ import annotations

from app.rendering.latex_escape import escape_latex


def test_escape_latex_escapes_required_special_characters() -> None:
    text = r"GmbH & Co. 50%_#{}"

    assert escape_latex(text) == r"GmbH \& Co. 50\%\_\#\{\}"


def test_escape_latex_handles_none_as_empty_text() -> None:
    assert escape_latex(None) == ""
