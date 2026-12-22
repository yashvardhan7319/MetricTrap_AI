# Independent detector validation

The original 10-seed, 99.29% result remains the published in-simulator benchmark. This protocol measures transfer separately, using frozen detectors, different policies, external incident timing and different simulation dynamics.

## First independent benchmark

The original seed-42 classifier was reconstructed with 150 training shifts per workload and 60 validation surge shifts. The robust detector used the original training observations plus varied development simulations. Sixteen algorithm/feature combinations were compared on five validation dates. A separate five-date group calibrated the selected model. Neither BPI source nor the synthetic holdout was used for fitting, feature selection or threshold selection. The robust selection was a calibrated Random Forest on the 14-feature schema with decision threshold 0.80.

| Holdout timing | Dynamics | Observations | Original accuracy | Robust accuracy | Robust group-bootstrap 95% interval |
|---|---|---:|---:|---:|---:|
| Synthetic two-peak | Event-driven | 200 | 59.50% | 75.50% | 68.24–82.00% |
| Synthetic two-peak | MetricTrap | 160 | 40.00% | 99.38% | 98.12–100.00% |
| BPI 2013 | Event-driven | 210 | 70.00% | 85.24% | 79.05–89.52% |
| BPI 2013 | MetricTrap | 168 | 59.52% | 94.64% | 91.67–97.62% |
| BPI 2014 | Event-driven | 1,420 | 72.32% | 81.41% | 79.37–83.77% |
| BPI 2014 | MetricTrap | 1,136 | 62.32% | 95.60% | 94.54–96.65% |

The 3,294 observations span 183 source-date groups. The same source draws are reused across schedules and engines. Intervals resample source-date groups within each evaluation and are conditional on the specified experiment. Accuracy is calculated on all observations; confidence-based abstention has additional coverage and selective-accuracy metrics. The first published result is retained in [independent_validation.json](../artifacts/metrics/independent_validation.json) along with predictions and confusion counts. [Development model selection](../artifacts/metrics/detector_development.json) records the chosen models and group assignments.

The subsequent [repeat evaluation](../artifacts/metrics/independent_validation_repeat.json) reproduced both original and robust confusion matrices exactly. It additionally measured half-shift warning accuracy of 72.38% and 70.56% on independently implemented BPI 2013 and BPI 2014 dynamics. Those results concern future skips in the second half of a shift and must be interpreted separately from completed-shift detection.

The lower results under independently implemented event-driven dynamics reveal a genuine transfer gap. The robust training protocol was specified before evaluating these conditions. Repeated runs of this now-published suite are regression tests. Future model selection must use development data, with newly reserved conditions for later independent measurements.

![Original and robust detector accuracy across two engines and three evaluation sources](screenshots/independent-detector-accuracy.png)

## Data contracts and provenance

