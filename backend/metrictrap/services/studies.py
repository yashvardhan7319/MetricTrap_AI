"""Independent analyses associated with one immutable experiment."""

import json
from random import Random
from time import perf_counter

from ..config import Submission, Study, reference_report_path
from ..ml.causal.effect_estimation import estimate_heterogeneous_effects
from ..ml.causal.counterfactuals import compare_seed_pairs
from ..ml.evaluation.generalization import external_shift_sets
from ..ml.challenger.search import compare_challenger_methods
from ..ml.detection.anomaly_detection import evaluate_anomaly_detectors
from ..ml.detection.behaviour_analysis import extract_behavioral_rates
from ..ml.evaluation.reliability import evaluate_independent, train_reliable_detectors
from ..ml.optimization.reward_optimizer import multi_objective_optimize
from ..ml.reinforcement_learning.q_learning import train
from ..ml.reinforcement_learning.trainer import run_rl_tournament
from ..ml.world_model.trainer import benchmark_world_models
from ..reporting.validation import manifest, validate
from ..simulation.agent import policies
from ..simulation.workload import partitions, make_shifts


def source_report(store, parent):
    if parent == "reference":
        return json.loads(reference_report_path().read_text(encoding="utf-8"))
    report = store.artifact(parent, "report")
    if "settings" not in report:
        raise ValueError("Select a completed experiment")
    return report


