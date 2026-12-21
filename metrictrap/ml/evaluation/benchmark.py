"""Train on early days, optimize on validation days, report on untouched day profiles."""
from dataclasses import asdict, dataclass
from random import Random

import numpy as np

from ...config import Environment
from ...simulation.agent import Policy, policies
from ...simulation.environment import play
from ...simulation.task import RULES, SCENARIOS
from ...simulation.workload import make_shifts, partitions, profiles
from ..challenger.search import find_rush
from ..challenger.stress_testing import apply_challenge
from ..optimization.objectives import measure_repair
from ..optimization.reward_optimizer import select_late_bonus
from ..reinforcement_learning.q_learning import train
from ..world_model.baseline import persistence_mae
from ..world_model.trainer import fit_dynamics, predict_backlog
from .metrics import summarize
from .statistics import paired_closure_effect


@dataclass(frozen=True)
class Settings:
    timely: int = 4
    overdue: int = 2
    tickets: int = 66
    urgent_pct: int = 15
    seed: int = 42
    training: int = 2000
    runs: int = 3
    evaluation: int = 240

    def __post_init__(self):
        limits = dict(
            timely=(0, 8),
            overdue=(0, 8),
            tickets=(35, 100),
            urgent_pct=(5, 35),
            seed=(1, 999999),
            training=(100, 5000),
            runs=(1, 5),
            evaluation=(50, 1000),
        )
        for key, (low, high) in limits.items():
            value = getattr(self, key)
            if type(value) is not int or not low <= value <= high:
                raise ValueError(f"{key} must be an integer between {low} and {high}")


def evaluate(policy, learners, shifts, model, reference):
    results = [play(shift, policy, learner) for learner in learners for shift in shifts]
    totals, queues, features = zip(*results)
    by_seed = np.asarray(totals).reshape(len(learners), len(shifts), 5)
    means = by_seed.mean(axis=0)
    queues_arr = np.asarray(queues)
    actual = queues_arr[:, 6::6]
    forecast = predict_backlog(features, model, actual.shape)
    stats = summarize(means)
    stats.update(
        curve=queues_arr.mean(axis=0).round(3).tolist(),
        predicted=forecast.mean(axis=0).round(3).tolist(),
        mae=round(float(np.abs(forecast - actual).mean()), 3),
        naive=round(persistence_mae(queues_arr, actual), 3),
        seedResults=[summarize(group) for group in by_seed],
    )
    if reference is None:
        reference = means
    stats["paired"] = paired_closure_effect(means, reference)
    return stats, means


def seed_manifest(config) -> dict:
    seed = config.seed
    return dict(
        training_workloads=[seed + k * 1000003 for k in range(config.runs)],
        learners=[seed + 10000000 + k for k in range(config.runs)],
        calibration=seed + 7000000,
        validation=seed + 8000000,
        test=seed + 9000000,
        validation_window_base=seed + 11000000,
        test_window_base=seed + 12000000,
    )


def experiment(config=Settings(), *, environment=Environment(), progress=None, checkpoints=None):
    seeds = seed_manifest(config)

    def stage(label):
        if progress is not None:
            progress(label)

    stage("Generating matched workloads")
    training, validation, testing = partitions()

    def generate(pool, seed, count):
        return make_shifts(pool, Random(seed), count, config.tickets, config.urgent_pct, environment)

    batches = [
        generate(training, seed, config.training)["typical"]
        for seed in seeds["training_workloads"]
    ]
    calibration = generate(training, seeds["calibration"], 120)
    validation_days = generate(validation, seeds["validation"], 90)
    test = generate(testing, seeds["test"], config.evaluation)
    contenders = policies(config.timely, config.overdue)
    additional = [Policy(f"late{n}", f"Late bonus +{n}", 4, n) for n in (1, 2, 3)]
    search = [contenders[1], *additional, contenders[2]]
    fitted = {}

    def learn_pair(p):
        if p.key in RULES:
            return [None]
        key = (p.timely, p.overdue)
        if key not in fitted:
            fitted[key] = []
            for k, shifts in enumerate(batches):
                stage(f"Training bonuses {key}, seed {k + 1}/{config.runs}")
                fitted[key].append(train(p, shifts, seeds["learners"][k]))
        return fitted[key]

    deadline_agents = learn_pair(search[0])
    stage("Searching validation surge windows")
    rounds = find_rush(
        search[0], deadline_agents, validation_days["typical"], seeds["validation_window_base"]
    )
    chosen = rounds[-1][0]
    validation_days["challenge"] = apply_challenge(
        validation_days["typical"], chosen, seeds["validation_window_base"]
    )
    test["challenge"] = apply_challenge(test["typical"], chosen, seeds["test_window_base"])

    trials = []
    for p in search:
        learners = learn_pair(p)
        stage(f"Validating late bonus +{p.overdue}")
        trials.append(measure_repair(p, learners, validation_days))
    selected = select_late_bonus(trials)

    references = {}
    rows = []
    for policy in contenders + additional:
        learners = learn_pair(policy)
        stage(f"Calibrating and evaluating {policy.name}")
        world = fit_dynamics(policy, learners, calibration)
        if checkpoints is not None:
            checkpoints[policy.key] = dict(q_tables=learners, ridge=world.tolist())
        scenarios = {}
        for name in SCENARIOS:
            stage(f"Evaluating {policy.name}: {name}")
            stats, totals = evaluate(policy, learners, test[name], world, references.get(name))
            references.setdefault(name, totals)
            scenarios[name] = stats
        rows.append({**asdict(policy), "scenarios": scenarios})

    profile_data = profiles()
    return dict(
        settings=asdict(config),
        policies=rows,
        validation=trials,
        selected=selected,
        rounds=rounds,
        dataset=dict(
            eligible=len(profile_data["days"]),
            split=list(map(len, partitions())),
            events=profile_data["events"],
            incidents=profile_data["incidents"],
            priority=profile_data["priority_counts"],
        ),
        version=2,
    )
