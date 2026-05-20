# WP04 – Jinja2 LaTeX Renderer

## Ziel

Erzeuge aus einem validierten Invoice-Modell eine `.tex`-Datei.

## Aufgaben für Codex

1. Erstelle `app/rendering/jinja_env.py`.
2. Erstelle `app/rendering/latex_escape.py`.
3. Erstelle `app/rendering/latex_renderer.py`.
4. Erstelle `app/templates/invoice.tex.j2`.
5. Implementiere Filter:
   - `latex`
   - `money`
   - `date_de`
   - `decimal_de`
6. Verwende LaTeX-freundliche Jinja2-Delimiter:
   - `\VAR{ ... }`
   - `\BLOCK{ ... }`
7. Erzeuge einen Renderkontext, der keine Pydantic-internen Details enthält.

## Template-Anforderungen

Das Template soll enthalten:

- Verkäuferdaten
- Kundendaten
- Rechnungsnummer
- Rechnungsdatum
- Leistungsdatum optional
- Positionstabelle
- Netto-/MwSt.-/Bruttosummen
- Zahlungsbedingungen
- Bankdaten optional
- Fußzeile

## Vorgeschlagene Dateien

```text
app/rendering/jinja_env.py
app/rendering/latex_escape.py
app/rendering/latex_renderer.py
app/templates/invoice.tex.j2
tests/test_latex_escape.py
tests/test_latex_renderer.py
```

## Akzeptanzkriterien

- Eine Musterrechnung rendert zu gültigem `.tex`.
- Sonderzeichen in Kundentexten werden escaped:
  - `&`
  - `%`
  - `_`
  - `#`
  - `{`
  - `}`
- Geldwerte werden deutsch formatiert.
- Tests prüfen mindestens einen Namen mit Sonderzeichen.
- Renderer kompiliert noch nicht. Kompilierung kommt in WP05.

## Architekturhinweis

Der Renderer nimmt Domain-Objekte entgegen und gibt Pfade oder Strings zurück. Er schreibt keine Datenbank und startet keine UI.
