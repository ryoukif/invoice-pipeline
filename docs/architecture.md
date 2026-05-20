# Architecture Notes

## Ziel

Die Anwendung soll Rechnungen erfassen, speichern, rendern und archivieren. Sie soll später um E-Rechnungsformate erweitert werden können, ohne die UI oder das Datenmodell grundlegend umzubauen.

## Schichten

### 1. UI Layer

Paket: `app/ui/`

Aufgabe:

- Eingaben erfassen
- Validierungsfehler anzeigen
- Rechnungsentwurf öffnen/speichern/finalisieren
- PDF-Erzeugung starten
- keine Berechnungslogik
- keine SQL-Zugriffe
- keine direkten LaTeX-Aufrufe

### 2. Application Service Layer

Paket: `app/services/`

Aufgabe:

- Workflows koordinieren
- Rechnung als Entwurf speichern
- Rechnung finalisieren
- Nummer vergeben
- Renderer aufrufen
- Archiv schreiben

Beispiel:

```python
InvoiceService.create_draft(...)
InvoiceService.update_draft(...)
InvoiceService.finalize_invoice(...)
RenderService.render_pdf(...)
ArchiveService.archive_final_invoice(...)
```

### 3. Domain Layer

Paket: `app/domain/`

Aufgabe:

- Pydantic-Modelle
- Geldbeträge mit `Decimal`
- Steuerberechnung
- Summenlogik
- Statuslogik
- keine UI-Abhängigkeiten
- keine Datenbank-Abhängigkeiten

### 4. Storage Layer

Paket: `app/storage/`

Aufgabe:

- SQLite-Verbindung
- Schema
- Repositories
- Transaktionen
- Migrationen

### 5. Rendering Layer

Paket: `app/rendering/`

Aufgabe:

- Jinja2-LaTeX-Umgebung
- LaTeX-Escaping
- Template-Rendering
- XeLaTeX/latexmk-Aufruf
- Build-Verzeichnis verwalten
- Compilerfehler lesbar machen

### 6. Future E-Invoice Layer

Späteres Paket: `app/einvoice/`

Aufgabe:

- EN16931-konforme Daten aus Domain-Modell ableiten
- XRechnung-XML erzeugen
- Factur-X/ZUGFeRD-XML erzeugen
- PDF/A-3 mit XML-Anhang erstellen

## Wichtige Designentscheidung

Die Anwendung speichert nicht nur berechnete Werte, sondern auch einen **Snapshot** der finalisierten Rechnung. Dieser Snapshot dient als Grundlage für:

- Nachvollziehbarkeit
- spätere PDF-Neuerzeugung
- spätere E-Rechnung
- Audit-Trail
- Fehleranalyse

## Statusmodell

```text
DRAFT       bearbeitbar, keine finale Rechnungsnummer nötig
FINAL       unveränderlich, Rechnungsnummer vergeben, PDF archiviert
CANCELLED   Storno oder kaufmännisch ungültig gemacht
```

Optional später:

```text
SENT
PAID
OVERDUE
```

## Regel für Finalisierung

Eine Rechnung darf erst finalisiert werden, wenn:

- Kunde vollständig ist,
- mindestens eine Position vorhanden ist,
- alle Mengen > 0 sind,
- alle Preise >= 0 sind,
- Steuerangaben konsistent sind,
- Rechnungsdatum gesetzt ist,
- Ausstellerdaten gesetzt sind,
- Nummer erfolgreich vergeben wurde,
- PDF erfolgreich erzeugt wurde,
- Snapshot erfolgreich archiviert wurde.

## Zukunftssicherheit

Nicht direkt `invoice.pdf` als Wahrheit behandeln. Das PDF ist nur eine Repräsentation. Die Wahrheit ist:

```text
InvoiceSnapshot JSON + Domain Model Version
```

Empfohlen:

```json
{
  "schema_version": "1.0",
  "invoice": { "...": "..." },
  "calculated_totals": { "...": "..." },
  "rendered_files": {
    "pdf": "output/2026/2026-0001_customer.pdf"
  }
}
```
