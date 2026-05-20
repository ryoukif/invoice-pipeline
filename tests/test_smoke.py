from __future__ import annotations

import subprocess
import sys


def test_project_imports() -> None:
    import app

    assert app.__version__


def test_cli_help_runs() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "app.cli", "--help"],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    assert "Invoice pipeline command line interface" in result.stdout
