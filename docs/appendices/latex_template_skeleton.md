# LaTeX Template Status

The original skeleton has been implemented as `app/templates/invoice.tex.j2`.
That template is now the maintained source for PDF layout work.

Current template characteristics:

- KOMA-Script `scrartcl` document,
- XeLaTeX-friendly font setup,
- German language and number formatting,
- custom Jinja2 delimiters,
- escaped seller/customer/address/item/payment text,
- item table with net totals,
- VAT breakdown table,
- invoice totals,
- optional notes and payment terms.

When changing invoice layout, edit `app/templates/invoice.tex.j2` and verify
with:

```bash
python -m pytest tests/test_latex_renderer.py tests/test_latex_escape.py
```

For full PDF output, `latexmk` and XeLaTeX must be installed locally:

```bash
python -m app.cli render-sample
```
