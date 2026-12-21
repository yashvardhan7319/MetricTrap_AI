# MetricTrap Requirements Traceability Matrix

| Phase | Requirement | Implementation Path | Verification Evidence | Status |
|---|---|---|---|---|
| Phase 0 | Dataset provenance (UCI 498, 41/10/13 chronological split) | `data/profiles/arrivals.json`, `data/README.md`, `scripts/prepare_data.py` | SHA-256 parity + `test_chronological_split` | Verified |
| Phase 0 | Exact seed-42 benchmark reproduction & timing | `metrictrap/ml/evaluation/benchmark.py`, `scripts/reproduce_experiment.py` | Exact dict match in 8.73–9.04s | Verified |
| Phase 1 | Strict config contracts, SQLite/Alembic, isolated worker, cancellation, recovery | `metrictrap/config.py`, `metrictrap/database/`, `metrictrap/workers/` | `test_management.py`, `test_api.py`, `test_api_live.py` | Verified |
| Phase 2 | Configurable N-agent simulator, skills, resource caps, perturbations, CSV import, 2D UI | `metrictrap/simulation/`, `frontend/src/pages/Simulation.tsx`, `Environment.tsx` | `test_multi_agent.py` (6 tests) + live browser E2E | Verified |
| Phase 3 | RL suite trained from scratch (Q-learning, Double DQN, PPO, MAPPO + 4 rules) | `metrictrap/ml/reinforcement_learning/`, `ModelTournament.tsx` | `test_rl_algorithms.py` + `benchmark_results.json` | Verified |
| Phase 4 | Rule-based + behavioral + Isolation Forest reward-hacking detection (P/R/F1/FPR) | `metrictrap/ml/detection/`, `Analytics.tsx` | `test_detection.py` (3 tests) + `benchmark_results.json` | Verified |
| Phase 5 | Multi-dim world models (Persistence, Ridge, GBDT, GRU, 2-step, OOD, 90% conformal) & causal | `metrictrap/ml/world_model/`, `metrictrap/ml/causal/`, `WorldModel.tsx` | `test_world_model_causal.py` + `benchmark_results.json` | Verified |
| Phase 6 | Equal-budget challenger comparison & multi-objective Pareto optimizer w/ infeasibility | `metrictrap/ml/challenger/`, `metrictrap/ml/optimization/`, `Challenger.tsx`, `Optimizer.tsx` | `test_challenger_optimizer.py` (3 tests) + `benchmark_results.json` | Verified |
| Reporting | Formal A4 PDF, DOCX, HTML, XLSX, CSV, JSON + Matplotlib charts | `metrictrap/reporting/`, `Reports.tsx` | `test_reporting.py` (6 tests) + live HTTP downloads | Verified |
| Dashboard | 14-page enterprise React/TS dashboard, live integration, browser E2E | `frontend/src/` | `tsc --noEmit && vite build` + Live Browser E2E (0 errors) | Verified |
