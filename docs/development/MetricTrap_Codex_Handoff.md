# MetricTrap: Codex development handoff

> Historical development record. For the active directory layout, current stack and launch commands, see the [project README](../../README.md).

Last consolidated: 21 December 2026

This document captures the agreed project research, scope, user requirements, design direction, intended architecture and current state. Read alongside README.md and MetricTrap_Project_Context.md, which document the running baseline and exact experiment. The latter is a historical foundation; this handoff contains the later product requirements. No advanced module described as planned should be represented as finished.

## 1. Objective and research question

MetricTrap is an original software-only multi-agent incentive stress-testing laboratory for organizational KPIs. It examines whether rational reward-maximizing policies can cause undesirable operational outcomes, discovers difficult conditions, and evaluates alternative incentives before anyone considers a real-world trial.

Combine four core AI/ML areas:
- Multi-agent simulation: multiple learning agents interact with a shared queue and limited resources.
- Reinforcement learning: agents learn actions and policies from simulated rewards, rather than using a general-purpose chatbot.
- World models: learn state transitions and forecast future backlog; ultimately test generalization and multi-step prediction.
- Causal AI: use controlled, matched simulator interventions to estimate policy effects within the environment.

Complement those with adversarial workload search, reward-hacking detection, robust multi-objective incentive optimization and AI evaluation/reliability.

The design combines established, lower-risk techniques (discrete-time simulation, tabular RL, controlled experiments, statistical baselines) with more uncertain research (emergent reward hacking, adaptive challenger, learned dynamics outside training distributions, incentive robustness). The research hypotheses are not promised improvements.

Motivation: a manager may reward ticket count, causing agents to prefer easy tasks over important ones; a deadline bonus can create an incentive to ignore work after its deadline. Quantify whether that occurs under a learned policy and whether a different reward reduces the harm without disproportionate costs.

Differentiation: ordinary ChatGPT/Claude prompting can suggest incentives but does not by itself supply an executable, validated simulator, trained policies, controlled experiments, held-out evaluation, or reproducible evidence. A general assistant with coding/execution tools could build or run such a system. Related work includes incentive design and specification gaming; unlike the previously discussed AI Economist's broad economic-policy-design framing, MetricTrap focuses on operational reward failures, stress testing and policy trade-offs. Do not claim verified novelty or real-world behavior prediction.

## 2. Non-negotiable user requirements

- Free local development stack, no required paid API, LLM, cloud hosting, external hardware, GPU, robots, sensors or physical tests.
- Train the project's own ML models from scratch using simulated experience and public data as appropriate. Existing libraries or frameworks are fine; no dependence on pretrained LLMs.
- Maximize experimentally validated performance, not superficial accuracy claims. Do not fabricate results or force an accuracy figure. Correctness, generalization, uncertainty and computational efficiency matter.
- Professional, conventional, generic-looking enterprise dashboard across every view. Clear labels, neutral/light surfaces, navy text, restrained blue accent, unobtrusive borders, conventional sidebar/menu, consistent spacing, tables and charts. No unnecessary gradients, decorative badges, gratuitous animations, filler copy, flashy or AI-template-looking elements.
- Smooth interactions and background execution of expensive jobs. Real progress, cancellation/error states when supported, no frozen UI, no dummy buttons, no false completion. Benchmark on the user's existing PC; a zero-bug guarantee is not realistic.
- Entire codebase (frontend, backend, database, models, environment, reporting, configuration, tests, deployment) must be conventional, readable, coherent, modular and maintainable. Meaningful names, concise comments that explain decisions, no redundant abstractions or fake commit history. User must be able to explain technical decisions; don't guarantee undetectability of AI assistance.
- Formal, accurate, detailed company-facing research reports with every finding traceable to a real run, data, assumptions and evidence. No LLM-generated fabricated statistics.
- Step-by-step implementation in VS Code; preserve working baseline. Verify each phase before starting the next. Distinguish current features from planned features.

## 3. End-user experience and scope

Primary intended user: a service delivery manager, operations analyst, researcher or AI reliability engineer. First domain: IT customer support/service desk. Additional industries (warehouse, manufacturing, software, logistics, e-commerce) are later extensions only if justified by results.

Illustrative future scenario (not a completed feature or benchmark): configure 20 agents, 500 tickets/day, 8-hour shifts, 15% urgent share, 10-minute routine and 30-minute urgent tasks, 60-minute urgent deadline. Assess quantity-only incentives, deadline bonuses and partial late-work bonuses on matched workloads.

