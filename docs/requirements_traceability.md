# Verification by phase

| Phase | Implemented behavior | Evidence |
|---|---|---|
| 0. Reproducibility | Preserve the original default experiment and profile chronology | `scripts/reproduce_experiment.py`, `tests/ml/test_reliability.py` |
| 1. Management | SQLite migrations, ownership, background jobs, progress, cancellation, recovery and configuration | Management tests, `tests/integration/test_studies.py`, upgrade check on a copy of the existing store |
| 2. Simulation | Variable staffing, skill, CSV timing, capacity, shared points, variable durations, event logs, independent stress case | `tests/simulation`, 20-agent test in `tests/ml/test_reliability.py` |
| 3. Incentives and policies | Late adjustments, four rules and four trained algorithms, checkpoint replay, discrepancy and behavior measures | `tests/ml/test_rl_algorithms.py`, `tests/ml/test_detection.py`, `tests/integration/test_studies.py` |
| 4. Forecasting | Four targets, persistence and learned models, two-hour forecasts, interval coverage, matched counterfactuals | `tests/ml/test_world_model_causal.py`, `tests/ml/test_reliability.py` |
| 5. Search | Equal-budget challenger comparison, validation frontier and held-out feasibility | `tests/ml/test_challenger_optimizer.py`, [benchmark results](model_evaluation.md) |
| 6. Interface and exports | Dashboard navigation, responsive forms, contrast, history, linked studies, six export formats | `frontend/tests/dashboard.mjs`, `tests/reporting`, `tests/integration/test_studies.py`, visual review of a custom technical PDF |
| 7. Integration | Build, temporary-database workflow, package resources, exact reference and local benchmark | [Reproduction commands](../README.md), `tests/browser_suite.py`, `.github/workflows/ci.yml` |

## Coverage boundaries

Local checks cover Windows with Python 3.13 and Playwright runs on Edge, Firefox and WebKit. Each browser run checks 14 pages at widths of 320, 390, 900 and 1440 pixels, runs a CSV experiment, reloads saved results, exercises five studies and checks nine downloads. CI defines separate Linux jobs for Chromium, Firefox and WebKit. The 20-agent case covers replay and a validated 500-ticket benchmark with one seed, 100 training shifts and 50 test shifts per scenario. The automated end-to-end experiment uses three agents. The reference experiment has two.

The held-out replay test preserves all 2,698 arrival counts across 13 days and checks ticket accounting under priority and FIFO scheduling. Urgency and agent order are simulated. Field outcomes, native Safari and multi-user deployment remain unverified. See [limitations](limitations.md).

## Repository layout verification

The reorganized checkout uses an editable Python package under `backend/metrictrap/`. The layout tests verify root and resource resolution, database relocation, compatibility with a legacy database and explicit database overrides. The full regression run passed 48 tests and 26 subtests. Edge, Firefox and WebKit passed the dashboard workflow. The built wheel was installed outside the checkout and verified against the dashboard, SQLite migrations, arrival data and reference PDF export. The seed-42 report reproduced exactly and the benchmark metrics matched with elapsed times excluded.
