# MetricTrap Architecture

## Implemented Baseline (Phase 0–1 + Modular Decomposition)
- `metrictrap/simulation/`: Pure-Python discrete-time service-desk queue (`task.py`, `workload.py`, `agent.py`, `rewards.py`, `scheduler.py`, `events.py`, `environment.py`, `engine.py`).
- `metrictrap/ml/`:
  - Implemented & tested: `reinforcement_learning/q_learning.py`, `world_model/baseline.py` & `trainer.py`, `causal/interventions.py`, `detection/reward_hacking.py`, `challenger/*`, `optimization/constraints.py` & `objectives.py` & `reward_optimizer.py`, `evaluation/*`.
  - Planned stubs (no fake implementations): `double_dqn.py`, `ppo.py`, `mappo.py`, `xgboost_model.py`, `gru.py`, `uncertainty.py`, `counterfactuals.py`, `effect_estimation.py`, `anomaly_detection.py`, `behaviour_analysis.py`, `hyperparameters.py`.
- `metrictrap/database/`: SQLAlchemy Core + Alembic (`001_runs.py`), WAL-mode SQLite transactions (`repositories.py`).
- `metrictrap/workers/`: Isolated spawned CPU worker (`executor.py`, `jobs.py`, `progress.py`) with exclusive owner lock and cooperative cancellation.
- `metrictrap/reporting/`: Strict validator & manifest builder (`validation.py`), rule-based findings & risk register (`findings.py`, `risk_assessment.py`), CSV/JSON/A4 HTML exports (`generator.py`, `templates/*.html`).
- `metrictrap/api/`: Local-only FastAPI app (`127.0.0.1:8765`, `TrustedHostMiddleware`) exposing `/api/run`, `/api/runs`, `/api/runs/{id}/export/{fmt}`, `/api/runs/{id}/findings`, `/api/simulation/replay`, `/api/environments/profiles`, `/api/agents/capabilities`, `/api/training/status`, `/api/policies/defaults`, `/api/predictions/capabilities`, `/api/health`.
- `frontend/`: React 18 + TypeScript + Vite dashboard using neutral navy/white/blue enterprise styling across 14 navigable views wired to validated reference or live SQLite run records.
