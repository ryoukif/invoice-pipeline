# Appendix – Implementation Notes for Codex

## Pydantic v2

Verwende nach Möglichkeit Pydantic-v2-Stil:

```python
from pydantic import BaseModel, Field, computed_field
```

## Decimal Serialisierung

Achte darauf, dass JSON-Snapshots lesbar bleiben. Geldbeträge können als Strings serialisiert werden, um Rundungsartefakte zu vermeiden.

## PyQt6

UI-Widgets sollten Daten aus Formularen in einfache Python-Dicts oder direkt in Pydantic-Modelle überführen.

Nicht:

```python
invoice.total = QLabel(...)
```

Sondern:

```python
invoice = Invoice.model_validate(form_data)
```

## Fehleranzeige

Pydantic-Fehler können als Liste angezeigt werden:

```text
- Position 2: Menge muss größer als 0 sein.
- Kunde: Name fehlt.
```

## Tests ohne TeX

Die meisten Tests sollen ohne installierte TeX-Distribution laufen. TeX-Integrationstests nur ausführen, wenn `latexmk` gefunden wird.

## Security / Robustness

LaTeX ist kein Sandbox-System. Nutzereingaben nie ungeescaped übernehmen. Für Rechnungen reicht normalerweise striktes Escaping und keine freie LaTeX-Eingabe durch Nutzer.

## Internationalisierung

MVP: Deutsch, EUR, deutsche Datums- und Zahlenformatierung.

Später möglich:

- Sprache
- Währung
- Steuersätze
- Reverse Charge
- Kleinunternehmerregelung
- innergemeinschaftliche Lieferung
