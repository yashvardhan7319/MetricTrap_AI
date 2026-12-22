# MetricTrap AI architecture

The React and TypeScript dashboard uses the FastAPI application on loopback. Vite builds static files under `frontend/dist`. The read-only seed-42 report ships with the UI. Saved experiments and studies use the local API. A legacy browser preview must be rerun to acquire a managed identity and checkpoints.

## Requests and storage

1. The API validates the versioned `Submission` or `Study` contract in `backend/metrictrap/config.py`. The repository inserts a queued record into SQLite under a short transaction.
2. A single supervisor owns the database, runs migrations, recovers interrupted work and starts an isolated process for each job. Stop requests can terminate the process. Publication uses a conditional update to avoid publishing cancelled results.
3. Migration `002_progress` records each stage transition and preserves the latest known observation for older runs. A completed benchmark contains its configuration, provenance, numerical summaries, fitted Q tables and ridge coefficients. Study records store their parent, parameters, results and any tournament checkpoints. Queries separate experiment history from related analyses without rewriting existing records.
4. `frontend/src/hooks/useStudy.tsx` polls active jobs and loads selected results. The Reports page requests the latest completed study per kind and forecast policy. A direct report lookup returns the original artifact.

## Computation

- `backend/metrictrap/simulation/workload.py` draws matched arrivals. `backend/metrictrap/simulation/environment.py` preserves the optimized reference path. `backend/metrictrap/simulation/engine.py` handles configurable training, event logs, replay snapshots and neural decisions. Assignments must fit before close. The queue includes unfinished urgent work through completion.
- `backend/metrictrap/ml/evaluation/benchmark.py` trains reward variants and compares policies. The tournament adds Double DQN, independent PPO and MAPPO. The latter uses centralized training and per-agent inference. Numeric JSON stores inference parameters.
- `backend/metrictrap/services/studies.py` runs forecast, challenger, optimizer, tournament and analytics jobs. Forecasting compares persistence, ridge, histogram gradient boosting and GRU. Analytics uses simulated decision logs and matched interventions.
- `backend/metrictrap/reporting/` validates reports, derives findings and generates charts, PDF, DOCX, XLSX, HTML, CSV and JSON. Views show reference, saved or simulated results as appropriate.

## Local deployment

Use the source checkout and the README commands. Build the dashboard before building a wheel. The wheel includes the compiled frontend, arrival data, reference report, templates and migrations. The checkout uses `runtime/database/runs.sqlite3` by default. If that file is absent and the previous `artifacts/experiments/runs.sqlite3` exists, the older database remains accessible. Installed wheels default to `~/.metrictrap/runs.sqlite3`. Set `METRICTRAP_DB` to override the path. Use separate database paths for concurrent servers.
