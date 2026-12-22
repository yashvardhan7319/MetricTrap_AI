# MetricTrap — Project Context and Tech Stack

> Historical development record. For the active directory layout, current stack and launch commands, see the [project README](../../README.md).

Version: 1.0 | Stack verified: 21 December 2026

## 1. Project charter

MetricTrap is a software-only incentive stress-testing lab. It investigates whether optimizing a measurable workplace KPI produces undesirable emergent behavior in a simulated service desk, and tests whether alternative reward designs mitigate the failure.

The project combines multi-agent simulation, reinforcement learning, a learned environment dynamics model, and controlled counterfactual comparisons. The intended CV contribution is a reproducible experimental system that learns policies, simulates thousands of shifts, selects adversarial workloads on validation data, and quantifies trade-offs on held-out scenarios. A prose answer or dashboard over a static dataset is not the core contribution.

Research question: Can we discover KPI-gaming failure modes and improve incentive designs while preserving service throughput across unseen workload patterns?

Example: Give support agents one point per ticket closed and four extra points for finishing an urgent ticket within one hour. Once the deadline passes, the extra reward disappears. A learning agent may favor routine tickets rather than spending time on overdue urgent cases. Test a partial late-work bonus and compare urgent completion, timely completion and routine backlog against simple scheduling rules.

This is a simulation experiment, not a system for monitoring employees, and not validated evidence of how real people behave.

## 2. Constraints and differentiation

- No external hardware, sensors, robots or physical experiments.
- Free local tools; no mandatory LLM, API key, cloud service, subscription or GPU.
- Ordinary prompting of a general-purpose assistant is not the proposed experiment. An assistant could help recreate or run the code with execution tools, but the research contribution is the trained policies, matched simulation, evaluation protocol and measured results.
- The differentiation from economic-policy design projects such as the previously discussed AI Economist is the chosen research objective: discovering and stress-testing failures in operational incentives rather than building a broad economic policy optimizer. Novelty must be established by reviewing related work; it is not yet proven.
- Higher-confidence components: reproducible queue simulation, independent tabular Q-learning, baseline comparisons, seeded experiments, frontend and API.
- Higher-uncertainty hypotheses: generalization to unseen stressors, robust incentive improvements, accurate learned multi-step world models, and adaptive adversarial challenge generation.

## 3. Frozen local stack

| Layer | Technology | Role | Status |
|---|---|---|---|
| Development | VS Code, Git, PowerShell | Editing, source control, local Windows workflow | Installed; repository not initialized |
| Python runtime | Python 3.13.7, venv, pip | Isolated ML/backend environment | Verified |
| ML/numerics | NumPy 2.2.5 | Q-value operations, ridge regression, aggregate evaluation | Verified |
| Environment | Custom pure-Python discrete-time queue simulator | Arrivals, agents, assignments, service, deadlines | Implemented |
| Multi-agent RL | Independent tabular Q-learning | Train two agents under each reward design | Implemented |
| World model | Per-policy NumPy ridge regression | Forecast next-hour urgent backlog from observed state | Implemented, limited |
| Intervention analysis | Matched simulator runs, shared random inputs | Compare rewards under identical simulated conditions | Implemented |
| Stress search | Successive halving over 12 workload windows | Find failure-prone timing and verify on test data | Implemented |
| API | FastAPI 0.115.12, Pydantic, Uvicorn 0.34.2 | Validation, local REST API, serve frontend | Verified |
| Frontend | React 18.3.1, TypeScript 5.7.3, Vite 6.4.1 | Interactive research dashboard | Verified |
| Visuals | CSS, Lucide React 0.468.0, local chart components | Charts, indicators and controls | Implemented |
| Node tooling | Node 25.9.0, npm 11.12.1 | Development builds; lockfile pins frontend packages | Verified on this PC |
| Storage | JSON, CSV, browser localStorage | Reports, exports, recent browser history | Implemented |
| Testing | Python unittest, TypeScript compiler, Vite build | Unit tests and compilation | Passing |
| Deployment | Local Uvicorn, Windows batch launcher, offline HTML | CPU-only local research and portable demo | Implemented |

SQLite is a sensible next addition for persistent experiment history if needed. Docker is optional; it is not needed for the current local workflow. PyTorch, Gymnasium/PettingZoo, scikit-learn, advanced causal libraries and experiment tracking are possible upgrades, not installed dependencies or implemented features of this release.

## 4. Current architecture

```text
UCI incident-log arrival profiles
        |
        v
Seeded service-desk simulator <---- policy / reward configuration
        |
        +--> independent Q-learning agents
        |       |
        |       v
        |    learned scheduling policies + fixed-rule baselines
        |
        +--> intervention pairs with matched workloads
        +--> ridge dynamics forecasting model
        +--> validation-only challenger and bonus search
        |
        v
Held-out evaluation: service metrics, forecast error, trade-offs
        |
        v
FastAPI /api/run  --> React dashboard --> JSON / CSV exports
```

FastAPI binds to localhost (127.0.0.1:8765). The offline HTML contains a saved report and does not train. The running application trains on demand.

## 5. Data and evaluation

