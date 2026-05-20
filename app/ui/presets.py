"""Built-in tax settings and text snippets for the PyQt UI."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TaxPreset:
    key: str
    label_de: str
    label_en: str
    vat_rate: str
    note: str = ""

    def label(self, language: str) -> str:
        return self.label_en if language == "en" else self.label_de


@dataclass(frozen=True)
class TextSnippet:
    key: str
    label_de: str
    label_en: str
    text: str

    def label(self, language: str) -> str:
        return self.label_en if language == "en" else self.label_de


@dataclass(frozen=True)
class ItemTemplate:
    key: str
    label: str
    item_type: str
    description: str
    quantity: str
    unit: str
    unit_price: str
    vat_rate: str


TAX_PRESETS = [
    TaxPreset(
        key="standard_de_19",
        label_de="Standard 19%",
        label_en="Standard 19%",
        vat_rate="0.19",
    ),
    TaxPreset(
        key="reduced_de_7",
        label_de="Ermäßigt 7%",
        label_en="Reduced 7%",
        vat_rate="0.07",
        note="Ermäßigter Umsatzsteuersatz.",
    ),
    TaxPreset(
        key="tax_free_0",
        label_de="Steuerfrei 0%",
        label_en="Tax-free 0%",
        vat_rate="0.00",
        note="Umsatzsteuerfreie Leistung.",
    ),
    TaxPreset(
        key="small_business",
        label_de="Kleinunternehmer §19 UStG",
        label_en="Small business §19 UStG",
        vat_rate="0.00",
        note="Keine Umsatzsteuer gemäß § 19 UStG.",
    ),
]

PAYMENT_SNIPPETS = [
    TextSnippet(
        key="payment_due_14",
        label_de="Zahlungsziel 14 Tage",
        label_en="Payment due in 14 days",
        text="Bitte überweisen Sie den Rechnungsbetrag innerhalb von 14 Tagen.",
    ),
    TextSnippet(
        key="payment_due_30",
        label_de="Zahlungsziel 30 Tage",
        label_en="Payment due in 30 days",
        text="Bitte überweisen Sie den Rechnungsbetrag innerhalb von 30 Tagen.",
    ),
    TextSnippet(
        key="payment_due_now",
        label_de="Zahlbar sofort",
        label_en="Due immediately",
        text="Zahlbar sofort ohne Abzug.",
    ),
]

NOTE_SNIPPETS = [
    TextSnippet(
        key="note_thanks",
        label_de="Dank für Zusammenarbeit",
        label_en="Thank you note",
        text="Vielen Dank für die gute Zusammenarbeit.",
    ),
    TextSnippet(
        key="note_questions",
        label_de="Rückfragen",
        label_en="Questions note",
        text="Bei Rückfragen stehen wir gerne zur Verfügung.",
    ),
    TextSnippet(
        key="note_reverse_charge",
        label_de="Reverse-Charge-Hinweis",
        label_en="Reverse charge note",
        text="Reverse Charge: Steuerschuldnerschaft des Leistungsempfängers.",
    ),
]

DEFAULT_ITEM_TEMPLATES = [
    ItemTemplate(
        key="sketch_sw",
        label="Sketch s/w 15 EUR",
        item_type="service",
        description="Sketch s/w",
        quantity="1.0",
        unit="h",
        unit_price="15.00",
        vat_rate="0.19",
    ),
    ItemTemplate(
        key="consulting_hour",
        label="Beratung 75 EUR/h",
        item_type="service",
        description="Beratung",
        quantity="1.0",
        unit="h",
        unit_price="75.00",
        vat_rate="0.19",
    ),
]


def tax_preset_by_key(key: str) -> TaxPreset:
    return _by_key(TAX_PRESETS, key)


def payment_snippet_by_key(key: str) -> TextSnippet:
    return _by_key(PAYMENT_SNIPPETS, key)


def note_snippet_by_key(key: str) -> TextSnippet:
    return _by_key(NOTE_SNIPPETS, key)


def _by_key(values: list[TaxPreset] | list[TextSnippet], key: str):
    for value in values:
        if value.key == key:
            return value
    raise KeyError(key)
