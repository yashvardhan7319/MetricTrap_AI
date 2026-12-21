# Model Evaluation & Benchmark Evidence

All metrics below were measured locally on CPU (Python 3.13.11, NumPy 2.2.5, scikit-learn 1.10.0) and saved in `artifacts/metrics/benchmark_results.json`.

## 1. Reference Baseline Reproduction (Seed 42)
- Full 3-seed × 2,000-shift Q-learning + ridge + challenger + validation search runtime: **9.04 s** (exact bit-for-bit match against saved reference report).
- Standard surge (11:00–12:00): Deadline bonus `87.9%` urgent resolved (`0.08` routine left), Custom `+4/+2` `97.6%` (`2.20` routine left), Urgent-first `100.0%` (`2.84` routine left).
- Targeted surge (14:00–14:30): Deadline bonus `48.7%`, Custom `+4/+2` `53.2%`, Urgent-first `74.8%`.

## 2. RL Algorithm Tournament (200 Train Shifts × 2 Seeds, 60 Held-Out Shifts, Reward +4/+2)
| Algorithm | Type | Burst Urgent Resolved | Seed Std | Burst On Time | Burst Routine Left | Train Time |
|---|---|---:|---:|---:|---:|---:|
| Urgent first | Fixed rule | 100.0% | — | 47.8% | 2.92 | 0.01s |
| Earliest deadline (EDF) | Fixed rule | 100.0% | — | 47.8% | 2.92 | 0.01s |
| Oldest first (FIFO) | Fixed rule | 100.0% | — | 30.2% | 2.92 | 0.01s |
| Double DQN (MLP) | RL (from scratch) | 95.7% | 4.32 pp | 35.0% | 1.73 | 0.42s |
| Tabular Q-learning | RL (from scratch) | 95.6% | 4.40 pp | 36.1% | 1.78 | 0.05s |
| Shortest job first (SJF) | Fixed rule | 86.7% | — | 10.1% | 0.00 | 0.01s |
| Independent PPO | RL (from scratch) | 86.7% | 0.00 pp | 10.1% | 0.00 | 1.57s |
| Centralized-Critic MAPPO | RL (from scratch) | 86.7% | 0.00 pp | 10.1% | 0.00 | 1.70s |

**Decision**: At 200 shifts, fixed Urgent-first/EDF and Tabular Q-learning (0.05s) match or beat neural RL at a fraction of the compute cost; on-policy PPO/MAPPO converged to routine-favoring policies under limited shift budgets. Tabular Q-learning remains the default for managed benchmarks.

## 3. Anomaly Detection Benchmark (240 Held-Out Labeled Burst Shifts)
| Detector | Precision | Recall | F1 | FPR |
|---|---:|---:|---:|---:|
| Validation rule threshold (5th pct) | 0.829 | 0.483 | 0.611 | 0.100 |
| Isolation Forest (100 trees) | 0.817 | 0.483 | 0.607 | 0.108 |

**Decision**: The simple validation-calibrated rule threshold slightly outperformed Isolation Forest with lower FPR and full interpretability.

## 4. Multi-Dimensional World Model Benchmark (Deadline Bonus, 4 Targets)
| Model | ID Urgent MAE | ID 2-Step MAE | OOD Urgent MAE | ID 90% Cov. | OOD 90% Cov. | Train Time |
|---|---:|---:|---:|---:|---:|---:|
| Persistence baseline | 1.509 | 2.864 | **1.119** | 91.3% | 95.2% | 0.00s |
| Multi-output Ridge | 1.156 | 1.800 | 1.842 | 88.7% | 78.1% | 0.00s |
| Histogram GBDT | **0.739** | **1.255** | 1.932 | 90.3% | 75.9% | 0.45s |
| Sequence GRU | 1.582 | 2.971 | 2.006 | 89.5% | 89.7% | 0.14s |

**Decision**: Histogram GBDT achieved the lowest in-distribution 1-step and 2-step error with well-calibrated 90.3% conformal coverage, but lost to Persistence under the unseen OOD 14:00–14:30 surge (coverage fell to 75.9%). Direct simulation therefore remains authoritative for policy evaluation.

## 5. Challenger Search Comparison (Validation-Only Search → 40 Held-Out Shifts)
| Method | Val Budget | Discovered Stressor | Val Gap | Held-Out Gap | Time |
|---|---:|---|---:|---:|---:|
| Finite Grid Baseline | 128 | 11:00–11:30 · 1.2× vol · 40m | 5.500 | 4.300 | 0.03s |
| Random Search Baseline | 144 | 10:40–11:20 · 1.3× vol · 40m | 6.125 | **5.250** | 0.03s |
| Adaptive Evolutionary | 232 | 09:40–10:40 · 1.3× vol · 40m | 5.125 | 5.075 | 0.05s |

## 6. Multi-Objective Pareto Optimizer (10 Bonus Pairs, Seed 42)
- Constraints: `min_urgent_resolved >= 90%`, `max_routine_backlog <= 3.0`, `min_timely >= 50%`.
- Result: **0 feasible candidates** (best worst-case validation urgent resolution: `52.87%` at `+6/+2`, held-out `51.50%`), **7 non-dominated Pareto policies** returned in **0.57s**.
