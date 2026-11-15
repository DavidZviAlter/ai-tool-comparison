# Catalog model v1

The curated `data/catalog.json` is separate from Arena staging evidence.

- Products reference providers; plans reference products and official sources.
- Capability states are available, limited, not_included and unknown. Non-unknown claims require a source. Missing evidence never becomes a zero score.
- Published model labels describe vendor statements, not benchmark identities. All benchmark mappings remain unverified; no observation IDs may be attached in this version.
- Price fields include amount, currency, billing period, tax status and region. Paid prices require context. Current paid amounts are null pending regional verification.
- Category names support Hebrew and English. Capability presence is not quality.
- Comparison accepts two or three distinct plans, retains sources, and returns no winner or score. Reviews older than 30 days are flagged. This is an initial review policy, not an assurance of freshness.

Not implemented: exact model/version/mode/plan benchmark equivalence, consumer quality scoring, price/value recommendations or automatic refresh of curated product facts. Company-name matching is insufficient to implement these.
