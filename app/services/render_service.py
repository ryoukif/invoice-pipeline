"""Application service for rendering and compiling invoice PDFs."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from app.config import BUILD_DIR
from app.domain.models import Invoice
from app.rendering.latex_renderer import write_invoice_tex
from app.rendering.tex_compiler import compile_tex

TexWriter = Callable[[Invoice, Path], Path]
TexCompiler = Callable[[Path, Path], Path]


class RenderService:
    def __init__(
        self,
        build_root: Path = BUILD_DIR,
        tex_writer: TexWriter = write_invoice_tex,
        tex_compiler: TexCompiler = compile_tex,
    ) -> None:
        self.build_root = build_root
        self.tex_writer = tex_writer
        self.tex_compiler = tex_compiler

    def render_tex(self, invoice: Invoice) -> Path:
        tex_path = self.tex_path_for(invoice)
        return self.tex_writer(invoice, tex_path)

    def render_pdf(self, invoice: Invoice) -> Path:
        tex_path = self.render_tex(invoice)
        return self.tex_compiler(tex_path, tex_path.parent)

    def render_pdf_from_snapshot(self, invoice: Invoice) -> Path:
        return self.render_pdf(invoice)

    def tex_path_for(self, invoice: Invoice) -> Path:
        return self._build_dir(invoice) / "invoice.tex"

    def _build_dir(self, invoice: Invoice) -> Path:
        identifier = invoice.invoice_number or f"draft_{invoice.issue_date.isoformat()}"
        build_dir = self.build_root / identifier
        build_dir.mkdir(parents=True, exist_ok=True)
        return build_dir
