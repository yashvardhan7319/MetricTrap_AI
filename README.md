<div align="center">

<img src="frontend/public/logo.png" width="120" alt="MetricTrap AI logo"/>

# MetricTrap AI

### Multi-Agent Reinforcement Learning & Incentive Stress-Testing Platform

**Reward Hacking Detection • Operational Simulation • Counterfactual Analysis • World Models • Incentive Optimization**

Design, train and stress-test workplace reward systems in a simulated service desk. Discover how agents optimize measurable KPIs, detect undesirable behavior and evaluate alternative incentives with reproducible experiments.

**Start here** · [Install locally](#installation) · [Reproduce a case](#case-study) · [Read the results](#model-performance) 

Powered by **Python**, **FastAPI**, **React**, **TypeScript**, **NumPy** and **Scikit-learn**.

<br>

![Version](https://img.shields.io/badge/version-v1.2.0-2563EB)
![Python](https://img.shields.io/badge/Python-3.12%20%7C%203.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-5.7-3178C6?logo=typescript&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-6-646CFF?logo=vite&logoColor=white)
![Scikit-learn](https://img.shields.io/badge/scikit--learn-1.10-F7931E?logo=scikit-learn&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![Local CPU](https://img.shields.io/badge/Runtime-Local%20CPU-16A34A)
![License](https://img.shields.io/badge/License-MIT-success)

<br>

<a href="#installation"><img src="https://img.shields.io/badge/Get_Started-2563EB?style=for-the-badge" alt="Get started"/></a>
<a href="#core-features"><img src="https://img.shields.io/badge/Features-16A34A?style=for-the-badge" alt="Features"/></a>
<a href="#architecture"><img src="https://img.shields.io/badge/Architecture-EA580C?style=for-the-badge" alt="Architecture"/></a>
<a href="#model-performance"><img src="https://img.shields.io/badge/Model_Performance-0F766E?style=for-the-badge" alt="Model performance"/></a>
<a href="#roadmap"><img src="https://img.shields.io/badge/Roadmap-9333EA?style=for-the-badge" alt="Roadmap"/></a>

</div>

---

## Dashboard Preview

<p align="center">
  <img src="docs/screenshots/dashboard.png" width="100%" alt="MetricTrap AI overview showing urgent ticket completion, routine backlog and challenger findings for the saved reference experiment"/>
</p>

<p align="center"><em>Actual dashboard displaying the bundled seed-42 reference experiment. All displayed outcomes are simulated.</em></p>

## Feature Highlights

| Simulation | AI & Machine Learning | Causal & Policy Analysis | Research Workspace |
|---|---|---|---|
| Configurable multi-agent service desk | Tabular Q-learning, Double DQN, PPO & MAPPO | Matched multi-seed & cross-source counterfactuals | 14-page dashboard & 7 advanced studies |
| Independent continuous-time event-driven engine | Frozen calibrated reward-hacking detectors | Adversarial multi-seed workload search | Saved experiment history & progress logs |
| UCI 498, BPI 2013, BPI 2014 & custom CSV profiles | Feature ablations & half-shift early warning | Pareto optimization with capacity bounds | Digest-verified local detector checkpoints |
| Interactive 2D shift replay & outage modeling | Multi-target world models (1–3h horizons) | Cross-source evaluation on external timing | Reproducible benchmarks & 9 report exports |
| Agent decision traces & 6 behavioral indicators | Conformal intervals & abstention coverage | Operational trade-off & feasibility checks | 58 automated tests + 31 subtests |

<div align="center">

| In-Simulator Detection | Independent Transfer | Simulated Urgent Completion | Automated Verification |
| :---: | :---: | :---: | :---: |
| **99.29%** accuracy | **85.24% / 81.41%** event-driven | **97.6%** reference custom reward | **58** automated tests |
| 10 seeds, standard-surge benchmark | **94.64% / 95.60%** MetricTrap (BPI 2013/14) | Seed 42, 240 shifts per scenario | **31** subtests · 3-browser suite |

</div>

> **Research scope**
>
> Historical incidents supply arrival timing. The simulator generates staffing, urgency, service times and decisions. The detector classifies completed simulated shifts. Its accuracy does not establish intent or predict employee behavior.

---

## Table of Contents

- [About MetricTrap AI](#about-metrictrap-ai)
- [Problem Statement](#problem-statement)
- [Solution Overview](#solution-overview)
- [Research Questions](#research-questions)
- [Project Vision](#project-vision)
- [Use Cases](#use-cases)
- [Architecture](#architecture)
- [Application Workflow](#application-workflow)
- [Core Features](#core-features)
- [Model Design](#model-design)
- [Model Performance](#model-performance)
  - [Independent validation](#independent-validation) · [Detector results](#reward-hacking-detection) · [Scheduling](#reinforcement-learning-benchmark) · [Forecasts](#world-model-benchmark) · [Compute](#compute-and-inference-time)
- [Dataset and Research Methodology](#dataset-and-research-methodology)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Environment Variables](#environment-variables)
- [Installation](#installation)
- [Run Your First Experiment](#run-your-first-experiment)
- [Case Study · Dual Outage Stress Test](#case-study)
- [Testing and Reproducibility](#testing-and-reproducibility)
- [Troubleshooting](#troubleshooting)
- [Sample Reports](#sample-reports)
- [Documentation](#documentation)
- [Roadmap](#roadmap)
- [Research References](#research-references) 
- [License](#license)

---

## About MetricTrap AI

**MetricTrap AI** is an experimental platform for investigating unintended consequences of operational KPIs. It combines a discrete-time queue simulator, independently trained reinforcement learning policies, statistical and supervised detection, learned world models, causal comparisons and incentive optimization.

The service desk is the experimental environment. Agents earn rewards for completing urgent and routine tickets while competing for time and shared resources. Experiments measure how changing the reward function influences the choices agents learn and the resulting service outcomes.

The platform provides an interactive, local research workspace, including reproducible reports and model comparisons.

## Problem Statement

Organizations define measurable KPIs to track service performance. Rewarding ticket closures, deadline compliance or other proxy metrics can unintentionally encourage behavior that undermines the actual service objective.

For example, a service desk might award one point for a closure and four additional points for completing urgent work before its SLA deadline. After the deadline expires, routine work becomes relatively attractive to a reward-maximizing agent. This creates an incentive to leave overdue urgent tickets unresolved.

MetricTrap studies questions such as:

- Can agents learn to prioritize easy tasks while urgent work remains feasible?
- How do strict deadline bonuses influence overdue ticket recovery?
- Which workload conditions expose weaknesses in an incentive policy?
- Can an alternative bonus reduce urgent backlog without excessive costs to routine service?
- How reliably can simulated behavior be detected from queue and dispatch observations?

## Research Questions

| Hypothesis | How to test it | Evidence in this repository |
|---|---|---|
| Paying for late urgent work reduces the number of urgent tickets left behind. | Hold arrivals and dispatch order fixed. Change the late bonus and measure both queues. | [Seed 42](#verified-reference-experiment) improves urgent completion by 9.7 percentage points at a cost of 2.12 extra routine tickets per shift. |
| Dispatch traces can identify shifts with late urgent work skipped. | Compare detectors on the same labeled shifts. Count missed shifts and false alarms. | The [selected classifier](#reward-hacking-detection) misses 13 positive shifts out of 1,422 during the standard surge. |
| A learned scheduler can outperform urgent-first under stress. | Compare the policies under two demand waves and reduced capacity. | [PPO and MAPPO](#reinforcement-learning-benchmark) tie urgent-first on urgent resolution in both conditions. |
| A model trained on familiar demand can forecast a surge at a new time. | Move the surge to 14:00 and compare against carrying the latest queue size forward. | [Persistence](#world-model-benchmark) has the smallest late-surge error at both horizons. |

## Solution Overview

MetricTrap combines configurable simulations with repeatable machine learning experiments.

```mermaid
flowchart LR
    D["Historical arrival timing"] --> E["Service-desk environment"]
    R["Reward design"] --> E
    E --> A["Train and evaluate agents"]
    A --> B["Behavior and service outcomes"]
    B --> C["Detect reward failures"]
    B --> F["Forecast and stress-test"]
    C --> O["Evaluate alternative rewards"]
    F --> O
    O --> P["Validated results and reports"]
```

| Capability | Purpose |
|---|---|
| Simulate | Reproduce configurable shifts, queues and agent decisions |
| Learn | Train policies using simulated discrete-time experiences |
| Detect | Identify priority neglect, deadline gaming and other measurable discrepancies |
| Predict | Estimate urgent and routine backlog, throughput and utilization |
| Intervene | Compare rewards under matched workload conditions |
| Stress-test | Search for demand timing and service conditions that expose weaknesses |
| Optimize | Evaluate incentive trade-offs and feasibility constraints |
| Report | Export traceable experiment results for inspection and reproducibility |

## Project Vision

The long-term research objective is a reproducible laboratory for testing incentive systems before considering operational trials. Its core principles are matched observations, meaningful baselines, transparent trade-offs, uncertainty reporting and CPU-accessible experiments.

## Use Cases

| Audience | Application |
|---|---|
| Operations analysts | Compare simulated SLA and throughput incentives |
| Service delivery managers | Explore staffing, demand surges and queue trade-offs |
| AI reliability researchers | Study emergent reward failures and out-of-distribution robustness |
| ML engineers | Compare reinforcement learning, anomaly detection and forecasting methods |
| Students and research teams | Reproduce controlled experiments and analyze model results |

---

## Architecture

MetricTrap uses a React and TypeScript interface, a local FastAPI application, an isolated CPU worker and SQLite experiment storage.

### High-Level System Architecture

```mermaid
flowchart TB
    UI["React / TypeScript dashboard"] --> API["FastAPI REST API"]
    API --> V["Pydantic request validation"]
    V --> S["Experiment and study services"]
    S --> DB[("SQLite / SQLAlchemy")]
    S --> W["Job supervisor"]
    W --> P["Isolated CPU worker"]
    P --> SIM["Discrete-time service-desk simulator"]
    SIM <--> RL["Reinforcement learning"]
    SIM --> ML["Detection and world models"]
    SIM --> CA["Counterfactuals and stress search"]
    RL --> O["Reward optimization"]
    CA --> O
    ML --> DB
    O --> DB
    RL --> DB
    DB --> G["Validated report generator"]
    G --> UI
    G --> X["PDF / DOCX / XLSX / HTML / CSV / JSON"]
```

### Component Architecture

| Layer | Responsibility | Source |
|---|---|---|
| Presentation | Dashboard, forms, charts, simulation playback and API clients | [frontend/src](frontend/src/) |
| API | Validated REST requests and response routing | [api](backend/metrictrap/api/) |
| Services | Experiment orchestration and linked studies | [services](backend/metrictrap/services/) |
| Execution | Background processing, progress, cancellation and recovery | [workers](backend/metrictrap/workers/) |
| Simulation | Ticket queues, agent policies, service durations and rewards | [simulation](backend/metrictrap/simulation/) |
| Intelligence | RL, classifiers, world models, causal analysis and search | [ml](backend/metrictrap/ml/) |
| Persistence | SQLite schema, migrations and repositories | [database](backend/metrictrap/database/) |
| Reporting | Findings, charts and formatted exports | [reporting](backend/metrictrap/reporting/) |

### Experiment Management and Database

```mermaid
sequenceDiagram
    participant U as Dashboard
    participant A as FastAPI
    participant D as SQLite
    participant W as CPU worker
    U->>A: Queue experiment or analysis
    A->>D: Store validated configuration
    A-->>U: HTTP 202 and run ID
    W->>D: Claim queued job
    W->>W: Train, evaluate and validate
    W->>D: Store progress and results
    loop Progress polling
        U->>A: Request run status
        A-->>U: Stage and state
    end
    U->>A: Request report or checkpoint
    A->>D: Load saved artifact
    A-->>U: Validated result
```

The database stores run identities, configuration, status, stage transitions, linked studies, numerical reports and supported model checkpoints. Alembic manages schema migrations. WAL-mode SQLite and conditional publication preserve consistency during local jobs and cancellations.

<details>
<summary><strong>SQLite schema and job lifecycle</strong></summary>

```mermaid
erDiagram
    runs ||--o{ job_events : records
    runs {
        string id PK
        string name
        string status
        string stage
        string created
        string started
        string finished
        string configuration
        string report
        string models
        string error
    }
    job_events {
        int sequence PK
        string run_id FK
        string recorded
        string status
        string stage
        string error
    }
```

Each experiment or study has a row in `runs`. The index on status and creation time helps the worker find queued jobs. A study stores its parent ID or `reference` in `configuration.parent`. The event table links to the job through `run_id`, and database triggers record changes in order.

A job normally moves from `queued` to `running` to `completed`. Cancellation can pass through `cancelling`. If a worker stops unexpectedly, check the recovered job for `interrupted` before retrying. Inspect `GET /api/runs/{run_id}/events` for the recorded stages and error messages.

See the [database implementation and migrations](backend/metrictrap/database/) for persistence and recovery.

</details>

## Application Workflow

```mermaid
flowchart TD
    A["Configure environment"] --> B["Configure agents and training seeds"]
    B --> C["Design reward policy"]
    C --> D["Queue benchmark"]
    D --> E["Train and evaluate on matched shifts"]
    E --> F["Open validated experiment"]
    F --> G["Replay simulation"]
    F --> H["Compare policies"]
    F --> I["Run advanced studies"]
    I --> J["Forecast, detection, challenger, optimizer and tournament"]
    G --> K["Review findings"]
    H --> K
    J --> K
    K --> L["Export research reports"]
```

### Model Evaluation Pipeline

```mermaid
flowchart LR
    P["64 weekday profiles"] --> T["41 training dates"]
    P --> V["10 validation dates"]
    P --> S["13 test dates"]
    T --> M["Train models"]
    M --> C["Compare and select"]
    V --> C
    C --> F["Freeze selected configuration"]
    F --> E["Evaluate on test workloads"]
    S --> E
    E --> R["Record metrics and limitations"]
```

The chronological split applies to the bundled historical profiles. Custom CSV experiments independently sample training and evaluation shifts from the same supplied distribution.

---

## Core Features

### 1. Experiment Environment and Reward Designer

- Configure 1–20 agents, 35–500 typical tickets per shift and a shift length of 240–720 minutes.
- Set agent skills, service times, urgency, SLA deadlines, shared urgent capacity and cooperation mode.
- Import a custom CSV arrival profile or use the bundled historical timing library.
- Control the timely and late bonus, including late adjustments from -8 to +8.
- Train from scratch using reproducible random seeds and save experiment configurations.

<details>
<summary>View Reward Designer</summary>

![Timely and late reward controls for comparing urgent ticket incentives](docs/screenshots/reward-designer.png)

</details>

### 2. Multi-Agent Simulation

The interactive 2D service desk supports playback, pause, reset, step controls, queue states, utilization summaries and per-agent event inspection. Resource constraints and bounded outages can be introduced in what-if replays.

<p align="center">
  <img src="docs/screenshots/simulation.png" width="100%" alt="Interactive service desk simulation with timeline, agent workstations, queue counts and ticket conservation check"/>
</p>

### 3. Policy Comparison

Compare separately trained policies on the same shift arrivals and agent ordering. Inspect urgent resolution, timely completion, tickets closed, routine backlog and hourly queue trends.

<p align="center">
  <img src="docs/screenshots/policy-comparison.png" width="100%" alt="Deadline bonus and custom reward policy comparison showing matched urgent backlog and operational trade-offs"/>
</p>

### 4. Reinforcement Learning Tournament

| Algorithm | Role |
|---|---|
| Tabular Q-learning | Learn action values in a discrete state space |
| Double DQN | Learn action values with a neural network and replay buffer |
| Independent PPO | Optimize each agent's policy using clipped objectives |
| MAPPO | Centralized critic training with decentralized execution |
| Urgent-first, FIFO, EDF, SJF | Fixed scheduling baselines |

The Model Tournament runs matched training budgets and evaluates multi-seed results. Saved learned checkpoints can be selected for interactive replay.

<details>
<summary>View Model Tournament</summary>

![Tournament standings for learned schedulers and fixed dispatch rules](docs/screenshots/model-tournament.png)

</details>

### 5. Reward Hacking Detection & Independent Validation

The detection pipeline compares a validation-calibrated rule, Isolation Forest, Random Forest, Extra Trees and histogram gradient boosting. A dedicated **Independent Detector Validation** workflow (`Analytics → Independent detector validation`) further tests transferability without retraining:

- **Group-disjoint development & calibration:** Splits UCI 498 by date (41 train / 5 selection / 5 calibration) across 16 algorithm × feature-ablation candidates, freezing digest-verified local checkpoints for inference-only evaluation.
- **Independent event-driven engine & withheld policies:** Evaluates frozen detectors on an independently implemented continuous-time simulator (`backend/metrictrap/simulation/independent.py`) with withheld scheduling families (oldest-first, aging-based, random) and six observable behavioral indicators.
- **Half-shift early warning:** Trains a separate prefix-only model predicting whether feasible late-work skips will occur in the second half of a shift.
- **External timing & labelled CSV validation:** Supports Volvo IT (BPI 2013), Rabobank ICT (BPI 2014), synthetic holdouts, custom dated timing CSVs and user-supplied 14-feature labelled CSVs with ROC/PR curves, Brier calibration, group-bootstrap 95% confidence intervals and abstention coverage.

Cross-source evaluation also extends across the other live studies: the RL tournament adds paired learner/shift bootstraps on external timing; forecasting reports 1-, 2- and 3-hour external errors plus shiftwise empirical coverage; the challenger repeats searches across seeds on external timing; the optimizer evaluates external/stress per-seed feasibility alongside an urgent-only capacity upper bound; and causal analytics report multi-seed paired effects across development and external sources.

```mermaid
flowchart LR
    A["Simulation event traces"] --> B["Queue, timing and dispatch features"]
    A --> L["Simulated behavioral labels"]
    B --> M["Train candidate classifiers"]
    L --> M
    M --> V["Validation model and threshold selection"]
    V --> T["Held-out evaluation"]
    T --> R["Accuracy / precision / recall / F1 / FPR"]
```

Features summarize observable service outcomes and decisions. The simulator's label-defining feasibility and lateness flags are excluded from classifier inputs. The label identifies a routine selection while feasible urgent work would finish late.

<details>
<summary>View Detection</summary>

![Single-seed analytics comparing the selected supervised detector with the anomaly baseline and cross-source causal effects](docs/screenshots/detection.png)

This dashboard shows one seed and 240 policy-shift observations alongside multi-seed cross-source causal effects. The [benchmark below](#reward-hacking-detection) pools ten seeds.

</details>

<details>
<summary>View Independent Detector Validation</summary>

![Live independent detector validation dashboard displaying frozen BPI 2013 and BPI 2014 transfer results, half-shift warning, confusion matrix, calibration, ROC and PR curves](docs/screenshots/independent-validation-ui.png)

</details>

### 6. World Model and Forecasting

Persistence, multi-output Ridge, histogram gradient boosting and a sequence GRU predict urgent backlog, routine backlog, throughput and utilization. Forecast evaluation includes one-hour predictions, two-hour open-loop rollouts, a late-surge stress case and nominal 90% split-conformal intervals.

<details>
<summary>View World Model</summary>

![Forecast errors for queue size, throughput and utilization at multiple horizons](docs/screenshots/world-model.png)

</details>

### 7. Causal Counterfactual Analysis

Matched simulator interventions evaluate the deadline and custom incentive with shared workloads. Results include within-shift effects, load-stratified comparisons and approximate 95% confidence intervals. The estimates describe changes within the simulated environment.

### 8. Adversarial Challenger and Reward Optimizer

The Challenger compares finite grid, random and adaptive evolutionary search under equal evaluation budgets. It finds validation stress conditions and measures their effect on held-out shifts.

<details>
<summary>View Challenger</summary>

![Comparison of search strategies and the retained stress conditions](docs/screenshots/challenger.png)

</details>

The Optimizer evaluates candidate bonuses on multiple objectives, including urgent completion, timely service and routine backlog. It reports the Pareto frontier and whether each candidate satisfies the configured constraints.

<details>
<summary>View Optimizer</summary>

![Candidate incentive outcomes and constraint checks on the Pareto frontier](docs/screenshots/optimizer.png)

</details>

### 9. Experiment History and Reports

Browse saved runs, activity logs and linked studies. Select completed experiments and export validated artifacts in six formats with nine options.

<details>
<summary>View Experiment History</summary>

![Saved Dual Outage Stress Test run and its activity history](docs/screenshots/history.png)

</details>

<p align="center">
  <img src="docs/screenshots/reports.png" width="100%" alt="Report export dashboard with executive and technical PDF, Word, HTML, Excel, CSV and JSON controls"/>
</p>

### Dashboard Pages

| Page | Purpose |
|---|---|
| Overview | Reference or selected experiment summary |
| Environment | Workload and staffing configuration |
| Agent Lab | Learning settings and seeds |
| Reward Designer | Incentive policies and bonus settings |
| Simulation | Interactive shift playback |
| Policy Comparison | Matched operational outcomes |
| World Model | Forecasts and uncertainty |
| Challenger | Stress scenario search |
| Optimizer | Incentive trade-offs and constraints |
| Model Tournament | RL and fixed scheduling benchmarks |
| Analytics | Behavior, detection and causal estimates |
| Reports | Validated report downloads |
| Experiment History | Saved experiments, status and study results |
| Settings | Local dashboard preferences |

---

## Model Design

The scheduler chooses work, the detector reviews a finished shift, and the world model predicts future queue conditions. Each has its own inputs, evaluation unit and success measure.

| Task | Input | Output | Primary check |
|---|---|---|---|
| Schedule tickets | Queue state and available actions | Routine or urgent dispatch | Urgent resolution alongside routine backlog |
| Detect skipped urgent work | Shift totals and dispatch events | One binary prediction per policy and shift | Missed positives and false alarms |
| Forecast workload | Observations available by the forecast time | Queue sizes, throughput and utilization | Absolute error by target and horizon |
| Tune incentives | Candidate bonuses and validation scenarios | Feasible candidates and Pareto frontier | Worst-case service and constraint violations |

<details>
<summary><strong>Reward equation, action values and incentive search</strong></summary>

A completed ticket earns one base point. For an urgent ticket, let $a$ be its age at completion, $D$ the deadline, and $b_{on}$ and $b_{late}$ the two adjustments. The individual reward is

```math
r = 1 + mathbf{1}_{mathrm{urgent}}left(b_{on}mathbf{1}_{ale D}+b_{late}mathbf{1}_{a>D}
ight).
```

With `+4` on time and `+0` late, an on-time urgent ticket earns five points. A late urgent ticket earns one, the same as a routine closure, even when it takes longer. A `+3` late bonus raises that payout to four. In team mode the completing agent keeps the base point and agents share the urgent adjustment.

The [tabular learner](backend/metrictrap/simulation/agent.py) discounts the reward to the completion tick. For a dispatch at tick $t$, service duration $d$ and next decision at $t'$, its update is

```math
Q(s,a)leftarrow Q(s,a)+alphaleft[gamma^{d-1}r+gamma^{t'-t}max_{a'in A(s')}Q(s',a')-Q(s,a)
ight].
```

Here $a$ denotes the chosen action and $A(s')$ contains the feasible next actions. The future value is zero at termination. Idle time affects the second discount.

For candidate bonuses $b$ and validation scenarios $c$, the optimizer maximizes a vector of urgent resolution $U$, timely completion $T$, closures $C$ and the negative of routine backlog $B$.

```math
f(b)=left(min_c U_c(b), mathrm{mean}_c, T_c(b), mathrm{mean}_c, C_c(b), -max_c B_c(b)
ight)
```

A candidate dominates another when it matches or exceeds every objective and improves at least one. The Pareto frontier keeps all undominated candidates. A separate feasibility check applies the requested service limits.

</details>

<details>
<summary><strong>Architectures and training settings</strong></summary>

| Model | Architecture | Training settings |
|---|---|---|
| Tabular Q-learning | 48 states per agent, built from 3 routine-depth bins × 4 urgent-age bins × 4 remaining-time bins, with 2 actions | Learning rate 0.045, discount 0.90, exploration decays from 0.35 to a floor of 0.03 |
| Double DQN | Per-agent 8 → 24 ReLU → 2 network. The online network selects the action and the target network evaluates it. | Learning rate 0.003, replay capacity 12,000, batch 64, target sync every 25 shifts |
| Independent PPO | Local tanh actor 8 → 24 → 2 and critic 8 → 24 → 1 | Learning rate 0.004, clipping 0.2, GAE λ 0.95, 3 epochs per 8-shift batch |
| MAPPO | Local actor with a centralized critic using 8 inputs plus one per agent | Same PPO update settings |
| Multi-output Ridge | Linear forecast of four targets | Penalty 0.1 |
| Histogram gradient boosting for forecasts | One regressor per target | 80 iterations, depth 5, learning rate 0.08 |
| GRU | 7 input features → 16 hidden units → 4 outputs | 35 epochs, learning rate 0.008 |

The tournament uses a short training budget for comparison. The bundled reference experiment uses a longer training schedule. Review the [learning algorithms](backend/metrictrap/ml/reinforcement_learning/), [forecast models](backend/metrictrap/ml/world_model/) and [mathematical formulation](docs/mathematical_formulation.md) for implementation details.

</details>

<details>
<summary><strong>Detector label, 14 features and validation protocol</strong></summary>

A shift is positive if at least one agent chooses routine work when both actions are feasible and the available urgent ticket would finish late. A missed deadline alone cannot establish the label. The [feature extractor](backend/metrictrap/ml/detection/anomaly_detection.py) excludes the simulator's feasibility and lateness flags and the count of labeled skips.

| Feature group | Count | Measurements |
|---|---:|---|
| Shift outcomes | 5 | Total closures, urgent resolution rate, timely urgent rate, unresolved urgent rate, routine tickets left |
| Demand and waiting | 3 | Urgent arrivals, maximum urgent wait and mean urgent wait from arrival to dispatch |
| Routine choices with urgent work waiting and capacity available | 5 | Dispatch count, distinct decision ticks, last such tick relative to first urgent arrival, peak and summed urgent queue lengths at those dispatches |
| Resource pressure | 1 | Number of resource-blocked events |

The three urgent rates divide by the larger of one and the urgent arrival count. A missing qualifying dispatch has relative time `-1`.

1. **Build the reference set.** The rule and Isolation Forest use five outcome features from 60 validation surge shifts under each of two reference policies, urgent-first and urgency bonus. The rule flags resolution below the fifth percentile. Isolation Forest uses 100 trees and 5% contamination.
2. **Fit supervised candidates.** Each seed supplies 150 training shifts × 3 workloads × 4 policies = **1,800 labeled observations**. The policies are urgent-first, urgency bonus, closure count and deadline bonus. Random Forest and Extra Trees each use 120 trees. Histogram gradient boosting uses 100 iterations, at most 12 leaves and a minimum of 5 samples per leaf.
3. **Select on validation data.** Evaluate each classifier on 60 surge shifts × 4 policies using thresholds from 0.10 to 0.90 in 0.05 steps. Rank by accuracy, then F1, then proximity to 0.50. A missing class in training or validation makes supervised selection unavailable.
4. **Freeze and evaluate.** Apply the chosen model and threshold to each test workload. Random Forest won 8 of the 10 selections and histogram gradient boosting won 2.

The supervised approach changes the available features, labels and training budget together. This comparison cannot isolate the effect of the algorithm alone.

</details>

---

## Model Performance

### Independent validation

Versioned frozen-model evaluation measures cross-source and cross-engine transfer using **Volvo IT (BPI 2013)**, **Rabobank ICT (BPI 2014)** and a **synthetic two-peak holdout**, tested across both MetricTrap and a separate continuous-time event-driven simulator with withheld scheduling policies (**3,294 observations across 183 source-date groups**). None of these holdout sources were used for training, feature selection, calibration or threshold selection.

The robust detector (calibrated **Random Forest** on all 14 features, threshold `0.80`) improves transfer accuracy over the reconstructed original seed-42 detector across every condition, while quantifying the remaining cross-engine transfer gap:

| Holdout timing | Engine | Obs. | Original acc. | Robust acc. | Robust F1 | ROC-AUC | Brier | Robust 95% CI | Selective acc. (cov.) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Synthetic two-peak | Event-driven | 200 | 59.50% | **75.50%** | 81.78% | 0.8720 | 0.2038 | 68.24–82.00% | 85.04% (63.5%) |
| Synthetic two-peak | MetricTrap | 160 | 40.00% | **99.38%** | 98.99% | 0.9985 | 0.1242 | 98.12–100.00% | 100.00% (62.5%) |
| BPI 2013 (Volvo IT) | Event-driven | 210 | 70.00% | **85.24%** | 87.45% | 0.9124 | 0.1178 | 79.05–89.52% | 89.06% (61.0%) |
| BPI 2013 (Volvo IT) | MetricTrap | 168 | 59.52% | **94.64%** | 91.43% | 0.9851 | 0.0723 | 91.67–97.62% | 97.39% (68.5%) |
| BPI 2014 (Rabobank) | Event-driven | 1,420 | 72.32% | **81.41%** | 84.29% | 0.9062 | 0.1283 | 79.37–83.77% | 83.62% (64.5%) |
| BPI 2014 (Rabobank) | MetricTrap | 1,136 | 62.32% | **95.60%** | 93.06% | 0.9836 | 0.0688 | 94.54–96.65% | 97.13% (70.6%) |

![Frozen original and robust detector accuracy on independent source timing and two simulation implementations](docs/screenshots/independent-detector-accuracy.png)

<details>
<summary><strong>Development feature ablation (16 candidates) and half-shift early warning</strong></summary>

#### Group-disjoint development selection (`detector_development.json`)

Trained on 41 UCI 498 dates (`2,456` observations), selected on 5 disjoint dates (`160` observations) and calibrated on 5 separate dates (`160` observations). Best validation balanced accuracy per feature set:

| Feature subset | Count | Best model | Balanced acc. | Accuracy | F1 score | FPR |
|---|---:|---|---:|---:|---:|---:|
| `all_features` (selected) | 14 | **Random Forest** | **100.00%** | 100.00% | 100.00% | 0.00% |
| `dispatch_only` | 5 | Histogram GBDT | 99.50% | 99.38% | 99.16% | 0.99% |
| `without_concurrent_dispatch` | 9 | Random Forest | 97.52% | 96.88% | 95.93% | 4.95% |
| `outcome_only` | 5 | Random Forest / Extra Trees | 95.54% | 94.37% | 92.91% | 8.91% |

#### Half-shift early warning (`independent_validation_repeat.json`)

A repeat evaluation reproduced both original and robust completed-shift confusion matrices identically and additionally evaluated a separate prefix-only model predicting future late-work skips in the second half of a shift (distinct from completed-shift detection):

| Holdout timing | Engine | Obs. | Accuracy | Recall | F1 score | ROC-AUC | Selective acc. (cov.) |
|---|---|---:|---:|---:|---:|---:|---:|
| Synthetic two-peak | Event-driven | 200 | 65.50% | 59.78% | 61.45% | 0.7115 | 68.02% (86.0%) |
| Synthetic two-peak | MetricTrap | 160 | 88.75% | 78.26% | 80.00% | 0.9312 | 93.33% (84.4%) |
| BPI 2013 (Volvo IT) | Event-driven | 210 | 72.38% | 86.96% | 73.39% | 0.8294 | 73.33% (85.7%) |
| BPI 2013 (Volvo IT) | MetricTrap | 168 | 86.90% | 96.00% | 81.36% | 0.9725 | 89.04% (86.9%) |
| BPI 2014 (Rabobank) | Event-driven | 1,420 | 70.56% | 88.23% | 72.35% | 0.8235 | 71.07% (84.2%) |
| BPI 2014 (Rabobank) | MetricTrap | 1,136 | 86.88% | 96.47% | 81.49% | 0.9709 | 91.65% (80.1%) |

</details>

All labels above are simulated, and this published suite now serves as a reproducible regression benchmark (new unseen sources are required for future confirmation). See [Independent validation methodology](docs/independent_validation.md) and the recorded artifacts ([development selection](artifacts/metrics/detector_development.json), [first independent benchmark](artifacts/metrics/independent_validation.json), [repeat & early-warning benchmark](artifacts/metrics/independent_validation_repeat.json)).

The following figures come from recorded CPU experiments. The original seed-42 reference experiment and the ten-seed detector benchmark use different evaluation budgets.

### Reward Hacking Detection

Here, *burst* means the standard urgent surge. Precision measures how often a flag is correct. Recall measures how many positive shifts the detector finds. F1 is their harmonic mean.

| Detector / test workload | Accuracy | Precision | Recall | F1 score |
|---|---:|---:|---:|---:|
| Resolution rule — burst | 59.00% | 99.77% | 30.87% | 47.15% |
| Isolation Forest — burst | 52.63% | 86.63% | 23.70% | 37.22% |
| Validation-selected classifier — burst | **99.29%** | 99.72% | **99.09%** | **99.40%** |
| Validation-selected classifier — typical | 98.13% | 94.84% | 96.80% | 95.81% |
| Validation-selected classifier — high volume | 98.42% | 96.59% | 98.20% | 97.39% |

Each workload contributes **2,400 policy-shift observations** from 10 seeds × 60 test shifts × 4 policies. Per seed, each supervised candidate trains on 1,800 observations. The rule and Isolation Forest use 120 reference observations. The same 13 historical test dates and four policies recur across seeds. Five seeds were inspected during development.

![Detector accuracy by workload, comparing the rule, Isolation Forest and the validation-selected classifier](docs/screenshots/detector-accuracy.png)

**What does 99.29% mean?** Of 1,422 positive surge observations, the classifier identified 1,409 and missed 13. Of 978 negatives, it flagged 4 and correctly cleared 974. That gives 2,383 correct classifications out of 2,400 and a 0.41% false-positive rate. The measurement applies to completed simulated shifts with a specific behavioral label.

![Confusion matrices for the same surge observations. The rule misses 983 positives, Isolation Forest misses 1,085 and the selected classifier misses 13.](docs/screenshots/detector-confusion.png)

### Reinforcement Learning Benchmark

| Model | Standard surge urgent resolved | Separate stress workload |
|---|---:|---:|
| Tabular Q-learning | 95.598% | 79.319% |
| Double DQN | 95.681% | 82.286% |
| Independent PPO | 100.000% | 82.548% |
| Centralized-Critic MAPPO | 100.000% | 82.548% |
| Urgent-first scheduling rule | 100.000% | 82.548% |

The benchmark uses 200 training shifts per seed, two seeds and 60 test shifts per condition. The urgent-first baseline matches PPO and MAPPO on these displayed outcomes.

![Urgent resolution across four learned schedulers and four fixed rules under standard and stressed workloads](docs/screenshots/policy-tournament.png)

The separate stress workload combines two demand waves, one shared urgent slot and a 30-minute outage for the first agent. Compare urgent resolution across conditions before drawing conclusions from training reward.

<details>
<summary>View the training curves and averaging method</summary>

![Team reward at 20-shift checkpoints during 200 shifts of Q-learning, Double DQN, independent PPO and MAPPO training](docs/screenshots/learning-curves.png)

Each point averages team points over the most recent 25 training shifts, or all available shifts at the first checkpoint, then averages across two seeds. Some PPO and MAPPO points overlap. Reward measures what the incentive pays. The separate evaluation above measures how much urgent work the agents finish.

</details>

### World Model Benchmark

Mean absolute error in open urgent tickets for one-hour forecasts. Lower is better.

| Model | Standard surge MAE | Late surge MAE |
|---|---:|---:|
| Persistence | 1.5094 | **1.1187** |
| Multi-output Ridge | 1.1547 | 1.9063 |
| Histogram GBDT | **0.7781** | 1.9101 |
| Sequence GRU | 1.7428 | 2.0166 |

![One-hour and two-hour urgent backlog errors for each forecaster under the standard surge and the shifted surge](docs/screenshots/forecast-errors.png)

Moving the surge to 14:00–14:30 changes which forecast performs best. At two hours, the boosted model's error rises from 1.2712 to 3.5681 tickets, while persistence achieves 1.7857 on the late surge. A two-hour rollout feeds the first prediction into the next forecast.

The experiment trains the deadline policy for 200 shifts and fits forecasters on 80 shifts per training condition. It uses 40 validation surge shifts for calibration and 40 test shifts per evaluated condition. The nominal 90% intervals need a separate coverage check when arrival timing changes.

### Stress Search and Incentive Feasibility

With 144 validation evaluations per search strategy, the retained cases produced the following mean excess unfinished urgent tickets for the deadline policy relative to urgent-first over 40 held-out shifts. A larger gap indicates a more damaging stress case.

| Grid search | Random search | Adaptive search |
|---:|---:|---:|
| 1.500 | 3.000 | 4.125 |

The optimizer found **0 feasible candidates out of 10** given a 90% minimum worst-case urgent resolution rate, 50% mean timely service and a maximum routine backlog of 3. The best worst-case resolution reached only 52.865%. Under these conditions, changing bonuses alone did not meet the target.

### Verified Reference Experiment

| Reward policy | Urgent completion during 11:00 surge | Routine backlog per shift | Urgent completion during 14:00–14:30 targeted surge |
|---|---:|---:|---:|
| Deadline bonus (+4 on time, +0 late) | 87.9% | 0.08 | 48.7% |
| Custom (+4 on time, +2 late) | 97.6% | 2.20 | 53.2% |
| Urgent-first | 100.0% | 2.84 | 74.8% |

The reference uses two agents, three training seeds and 240 test shifts per scenario. The custom incentive improves urgent completion by 9.7 percentage points during the standard surge, with an additional 2.12 routine tickets left per shift.

The full tables, compute budgets, negative results and uncertainty are in [Model evaluation](docs/model_evaluation.md). Machine-readable results are in [Benchmark results JSON](artifacts/metrics/benchmark_results.json).

### Compute and Inference Time

The [recorded benchmark](artifacts/metrics/benchmark_results.json) reports CPU wall time for each study. These measurements cover different workloads and budgets.

| Reference run | RL tournament | Ten-seed detection | Forecasting | Challenger | Optimizer |
|---:|---:|---:|---:|---:|---:|
| 7.092 s | 2.311 s | 12.283 s | 0.955 s | 0.345 s | 0.427 s |

Across two seeds of 200 shifts each, training took 0.108 s for Q-learning, 0.325 s for Double DQN, 0.378 s for independent PPO and 0.449 s for MAPPO. The full tournament also includes evaluation.

A separate local timing check on Windows with an Intel Core i7-13650HX and Python 3.13.11 measured the seed-42 Random Forest's `predict_proba` on a precomputed matrix of 240 surge observations × 14 features. After five warm-up calls, 100 timed batches had a **4.94 ms median** and **5.78 ms 95th percentile**. This measures one batch in memory and excludes simulation, feature extraction, fitting and HTTP. Timings vary by machine.

---

## Dataset and Research Methodology

### Development timing library

| Item | Details |
|---|---|
| Dataset | UCI Incident Management Process Enriched Event Log (UCI 498) |
| Original events | 141,712 |
| Deduplicated incidents | 24,918 |
| Eligible weekday profiles | 64 |
| Arrival timing | 42 ten-minute intervals, 08:00–15:00 |
| Training / validation / test dates | 41 / 10 / 13 (5 selection + 5 calibration dates for detector development) |
| Data license | CC BY 4.0 |

### Independent evaluation timing sources

Held out from model fitting, feature selection, calibration and threshold selection; bundled as aggregate 42-slot weekday arrival profiles with recorded SHA-256 digests:

| Source | Artifact | Distinct records | Eligible dates | Arrivals | Reference |
|---|---|---:|---:|---:|---|
| BPI Challenge 2013 (Volvo IT) | [`data/profiles/external_bpi2013.json`](data/profiles/external_bpi2013.json) | 7,554 | 21 | 3,782 | [DOI](https://doi.org/10.4121/uuid:500573e6-accc-4b0c-9576-aa5468b10cee) |
| BPI Challenge 2014 (Rabobank ICT) | [`data/profiles/external_bpi2014.json`](data/profiles/external_bpi2014.json) | 46,606 | 142 | 34,584 | [DOI](https://doi.org/10.4121/uuid:3cfa2260-f5c5-44be-afe1-b70d35288d6d) |
| Synthetic two-peak holdout | Generated deterministically | — | 20 | 3,995 | [Independent validation](docs/independent_validation.md) |

Matched workload draws and agent turn orders support policy comparison. Validation data determines model selection, thresholds, uncertainty radii and incentive candidates. Held-out profiles measure final performance. Reference runs and manifests record their seeds, settings and data provenance.

### From incident events to simulated shifts

1. Keep the first event for each incident number. Repeated updates to a ticket would otherwise inflate demand.
2. Parse `opened_at` as day/month/year and hour:minute. Retain weekday openings from 08:00 inclusive to 15:00 exclusive and group them into 42 ten-minute slots per date.
3. Keep dates with at least 40 openings. Sort by date before splitting the 64 eligible profiles into 41 training, 10 validation and 13 test dates.
4. Sample arrival times from the appropriate split. Generate ticket demand, urgency, service times and agent actions in the simulator. The incident log supplies no ground-truth reward-hacking labels.

### Reading a run manifest

| Field | Meaning |
|---|---|
| `settings.seed` | Base seed used to derive reproducible random streams |
| `settings.training` | Training shifts for each learned policy per training seed |
| `settings.runs` | Number of independently trained replicas of a learned policy |
| `settings.evaluation` | Shared test shifts per workload scenario |
| `environment.arrival_counts` | `null` for bundled historical timing, or 42 weights for a custom profile |
| `environment.perturbation` | Configured disruption, if any |

For the main benchmark, let `s` be the base seed and `k` the zero-based replica index. Training workloads use `s + 1,000,003 × k` and the learner uses `s + 10,000,000 + k`. Validation starts at `s + 8,000,000` and testing at `s + 9,000,000`. Three trained replicas evaluated on 100 shared shifts still represent **100 distinct test shifts per scenario**. The replicas measure training variation.

A custom CSV supplies one timing pattern. Repeating it across splits cannot measure generalization to unseen dates.

Source and preprocessing details are available in [Data provenance](data/README.md) and [Research methodology](docs/research_methodology.md).

---

## Technology Stack

### Frontend

| Technology | Purpose |
|---|---|
| React 18 | Component-based dashboard |
| TypeScript 5.7 | Typed application models and interfaces |
| Vite 6 | Development server and production bundling |
| Lucide React | Interface icons |
| CSS | Responsive enterprise dashboard styling |

### Backend and Database

| Technology | Purpose |
|---|---|
| Python 3.12 / 3.13 | Application runtime |
| FastAPI and Starlette | REST API, validation and static dashboard service |
| Pydantic | Versioned configuration contracts |
| Uvicorn | Local ASGI server |
| SQLite and SQLAlchemy | Durable experiment and study storage |
| Alembic | Schema migrations |
| Multiprocessing | Isolated CPU job execution |

### AI, Analytics and Reporting

| Technology | Purpose |
|---|---|
| NumPy, SciPy | Numerical modeling and statistics |
| Scikit-learn | Classification and forecasting |
| Custom Python/NumPy RL | Train reinforcement learning agents from scratch |
| Matplotlib | Formal scientific charts |
| ReportLab | A4 PDF export |
| python-docx | Editable Word reports |
| OpenPyXL | Multi-sheet Excel workbooks |
| Jinja2 | HTML reports |
| Pytest, Playwright | Regression and browser workflow checks |
| GitHub Actions | Configured Linux build and test workflow |

All model training and inference run locally on the CPU. No external AI provider, paid API key or cloud account is required.

---

## Project Structure

```text
MetricTrap/
├── backend/
│   └── metrictrap/
│       ├── api/                    
│       ├── simulation/             
│       ├── ml/
│       │   ├── reinforcement_learning/
│       │   ├── detection/
│       │   ├── world_model/
│       │   ├── causal/
│       │   ├── challenger/
│       │   ├── optimization/
│       │   └── evaluation/
│       ├── database/               
│       ├── services/               
│       ├── workers/                
│       ├── reporting/              
│       └── config.py               
├── frontend/
│   ├── public/                     
│   ├── src/                        
│   ├── tests/                      
│   ├── package.json
│   └── vite.config.ts
├── data/profiles/                  
├── configs/                        
├── artifacts/
│   ├── experiments/reference/      
│   ├── metrics/                    
│   └── reports/                     
├── runtime/                        
├── research/notebooks/             
├── scripts/                        
├── tests/                          
├── docs/                     
├── .github/workflows/ci.yml
├── .env.example
├── alembic.ini
├── requirements.txt
├── requirements-dev.txt
├── pyproject.toml
├── run.py
├── Start_MetricTrap.bat
├── LICENSE
└── README.md
```

Install the Python project in editable mode from the repository root. The import namespace is `metrictrap`, located under `backend/`.

---

## Prerequisites

| Requirement | Version |
|---|---|
| Python | 3.12 or 3.13 |
| Node.js | 22 or newer |
| npm | Included with Node.js |
| Hardware | Local CPU |
| API keys | None required |

## Environment Variables

All settings have defaults. The [.env.example](.env.example) documents the available runtime overrides. Set variables in your shell before starting the application.

| Variable | Default | Purpose |
|---|---|---|
| `METRICTRAP_HOST` | `127.0.0.1` | Local loopback host |
| `METRICTRAP_PORT` | `8765` | HTTP port |
| `METRICTRAP_DB` | `runtime/database/runs.sqlite3` | Checkout database path |
| `METRICTRAP_PROFILES` | `data/profiles/arrivals.json` | Arrival-profile path |

Existing checkouts with a database at the earlier location retain access to it until it is moved. Installed wheels default to `~/.metrictrap/runs.sqlite3`. Keep the application bound to loopback.

## Installation

Clone or download this repository, then open a terminal in the project root containing `pyproject.toml`.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .

npm --prefix frontend ci
npm --prefix frontend run build

.\.venv\Scripts\python.exe run.py
```

You can also double-click `Start_MetricTrap.bat`. It checks the Python environment, installs the project if required and builds the dashboard when no build exists.

### Linux / macOS

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .

npm --prefix frontend ci
npm --prefix frontend run build

python run.py
```

<div align="center">

<a href="http://127.0.0.1:8765/"><img src="https://img.shields.io/badge/Open_Dashboard-2563EB?style=for-the-badge" alt="Open local dashboard"/></a>
<a href="http://127.0.0.1:8765/docs"><img src="https://img.shields.io/badge/Swagger_API-009688?style=for-the-badge" alt="Open local Swagger API"/></a>

</div>

The dashboard is available at [http://127.0.0.1:8765/](http://127.0.0.1:8765/) after launch. Rebuild the frontend after changing its source.

## Run Your First Experiment

1. Open **New experiment**.
2. Set seed `73`, typical tickets `80` and urgent share `20%`.
3. Set the timely bonus to `+4` and the late bonus to `+2`.
4. Keep two agents, 2,000 training shifts, three training seeds and 240 evaluation shifts.
5. Queue the benchmark and follow the activity log in **Experiment History**.
6. Open the completed result and inspect **Policy Comparison** and **Simulation**.
7. Run the **Analytics**, **World Model**, **Challenger**, **Optimizer** or **Model Tournament** study.
8. Export the selected experiment from **Reports**.

The recorded seed-73 standard-surge urgent completion figures are 52.061% for the deadline bonus, 88.743% for the custom policy and 97.341% for urgent-first. Inspect routine backlog alongside each value.

A smaller CSV-based test case and a full walkthrough are in the [User guide](docs/user_guide.md).

## Case Study

**Can a late bonus help when two agents face heavy demand?** This example reproduces the saved **Dual Outage Stress Test** with seed `641927`. The experiment name is a user label. The saved settings used historical timing and `perturbation: null`, so these results measure workload pressure with both agents available. A replay with an agent offline is a separate intervention.

### Reproduce the saved run

1. In **Environment**, use the bundled arrival profiles and the staffing, timing and capacity below.
2. In **New experiment**, enter the workload, rewards and training budget. Confirm the agent and seed counts before queuing.
3. Open the completed run in **Experiment History**. Choose **Urgent surge** on the overview and compare the three policies. Check **Challenger** separately for the targeted interval.
4. Export **JSON** from **Reports** and verify `manifest.configuration`. The [API example](#working-api-example) submits the same configuration.

| Setting | Value |
|---|---|
| Workload | 120 typical tickets, 30% urgent, historical arrival profiles |
| Staffing | 2 independent agents, default speeds, 2 simultaneous urgent jobs |
| Timing | 480-minute shift, 10-minute routine service, 40-minute urgent service, 60-minute deadline |
| Service variability | `bounded_stochastic` |
| Custom reward | +4 on time, +3 late |
| Training and evaluation | Seed 641927, 200 training shifts per replica, 3 training seeds, 100 shared test shifts per scenario |

### Expected results

The standard urgent surge averaged 35.31 urgent arrivals per shift. Both percentages use urgent arrivals as the denominator. The last two columns are average ticket counts per shift.

| Policy | Urgent resolved | Urgent on time | Routine left | All tickets closed |
|---|---:|---:|---:|---:|
| Deadline bonus (+4, +0) | 9.856% | 5.976% | 4.51 | 82.320 |
| Custom (+4, +3) | 17.908% | 6.400% | 14.74 | 74.933 |
| Urgent-first | 40.470% | 6.429% | 46.62 | 51.020 |

![Custom rewards raise urgent resolution from 9.86% to 17.91% and leave 10.23 additional routine tickets per shift](docs/screenshots/case-tradeoff.png)

Compared with the deadline bonus, the custom bonus gains **8.052 percentage points** in urgent resolution and only **0.424 points** in on-time service. Agents clear more overdue work while leaving **10.23 additional routine tickets** and closing **7.387 fewer tickets** per shift. The dashboard displays the resolution gain as +8.1 points because it calculates the difference before rounding.

The JSON also includes an urgency bonus of +4 regardless of lateness. It resolves 37.789% of urgent tickets while leaving 43.243 routine tickets per shift. This fourth policy illustrates the backlog cost of increasing the bonus again.

The challenger selected **08:00–08:30** on validation data. On the targeted test workload, urgent resolution was 10.903% for deadline bonus, 18.399% for the custom policy and 66.015% for urgent-first. These figures belong to a different surge window from the table above.

<details>
<summary><strong>Verify a custom CSV or an outage variation</strong></summary>

To try two demand peaks, save the following illustrative weights as a CSV. Slots range from 0 to 41. Unlisted slots have zero weight. Counts control the timing distribution, while the experiment's ticket setting controls volume.

```csv
slot,count
0,2
1,6
2,3
24,3
25,6
26,2
```

1. In **Environment → Import arrival timing**, load the file, select **Validate CSV profile**, then **Use for next experiment**.
2. Confirm **Custom CSV timing**, **Agents** and **Training seeds** in **New experiment**. Give the variation its own name.
3. Check `manifest.configuration.environment.arrival_counts` for 42 entries. Verify `num_agents`, `agent_skills` and `perturbation` in that same object, plus `manifest.configuration.settings.runs`.
4. For a shift-level what-if, open **Simulation**, choose **Agent offline** and compare the replay with the same shift before the change. Keep replay observations separate from the saved multi-shift averages.

This variation changes the input distribution. Use the original historical settings when comparing against the expected results above.

</details>

---

## API Reference

The local API exposes interactive documentation at [Swagger UI](http://127.0.0.1:8765/docs).

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Local service health and version |
| POST | `/api/runs` | Queue a benchmark |
| GET | `/api/runs` | List experiment history |
| GET | `/api/runs/{run_id}` | Status and configuration |
| GET | `/api/runs/{run_id}/events` | Activity log |
| POST | `/api/runs/{run_id}/cancel` | Cancel a queued or running job |
| GET | `/api/runs/{run_id}/report` | Validated report |
| GET | `/api/runs/{run_id}/models` | Stored model checkpoints |
| GET | `/api/runs/{run_id}/findings` | Evidence-backed findings |
| POST | `/api/studies` | Queue an advanced analysis (`tournament`, `forecast`, `challenger`, `optimizer`, `analytics`, `reliability`, `validation`) |
| GET | `/api/studies/{parent}` | List related analyses |
| POST | `/api/simulation/replay` | Simulate and return a shift replay |
| POST | `/api/environments/profiles/import` | Validate custom arrival CSV |
| POST | `/api/runs/anomaly-benchmark` | Compare reward hacking detectors |
| GET | `/api/runs/{run_id}/export/{fmt}` | Download report |

## Available Scripts

Run Python commands from the repository root with the virtual environment active.

| Command | Purpose |
|---|---|
| `python run.py` | Start local FastAPI and dashboard |
| `python scripts/setup.py` | Check environment and required data |
| `python scripts/train.py --seed 318` | Run a reproducible CLI benchmark |
| `python scripts/reproduce_experiment.py` | Verify the bundled reference result exactly |
| `python scripts/evaluate.py` | Validate and summarize a saved report |
| `python scripts/prepare_data.py <path-to-zip>` | Rebuild UCI 498 historical arrival profiles |
| `python scripts/prepare_external_data.py <archive> --source bpi2013\|bpi2014 --output <json>` | Rebuild BPI 2013/2014 evaluation timing profiles |
| `python scripts/validate_detector.py train --checkpoint <json> --output <json>` | Train and freeze calibrated local detector artifacts |
| `python scripts/validate_detector.py evaluate --checkpoint <json> --output <json>` | Run inference-only independent validation on frozen checkpoints |
| `python -m tests.performance.benchmark_suite` | Run the complete measured ML benchmark |
| `npm --prefix frontend ci` | Install pinned frontend dependencies |
| `npm --prefix frontend run dev` | Start the Vite development server |
| `npm --prefix frontend run build` | Compile and build the dashboard |

## Testing and Reproducibility

The recorded local regression run passed **58 tests and 31 subtests**. Edge, Firefox and WebKit passed the browser workflow covering 14 pages at four viewport widths, seven advanced studies (including frozen detector training and independent validation), checkpoint replay, persisted results and nine downloads. [CI](.github/workflows/ci.yml) defines Ubuntu backend checks and a three-engine browser matrix.

Run these checks from the project root after installation. The benchmark writes a separate result under `runtime/` so you can compare it against the published [metrics](artifacts/metrics/benchmark_results.json). Compare metrics and configuration first, as elapsed times depend on hardware.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe scripts\setup.py
.\.venv\Scripts\python.exe -m pytest -v -W error
.\.venv\Scripts\python.exe scripts\reproduce_experiment.py
.\.venv\Scripts\python.exe scripts\evaluate.py
New-Item -ItemType Directory -Force runtime/results | Out-Null
.\.venv\Scripts\python.exe -m tests.performance.benchmark_suite --output runtime/results/benchmark_results.json
npm --prefix frontend run build
```

### Browser verification

On Windows, run these commands from the repository root. The npm prefix selects the frontend's Playwright dependency. Edge is the default Windows engine.

```powershell
npm --prefix frontend exec -- playwright-core install firefox webkit

.\.venv\Scripts\python.exe -m tests.browser_suite
$env:METRICTRAP_TEST_BROWSER = 'firefox'
.\.venv\Scripts\python.exe -m tests.browser_suite
$env:METRICTRAP_TEST_BROWSER = 'webkit'
.\.venv\Scripts\python.exe -m tests.browser_suite
Remove-Item Env:METRICTRAP_TEST_BROWSER
```

On Linux, install browsers with `npm --prefix frontend exec -- playwright-core install --with-deps chromium firefox webkit`. The browser suite starts an isolated server and temporary SQLite database.

---

## Troubleshooting

| Symptom | What to check |
|---|---|
| `ModuleNotFoundError: metrictrap` | Open the directory containing `pyproject.toml`. Use the same virtual environment for `python -m pip install -e .` and `python run.py`. |
| The dashboard is missing or still shows an old build | Run `npm --prefix frontend ci` and `npm --prefix frontend run build`. Restart the server and reload the page. |
| Port 8765 is busy | Check [service health](http://127.0.0.1:8765/api/health). To use a different port in PowerShell, set `$env:METRICTRAP_PORT = '8766'` before launch and update the API example's base URL. |
| A job is queued or stopped | Inspect **Experiment History** and `GET /api/runs/{run_id}/events`. A queued study can be waiting for an earlier job. Read the final error before resubmitting. |
| The CSV passed validation but results use historical timing | Select **Use for next experiment**, then verify `arrival_counts` in the new report. Existing reports retain their saved configuration. |
| Detection accuracy differs from 99.29% | Check the seed count, workload, observation count and selected threshold. The dashboard can display a single study while the published table pools ten seeds. |
| Supervised metrics are absent | Check for both positive and negative shifts in training and validation. Try a larger sample or a workload that allows both behaviors. |
| No reward candidate passes | Check the worst-case scenario and the binding service limits. Record the failed search before changing capacity, the search range or targets. |
| Browser tests cannot find an executable | Install the engines shown in [Browser verification](#browser-verification) and confirm the selected engine is installed. |

## Sample Reports

Download bundled exports from the saved reference experiment.

| Format | Artifacts |
|---|---|
| PDF | [Executive PDF](artifacts/reports/reference-pdf-executive.pdf) · [Technical PDF](artifacts/reports/reference-pdf-technical.pdf) |
| DOCX | [Executive Word](artifacts/reports/reference-docx-executive.docx) · [Technical Word](artifacts/reports/reference-docx-technical.docx) |
| Excel | [Multi-sheet workbook](artifacts/reports/reference-xlsx.xlsx) |
| HTML | [Executive HTML](artifacts/reports/reference-html-executive.html) · [Technical HTML](artifacts/reports/reference-html-technical.html) |
| CSV | [Policy results](artifacts/reports/reference-csv.csv) |
| JSON | [Reference artifact](artifacts/reports/reference-json.json) |

New reports are generated from the active validated experiment and its latest completed linked studies.

## Documentation

| Document | Coverage |
|---|---|
| [Architecture](docs/architecture.md) | System design, execution model and packaging |
| [API reference](docs/api_reference.md) | Endpoints and saved analyses |
| [Research methodology](docs/research_methodology.md) | Data splits, matched comparisons and validation |
| [Mathematical formulation](docs/mathematical_formulation.md) | Queue, RL, world models and optimization |
| [Model evaluation](docs/model_evaluation.md) | Measured results, limitations and compute budgets |
| [Independent validation](docs/independent_validation.md) | Frozen detector benchmarks, external timing, calibration, feature ablation and uncertainty |
| [User guide](docs/user_guide.md) | Setup, experiments and replay walkthrough |
| [Requirements traceability](docs/requirements_traceability.md) | Implementation and verification coverage |
| [Development history](docs/development/) | Project context and earlier design decisions |

## Roadmap

| Status | Capability |
|---|---|
| Tested | Configurable multi-agent simulation and seed reproduction |
| Tested | Q-learning, Double DQN, PPO and MAPPO tournament |
| Tested | Supervised detection, world models and counterfactuals |
| Tested | Adversarial search and Pareto incentive optimization |
| Tested | Dashboard, persistence, replay and report exports |
| Tested | Independent arrival sources, frozen-model inference, event-driven transfer and half-shift warning |
| Future research | Independently labelled field decision traces and additional operational domains |
| Future research | Prospective real-world operational validation |
| Future engineering | Shared deployment, authentication and concurrent-user validation |

## Research References

These sources describe the methods and research questions behind the project. MetricTrap's measurements come from its [benchmark artifact](artifacts/metrics/benchmark_results.json).

| Topic | Reading |
|---|---|
| Incentives and reward hacking | Amodei et al., [Concrete Problems in AI Safety](https://arxiv.org/abs/1606.06565) |
| Value learning | Watkins and Dayan, [Q-learning](https://link.springer.com/article/10.1007/BF00992698) · van Hasselt et al., [Deep Reinforcement Learning with Double Q-learning](https://arxiv.org/abs/1509.06461) |
| Policy optimization | Schulman et al., [Proximal Policy Optimization Algorithms](https://arxiv.org/abs/1707.06347) · Yu et al., [The Surprising Effectiveness of PPO in Cooperative, Multi-Agent Games](https://arxiv.org/abs/2103.01955) |
| Detection | Liu et al., [Isolation Forest](https://www.lamda.nju.edu.cn/publication/icdm08b.pdf) · Breiman, [Random Forests](https://link.springer.com/article/10.1023/A:1010933404324) · Geurts et al., [Extremely randomized trees](https://link.springer.com/article/10.1007/s10994-006-6226-1) |
| Sequence learning | Cho et al., [Learning Phrase Representations using RNN Encoder–Decoder for Statistical Machine Translation](https://arxiv.org/abs/1406.1078) |
| Forecast uncertainty | Angelopoulos and Bates, [A Gentle Introduction to Conformal Prediction and Distribution-Free Uncertainty Quantification](https://arxiv.org/abs/2107.07511) |
| Incident timing | Amaral, Fantinato and Peres, [UCI 498 Incident management log](https://doi.org/10.24432/C57S4H) · Steeman / Volvo IT, [BPI Challenge 2013](https://doi.org/10.4121/uuid:500573e6-accc-4b0c-9576-aa5468b10cee) · van Dongen / Rabobank ICT, [BPI Challenge 2014](https://doi.org/10.4121/uuid:3cfa2260-f5c5-44be-afe1-b70d35288d6d) |

## License

The MetricTrap AI source code is available under the [MIT License](LICENSE).

Development arrival timing is derived from Amaral, C., Fantinato, M., & Peres, S. (2018), *Incident management process enriched event log*, UCI Machine Learning Repository, DOI [10.24432/C57S4H](https://doi.org/10.24432/C57S4H) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). External evaluation timing profiles are derived from *BPI Challenge 2013, incidents* (Volvo IT, DOI [10.4121/uuid:500573e6-accc-4b0c-9576-aa5468b10cee](https://doi.org/10.4121/uuid:500573e6-accc-4b0c-9576-aa5468b10cee)) and *BPI Challenge 2014: Incident details* (Rabobank Group ICT, DOI [10.4121/uuid:3cfa2260-f5c5-44be-afe1-b70d35288d6d](https://doi.org/10.4121/uuid:3cfa2260-f5c5-44be-afe1-b70d35288d6d)).

---

<div align="center">

**MetricTrap AI**

Multi-agent simulation • Reinforcement learning • Reward hacking detection • Incentive stress testing

[Back to top](#metrictrap-ai) · [Get started](#installation) · [Model evaluation](docs/model_evaluation.md)

</div>
