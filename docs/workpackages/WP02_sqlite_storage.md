# WP02 – SQLite Storage and Repository Layer

## Ziel

Implementiere eine robuste SQLite-Persistenz für Kunden, Entwürfe, Rechnungen und Nummernkreise.

## Aufgaben für Codex

1. Erstelle `app/storage/db.py`.
2. Erstelle `app/storage/schema.sql`.
3. Erstelle `app/storage/repositories.py`.
4. Implementiere eine Initialisierung:
   - Datenbankdatei erzeugen
   - Schema anwenden
   - Migrationstabelle vorbereiten
5. Speichere Rechnungen als:
   - strukturierte Metadaten
   - JSON-Snapshot
   - Status
   - Pfade zu gerenderten Dateien
6. Verwende Transaktionen für Schreibvorgänge.
7. Lege sinnvolle Indizes an:
   - invoice number
   - customer name
   - issue date
   - status

## Empfohlenes Minimal-Schema

```sql
CREATE TABLE invoices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_number TEXT UNIQUE,
    status TEXT NOT NULL,
    customer_name TEXT NOT NULL,
    issue_date TEXT NOT NULL,
    currency TEXT NOT NULL DEFAULT 'EUR',
    snapshot_json TEXT NOT NULL,
    pdf_path TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    finalized_at TEXT
);
```

Zusätzlich:

```sql
CREATE TABLE invoice_sequences (
    year INTEGER PRIMARY KEY,
    last_number INTEGER NOT NULL
);
```

Optional später:

```sql
customers
invoice_items
settings
```

## Vorgeschlagene Dateien

```text
app/storage/db.py
app/storage/schema.sql
app/storage/repositories.py
tests/test_repository.py
```

## Akzeptanzkriterien

- Datenbank wird automatisch initialisiert.
- Rechnung kann gespeichert und geladen werden.
- Snapshot bleibt als JSON erhalten.
- Invoice Number ist unique.
- Tests verwenden temporäre SQLite-Datei.
- Keine UI-Abhängigkeit.
