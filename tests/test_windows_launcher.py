from __future__ import annotations

from pathlib import Path


def test_windows_launcher_checks_runtime_and_installs_dependencies() -> None:
    launcher = Path("start_invoice_app.cmd")
    source = launcher.read_text(encoding="utf-8")

    assert "Python 3.12 or newer was not found" in source
    assert "sys.version_info >= (3, 12)" in source
    assert "call :require_tool latexmk" in source
    assert "call :require_tool xelatex" in source
    assert "where %~1" in source
    assert "-m pip install -e" in source
    assert "import PyQt6, jinja2, pydantic" in source
    assert "%PYTHON_CMD% -m app.main" in source
    assert source.count("pause") >= 4
