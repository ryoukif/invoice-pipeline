# Rendering Pipeline

## Ziel

Eine validierte Rechnung wird aus dem Domain-Modell in eine `.tex`-Datei gerendert und anschließend über XeLaTeX/latexmk in ein PDF kompiliert.

## Ablauf

```text
Invoice model
  ↓
Render context dict
  ↓
Jinja2 template invoice.tex.j2
  ↓
build/invoice_2026-0001.tex
  ↓
latexmk -xelatex
  ↓
build/invoice_2026-0001.pdf
  ↓
output/2026/2026-0001_customer.pdf
```

## Warum Jinja2 statt LaTeX im Python-Code?

- Vorlage bleibt für Menschen lesbar.
- Layoutänderungen brauchen keine Änderung an Python-Logik.
- Designerisches Arbeiten bleibt in `.tex.j2`.
- Tests können Renderkontext und TeX-Ausgabe prüfen.

## Jinja2-Delimiter für LaTeX

Normale Jinja2-Syntax kollidiert mit LaTeX-Klammern. Daher eigene Delimiter verwenden:

```python
Environment(
    block_start_string=r"\BLOCK{",
    block_end_string="}",
    variable_start_string=r"\VAR{",
    variable_end_string="}",
    comment_start_string=r"\#{",
    comment_end_string="}",
)
```

## LaTeX-Escaping

Alle freien Texte aus Nutzereingaben müssen escaped werden:

- Kundennamen
- Adressen
- Positionstexte
- Notizen
- Zahlungsbedingungen

Nicht escapen:

- kontrollierte LaTeX-Fragmente aus eigenen Templates
- Zahlen, die über eigene Formatter laufen
- Datumswerte, die formatiert werden

## Compilerstrategie

Primär:

```bash
latexmk -xelatex -interaction=nonstopmode -halt-on-error invoice.tex
```

Fallback optional:

```bash
xelatex -interaction=nonstopmode -halt-on-error invoice.tex
xelatex -interaction=nonstopmode -halt-on-error invoice.tex
```

## Fehlerbehandlung

Bei Compilerfehlern:

- vollständiges `.log` im Build-Verzeichnis behalten
- kurzen Fehlerauszug anzeigen
- Pfad zur `.tex`-Datei anzeigen
- keine Rechnung finalisieren, wenn PDF nicht erzeugt wurde

## Build-Verzeichnis

Jede Rechnung bekommt idealerweise ein isoliertes Build-Verzeichnis:

```text
build/2026-0001/
  invoice.tex
  invoice.pdf
  invoice.log
  invoice.aux
```

## Output-Dateiname

Empfohlen:

```text
output/2026/2026-0001_muster_gmbh.pdf
```
