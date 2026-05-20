# WP01 – Domain Models with Pydantic

## Ziel

Implementiere das fachliche Datenmodell für Rechnungen.

## Aufgaben für Codex

1. Erstelle `app/domain/models.py`.
2. Implementiere Pydantic-v2-Modelle:
   - `Address`
   - `Party`
   - `InvoiceItem`
   - `VatBreakdown`
   - `InvoiceTotals`
   - `Invoice`
   - `InvoiceSnapshot`
3. Verwende `Decimal` für alle Geldwerte.
4. Verwende `date` aus der Standardbibliothek.
5. Definiere einen Invoice-Status:
   - `DRAFT`
   - `FINAL`
   - `CANCELLED`
6. Ergänze Validierung:
   - Menge > 0
   - Einzelpreis >= 0
   - MwSt.-Satz >= 0
   - Währung default `EUR`
   - mindestens eine Position vor Finalisierung
7. Ergänze `schema_version`.

## Vorgeschlagene Dateien

```text
app/domain/models.py
app/domain/money.py
tests/test_money.py
tests/test_domain_models.py
```

## Akzeptanzkriterien

- Modelle lassen sich aus Dictionaries erzeugen.
- Ungültige Werte erzeugen verständliche Validierungsfehler.
- Keine Abhängigkeit auf PyQt, SQLite oder LaTeX.
- Tests decken mindestens:
  - negative Menge
  - negativer Preis
  - gültige Musterrechnung
  - JSON-Serialisierung

## Architekturhinweis

Das Domain-Modell ist die Wahrheit. UI, PDF und spätere XML-Ausgabe sind nur verschiedene Sichten darauf.
