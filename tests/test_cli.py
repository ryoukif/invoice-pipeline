from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from app import cli

TEST_CLI_DIR = Path("data") / "test-cli"


def make_paths() -> tuple[Path, Path, Path]:
    root = TEST_CLI_DIR / str(uuid4())
    return root / "invoices.sqlite3", root / "build", root / "output"


def args(command: str, db_path: Path, build_root: Path, output_root: Path) -> list[str]:
    return [
        command,
        "--db",
        str(db_path),
        "--build-root",
        str(build_root),
        "--output-root",
        str(output_root),
    ]


def test_init_db_creates_database(capsys) -> None:
    db_path, build_root, output_root = make_paths()

    assert cli.main(args("init-db", db_path, build_root, output_root)) == 0

    assert db_path.exists()
    assert "Initialized database" in capsys.readouterr().out


def test_create_sample_and_list_invoices(capsys) -> None:
    db_path, build_root, output_root = make_paths()

    assert cli.main(args("create-sample", db_path, build_root, output_root)) == 0
    create_output = capsys.readouterr().out
    assert "Created sample draft invoice: 1" in create_output

    assert cli.main(args("list-invoices", db_path, build_root, output_root)) == 0
    list_output = capsys.readouterr().out
    assert "DRAFT" in list_output
    assert "Muster GmbH & Co. KG" in list_output


def test_render_sample_writes_tex_when_pdf_compilation_fails(monkeypatch, capsys) -> None:
    db_path, build_root, output_root = make_paths()
    monkeypatch.setattr("app.rendering.tex_compiler.shutil.which", lambda name: None)

    assert cli.main(args("render-sample", db_path, build_root, output_root)) == 0

    output = capsys.readouterr().out
    tex_path = build_root / "draft_2026-05-20" / "invoice.tex"
    assert "PDF rendering failed" in output
    assert f"Rendered TeX: {tex_path}" in output
    assert tex_path.exists()


def test_render_invoice_writes_tex_for_existing_draft_without_tex(monkeypatch, capsys) -> None:
    db_path, build_root, output_root = make_paths()
    monkeypatch.setattr("app.rendering.tex_compiler.shutil.which", lambda name: None)

    assert cli.main(args("create-sample", db_path, build_root, output_root)) == 0
    capsys.readouterr()

    render_args = args("render-invoice", db_path, build_root, output_root) + ["1"]
    assert cli.main(render_args) == 0

    output = capsys.readouterr().out
    tex_path = build_root / "draft_2026-05-20" / "invoice.tex"
    assert "Rendered TeX" in output
    assert tex_path.exists()


def test_render_invoice_reports_missing_record(capsys) -> None:
    db_path, build_root, output_root = make_paths()

    assert cli.main(args("render-invoice", db_path, build_root, output_root) + ["999"]) == 1

    assert "Invoice record not found: 999" in capsys.readouterr().err


def test_cli_help_still_runs(capsys) -> None:
    try:
        cli.main(["--help"])
    except SystemExit as exc:
        assert exc.code == 0

    assert "render-sample" in capsys.readouterr().out
