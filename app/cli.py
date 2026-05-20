"""Command line adapter for the invoice pipeline."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from app import __version__
from app.config import BUILD_DIR, DATA_DIR, OUTPUT_DIR
from app.domain.models import Invoice
from app.services.invoice_service import InvoiceService
from app.storage.db import initialize_database
from app.storage.repositories import InvoiceRepository

DEFAULT_DB_PATH = DATA_DIR / "invoice_pipeline.sqlite3"


def build_parser() -> argparse.ArgumentParser:
    """Create the top-level CLI parser."""
    parser = argparse.ArgumentParser(
        prog="invoice-pipeline",
        description="Invoice pipeline command line interface.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    _add_runtime_options(parser)
    subparsers = parser.add_subparsers(dest="command")

    init_db = subparsers.add_parser("init-db", help="Initialize the SQLite database")
    _add_runtime_options(init_db, suppress_defaults=True)

    create_sample = subparsers.add_parser("create-sample", help="Create a sample draft invoice")
    _add_runtime_options(create_sample, suppress_defaults=True)

    render_sample = subparsers.add_parser("render-sample", help="Render a sample invoice PDF or TeX fallback")
    _add_runtime_options(render_sample, suppress_defaults=True)

    render_invoice = subparsers.add_parser("render-invoice", help="Render an existing invoice")
    _add_runtime_options(render_invoice, suppress_defaults=True)
    render_invoice.add_argument("invoice_id", type=int)

    list_invoices = subparsers.add_parser("list-invoices", help="List stored invoices")
    _add_runtime_options(list_invoices, suppress_defaults=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0

    try:
        return _run_command(args)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


def _run_command(args: argparse.Namespace) -> int:
    match args.command:
        case "init-db":
            initialize_database(args.db)
            print(f"Initialized database: {args.db}")
            return 0
        case "list-invoices":
            _print_invoice_list(InvoiceRepository(args.db))
            return 0
        case "create-sample":
            service = _service_from_args(args)
            draft = service.create_draft(sample_invoice_data())
            invoice_id = service.save_draft(draft)
            print(f"Created sample draft invoice: {invoice_id}")
            return 0
        case "render-sample":
            service = _service_from_args(args)
            draft = service.create_draft(sample_invoice_data())
            _render_draft_with_fallback(service, draft)
            return 0
        case "render-invoice":
            service = _service_from_args(args)
            _render_invoice_with_fallback(service, args.invoice_id)
            return 0
    raise ValueError(f"Unknown command: {args.command}")


def _service_from_args(args: argparse.Namespace) -> InvoiceService:
    return InvoiceService.from_paths(
        db_path=args.db,
        build_root=args.build_root,
        output_root=args.output_root,
    )


def _render_draft_with_fallback(service: InvoiceService, draft: Invoice) -> None:
    try:
        pdf_path = service.render_preview_pdf(draft)
    except Exception as exc:
        tex_path = service.render_service.tex_path_for(draft)
        if not tex_path.exists():
            service.render_service.render_tex(draft)
        print(f"PDF rendering failed: {exc}")
        print(f"Rendered TeX: {tex_path}")
        return
    print(f"Rendered PDF: {pdf_path}")


def _render_invoice_with_fallback(service: InvoiceService, invoice_id: int) -> None:
    record = service.repository.get(invoice_id)
    if record is None:
        raise ValueError(f"Invoice record not found: {invoice_id}")
    invoice = record.snapshot.invoice
    try:
        pdf_path = service.render_invoice_pdf(invoice_id)
    except Exception as exc:
        tex_path = service.render_service.tex_path_for(invoice)
        if not tex_path.exists():
            service.render_service.render_tex(invoice)
        print(f"PDF rendering failed: {exc}")
        print(f"Rendered TeX: {tex_path}")
        return
    print(f"Rendered PDF: {pdf_path}")


def _print_invoice_list(repository: InvoiceRepository) -> None:
    records = repository.list_all()
    if not records:
        print("No invoices found.")
        return
    for record in records:
        invoice_number = record.invoice_number or "-"
        print(
            f"{record.id}\t{record.status.value}\t{invoice_number}\t"
            f"{record.issue_date}\t{record.customer_name}"
        )


def sample_invoice_data() -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "status": "DRAFT",
        "currency": "EUR",
        "seller": {
            "name": "Beispiel Studio",
            "address": {
                "street": "Musterstrasse 1",
                "postal_code": "12345",
                "city": "Musterstadt",
                "country": "DE",
            },
            "phone": "+49 30 123456",
            "email": "rechnung@example.com",
            "tax_id": "12/345/67890",
            "vat_id": "DE123456789",
            "iban": "DE89370400440532013000",
            "bic": "COBADEFFXXX",
        },
        "customer": {
            "name": "Muster GmbH & Co. KG",
            "address": {
                "street": "Kundenweg 5",
                "postal_code": "54321",
                "city": "Kundenstadt",
                "country": "DE",
            },
        },
        "issue_date": "2026-05-20",
        "service_date": "2026-05-20",
        "items": [
            {
                "description": "Beratung & Konzeption",
                "quantity": "2.0",
                "unit": "h",
                "unit_price": "75.00",
                "vat_rate": "0.19",
            },
            {
                "description": "Dokumentation",
                "quantity": "1.0",
                "unit": "pauschal",
                "unit_price": "120.00",
                "vat_rate": "0.19",
            },
        ],
        "payment_terms": "Bitte ueberweisen Sie den Rechnungsbetrag innerhalb von 14 Tagen.",
    }


def _add_runtime_options(parser: argparse.ArgumentParser, suppress_defaults: bool = False) -> None:
    db_default = argparse.SUPPRESS if suppress_defaults else DEFAULT_DB_PATH
    build_default = argparse.SUPPRESS if suppress_defaults else BUILD_DIR
    output_default = argparse.SUPPRESS if suppress_defaults else OUTPUT_DIR
    parser.add_argument(
        "--db",
        type=Path,
        default=db_default,
        help="SQLite database path",
    )
    parser.add_argument(
        "--build-root",
        type=Path,
        default=build_default,
        help="Build directory",
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=output_default,
        help="Output directory",
    )


if __name__ == "__main__":
    raise SystemExit(main())
