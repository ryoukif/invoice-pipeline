# Appendix – Minimal `invoice.tex.j2` Skeleton

Dies ist ein bewusst schlankes Starttemplate. Es soll von Codex in `app/templates/invoice.tex.j2` übertragen und später gestaltet werden.

```latex
% !TeX program = xelatex
% !TeX encoding = UTF-8

\documentclass[fontsize=10pt, parskip=half]{scrartcl}

\usepackage[a4paper,left=22mm,right=22mm,top=18mm,bottom=20mm]{geometry}
\usepackage{fontspec}
\usepackage{polyglossia}
\setmainlanguage{german}
\setmainfont{Latin Modern Roman}
\setsansfont{Latin Modern Sans}

\usepackage{tabularx}
\usepackage{booktabs}
\usepackage{array}
\usepackage{siunitx}
\sisetup{locale=DE, detect-all=true}
\usepackage{hyperref}

\begin{document}

{\sffamily\Large Rechnung}

\vspace{1em}

\begin{tabularx}{\linewidth}{@{}X X@{}}
\textbf{Von} &
\textbf{An} \\
\VAR{ invoice.seller.name | latex } &
\VAR{ invoice.customer.name | latex } \\
\VAR{ invoice.seller.address_block | latex } &
\VAR{ invoice.customer.address_block | latex } \\
\end{tabularx}

\vspace{1.5em}

\begin{tabular}{@{}ll@{}}
Rechnungsnummer: & \VAR{ invoice.number | latex } \\
Rechnungsdatum: & \VAR{ invoice.issue_date | date_de } \\
\BLOCK{ if invoice.service_date }
Leistungsdatum: & \VAR{ invoice.service_date | date_de } \\
\BLOCK{ endif }
\end{tabular}

\vspace{2em}

\begin{tabularx}{\linewidth}{@{}X r r r r@{}}
\toprule
Beschreibung & Menge & Einzelpreis & MwSt. & Gesamt netto \\
\midrule
\BLOCK{ for item in invoice.items }
\VAR{ item.description | latex } &
\VAR{ item.quantity | decimal_de }~\VAR{ item.unit | latex } &
\VAR{ item.unit_price | money } &
\VAR{ item.vat_rate_percent | decimal_de }\,\% &
\VAR{ item.net_total | money } \\
\BLOCK{ endfor }
\bottomrule
\end{tabularx}

\vspace{1.5em}

\begin{flushright}
\begin{tabular}{@{}lr@{}}
Netto: & \VAR{ invoice.totals.net | money } \\
MwSt.: & \VAR{ invoice.totals.vat | money } \\
\textbf{Brutto:} & \textbf{\VAR{ invoice.totals.gross | money }} \\
\end{tabular}
\end{flushright}

\vfill

\VAR{ invoice.payment_terms | latex }

\end{document}
```
