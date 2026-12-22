# API Reference (Localhost `http://127.0.0.1:8765`)

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Service health & version |
| `POST` | `/api/studies` | Queue an analysis for a completed parent or the saved reference |
| `GET` | `/api/studies/{parent}` | List associated studies, optionally filtered by `kind` |
| `POST` | `/api/runs` | Queue a managed SQLite benchmark run (`202 Accepted`) |
| `GET` | `/api/runs` | Paginated experiment history (`limit`, `offset`) |
| `GET` | `/api/runs/{run_id}` | Run status, stage, timestamps, saved config |
| `POST` | `/api/runs/{run_id}/cancel` | Cancel queued or running job |
| `GET` | `/api/runs/{run_id}/events` | Chronological status and progress messages for experiments or studies |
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
| `POST` | `/api/runs/anomaly-benchmark` | Rule, Isolation Forest and validation-selected supervised detector. Accuracy, precision, recall, F1, FPR and confusion counts. Supervised results are null for single-class training or validation. |

## Saved analyses

Use the queued endpoints for interactive work. A request to `POST /api/studies` returns HTTP 202 with an ID. Poll `GET /api/runs/{id}`, then read `/api/runs/{id}/report` after completion. The cancellation route works for both kinds of jobs. The synchronous algorithm endpoints are retained for direct comparisons.

```json
{"parent":"reference","kind":"tournament","training_shifts":200,"eval_shifts":60,"runs":2,"algorithms":["q_learning","double_dqn","ppo","mappo"]}
```

Other kinds are `forecast`, `optimizer`, `analytics` and `challenger`. Use `policy_key` for forecasts. For replay, provide the managed `run_id`, a zero-based `shift_index` and `seed_index`, and a `policy_key`. To replay a tournament add `tournament_id`, set `policy_key` to `custom` and provide `algorithm`. Omit `run_id` when replaying a reference tournament. Check [local OpenAPI](http://127.0.0.1:8765/docs) for exact bounds.

The profile import endpoint returns 42 integer counts. Submit them as `environment.arrival_counts` to apply timing to training and evaluation. Set `environment.num_agents` and optionally one `agent_skills` entry per agent. The manifest hashes the compact JSON counts and records an empty date split for a custom profile. The dataset summary describes the bundled library.