User flow:
1. New experiment: name, environment/template, arrival profile/CSV import, staffing, hours, task priorities, durations, deadlines, resources and workload.
2. Agent Lab: modeled skills, productivity/service-time distributions, learning settings and cooperation/competition; avoid arbitrary personality labels.
3. Reward Designer: editable reward functions, penalties/bonuses and policies.
4. Train: enqueue background jobs, progress, logs, status, safe cancellation and save policies.
5. Live Simulation: 2D, start/pause/reset, timing, inspect agents, ticket queues, decisions and outcomes; user-introduced bounded workload perturbations.
6. Reward Hacking Detector: supported evidence for cherry-picking, priority neglect, deadline gaming, resource monopolization or other modeled behaviors. Separate clear metric discrepancies from unproven behavior labels.
7. Parallel Universes / Policy Comparison: compare independently trained policies with common initial conditions, workloads and randomness, report trade-offs.
8. World Model: forecasts vs actual simulator state, errors, uncertainty and limitations.
9. Challenger: discover failure-prone stressors (volume, timing, staffing, service durations, resource constraints) within configured bounds.
10. Optimizer: evaluate alternate incentives with multiple objectives and constraints; report infeasibility as a valid finding.
11. Policy Tournament: compare rule-based scheduling, tabular RL and stronger algorithms under matched budgets.
12. Analytics, reproducibility, saved experiments/model checkpoints, report/export.

Proposed navigation: Overview, Environment, Agent Lab, Reward Designer, Live Simulation, Policy Comparison, World Model, Challenger, Policy Optimizer, Model Tournament, Research Analytics, Experiments/History, Settings. Do not expose an inactive fake feature as functional. The approved direction is a clean dashboard visual concept, not final implementation.

Design mockup saved in ChatGPT Library: MetricTrap experiment overview dashboard.png (libfile_1b3e56f6ca2c8191ad80c7ac22ba95c0). It shows sidebar, reference experiment controls, KPI cards, policy comparison bar chart, trade-off chart, exact reference results and challenger finding. No need to reproduce it pixel-perfect; it expresses the desired visual style.

## 4. Current working baseline (verified, not the full product)

Project directory:
C:\Users\yash_rog_strix_g16\Documents\Codex\2026-12-19\new-chat\work\MetricTrap

Files:
- metrictrap/desk.py: two-agent queue, workload profiles, independent Q-learning, policies and fixed scheduling rules.
- metrictrap/experiment.py: settings, train/validation/test, matched evaluation, one-hour policy-conditioned ridge prediction, finite challenger and bonus search.
- metrictrap/api.py: localhost FastAPI endpoints and one active job lock.
- frontend/src/: React + TypeScript dashboard, history in localStorage, exports.
- data/arrivals.json: public-log timing aggregates and provenance.
- sample/report.json and sample/summary.csv: reference experiment results.
- prepare.py, benchmark.py, bundle.py, run.py, Start_MetricTrap.bat, tests/.
- README.md, MetricTrap_Project_Context.md.

Actual stack verified: Python 3.13.7, local .venv, NumPy 2.2.5, FastAPI 0.115.12, Uvicorn 0.34.2, React 18.3.1, TS 5.7.3, Vite 6.4.1, Lucide React 0.468.0, CSS, Node 25.9.0, npm 11.12.1, JSON/CSV/localStorage, unittest. Python dependencies and frontend lockfile exist. Git and VS Code installed; repository was not initialized as of last check. Do not overwrite baseline with new scaffolding. Verify runtime dependencies before adding ML libraries; choose an additional supported Python version/environment if compatibility requires it, with a clear reason.

Verified on 21 December: pip check successful, ten unit tests passed, TS and Vite build succeeded. Prior release also passed deterministic benchmark regeneration, offline and live browser/API smoke tests and export/history checks. This is not exhaustive bug-free certification.

Run locally: Start_MetricTrap.bat or .\.venv\Scripts\python.exe run.py; http://127.0.0.1:8765/ ; /docs for API. Offline MetricTrap.html shows only saved reference results.
Test: .\.venv\Scripts\python.exe -m unittest discover -s tests -v
Build: npm --prefix frontend run build ; .\.venv\Scripts\python.exe bundle.py
Benchmark: .\.venv\Scripts\python.exe benchmark.py --output results

Prior saved baseline package: outputs/MetricTrap.zip. Do not replace its results with hypothetical outputs.

