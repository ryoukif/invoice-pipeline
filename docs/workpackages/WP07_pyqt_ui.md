# WP07 – PyQt UI

## Ziel

Baue eine einfache, stabile Oberfläche zur Rechnungserfassung.

## Aufgaben für Codex

1. Erstelle `app/ui/main_window.py`.
2. Erstelle `app/ui/invoice_form.py`.
3. Erstelle `app/ui/item_table_model.py`.
4. Implementiere Eingabebereiche:
   - Verkäuferdaten optional aus Settings oder Default
   - Kundendaten
   - Rechnungsdatum
   - Leistungsdatum optional
   - Positionen
   - Zahlungsbedingungen
   - Notizen
5. Positionstabelle:
   - Beschreibung
   - Menge
   - Einheit
   - Einzelpreis netto
   - MwSt.-Satz
   - berechnete Zeilensumme
6. Buttons:
   - Entwurf speichern
   - PDF-Vorschau erzeugen
   - Finalisieren
   - Rechnung laden
7. Zeige Validierungsfehler verständlich an.
8. Keine Geschäftslogik in Widgets implementieren.

## Vorgeschlagene Dateien

```text
app/ui/main_window.py
app/ui/invoice_form.py
app/ui/item_table_model.py
app/main.py
```

## Akzeptanzkriterien

- Anwendung startet mit `python -m app.main`.
- Eine Musterrechnung kann erfasst werden.
- Validierungsfehler erscheinen im UI.
- UI ruft `InvoiceService` auf.
- UI importiert nicht direkt `sqlite3`, `jinja2` oder `subprocess`.
- Positionen können hinzugefügt und entfernt werden.

## Hinweise zur UI

MVP darf schlicht sein. Wichtiger als optische Perfektion:

- stabile Datenerfassung
- klare Fehler
- keine Vermischung der Schichten
- keine versteckten Seiteneffekte
