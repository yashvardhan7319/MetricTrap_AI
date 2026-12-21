# Data Provenance and Layout

- `profiles/arrivals.json` — Verified aggregated weekday arrival timing profile derived from the **UCI Incident Management Process Enriched Event Log** (Amaral, Fantinato, & Peres, 2018; DOI: https://doi.org/10.24432/C57S4H, CC BY 4.0).
  - Source totals: 141,712 events, 24,918 deduplicated incidents.
  - Eligible profiles: 64 weekdays with ≥ 40 openings in 08:00–15:00 binned into 42 ten-minute intervals.
  - Chronological split: 41 train / 10 validation / 13 test date profiles.
  - SHA-256 (`profiles/arrivals.json`): `E688A89F2D1CB7122D80DB88A9801A37825B3AD60A5B7531D0A4608AA17B902E`
  - **Scope limitation**: Historical data provides within-day arrival timing only. Staffing, urgency, service durations, deadlines, and agent incentive responses are simulated.
- `raw/` — Optional local drop zone for the original UCI 498 ZIP archive when regenerating `profiles/arrivals.json` via `python scripts/prepare_data.py <path-to-zip>`.
- `processed/` — Reserved for future processed tables (not populated in current release).
- `synthetic/` — Reserved for future synthetic scenario archives (not populated in current release).
