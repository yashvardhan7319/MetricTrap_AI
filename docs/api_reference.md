# API Reference (Localhost `http://127.0.0.1:8765`)

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Service health & version |
| `POST` | `/api/runs` | Queue a managed SQLite benchmark run (`202 Accepted`) |
| `GET` | `/api/runs` | Paginated experiment history (`limit`, `offset`) |
| `GET` | `/api/runs/{run_id}` | Run status, stage, timestamps, saved config |
| `POST` | `/api/runs/{run_id}/cancel` | Cancel queued or running job |
| `GET` | `/api/runs/{run_id}/report` | Validated v3 report JSON + manifest |
| `GET` | `/api/runs/{run_id}/models` | Saved Q-table and ridge model checkpoints |
| `GET` | `/api/runs/{run_id}/findings` | Rule-based reward-hacking findings & risk register |
| `GET` | `/api/runs/{run_id}/export/{fmt}` | Export `pdf-executive`, `pdf-technical`, `docx-executive`, `docx-technical`, `xlsx`, `html-executive`, `html-technical`, `csv`, `json` (`run_id` may be `reference`) |
| `POST` | `/api/run` | Backward-compatible synchronous benchmark endpoint |
| `POST` | `/api/simulation/replay` | Deterministic N-agent 2D shift replay with skills, resource caps, cooperation, and perturbations |
| `GET` | `/api/environments/profiles` | UCI 498 provenance & configurable environment bounds |
| `POST` | `/api/environments/profiles/import` | Validate 42-slot custom arrival CSV |
| `GET` | `/api/agents/capabilities` | Implemented RL algorithms & rule baselines |
| `GET` | `/api/training/status` | Background worker liveness & active queue |
| `POST` | `/api/training/tournament` | Live multi-seed RL tournament (`priority`, `fifo`, `edf`, `sjf`, `q_learning`, `double_dqn`, `ppo`, `mappo`) |
| `GET` | `/api/predictions/capabilities` | World-model & causal capability list |
| `POST` | `/api/predictions/benchmark` | Multi-dim world model benchmark (Persistence, Ridge, GBDT, GRU, 2-step rollout, OOD, 90% conformal coverage) |
| `POST` | `/api/predictions/counterfactual` | Load-stratified matched counterfactual CIs |
| `GET` | `/api/policies/defaults` | Default policy roster |
| `POST` | `/api/policies/challenger-benchmark` | Equal-budget Finite Grid vs Random vs Adaptive Evolutionary challenger comparison |
| `POST` | `/api/policies/optimize` | Multi-objective Pareto incentive optimizer with constraint feasibility check |
| `POST` | `/api/runs/anomaly-benchmark` | Rule threshold vs Isolation Forest detection Precision/Recall/F1/FPR |
