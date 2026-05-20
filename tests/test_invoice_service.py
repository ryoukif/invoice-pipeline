from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest

from app.domain.models import Invoice, InvoiceSnapshot, InvoiceStatus
from app.domain.presets import ItemTemplate
from app.services.archive_service import ArchiveService
from app.services.invoice_service import InvoiceService, InvoiceServiceError
from app.services.render_service import RenderService
from app.storage.repositories import InvoiceRepository

TEST_SERVICE_DIR = Path("data") / "test-services"


def make_test_dir() -> Path:
    directory = TEST_SERVICE_DIR / str(uuid4())
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def sample_invoice_data() -> dict[str, object]:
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
            "tax_id": "12/345/67890",
            "vat_id": "DE123456789",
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
                "description": "Beratung",
                "quantity": "2.0",
                "unit": "h",
                "unit_price": "75.00",
                "vat_rate": "0.19",
            }
        ],
    }


def make_service(root: Path) -> InvoiceService:
    repository = InvoiceRepository(root / "invoices.sqlite3")

    def tex_writer(invoice: Invoice, tex_path: Path) -> Path:
        tex_path.parent.mkdir(parents=True, exist_ok=True)
        tex_path.write_text(f"Invoice {invoice.invoice_number}", encoding="utf-8")
        return tex_path

    def tex_compiler(tex_path: Path, output_dir: Path) -> Path:
        pdf_path = output_dir / "invoice.pdf"
        pdf_path.write_bytes(b"%PDF-1.7\n")
        (output_dir / "invoice.log").write_text("compiler log", encoding="utf-8")
        return pdf_path

    render_service = RenderService(
        build_root=root / "build",
        tex_writer=tex_writer,
        tex_compiler=tex_compiler,
    )
    archive_service = ArchiveService(output_root=root / "output")

    def allocator(db_path: Path, year: int) -> str:
        assert db_path == repository.db_path
        return f"{year}-0001"

    return InvoiceService(repository, render_service, archive_service, number_allocator=allocator)


def test_create_and_save_and_load_draft() -> None:
    root = make_test_dir()
    service = make_service(root)

    draft = service.create_draft(sample_invoice_data())
    invoice_id = service.save_draft(draft)
    loaded = service.load_draft(invoice_id)

    assert loaded.status is InvoiceStatus.DRAFT
    assert loaded.invoice_number is None
    assert loaded.customer.name == "Muster GmbH & Co. KG"


def test_list_and_load_invoice_records() -> None:
    root = make_test_dir()
    service = make_service(root)
    draft = service.create_draft(sample_invoice_data())
    invoice_id = service.save_draft(draft)

    records = service.list_invoices()
    loaded = service.load_invoice(invoice_id)

    assert [record.id for record in records] == [invoice_id]
    assert loaded.customer.name == "Muster GmbH & Co. KG"


def test_service_manages_presets_in_database() -> None:
    service = make_service(make_test_dir())
    party = {
        "name": "Neue Kundin",
        "address": {
            "street": "Neue Straße 1",
            "postal_code": "10115",
            "city": "Berlin",
            "country": "DE",
        },
    }
    template = ItemTemplate(
        key="custom_sketch",
        label="Sketch 25 EUR",
        item_type="service",
        description="Sketch",
        quantity="1.0",
        unit="h",
        unit_price="25.00",
        vat_rate="0.19",
    )

    service.save_customer_preset(party)
    service.save_item_template(template)

    assert service.list_customer_presets() == [party]
    assert template in service.list_item_templates()

    service.delete_customer_preset("Neue Kundin")

    assert service.list_customer_presets() == []


def test_service_migrates_legacy_settings_presets() -> None:
    service = make_service(make_test_dir())
    seller = {
        "name": "Atelier",
        "address": {
            "street": "Studio 1",
            "postal_code": "12345",
            "city": "Kunststadt",
            "country": "DE",
        },
    }
    template = ItemTemplate(
        key="legacy_template",
        label="Legacy Template",
        item_type="goods",
        description="Print",
        quantity="1.0",
        unit="Stk.",
        unit_price="15.00",
        vat_rate="0.19",
    )

    service.migrate_presets_from_settings([seller], [], [template])

    assert service.list_seller_presets() == [seller]
    assert template in service.list_item_templates()