## 5. Data and baseline experimental evidence

UCI Incident Management Process Enriched Event Log: 141,712 events, 24,918 incidents; historical timing only. 64 eligible date profiles, chronologically split 41 train / 10 validation / 13 test. Urgency, duration, rewards, agent behavior are simulated, not estimated human responses. See README for preprocessing and licensing.

Reference configuration: seed 42, three independent training seeds, 2,000 training shifts per seed, 240 simulated held-out shifts per workload. Two support agents, 8-hour shifts, routine service 10 min, urgent 30 min, SLA 60 min, 15% urgent share. Q-learning 48-state table per agent; compare genuine fixed rules. Tested reward changes with matched workload and availability ordering.

| Policy | Urgent resolved by shift end (standard surge) | Routine backlog per shift | Urgent resolved (targeted surge) |
|---|---:|---:|---:|
| Deadline-only bonus | 87.9% | 0.08 | 48.7% |
| Modified policy (+4 on time, +2 late) | 97.6% | 2.20 | 53.2% |
| Fixed urgent-first | 100.0% rounded | 2.84 | 74.8% |

Challenger selected 14:00–14:30 from a finite grid of 12 timing windows using validation-only successive halving. None of five late-bonus candidates achieved the 90% minimum urgent completion goal in all four tested validation workloads. The simple priority rule was strong. Learned next-hour prediction sometimes loses to persistence. Report these negative results.

Research source starting points, already documented in the baseline README:
- UCI data: https://doi.org/10.24432/C57S4H (CC BY 4.0).
- Incentive design with multi-agent reinforcement learning: https://pmc.ncbi.nlm.nih.gov/articles/PMC9067926/
- Specification gaming: https://deepmind.google/blog/specification-gaming-the-flip-side-of-ai-ingenuity/
These are starting points, not a comprehensive novelty review. Verify current library compatibility and any new research claims when needed.

## 6. Proposed final technology stack (candidate tools, not mandatory dependencies)

Frontend: React, TypeScript, Vite, CSS Modules, React Router, TanStack Query, Zustand if needed, Recharts, Lucide React, React Hook Form + Zod when forms warrant them.
Backend: Python, FastAPI, Uvicorn, Pydantic, SQLAlchemy, Alembic, multiprocessing/background jobs, SSE progress, logging.
Storage: SQLite local default, optional PostgreSQL only for future multi-user deployment; JSON/CSV and Parquet/PyArrow when volumes justify; Joblib for supported classical ML models, PyTorch checkpoints for neural models.
ML: NumPy, Pandas, SciPy, scikit-learn, PyTorch, XGBoost, Optuna; Gymnasium/PettingZoo; Stable-Baselines3 for supported methods; custom implementations for methods not supported.
RL candidates: Q-learning, Double DQN, PPO, independent PPO, MAPPO, QMIX where assumptions apply.
World model: ridge/persistence baselines, XGBoost, GRU/LSTM, ensembles/uncertainty. Multi-step out-of-distribution evaluation before using for selection.
Causal: controlled interventions and simulator ground truth first; optional DoWhy, NetworkX, statsmodels, structural causal modeling.
Detection: rule/statistical evidence baseline, Isolation Forest, change-point detection where labeled validation is available.
Challenger/optimizer: finite exhaustive/random baselines, successive halving, Bayesian/adaptive optimization, pymoo NSGA-II if multi-objective research needs it.
Experiment tracking: SQLite plus run manifest first; optional MLflow, DVC, YAML, TensorBoard when justified.
Report: Jinja2, ReportLab, python-docx, Matplotlib/Seaborn, openpyxl, Pandas.
Tests: current unittest and build; progress toward pytest, Hypothesis, HTTPX, Vitest, React Testing Library, Playwright, coverage, Ruff, mypy, ESLint, Prettier, pre-commit.
Performance: profile with cProfile; vectorization, multiprocessing, indexing, caching, lazy loading; Numba only if measured benefit.
Security: Pydantic/Zod input validation, parameterized SQL, environment config, backups, pip-audit/npm audit when possible; Argon2 if actual authentication needed. Local-only initial bind.
DevOps: VS Code, venv, npm, Git, GitHub, optional GitHub Actions, Docker Engine/Compose and Nginx if later warranted. Docker Desktop/public hosting may have usage cost; no required service.

Avoid installing the whole list. Keep small pinned dependencies and a reproducible environment. Compare actual benefit against cost.

## 7. Research evaluation and accuracy

