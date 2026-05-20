# WP03 – Transactional Invoice Numbering

## Ziel

Implementiere sichere fortlaufende Rechnungsnummern.

## Nummernformat

Für den MVP:

```text
YYYY-NNNN
```

Beispiele:

```text
2026-0001
2026-0002
```

## Aufgaben für Codex

1. Implementiere `app/domain/invoice_numbering.py`.
2. Implementiere in Storage eine transaktionale Funktion:
   - aktuelle Nummer für Jahr lesen
   - erhöhen
   - speichern
   - Nummer zurückgeben
3. Nummer darf erst bei Finalisierung vergeben werden.
4. Entwürfe dürfen noch keine finale Nummer blockieren.
5. Nummern dürfen nicht doppelt vergeben werden.

## Vorgeschlagene Dateien

```text
app/domain/invoice_numbering.py
app/storage/repositories.py
tests/test_invoice_numbering.py
```

## Akzeptanzkriterien

- Erste Nummer eines Jahres ist `YYYY-0001`.
- Zweite Nummer ist `YYYY-0002`.
- Neues Jahr startet bei `YYYY-0001`.
- Transaktionalität ist vorbereitet.
- Repository-Test prüft Sequenz in temporärer DB.

## Wichtiger Hinweis

Keine Nummer wiederverwenden, wenn eine Finalisierung nach Nummernvergabe scheitert. Für den MVP kann die Nummer erst unmittelbar vor erfolgreichem Speichern des finalen Snapshots vergeben werden. Später kann ein Audit-Log für reservierte/verfallene Nummern ergänzt werden.
