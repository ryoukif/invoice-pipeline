# WP10 – Future E-Invoice Extension Scaffold

## Ziel

Bereite die Architektur für spätere E-Rechnungen vor, ohne im MVP bereits vollständige ZUGFeRD/XRechnung umzusetzen.

## Aufgaben für Codex

1. Erstelle Paket:

```text
app/einvoice/
  __init__.py
  mapping.py
  models.py
  README.md
```

2. Implementiere noch keine vollständige Normlogik.
3. Erstelle nur ein Mapping-Konzept:
   - `Invoice` → `EinvoiceContext`
4. Dokumentiere fehlende Pflichtfelder für spätere EN16931-Konformität.
5. Ergänze Tests, die prüfen, dass das Mapping keine UI/DB-Abhängigkeit hat.

## Minimaler Zweck

Dieses WP soll verhindern, dass die aktuelle Architektur später E-Rechnung blockiert.

## Spätere mögliche Erweiterungen

- XRechnung XML
- Factur-X XML
- ZUGFeRD PDF/A-3
- Validierung gegen Schematron
- Profilwahl:
  - BASIC
  - EN16931
  - EXTENDED

## Akzeptanzkriterien

- Paket existiert.
- README erklärt geplante Erweiterung.
- Domain-Modell bleibt zentrale Quelle.
- Keine harte Abhängigkeit auf externe E-Invoice-Bibliotheken im MVP.
- Keine Fake-Konformität behaupten.

## Wichtiger Hinweis

Keine Ausgabe als „XRechnung-konform“ oder „ZUGFeRD-konform“ bezeichnen, solange keine echte Validierung eingebaut ist.