def test_save_draft_rejects_final_invoice() -> None:
    service = make_service(make_test_dir())
    final_invoice = Invoice.model_validate(
        sample_invoice_data() | {"status": "FINAL", "invoice_number": "2026-0001"}
    )

    with pytest.raises(InvoiceServiceError, match="draft"):
        service.save_draft(final_invoice)


def test_finalization_creates_snapshot_pdf_and_final_record() -> None:
    root = make_test_dir()
    service = make_service(root)
    draft = service.create_draft(sample_invoice_data())

    result = service.finalize_invoice(draft)
    record = service.repository.get(result.invoice_id)

    assert result.snapshot.invoice.status is InvoiceStatus.FINAL
    assert result.snapshot.invoice.invoice_number == "2026-0001"
    assert result.tex_path.exists()
    assert result.pdf_path.exists()
    archive_dir = root / "output" / "2026" / "2026-0001_muster_gmbh_co_kg"
    assert result.archive_dir == archive_dir
    assert result.pdf_path == archive_dir / "invoice.pdf"
    assert result.snapshot_path == archive_dir / "invoice.json"
    assert result.tex_path == archive_dir / "invoice.tex"
    assert result.manifest_path == archive_dir / "manifest.json"
    assert result.compile_log_path == archive_dir / "compile.log"
    assert (archive_dir / "compile.log").exists()
    assert record is not None
    assert record.status is InvoiceStatus.FINAL
    assert record.invoice_number == "2026-0001"
    assert record.pdf_path == str(result.pdf_path)
    assert record.tex_path == str(result.tex_path)
    assert record.snapshot_path == str(result.snapshot_path)
    assert record.archive_path == str(result.archive_dir)
    assert record.manifest_path == str(result.manifest_path)
    assert record.compile_log_path == str(archive_dir / "compile.log")


def test_invoice_number_is_assigned_only_during_finalization() -> None:
    root = make_test_dir()
    service = make_service(root)
    draft = service.create_draft(sample_invoice_data())

    draft_id = service.save_draft(draft)
    record = service.repository.get(draft_id)

    assert draft.invoice_number is None
    assert record is not None
    assert record.invoice_number is None
    assert service.finalize_invoice(draft).snapshot.invoice.invoice_number == "2026-0001"


def test_finalized_records_are_not_loaded_as_editable_drafts() -> None:
    service = make_service(make_test_dir())
    result = service.finalize_invoice(service.create_draft(sample_invoice_data()))

    with pytest.raises(InvoiceServiceError, match="draft"):
        service.load_draft(result.invoice_id)


def test_finalize_preserves_blank_country_fields() -> None:
    service = make_service(make_test_dir())
    data = sample_invoice_data()
    data["seller"]["address"]["country"] = None  # type: ignore[index]
    data["customer"]["address"]["country"] = None  # type: ignore[index]

    draft = service.create_draft(data)
    result = service.finalize_invoice(draft)
    stored = service.load_invoice(result.invoice_id)

    assert result.snapshot.invoice.seller.address.country is None
    assert result.snapshot.invoice.customer.address.country is None
    assert stored.seller.address.country is None
    assert stored.customer.address.country is None


def test_finalization_failure_does_not_save_final_record() -> None:
    root = make_test_dir()
    repository = InvoiceRepository(root / "invoices.sqlite3")

    def tex_writer(invoice: Invoice, tex_path: Path) -> Path:
        tex_path.parent.mkdir(parents=True, exist_ok=True)
        tex_path.write_text("diagnostic tex", encoding="utf-8")
        return tex_path

    def failing_compiler(tex_path: Path, output_dir: Path) -> Path:
        raise RuntimeError("compiler exploded")

    service = InvoiceService(
        repository=repository,
        render_service=RenderService(
            build_root=root / "build",
            tex_writer=tex_writer,
            tex_compiler=failing_compiler,
        ),
        archive_service=ArchiveService(output_root=root / "output"),
        number_allocator=lambda db_path, year: f"{year}-0001",
    )

    with pytest.raises(InvoiceServiceError, match="compiler exploded"):
        service.finalize_invoice(service.create_draft(sample_invoice_data()))

    assert repository.list_all() == []
    assert (root / "build" / "2026-0001" / "invoice.tex").exists()


