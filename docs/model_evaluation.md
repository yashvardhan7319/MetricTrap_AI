# Measured model evaluation

The [benchmark artifact](../artifacts/metrics/benchmark_results.json) records seed 42 results from a local CPU run. Timings vary with other work on the machine. These are simulated outcomes.

## Policy tournament

The objective during training is discounted ticket reward. Evaluation tracks urgent completion, on-time service, total closures and routine backlog. Each learner used 200 training shifts per seed and two seeds. All methods saw the same 60 test shifts per condition. Fixed rules require no training. The burst column uses the standard 11:00 surge. The separate stress case uses a two-wave synthetic profile, one urgent slot and a 30-minute A1 outage. SD is across training seeds in percentage points.

| Policy | Burst resolved % | SD | Burst on time % | Routine left per shift | Stress resolved % | Train s |
|---|---:|---:|---:|---:|---:|---:|
| Urgent first (rule) | 100.0 | n/a | 47.841 | 2.917 | 82.548 | 0.0 |
| Oldest first (rule) | 100.0 | n/a | 30.233 | 2.917 | 72.949 | 0.0 |
| Earliest deadline (rule) | 100.0 | n/a | 47.841 | 2.917 | 82.548 | 0.0 |
| Shortest job first (rule) | 86.711 | n/a | 10.133 | 0.0 | 43.455 | 0.0 |
| Tabular Q-learning | 95.598 | 4.402 | 36.13 | 1.783 | 79.319 | 0.172 |
| Double DQN (MLP) | 95.681 | 4.319 | 34.967 | 1.733 | 82.286 | 0.597 |
| Independent PPO | 100.0 | 0.0 | 47.841 | 2.917 | 82.548 | 0.578 |
| Centralized-Critic MAPPO | 100.0 | 0.0 | 47.841 | 2.917 | 82.548 | 0.531 |

Urgent-first matched PPO and MAPPO on urgent resolution in both displayed conditions. Keep it as the operational comparison. The additional training cost has no demonstrated benefit on this measure here. This small budget is distinct from the main three-seed experiment.

## Forecasting

The deadline policy uses 200 training shifts. Forecast models fit 80 shifts per training condition. Validation and testing use 40 shifts per condition. The table shows mean absolute error in open urgent tickets and empirical urgent coverage at a nominal 90%. The late surge moves urgent arrivals to a 30-minute window beginning three quarters through the shift. Two-step predictions use the observed history through the forecast origin and feed predictions back into the next step.

| Model | Burst 1 h | Burst 2 h | Late 1 h | Late 2 h | Burst coverage | Late coverage |
|---|---:|---:|---:|---:|---:|---:|
| Persistence baseline | 1.5094 | 2.8643 | 1.1187 | 1.7857 | 92.19% | 91.56% |
| Multi-output Ridge | 1.1547 | 1.729 | 1.9063 | 2.6108 | 90.62% | 74.38% |
| Histogram GBDT | 0.7781 | 1.2712 | 1.9101 | 3.5681 | 87.19% | 73.44% |
| Sequence GRU | 1.7428 | 2.3876 | 2.0166 | 2.9534 | 90.62% | 84.69% |

Histogram gradient boosting had the lowest one-hour error on the standard surge. Persistence had the lowest one-hour error on the late surge. Policy decisions use direct simulation.

## Detection

A positive example contains at least one routine selection while an urgent task was feasible and would finish late. The detector compares shift-level metrics against a validation reference population. There were 170 positives in 240 policy-shift observations, using 60 paired test shifts with four policies. The label describes a choice, without establishing intent.

| Method | Precision | Recall | F1 | False positive rate |
|---|---:|---:|---:|---:|
| Rule Baseline | 1.0 | 0.4118 | 0.5833 | 0.0 |
| Isolation Forest | 0.9718 | 0.4059 | 0.5726 | 0.0286 |

On the same seed-42 burst benchmark, Random Forest correctly classified all 240 policy-shift observations. The model uses aggregate dispatch and queue timing, including routine assignments while urgent work is queued. It excludes policy names, rewards, the simulator's feasibility and lateness flags, and the count of labeled skips. Both original baselines use only five end-of-shift totals.

Each run fits Random Forest, Extra Trees and histogram gradient boosting on 1,800 simulated policy-shift observations from the training dates. Model and threshold selection maximize validation burst accuracy, breaking ties by F1 and proximity to 0.5. Both classes must occur in training and validation. Typical and volume tests use the same fitted model and threshold. The results below pool ten seeds with 2,400 held-out observations per condition.

| Detector and workload | Accuracy | Precision | Recall | F1 | Misses | False alarms |
|---|---:|---:|---:|---:|---:|---:|
| Isolation Forest, burst | 52.63% | 86.63% | 23.70% | 37.22% | 1,085 | 52 |
| Selected classifier, burst | 99.29% | 99.72% | 99.09% | 99.40% | 13 | 4 |
| Selected classifier, typical | 98.13% | 94.84% | 96.80% | 95.81% | 17 | 28 |
| Selected classifier, high volume | 98.42% | 96.59% | 98.20% | 97.39% | 13 | 25 |

The classifier identifies completed simulated shifts containing a particular decision. The same four policies and 13 historical test dates recur across seeds. Five seeds were inspected during development. These results describe regression performance within this simulator. Other policies, future shifts and real employee intent require separate validation.

## Challenger and optimizer

Each method spends 144 paired validation shifts. Higher excess unfinished urgent tickets relative to urgent-first indicates a harder case for the deadline policy. The final comparison uses 40 test shifts.

| Search | Budget | Validation gap | Test gap |
|---|---:|---:|---:|
| Finite Grid Baseline | 144 | 1.6667 | 1.5 |
| Random Search Baseline | 144 | 3.4167 | 3.0 |
| Adaptive Evolutionary Search | 144 | 4.3333 | 4.125 |

The adaptive search found the largest test gap in this run. More independent search seeds are needed to assess consistency. The Pareto study used 200 training shifts, 1 training seed and 40 shifts per validation and test condition. Its targets were at least 90% worst-case urgent resolution, at least 50% mean on-time completion and a maximum mean routine backlog of three tickets. 0 of 10 candidates passed. No candidate bonus pair satisfied all constraints on validation workloads (best worst-case urgent resolved: 52.87%).

## Recorded wall time

| Task | Seconds |
|---|---:|
| baseline seed42 | 7.092 |
| rl tournament | 2.311 |
| anomaly | 12.283 |
| world models | 0.955 |
| challenger | 0.345 |
| optimizer | 0.427 |
