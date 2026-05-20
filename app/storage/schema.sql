CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

INSERT OR IGNORE INTO schema_migrations (version, name)
VALUES (1, 'initial_storage_schema');

CREATE TABLE IF NOT EXISTS invoices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_number TEXT UNIQUE,
    status TEXT NOT NULL,
    customer_name TEXT NOT NULL,
    issue_date TEXT NOT NULL,
    currency TEXT NOT NULL DEFAULT 'EUR',
    snapshot_json TEXT NOT NULL,
    pdf_path TEXT,
    tex_path TEXT,
    snapshot_path TEXT,
    archive_path TEXT,
    manifest_path TEXT,
    compile_log_path TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    finalized_at TEXT
);

CREATE TABLE IF NOT EXISTS invoice_sequences (
    year INTEGER PRIMARY KEY,
    last_number INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS party_presets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    role TEXT NOT NULL CHECK (role IN ('seller', 'customer')),
    name TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(role, name)
);

CREATE TABLE IF NOT EXISTS item_templates (
    key TEXT PRIMARY KEY,
    label TEXT NOT NULL,
    item_type TEXT NOT NULL CHECK (item_type IN ('service', 'goods')),
    description TEXT NOT NULL,
    quantity TEXT NOT NULL,
    unit TEXT NOT NULL,
    unit_price TEXT NOT NULL,
    vat_rate TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_invoices_invoice_number
    ON invoices (invoice_number);

CREATE INDEX IF NOT EXISTS idx_invoices_customer_name
    ON invoices (customer_name);

CREATE INDEX IF NOT EXISTS idx_invoices_issue_date
    ON invoices (issue_date);

CREATE INDEX IF NOT EXISTS idx_invoices_status
    ON invoices (status);

CREATE INDEX IF NOT EXISTS idx_party_presets_role_name
    ON party_presets (role, name);