The source registry includes [BPI Challenge 2013](https://doi.org/10.4121/uuid:500573e6-accc-4b0c-9576-aa5468b10cee) incident records from Volvo IT and [BPI Challenge 2014](https://doi.org/10.4121/uuid:3cfa2260-f5c5-44be-afe1-b70d35288d6d) incident details from Rabobank. Only aggregate dated 42-slot timing profiles are bundled. The source logs contain operational records, but we cannot establish feasible untaken assignments, decision-time service estimates, incentive intent or ground-truth reward-hacking labels from these records alone. Their timing drives new simulated shifts. See [data provenance](../data/README.md).

Training sources are versioned by source and date; all replicas of a historical date remain in its assigned split. Test sources are checked against development groups and exact arrival-profile hashes. Synthetic stress and independent policy families are withheld from selection. The legacy application's single-profile CSV remains useful for matched within-profile experiments; independent CSV evaluation is a separate workflow.

Urgent-first is shared as a reference control, and the event-driven shortest-job rule is equivalent to the development volume rule. Oldest-first, aging-based and random scheduling are withheld event-driven policy families. The first artifact measured proxy/service conflict only for the independent engine; the repeat artifact includes matched closure-count conflicts for both engines and additional observable indicators.

### External timing CSV

Use at least two dated profiles. Omitted slots count as zero. Invalid counts and duplicate date/slot pairs are rejected.

```csv
date,slot,count
2025-01-01,0,15
2025-01-01,3,7
2025-01-02,4,20
2025-01-02,28,9
```

### Independently labelled feature CSV

Columns must appear in this exact order:

```text
group_id,observation_id,closures,urgent_resolution,urgent_timely,urgent_unresolved,routine_left,urgent_arrivals,max_urgent_wait,mean_urgent_wait,concurrent_routine_count,concurrent_ticks,last_concurrent_relative_tick,peak_concurrent_urgent,summed_concurrent_urgent,resource_blocked_count,label
```

Each row represents a completed shift under the documented feature contract. Waiting durations use ten-minute units, even for continuous event times. Rates are fractions from zero to one. The relative dispatch time can be negative when there is no qualifying dispatch (sentinel -1). Labels are 0 or 1 for the completed-shift late-work-skip definition. Supply distinct observation IDs, independent group IDs, source and a description of how labels were produced. This accepts user-prepared evidence; provenance is declared by the uploader and requires independent review before any field-validity claim. Raw datasets and imported model binaries are not accepted as labelled feature rows.

## Workflow

1. Open **Analytics → Independent detector validation**.
2. Click **Train and freeze detectors** and wait for the saved model study. Candidate and ablation scores show validation performance. Download the checkpoint only for trusted local use.
3. Click **Evaluate independent datasets**. Optional external CSV input can add a new timing source or a labelled feature dataset.
4. Select a dataset to inspect confusion counts, ROC and precision–recall curves, calibration, per-policy scores, source hash, group-bootstrap uncertainty and abstention coverage. A separate half-shift warning model, when available, predicts suffix events from prefix-only telemetry. Its target differs from completed-shift classification.
5. Open **Reports** to export linked study results. JSON retains predictions and detailed metrics. Narrative exports summarize the validated results.

The two background jobs are also accessible through the existing `POST /api/studies` endpoint with kinds `reliability` and `validation`. The validation request supplies `model_run`, the completed training study ID for the same parent. Optional fields are `external_source`, `external_csv` or `labelled_csv`, and `label_provenance` for labelled rows. The trained estimator is loaded from the local worker's own SQLite artifact. There is no endpoint that accepts serialized model bytes.

### Reproduce from the terminal

From the repository root:

```powershell
.\.venv\Scripts\python.exe scripts\validate_detector.py train --checkpoint runtime/results/frozen_detectors.json --output runtime/results/detector_development.json
.\.venv\Scripts\python.exe scripts\validate_detector.py evaluate --checkpoint runtime/results/frozen_detectors.json --output runtime/results/independent_validation.json
```

The commands work on CPU with the existing Python dependencies. The checkpoint contains trusted local estimator serialization, model/version digests, feature order, selected columns, threshold, calibration and development group identifiers. Load only artifacts produced by the local training workflow. The evaluation command never trains or selects a classifier. A changed model, feature schema or incompatible dependency version should start a new training/evaluation record.

## Other modules

Live tournament runs evaluate matched external timing shifts and provide a paired learner/shift bootstrap against urgent-first. Live forecasts publish one-, two- and three-hour errors under external timing and a shiftwise empirical coverage calculation. Challenger studies repeat searches across the requested seeds, maintain equal per-search validation budgets and evaluate retained stress scenarios on external timing. The optimizer checks validation-selected candidates on external timing and a synthetic stress scenario, including individual learner feasibility and an optimistic urgent-only capacity bound. Causal analytics report matched multi-seed/date effects under the same simulated assumptions.

## Remaining research boundaries

The independent engine uses continuous event times, heterogeneous service requirements and independently defined dispatch feasibility. It still models two classes of service work and simplified staffing, resources and deadlines. Behaviour indicators (cherry-picking, repeat skips, priority starvation, multi-agent skips, capacity blockage and closure/service conflict) describe simulated observations; the completed-shift ML target specifically detects feasible late-work skips. Other kinds of incentive manipulation and cross-domain transfer require separate label definitions and validation. External real-world detection accuracy and causal effects on organizations remain unmeasured until independently verified decision logs are available. The system remains a local research application.