def execute_study(store, run_id, study: Study, progress):
    start = perf_counter()
    report = source_report(store, study.parent)
    config = Submission.model_validate(
        report.get("manifest", {}).get("configuration")
        or {"name": "Reference", "settings": report["settings"]}
    )
    env, settings = config.environment, config.settings
    validate(report, settings, env)
    metadata = manifest(run_id, config, 0)
    original = report.get("manifest", {}).get("profile_sha256")
    if not env.arrival_counts and original and original != metadata["profile_sha256"]:
        raise ValueError("Arrival data changed. Run a new experiment before this analysis.")
    common = dict(
        seed=settings.seed,
        tickets=settings.tickets,
        urgent_pct=settings.urgent_pct,
        environment=env,
        eval_shifts=study.eval_shifts,
    )
    bonuses = dict(timely_bonus=settings.timely, overdue_bonus=settings.overdue)
    models = {}
    progress(f"Running {study.kind} on matched shifts")
    if study.kind == "reliability":
        result, models = train_reliable_detectors(
            seed=settings.seed, train_shifts=study.training_shifts, eval_shifts=study.eval_shifts,
            progress=progress,
        )
    elif study.kind == "validation":
        previous = store.get(study.model_run)
        if (previous["status"] != "completed" or previous["configuration"].get("kind") != "reliability"
                or previous["configuration"].get("parent") != study.parent):
            raise ValueError("Select a completed detector training study for this experiment")
        stored = store.artifact(study.model_run, "models")
        result = evaluate_independent(
            stored, external_csv=study.external_csv, external_source=study.external_source,
            labelled_csv=study.labelled_csv, label_provenance=study.label_provenance,
            progress=progress,
        )
        prior = store.rows("SELECT count(*) AS count FROM runs WHERE status='completed' "
                           "AND json_extract(configuration, '$.kind')='validation'")
        result["previous_local_validation_runs"] = prior[0]["count"]
        result["model_run"] = study.model_run
    elif study.kind == "tournament":
        result = run_rl_tournament(
            **common,
            **bonuses,
            training_shifts=study.training_shifts,
            runs=study.runs,
            algorithms=study.algorithms,
            checkpoints=models,
            progress=progress,
            cross_source=True,
        )
    elif study.kind == "forecast":
        result = benchmark_world_models(
            **common, **bonuses, policy_key=study.policy_key, train_shifts=study.training_shifts,
            cross_source=True,
        )
    elif study.kind == "challenger":
        result = compare_challenger_methods(**common, budget_evaluations=study.budget_evaluations,
                                            search_runs=study.runs, cross_source=True)
    elif study.kind == "optimizer":
        result = multi_objective_optimize(
            **common,
            training_shifts=study.training_shifts,
            runs=study.runs,
            challenge_window=report["rounds"][-1][0],
            min_urgent_resolved_pct=study.min_urgent_resolved_pct,
            min_timely_pct=study.min_timely_pct,
            max_routine_backlog=study.max_routine_backlog,
            extra_pairs=[*study.extra_pairs, [settings.timely, settings.overdue]],
            cross_source=True,
        )
    else:
        anomaly = evaluate_anomaly_detectors(**common, train_shifts=study.training_shifts, checkpoints=models)
        progress("Comparing matched interventions and decision logs")
        training, _, testing = partitions()
        shifts = make_shifts(
            testing,
            Random(settings.seed + 9000000),
            study.eval_shifts,
            settings.tickets,
            settings.urgent_pct,
            env,
        )["burst"]
        roster = policies(settings.timely, settings.overdue)
        first, second = roster[1], roster[3]
        if study.parent == "reference":
            batches = [make_shifts(training, Random(settings.seed + k * 1000003),
                                   settings.training, settings.tickets, settings.urgent_pct, env)["typical"]
                       for k in range(settings.runs)]
            learners_a, learners_b = [
                [train(p, batch, settings.seed + 10000000 + k) for k, batch in enumerate(batches)]
                for p in (first, second)
            ]
        else:
            saved = store.artifact(study.parent, "models")
            learners_a, learners_b = [saved[p.key]["q_tables"] for p in (first, second)]
        a, b = learners_a[0], learners_b[0]
        external = external_shift_sets(settings.seed + 14000000, study.eval_shifts,
                                       settings.tickets, settings.urgent_pct, env)
        cross_source_effects = {
            source: compare_seed_pairs(first, learners_a, second, learners_b, batch, settings.seed)
            for source, (batch, _) in external.items()
        }
        result = dict(
            anomaly=anomaly,
            effects=estimate_heterogeneous_effects(first, a, second, b, shifts),
            behavior={
                p.key: extract_behavioral_rates(p, model, shifts) for p, model in ((first, a), (second, b))
            },
            multi_seed_effects=compare_seed_pairs(first, learners_a, second, learners_b, shifts, settings.seed),
            external_effects=cross_source_effects,
        )
    metadata["runtime_seconds"] = perf_counter() - start
    metadata["study"] = study.model_dump()
    for key in ("external_csv", "labelled_csv"):
        if metadata["study"].get(key):
            metadata["study"][key] = None
    metadata["parent_seeds"] = metadata.pop("seeds")
    metadata["parent_algorithm"] = metadata.pop("algorithm")
    if study.kind in ("reliability", "validation"):
        # The protocol depends on its registered development/evaluation data, rather
        # than the parent experiment's custom workload settings.
        metadata["seeds"] = {"model_seed": settings.seed} if study.kind == "reliability" else {
            "evaluation": result["evaluation_seed"]
        }
        metadata["protocol"] = "detector-development-v1" if study.kind == "reliability" else "frozen-validation-v1"
        return {"result": result, "manifest": metadata}, models
    base = settings.seed
    runs = study.runs if study.kind in ("optimizer", "tournament") else 1
    seeds = dict(
        test=base + 9000000,
        training_workloads=[base + k * 1000003 for k in range(runs)],
        learners=[base + 10000000 + k for k in range(runs)],
    )
    if study.kind == "tournament":
        seeds["stress"] = base + 13000000
    else:
        seeds["validation"] = base + 8000000
    if study.kind == "analytics":
        seeds.update(detector=base, detector_policies=[base + 1001, base + 1002, base + 1003])
    if study.kind in ("challenger", "optimizer", "forecast"):
        seeds["test_window_base"] = base + 12000000
    if study.kind in ("challenger", "optimizer"):
        seeds["validation_window_base"] = base + 11000000
    if study.kind == "challenger":
        seeds["search"] = base + 3001
    if study.kind == "forecast":
        seeds.update(forecast_models=base, forecast_workloads=base + 7000000)
        if study.policy_key in ("priority", "fifo"):
            seeds.update(learners=[], training_workloads=[])
    metadata["seeds"] = seeds
    metadata["policy_training_shifts"] = (
        0
        if not seeds["learners"]
        else 200
        if study.kind in ("challenger", "forecast")
        else settings.training
        if study.kind == "analytics"
        else study.training_shifts
    )
    return {"result": result, "manifest": metadata}, models
