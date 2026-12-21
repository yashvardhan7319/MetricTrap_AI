# MetricTrap

**Multi-Agent RL & Incentive Stress-Testing Simulator for Operational KPIs**

MetricTrap investigates whether optimizing a measurable workplace KPI (such as ticket closure count or a strict SLA deadline bonus) causes undesirable operational behavior among rational reward-maximizing agents, discovers difficult workload stressors, and evaluates alternative incentives before anyone considers a real-world trial.

> **Scope Notice:** Historical data from the UCI Incident Management Process Enriched Event Log supplies weekday arrival timing profiles only. Staffing, urgency, service durations, deadlines, and agent incentive responses are simulated. Results do not prove how real employees behave.

---

## Key Capabilities (Phases 0–7 Verified)

- **Experiment Management & Reproducibility (`metrictrap/database/`, `metrictrap/workers/`)**: Strict versioned Pydantic contracts, WAL-mode SQLite + SQLAlchemy + Alembic migrations, isolated spawned CPU worker with exclusive owner lock, live progress stages, cooperative cancellation, crash recovery, SHA-256 run manifests, and deterministic seed manifests.
- **Configurable Multi-Agent Service-Desk Simulator (`metrictrap/simulation/`)**: Preserves the exact 2-agent baseline (`08:00–16:00`, 48 ten-minute slots) and extends to 1–20 agents, per-agent skill multipliers, configurable shift/service/deadline lengths, shared urgent resource caps, cooperation modes, bounded stochastic durations, mid-shift perturbations, CSV arrival profile validation, and an interactive **2D Service Desk Floor** UI.
- **Reinforcement Learning Suite (`metrictrap/ml/reinforcement_learning/`)**: Trained from scratch on CPU with multi-seed evaluation and learning curves — Tabular Q-learning, Double DQN (MLP + experience replay), Independent PPO, and Centralized-Critic MAPPO — benchmarked fairly against four fixed scheduling rules (Urgent-first, FIFO, EDF, SJF).
- **Evidence-Based Reward-Hacking Detection (`metrictrap/ml/detection/`)**: Rule-based discrepancy checks (priority neglect, deadline gaming, task cherry-picking, routine backlog trade-offs), behavioral decision-rate extraction, and shift-level anomaly benchmarking comparing a validation-calibrated rule baseline against `IsolationForest` (Precision, Recall, F1, FPR).
- **Multi-Dimensional World Models & Causal Analysis (`metrictrap/ml/world_model/`, `metrictrap/ml/causal/`)**: 4-target state forecasting (Persistence, Multi-output Ridge, Histogram GBDT, Sequence GRU) evaluated on 1-step ID, 2-step open-loop rollouts, OOD targeted surge, and 90% split-conformal coverage, plus matched counterfactual interventions and load-stratified 95% CIs.
- **Adversarial Challenger & Pareto Policy Optimizer (`metrictrap/ml/challenger/`, `metrictrap/ml/optimization/`)**: Validation-only successive halving and equal-budget comparisons (Finite Grid vs. Random Search vs. Adaptive Evolutionary Search), plus multi-objective Pareto incentive optimization reporting infeasible constraints honestly.
- **Formal Multi-Format Reports (`metrictrap/reporting/`)**: A4 Executive and Technical **PDF** (ReportLab), **DOCX** (`python-docx`), multi-sheet **XLSX** (`openpyxl`), **HTML**, **CSV**, and **JSON** with embedded Matplotlib charts and verified numerical fidelity.
- **14-Page Enterprise Dashboard (`frontend/`)**: React 18 + TypeScript + Vite interface (`Overview`, `Environment`, `Agent Lab`, `Reward Designer`, `Simulation`, `Policy Comparison`, `World Model`, `Challenger`, `Optimizer`, `Model Tournament`, `Analytics`, `Reports`, `Experiment History`, `Settings`).

---

## Verified Reference Results (Seed 42, Simulated)

| Policy | Urgent Resolved (11:00 Surge) | Routine Backlog / Shift | Urgent Resolved (Targeted 14:00–14:30 Surge) |
|---|---:|---:|---:|
| Deadline bonus (+4 on time, +0 late) | 87.9% | 0.08 | 48.7% |
| Custom policy (+4 on time, +2 late) | 97.6% | 2.20 | 53.2% |
| Urgent first (fixed rule) | 100.0% | 2.84 | 74.8% |

Full measured benchmarks across RL algorithms, anomaly detectors, world models, challengers, and Pareto optimization are documented in [docs/model_evaluation.md](docs/model_evaluation.md) and stored in `artifacts/metrics/benchmark_results.json`.

---

## Quick Start (Windows PowerShell)

No paid APIs, GPUs, cloud services, or external hardware are required.

```powershell
# 1. Create virtual environment & install pinned Python dependencies
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. Build the React/TypeScript dashboard (requires Node 22+)
npm --prefix frontend ci
npm --prefix frontend run build

# 3. Launch locally (binds to 127.0.0.1:8765 only)
.\.venv\Scripts\python.exe run.py
```

Or double-click **`Start_MetricTrap.bat`**. Open `http://127.0.0.1:8765/` for the dashboard and `http://127.0.0.1:8765/docs` for Swagger API docs.

---

## Verification & Reproducibility Commands

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe scripts\setup.py
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe scripts\reproduce_experiment.py
.\.venv\Scripts\python.exe scripts\evaluate.py
.\.venv\Scripts\python.exe -m tests.performance.benchmark_suite
npm --prefix frontend run build
```

---

## Documentation

- [docs/architecture.md](docs/architecture.md) — System & module architecture
- [docs/api_reference.md](docs/api_reference.md) — Local FastAPI endpoints
- [docs/research_methodology.md](docs/research_methodology.md) — Splits, controls, and evaluation protocol
- [docs/mathematical_formulation.md](docs/mathematical_formulation.md) — Queue, semi-Markov RL, world models, Pareto definitions
- [docs/model_evaluation.md](docs/model_evaluation.md) — Measured PC benchmark results & model selection decisions
- [docs/user_guide.md](docs/user_guide.md) — Setup, usage, and CLI commands
- [docs/limitations.md](docs/limitations.md) — Explicit scope & modeling boundaries
- [docs/requirements_traceability.md](docs/requirements_traceability.md) — End-to-end phase traceability

---

## Data Source & License

- **Source data:** Amaral, C., Fantinato, M., & Peres, S. (2018). *Incident management process enriched event log*. UCI Machine Learning Repository (`https://doi.org/10.24432/C57S4H`), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). To regenerate `data/profiles/arrivals.json` from the original ZIP, run `python scripts/prepare_data.py <path-to-archive.zip>`.
- **Project code:** MIT License (see [LICENSE](LICENSE)).
