"""Compile LaTeX files to PDF through latexmk."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


class TexCompilerError(RuntimeError):
    """Raised when LaTeX compilation fails."""


class TexCompilerUnavailable(TexCompilerError):
    """Raised when latexmk cannot be found."""


def compile_tex(tex_path: Path, output_dir: Path) -> Path:
    """Compile a TeX file to PDF and return the resulting PDF path."""
    tex_path = tex_path.resolve()
    output_dir = output_dir.resolve()
    if not tex_path.exists():
        raise FileNotFoundError(tex_path)

    latexmk = shutil.which("latexmk")
    if latexmk is None:
        raise TexCompilerUnavailable("latexmk is not available on PATH")

    output_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = output_dir / tex_path.with_suffix(".pdf").name
    command = [
        latexmk,
        "-xelatex",
        "-interaction=nonstopmode",
        "-halt-on-error",
        f"-outdir={output_dir}",
        tex_path.name,
    ]
    result = subprocess.run(
        command,
        cwd=tex_path.parent,
        capture_output=True,
        text=True,
        check=False,
    )

    if result.returncode != 0:
        raise TexCompilerError(_format_failure(tex_path, output_dir, result))
    if not pdf_path.exists():
        raise TexCompilerError(
            f"latexmk finished successfully but no PDF was created\n"
            f"TeX file: {tex_path}\n"
            f"Expected PDF: {pdf_path}"
        )

    return pdf_path


def _format_failure(
    tex_path: Path,
    output_dir: Path,
    result: subprocess.CompletedProcess[str],
) -> str:
    excerpt = _read_log_excerpt(output_dir / f"{tex_path.stem}.log")
    if not excerpt:
        excerpt = _stream_excerpt(result.stderr) or _stream_excerpt(result.stdout)
    if not excerpt:
        excerpt = "No compiler output captured."

    return (
        f"latexmk failed with return code {result.returncode}\n"
        f"TeX file: {tex_path}\n"
        f"Log excerpt:\n{excerpt}"
    )


def _read_log_excerpt(log_path: Path, max_lines: int = 20) -> str:
    if not log_path.exists():
        return ""
    lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
    return "\n".join(lines[-max_lines:])


def _stream_excerpt(output: str | None, max_lines: int = 20) -> str:
    if not output:
        return ""
    return "\n".join(output.splitlines()[-max_lines:])
