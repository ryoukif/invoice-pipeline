"""Built-in invoice and text presets for the PyQt UI."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

TextTarget = Literal["payment_terms", "notes"]


@dataclass(frozen=True)
class InvoicePreset:
    key: str
    label_de: str
    label_en: str
    vat_rate: str
    payment_terms: str
    notes: str

    def label(self, language: str) -> str:
        return self.label_en if language == "en" else self.label_de


@dataclass(frozen=True)
class TextSnippet:
    key: str
    label_de: str
    label_en: str
    target: TextTarget
    text: str

    def label(self, language: str) -> str:
        return self.label_en if language == "en" else self.label_de


INVOICE_PRESETS = [
    InvoicePreset(
        key="standard_de_19",
        label_de="Standardrechnung DE 19%",
        label_en="Standard invoice DE 19%",
        vat_rate="0.19",
        payment_terms="Bitte überweisen Sie den Rechnungsbetrag innerhalb von 14 Tagen.",
        notes="Vielen Dank für die gute Zusammenarbeit.",
    ),
    InvoicePreset(
        key="reduced_de_7",
        label_de="Ermäßigte MwSt. 7%",
        label_en="Reduced VAT 7%",
        vat_rate="0.07",
        payment_terms="Bitte überweisen Sie den Rechnungsbetrag innerhalb von 14 Tagen.",
        notes="Es gilt der ermäßigte Umsatzsteuersatz.",
    ),
    InvoicePreset(
        key="tax_free_0",
        label_de="Steuerfrei 0%",
        label_en="Tax-free 0%",
        vat_rate="0.00",
        payment_terms="Bitte überweisen Sie den Rechnungsbetrag innerhalb von 14 Tagen.",
        notes="Diese Leistung ist umsatzsteuerfrei.",
    ),
    InvoicePreset(
        key="small_business",
        label_de="Kleinunternehmer §19 UStG",
        label_en="Small business §19 UStG",
        vat_rate="0.00",
        payment_terms="Bitte überweisen Sie den Rechnungsbetrag innerhalb von 14 Tagen.",
        notes="Gemäß § 19 UStG wird keine Umsatzsteuer berechnet.",
    ),
]

TEXT_SNIPPETS = [
    TextSnippet(
        key="payment_due_14",
        label_de="Zahlungsziel 14 Tage",
        label_en="Payment due in 14 days",
        target="payment_terms",
        text="Bitte überweisen Sie den Rechnungsbetrag innerhalb von 14 Tagen.",
    ),
    TextSnippet(
        key="payment_due_30",
        label_de="Zahlungsziel 30 Tage",
        label_en="Payment due in 30 days",
        target="payment_terms",
        text="Bitte überweisen Sie den Rechnungsbetrag innerhalb von 30 Tagen.",
    ),
    TextSnippet(
        key="payment_due_now",
        label_de="Zahlbar sofort",
        label_en="Due immediately",
        target="payment_terms",
        text="Zahlbar sofort ohne Abzug.",
    ),
    TextSnippet(
        key="note_thanks",
        label_de="Dank für Zusammenarbeit",
        label_en="Thank you note",
        target="notes",
        text="Vielen Dank für die gute Zusammenarbeit.",
    ),
    TextSnippet(
        key="note_questions",
        label_de="Rückfragen",
        label_en="Questions note",
        target="notes",
        text="Bei Rückfragen stehen wir gerne zur Verfügung.",
    ),
    TextSnippet(
        key="note_reverse_charge",
        label_de="Reverse-Charge-Hinweis",
        label_en="Reverse charge note",
        target="notes",
        text="Steuerschuldnerschaft des Leistungsempfängers (Reverse Charge).",
    ),
]


def invoice_preset_by_key(key: str) -> InvoicePreset:
    return _by_key(INVOICE_PRESETS, key)


def text_snippet_by_key(key: str) -> TextSnippet:
    return _by_key(TEXT_SNIPPETS, key)


def _by_key(values: list[InvoicePreset] | list[TextSnippet], key: str):
    for value in values:
        if value.key == key:
            return value
    raise KeyError(key)
