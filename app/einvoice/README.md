# E-Invoice Extension Scaffold

This package is a placeholder boundary for future electronic invoice work.
It maps the existing domain `Invoice` model into a neutral `EinvoiceContext`.

It does not:

- generate XRechnung XML,
- generate Factur-X or ZUGFeRD payloads,
- attach XML to PDF/A-3,
- validate against EN16931, Schematron, or any national profile,
- claim compliance with any e-invoice profile.

## Intended Direction

Future work can add profile-specific modules next to this scaffold, for example:

- `xrechnung.py` for XML serialization,
- `facturx.py` for Factur-X payload generation,
- `validation.py` for Schematron or external validator integration,
- profile selection such as `BASIC`, `EN16931`, or `EXTENDED`.

The domain model remains the source of truth. PDF, XML, and future exports
must be derived from the same validated invoice data.

## Known Missing Inputs

The MVP domain model already has many useful fields, but later EN16931-focused
work still needs a careful gap analysis. Likely additions include:

- stable endpoint/electronic address identifiers,
- complete payment means and payment account details,
- explicit tax category codes,
- service period start/end instead of only a single service date,
- buyer reference rules per target recipient,
- seller/customer legal registration identifiers,
- profile-specific unit code mapping,
- validator-backed business rule checks.

The current `missing_en16931_inputs` list is only an implementation aid. It is
not a validator.