Predefine metrics by module:
- RL: objective outcomes (urgent/timely completion, throughput, routine backlog, resource efficiency), cumulative learned reward (distinct from organizational utility), convergence, gap to fixed rules and regret where available.
- World model: MAE, RMSE against persistence/simple regression, multi-step and held-out distribution evaluation; uncertainty coverage if modeled.
- Detection: precision/recall/F1 with defined ground-truth or manually verified simulated labels; otherwise describe evidence, not accuracy.
- Causal: matched replay and effect error against known simulator interventions where possible; quantify assumptions, no real-employee causal claims.
- Challenger: failure discovery rate/strength under equal evaluation budgets and sealed test conditions.
- Optimizer: constraint satisfaction, worst-case service, Pareto trade-offs, search cost.
- Reliability: seeds, variance, uncertainty intervals, sensitivity to parameters and profile shifts, no leakage. Freeze a new sealed split before new design tuning; reuse existing test data only for baseline regression.

Record dataset/version/hash, code/configuration, seeds, model parameters, training/evaluation budgets, metrics and runtimes. Compare simple heuristics and ablations at fair budgets. Do not optimize merely for high reward or a fabricated '99% accuracy'.

## 8. Reporting requirements

Provide formal A4 executive and detailed technical report modes, sourced from the same validated structured result. Neutral navy/charcoal/white, conventional Arial/Calibri or suitable substitute, readable 11–12 pt body, numbered headings, clear tables, plots with units, repeated header/footer, page numbers, report/run identifiers and contents navigation when supported.

Sections: cover; executive summary; business problem; experiment configuration; data source and limitations; methodology; baseline; detected reward-hacking findings; investigated causes; counterfactual results; world model/forecast error; challenger stress results; risk register; optimizer and trade-offs; recommendations; further validation/implementation roadmap; limitations; conclusion; technical appendix with reproducibility.

Every finding: ID, problem, candidate cause and causal evidence, measured supporting results, simulated business implications (not asserted actual impact), configured risk threshold/severity, mitigation with observed or untested status, uncertainty/trade-offs. Distinguish simulated and real data, predictions and actual simulator outputs, exploratory and held-out results, proposed and confirmed mitigations. Risk severities need explicit rules, not arbitrary LLM labels. Include negative outcomes and no-feasible-policy outcomes. Generate values from backend reports, validate against source, avoid fabricated or hardcoded live outputs.

Formats: PDF, DOCX, HTML, XLSX, CSV, JSON. Implement and test progressively; PDF and JSON/CSV priority, others when reliable. Validate rendering, page breaks, tables/charts, consistency, download/export and numerical fidelity.

## 9. Development plan with gates

Phase 0: preserve working baseline; run tests; document setup.
Phase 1 (next): experiment management and configurable environment foundation. Versioned schemas, SQLite/SQLAlchemy storage, run IDs, seeds, durable state and result records, one background worker with progress/cancellation/error handling; validated environment parameters, reproduce original two-agent baseline. No major rewrite until baseline passes tests.
Phase 2: configurable queue, agent/capacity/duration/deadline/workload variation, event traces and usable simulation UI; conservation, boundary, determinism and stress tests. Sealed evaluation scenarios.
Phase 3: reward designer, evidence-based detector, comparison and RL benchmarks. Add stronger RL only if justified with fair comparisons and measured CPU budgets.
Phase 4: multi-dimensional learned world model, uncertainty, multi-step rollouts and robustness; do not use for decisions before validation.
Phase 5: adaptive challenger and multi-objective optimizer, separate search/evaluation budgets; record failures and trade-offs.
Phase 6: integrated professional dashboard, persistent history, exports and reports. Implement report templates incrementally alongside results.
Phase 7: end-to-end, performance, regression, security checks, README, reproducibility, quality gates, demo, CV evidence.

At each phase: inspect existing code, plan focused changes, implement conventional code, test, benchmark, fix, re-test, and communicate what is implemented vs not. Show current state before broad changes. Do not generate fake metrics or promise impossibly perfect performance.

## 10. Resume framing

MetricTrap — Multi-Agent RL & Incentive Stress-Testing Simulator. Use only verified functionality and actual results with context. Example baseline CV points: developed seeded multi-agent service desk simulation with independently trained Q-learning agents; implemented matched interventions, learned next-hour backlog forecasting and validation-driven stress search; built FastAPI/React dashboard for reproducible experiments and policy comparisons. Update after advanced features pass tests.
