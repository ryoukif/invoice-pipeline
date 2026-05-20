"""SQLite storage and repository layer."""

from app.storage.db import DEFAULT_DB_PATH, connect, initialize_database
from app.storage.repositories import (
    InvoiceRecord,
    InvoiceRepository,
    allocate_next_invoice_number,
    save_invoice_snapshot,
)

__all__ = [
    "DEFAULT_DB_PATH",
    "InvoiceRecord",
    "InvoiceRepository",
    "allocate_next_invoice_number",
    "connect",
    "initialize_database",
    "save_invoice_snapshot",
]