def test_finalization_rejects_empty_draft_before_allocating_number() -> None:
    root = make_test_dir()
    repository = InvoiceRepository(root / "invoices.sqlite3")
    allocator_called = False

    def allocator(db_path: Path, year: int) -> str:
        nonlocal allocator_called
        allocator_called = True
        return f"{year}-0001"

    service = InvoiceService(
        repository=repository,
        render_service=RenderService(build_root=root / "build"),
        archive_service=ArchiveService(output_root=root / "output"),
        number_allocator=allocator,
    )
    data = sample_invoice_data()
    data["items"] = []

    with pytest.raises(InvoiceServiceError, match="keine abrechenbare Position"):
        service.finalize_invoice(service.create_draft(data))

    assert allocator_called is False
    assert repository.list_all() == []


def test_create_draft_requires_seller_tax_number_above_small_invoice_limit() -> None:
    service = make_service(make_test_dir())
    data = sample_invoice_data()
    data["seller"].pop("tax_id")  # type: ignore[union-attr]
    data["items"][0]["quantity"] = "4.0"  # type: ignore[index]

    with pytest.raises(InvoiceServiceError, match="Steuer-Nr."):
        service.create_draft(data)


def test_create_draft_allows_missing_seller_tax_number_for_small_invoice() -> None:
    service = make_service(make_test_dir())
    data = sample_invoice_data()
    data["seller"].pop("tax_id")  # type: ignore[union-attr]
    data["items"][0]["unit_price"] = "100.00"  # type: ignore[index]

    draft = service.create_draft(data)

    assert draft.totals.gross == Decimal("238.00")


def test_create_draft_allows_missing_seller_tax_number_at_small_invoice_limit() -> None:
    service = make_service(make_test_dir())
    data = sample_invoice_data()
    data["seller"].pop("tax_id")  # type: ignore[union-attr]
    data["items"] = [
        {
            "description": "Kleinbetragsleistung",
            "quantity": "1.0",
            "unit": "pauschal",
            "unit_price": "250.00",
            "vat_rate": "0.00",
        }
    ]

    draft = service.create_draft(data)

    assert draft.totals.gross == Decimal("250.00")


def test_number_allocation_failure_is_wrapped() -> None:
    root = make_test_dir()

    def failing_allocator(db_path: Path, year: int) -> str:
        raise RuntimeError("sequence locked")

    service = InvoiceService(
        repository=InvoiceRepository(root / "invoices.sqlite3"),
        render_service=RenderService(build_root=root / "build"),
        archive_service=ArchiveService(output_root=root / "output"),
        number_allocator=failing_allocator,
    )

    with pytest.raises(InvoiceServiceError, match="sequence locked"):
        service.finalize_invoice(service.create_draft(sample_invoice_data()))


def test_rerender_pdf_from_snapshot_requires_final_snapshot() -> None:
    service = make_service(make_test_dir())
    draft = service.create_draft(sample_invoice_data())

    with pytest.raises(InvoiceServiceError, match="finalized"):
        service.rerender_pdf_from_snapshot(InvoiceSnapshot(invoice=draft))


def test_render_preview_pdf_renders_draft_without_saving_record() -> None:
    service = make_service(make_test_dir())
    draft = service.create_draft(sample_invoice_data())

    pdf_path = service.render_preview_pdf(draft)

    assert pdf_path.exists()
    assert service.repository.list_all() == []


def test_render_preview_pdf_rejects_final_invoice() -> None:
    service = make_service(make_test_dir())
    final_invoice = Invoice.model_validate(
        sample_invoice_data() | {"status": "FINAL", "invoice_number": "2026-0001"}
    )

    with pytest.raises(InvoiceServiceError, match="previews"):
        service.render_preview_pdf(final_invoice)


def test_rerender_pdf_from_final_snapshot_returns_build_pdf() -> None:
    service = make_service(make_test_dir())
    result = service.finalize_invoice(service.create_draft(sample_invoice_data()))

    pdf_path = service.rerender_pdf_from_snapshot(result.snapshot)

    assert pdf_path.name == "invoice.pdf"
    assert pdf_path.parent.name == "2026-0001"
    assert pdf_path.exists()
