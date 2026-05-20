from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from unittest.mock import Mock, patch
from uuid import uuid4

import pytest

from app.rendering.tex_compiler import TexCompilerError, TexCompilerUnavailable, compile_tex

TEST_COMPILER_DIR = Path("data") / "test-compiler"


def make_test_dir() -> Path:
    directory = TEST_COMPILER_DIR / str(uuid4())
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def write_minimal_tex(directory: Path) -> Path:
    tex_path = directory / "invoice.tex"
    tex_path.write_text(
        "\\documentclass{article}\n\\begin{document}\nHello\n\\end{document}\n",
        encoding="utf-8",
    )
    return tex_path


def test_compile_tex_raises_when_latexmk_is_missing() -> None:
    directory = make_test_dir()
    tex_path = write_minimal_tex(directory)

    with patch("app.rendering.tex_compiler.shutil.which", return_value=None):
        with pytest.raises(TexCompilerUnavailable, match="latexmk"):
            compile_tex(tex_path, directory / "build")


def test_compile_tex_raises_when_tex_file_is_missing() -> None:
    directory = make_test_dir()

    with pytest.raises(FileNotFoundError):
        compile_tex(directory / "missing.tex", directory / "build")


def test_compile_tex_invokes_latexmk_and_returns_pdf_path() -> None:
    directory = make_test_dir()
    tex_path = write_minimal_tex(directory)
    output_dir = directory / "build"

    def fake_run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "invoice.pdf").write_bytes(b"%PDF-1.7\n")
        return subprocess.CompletedProcess(command, 0, stdout="ok", stderr="")

    run_mock = Mock(side_effect=fake_run)
    with patch("app.rendering.tex_compiler.shutil.which", return_value="latexmk"):
        with patch("app.rendering.tex_compiler.subprocess.run", run_mock):
            pdf_path = compile_tex(tex_path, output_dir)

    assert pdf_path == output_dir.resolve() / "invoice.pdf"
    command = run_mock.call_args.args[0]
    assert command[:4] == [
        "latexmk",
        "-xelatex",
        "-interaction=nonstopmode",
        "-halt-on-error",
    ]
    assert f"-outdir={output_dir.resolve()}" in command
    assert command[-1] == "invoice.tex"
    assert run_mock.call_args.kwargs["cwd"] == tex_path.resolve().parent
    assert run_mock.call_args.kwargs["check"] is False


def test_compile_tex_failure_includes_returncode_tex_path_and_log_excerpt() -> None:
    directory = make_test_dir()
    tex_path = write_minimal_tex(directory)
    output_dir = directory / "build"
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "invoice.log").write_text(
        "line one\n! Undefined control sequence\n",
        encoding="utf-8",
    )
    result = subprocess.CompletedProcess(["latexmk"], 12, stdout="", stderr="stderr details")

    with patch("app.rendering.tex_compiler.shutil.which", return_value="latexmk"):
        with patch("app.rendering.tex_compiler.subprocess.run", return_value=result):
            with pytest.raises(TexCompilerError) as exc_info:
                compile_tex(tex_path, output_dir)

    message = str(exc_info.value)
    assert "return code 12" in message
    assert str(tex_path.resolve()) in message
    assert "Undefined control sequence" in message


def test_compile_tex_failure_falls_back_to_stderr_excerpt() -> None:
    directory = make_test_dir()
    tex_path = write_minimal_tex(directory)
    result = subprocess.CompletedProcess(
        ["latexmk"],
        1,
        stdout="",
        stderr="fatal latex error",
    )

    with patch("app.rendering.tex_compiler.shutil.which", return_value="latexmk"):
        with patch("app.rendering.tex_compiler.subprocess.run", return_value=result):
            with pytest.raises(TexCompilerError, match="fatal latex error"):
                compile_tex(tex_path, directory / "build")


def test_compile_tex_success_requires_created_pdf() -> None:
    directory = make_test_dir()
    tex_path = write_minimal_tex(directory)
    result = subprocess.CompletedProcess(["latexmk"], 0, stdout="ok", stderr="")

    with patch("app.rendering.tex_compiler.shutil.which", return_value="latexmk"):
        with patch("app.rendering.tex_compiler.subprocess.run", return_value=result):
            with pytest.raises(TexCompilerError, match="no PDF"):
                compile_tex(tex_path, directory / "build")


@pytest.mark.skipif(shutil.which("latexmk") is None, reason="latexmk is not installed")
def test_compile_tex_integration_when_latexmk_is_available() -> None:
    directory = make_test_dir()
    tex_path = write_minimal_tex(directory)

    pdf_path = compile_tex(tex_path, directory / "build")

    assert pdf_path.exists()