Source: UCI Incident Management Process Enriched Event Log (DOI https://doi.org/10.24432/C57S4H). The original data contains 141,712 historical events and 24,918 incidents. The shipped dataset consists of aggregated arrival timing profiles. Agent behavior, ticket urgency, durations and rewards are simulated. There are 64 eligible date profiles divided chronologically into 41 training, 10 validation and 13 test profiles.

Current methods:
- Two agents, shared queue, 48-state Q-tables; each closure earns a point plus applicable urgent bonuses.
- Fixed scheduling rules are included as serious baselines.
- Training, validation and held-out evaluation are separated. The challenger selects timing on validation data only.
- The reference configuration uses seed 42, three training seeds, 2,000 training shifts per seed, and 240 evaluation shifts per workload.
- Compare urgent completion by shift end, completion within deadline, tickets closed, routine backlog, per-seed outcomes and paired closure differences.
- Forecast next-hour urgent backlog from observed state; compare MAE against persistence.
- Use the same arrivals and availability order for intervention comparisons. Interpret effects only within simulator assumptions.
- Repeated tuning on the current held-out split would compromise its role. Freeze new tests before introducing new model designs.

Reference results (simulated, rounded):

| Policy | Urgent completion, standard surge | Routine backlog per shift | Urgent completion, targeted surge |
|---|---:|---:|---:|
| Deadline-only bonus | 87.9% | 0.08 | 48.7% |
| +4 on-time / +2 late reward | 97.6% | 2.20 | 53.2% |
| Fixed urgent-first | 100.0% | 2.84 | 74.8% |

The late-work bonus can help urgent completion but increases routine backlog. The simple urgent-first baseline is stronger on urgent completion. None of the five tested late-bonus options achieved a minimum 90% urgent completion across all four validation workloads. The learned model does not universally beat persistence. These negative results are part of the research, not defects to hide.

## 6. Repository map

```text
MetricTrap/
  metrictrap/
    desk.py           # simulator and RL agents
    experiment.py     # evaluation, world model, challenger, search
    api.py            # local FastAPI endpoint
  frontend/
    src/              # dashboard source
    package.json
    package-lock.json
  data/arrivals.json  # historical timing aggregates
  sample/             # saved reproducible reference report
  tests/              # unit tests
  prepare.py          # regenerate aggregated data from source
  benchmark.py        # standalone benchmark CLI
  requirements.txt    # pinned top-level Python dependencies
  run.py              # local server launcher
  bundle.py           # package frontend into offline HTML
  Start_MetricTrap.bat
  MetricTrap.html
  README.md
  MetricTrap_Project_Context.md
```

Working directory on this computer:
C:\Users\yash_rog_strix_g16\Documents\Codex\2026-12-19\new-chat\work\MetricTrap

## 7. Run and verify

Double-click Start_MetricTrap.bat or run the following commands in PowerShell from the above directory:

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
npm --prefix frontend run build
.\.venv\Scripts\python.exe bundle.py
.\.venv\Scripts\python.exe run.py
```

If moving to a fresh computer, first install a supported Python runtime (3.11–3.13 for this release), create the environment with python -m venv .venv, and install requirements.txt with the environment's pip. Install Node only for frontend development; then run npm --prefix frontend ci. Initial dependency installation requires internet. The prebuilt HTML and CPU simulation do not require a paid API.

Open http://127.0.0.1:8765/ and use New experiment. API docs: http://127.0.0.1:8765/docs. To reproduce the benchmark without the UI:

```powershell
.\.venv\Scripts\python.exe benchmark.py --output results
```

Verification on 21 December: Python package dependency check passed; all 10 Python tests passed; TypeScript check and Vite production build passed. npm printed a non-blocking warning about an existing http-proxy config. Git and VS Code are available, but the project is not yet a Git repository.

## 8. Development roadmap

1. Foundation (done): preserve this working baseline, dependency files, data provenance, fixed baselines and reproducible reports.
2. Experiment engineering (next): version experiment configurations and result schemas, persistent local storage, run IDs, explicit seed manifests, failure handling, and stronger integration tests.
3. Simulation rigor: vary capacity, service-time distributions, urgency, deadlines and arrival patterns; audit queue conservation and verify parameter ranges; keep new sealed evaluation scenarios.
4. RL research: compare tabular agents with stronger learning algorithms where justified, e.g. DQN or multi-agent methods. Include simple heuristics, ablations, multi-seed uncertainty and explicit compute budgets.
5. World-model research: predict a multi-dimensional next state, add uncertainty estimates, compare multi-step rollouts against persistence and exact simulation, and evaluate out-of-distribution errors. Only use a learned model for policy selection after validating it.
6. Robust incentive design: search reward choices under multiple service objectives. Extend the challenger beyond a fixed surge grid, use separate search and evaluation budgets, and report where no feasible reward exists.
7. Portfolio release: polished dashboard, documented experiments, reproducibility, clear limitations, demo video and Git history. Keep results and claims aligned.

Acceptance criteria for stronger research: report actual held-out gains or negative results, variance across seeds, forecast accuracy relative to baselines, efficiency/cost, and sensitivity to simulator assumptions. No claimed causal proof about real employees, no unsupported novelty, and no claim that deeper algorithms automatically improve performance.

## 9. CV direction after completion

MetricTrap — Multi-Agent RL & Incentive Stress-Testing Simulator

- Developed a seeded multi-agent service-desk simulator using independent Q-learning to compare alternative KPI reward designs and rule-based baselines.
- Implemented matched intervention evaluation, a learned backlog forecasting component and validation-driven adversarial workload search.
- Built a local React/TypeScript and FastAPI dashboard to run reproducible benchmarks and export policy trade-offs.

Add measured results only with their baseline, scenario and limitations. Update these bullets when additional modules are actually implemented.
