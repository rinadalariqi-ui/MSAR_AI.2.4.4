# MASAR scholarship data governance

## Record status

- `Verified`: the record has been checked against the named official source and the check date is recorded.
- `Unverified`: the record exists but has not completed source verification.
- `Expired`: the application deadline is in the past; this is a date-derived state, not proof that the provider closed the opportunity.
- `Information Missing`: important eligibility, funding, date, or document facts are absent from the source or catalog.
- `Demo`: synthetic test content. Never present it as a live scholarship.

## Minimum source workflow

1. Create one stable `scholarship_id` per opportunity.
2. Capture the official provider name and exact source page in `source`.
3. Record the date checked in `last_updated` using ISO format (`YYYY-MM-DD`).
4. Copy eligibility, funding, dates, and document requirements from the official source. Do not infer missing requirements.
5. Set `verification_status=Verified` only after a human review of the official source.
6. Use only official HTTPS application destinations. MASAR blocks example.org, HTTP, and all links on records that are not explicitly verified.
7. Run `python scripts/validate_catalog.py path/to/catalog.csv` before replacing the production catalog.
8. Keep a review log for material changes and re-check time-sensitive deadlines regularly.

## Current catalog limitation

The included `masar_scholarships_demo.csv` contains synthetic demo records. The project does not currently connect to scholarship providers or automatically verify updates. The template is a schema aid, not a source of real scholarship facts.
