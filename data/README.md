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

## Independent evaluation timing data

- [external_bpi2013.json](profiles/external_bpi2013.json) — Ward Steeman / Volvo IT, *BPI Challenge 2013, incidents*, [DOI](https://doi.org/10.4121/uuid:500573e6-accc-4b0c-9576-aa5468b10cee). 7,554 distinct incident traces, 21 eligible dates. Downloaded the public XES release from the [research mirror](https://github.com/pcoz/formally-verified-learnable-process-intelligence/tree/main/examples/incident_management/data).
- [external_bpi2014.json](profiles/external_bpi2014.json) — Boudewijn van Dongen / Rabobank Group ICT, *BPI Challenge 2014: Incident details*, [DOI](https://doi.org/10.4121/uuid:3cfa2260-f5c5-44be-afe1-b70d35288d6d). 46,606 distinct records with opening timestamps, 142 eligible dates. Downloaded the [challenge archive](https://fluxicon.com/blog/2014/04/bpi-challenge-2014/) and processed `Detail Incident.csv`.

Both libraries contain only dated counts in 42 ten-minute bins, weekdays 08:00–15:00 with at least 10 observed first records per day. Each retains its source-archive SHA-256, aggregate SHA-256 and citation. The raw logs are kept outside tracked source files under ignored runtime storage; personal and case identifiers are excluded. Their role is external arrival timing for simulated testing. The source records do not establish ground-truth reward-hacking labels.

Rebuild with `scripts/prepare_external_data.py` (see `--help`) and the original archives. Do not replace the UCI development profile with a published holdout. See [independent validation methodology](../docs/independent_validation.md).
