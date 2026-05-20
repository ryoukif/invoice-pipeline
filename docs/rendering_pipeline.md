# Rendering Pipeline

The current rendering pipeline turns a validated `Invoice` domain model into a
LaTeX file and, when a local TeX toolchain is available, into a PDF.

## Flow

```text
Invoice
  -> app.rendering.latex_renderer.build_invoice_context
  -> app/templates/invoice.tex.j2
  -> build/<invoice-number-or-draft-date>/invoice.tex
  -> latexmk -xelatex
  -> build/<invoice-number-or-draft-date>/invoice.pdf
  -> output/<year>/<invoice-number>_<customer>/invoice.pdf for final invoices
```

Draft preview builds use:

```text
build/draft_<issue-date>/invoice.tex
```

Final invoices use:

```text
build/<invoice-number>/invoice.tex
```

## Jinja2 Setup

`app/rendering/jinja_env.py` configures delimiters that do not collide with
normal LaTeX syntax:

```python
block_start_string = r"\BLOCK{"
variable_start_string = r"\VAR{"
comment_start_string = r"\#{"
```

The template file is `app/templates/invoice.tex.j2`.

## Escaping and Formatting

`app/rendering/latex_escape.py` escapes user-controlled text before it reaches
LaTeX output.

The renderer formats:

- dates as German-style dates,
- decimals and money values for German invoice output,
- VAT rates as percentages,
- address blocks and one-line return addresses from domain addresses,
- local logo file paths for `graphicx` when a seller logo exists on disk.

Free text such as names, addresses, item descriptions, notes, and payment terms
is escaped. Template-owned LaTeX structure is not escaped.

The active invoice template keeps the page header empty and is oriented toward
DIN 5008 Form B. It uses fixed millimeter-positioned zones for the 85 x 45 mm
address field, the seller/invoice information block, and the optional logo.
Line items use a running position column, the final invoice amount is
highlighted, and the footer prints seller address, contact, IBAN/BIC, and the
seller tax number only when the EUR invoice amount is above the small-invoice
threshold.

## Compiler Behavior

`app/rendering/tex_compiler.py` calls:

```bash
latexmk -xelatex -interaction=nonstopmode -halt-on-error -outdir=<build-dir> invoice.tex
```

If `latexmk` is unavailable, `TexCompilerUnavailable` is raised. If compilation
fails or no PDF is produced, `TexCompilerError` includes the TeX path and a log
excerpt when available.

Tests mock the compiler, so the normal test suite does not require a TeX
installation.

## Final Archive

For finalized invoices, `ArchiveService` copies the generated artifacts into an
immutable archive directory:

```text
output/<year>/<invoice-number>_<customer-slug>/
  invoice.pdf
  invoice.tex
  invoice.json
  manifest.json
  compile.log
```

`compile.log` is included only when it exists.
