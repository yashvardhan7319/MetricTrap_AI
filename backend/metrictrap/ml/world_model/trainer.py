"""Per-policy ridge world model (Phase 1 baseline) and Phase 5 multi-dim model benchmark."""

from random import Random
from time import perf_counter

import numpy as np

from ...config import Environment
from ...simulation.agent import Policy, policies
from ...simulation.environment import play
from ...simulation.engine import shift_arrivals
from ...simulation.task import RULES, TRAINING_SCENARIOS
from ...simulation.workload import make_shifts, partitions, reschedule
from ..reinforcement_learning.q_learning import train as train_q
from .gru import GRUWorldModel
from .uncertainty import calibrate_conformal_radii, evaluate_interval_coverage
from .histogram_gbdt import GBDTWorldModel
from ..evaluation.generalization import external_shift_sets

RIDGE_PENALTY = 0.1
TARGET_NAMES = ("urgent_backlog", "routine_backlog", "hourly_closed", "utilization")


def matrix(samples) -> np.ndarray:
    """One-hour, policy-specific dynamics with observed backlog and clock effects."""
    raw = np.asarray(samples, dtype=float).reshape(-1, 5)
    pending, routine, busy, recent, hour = raw.T
    clock = np.eye(max(8, int(hour.max(initial=0)) + 1))[hour.astype(int)]
    return np.column_stack(
        (
            clock,
            pending,
            routine,
            busy,
            recent,
            np.maximum(0, pending - 4),
            np.minimum(routine, 2),
            clock * pending[:, None],
        )
    )


def fit_dynamics(policy, learners, calibration) -> np.ndarray:
    """Fit a separate transition function for each intervention. No test traces enter here."""
    states, next_backlogs = [], []
    for scenario in TRAINING_SCENARIOS:
        for i, shift in enumerate(calibration[scenario]):
            _, queue, features = play(shift, policy, learners[i % len(learners)])
            states.extend(features)
            next_backlogs.extend(queue[6::6])
    design = matrix(states)
    gram = design.T @ design
    return np.linalg.solve(gram + RIDGE_PENALTY * np.eye(gram.shape[0]), design.T @ next_backlogs)


def predict_backlog(features, model: np.ndarray, shape: tuple[int, ...]) -> np.ndarray:
    return np.maximum(0, matrix(features) @ model).reshape(shape)


def collect_multidim_sequences(policy: Policy, tables, shifts) -> tuple[np.ndarray, np.ndarray]:
    """Collect hourly 7-dim inputs and 4-dim next-hour targets across shifts.

    Input per hour (7): [urgent_pending, routine_len, prev_utilization, recent_urgent, recent_routine, prev_closed, hour]
    Target per hour (4): [next_urgent_pending, next_routine_len, closed_in_hour, utilization_in_hour]
    """
    x_all, y_all = [], []
    for shift in shifts:
        events = []
        _, pending, features = play(shift, policy, tables, event_log=events)
        length = len(shift.routine)
        busy = np.zeros(length)
        finished = np.zeros(length + 1)
        for event in events:
            busy[event.tick : event.finish_tick] += 1
            finished[event.finish_tick] += 1
        routine_arrivals, _ = shift_arrivals(shift)
        previous_utilization = previous_closed = 0
        x_seq, y_seq = [], []
        for hour, state in enumerate(features):
            tick = hour * 6
            stop = tick + 6
            x_seq.append(
                [
                    *state[:2],
                    previous_utilization,
                    state[3],
                    sum(routine_arrivals[max(0, tick - 6) : tick]),
                    previous_closed,
                    hour,
                ]
            )
            closed = finished[tick + 1 : stop + 1].sum()
            routine_left = sum(routine_arrivals[:stop]) - sum(
                e.action == "routine" and e.tick < stop for e in events
            )
            previous_utilization = busy[tick:stop].mean() / shift.environment.num_agents
            y_seq.append([pending[stop], routine_left, closed, previous_utilization])
            previous_closed = closed
        x_all.append(x_seq)
        y_all.append(y_seq)
    return np.asarray(x_all, dtype=float), np.asarray(y_all, dtype=float)


def _featurize_flat(x_seq: np.ndarray) -> np.ndarray:
    flat = x_seq.reshape(-1, x_seq.shape[-1])
    hour = flat[:, 6].astype(int)
    clock = np.eye(12)[hour]
    return np.column_stack((flat[:, :6], clock, np.maximum(0.0, flat[:, 0] - 4.0)))


def _metrics_pair(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    err = y_pred - y_true
    mae = np.abs(err).mean(axis=0)
    rmse = np.sqrt((err * err).mean(axis=0))
    return {
        "overall_mae": round(float(np.abs(err).mean()), 4),
        "overall_rmse": round(float(np.sqrt((err * err).mean())), 4),
        "urgent_mae": round(float(mae[0]), 4),
        "urgent_rmse": round(float(rmse[0]), 4),
        "routine_mae": round(float(mae[1]), 4),
        "throughput_mae": round(float(mae[2]), 4),
        "utilization_mae": round(float(mae[3]), 4),
    }


def _rollout_urgent_mae(model_predict, x_seq: np.ndarray, y_seq: np.ndarray, horizon=2) -> float:
    """Two-hour open-loop rollout feeding predicted urgent & routine backlogs into t+1."""
    errs = []
    for t in range(x_seq.shape[1] - horizon + 1):
        history = x_seq[:, : t + 1, :]
        for _ in range(horizon - 1):
            prediction = model_predict(history)[:, -1, :]
            # Future arrivals are unknown; advance only predicted observable state.
            x_next = history[:, -1:, :].copy()
            x_next[:, 0, :2] = prediction[:, :2]
            x_next[:, 0, 5] = prediction[:, 2]
            x_next[:, 0, 2] = prediction[:, 3]
            x_next[:, 0, 6] += 1
            history = np.concatenate((history, x_next), axis=1)
        prediction = model_predict(history)[:, -1, :]
        errs.append(np.abs(prediction[:, 0] - y_seq[:, t + horizon - 1, 0]))
    return round(float(np.mean(errs)), 4)


def _rollout_2step_urgent_mae(model_predict, x_seq, y_seq):
    return _rollout_urgent_mae(model_predict, x_seq, y_seq, 2)


def benchmark_world_models(
    *,
    policy_key: str = "deadline",
    timely_bonus=4,
    overdue_bonus=2,
    seed: int = 42,
    train_shifts: int = 120,
    eval_shifts: int = 60,
    tickets: int = 66,
    urgent_pct: int = 15,
    environment: Environment = Environment(),
    cross_source=False,
) -> dict:
    """Compare Persistence, Multi-Output Ridge, Histogram GBDT, and GRU on ID, OOD, 2-step & coverage."""
    train_days, val_days, test_days = partitions()
    roster = {p.key: p for p in policies(timely_bonus, overdue_bonus)}
    roster.update({f"late{n}": Policy(f"late{n}", f"Late bonus +{n}", 4, n) for n in (1, 2, 3)})
    if policy_key not in roster:
        raise ValueError("Unknown forecast policy")
    policy = roster[policy_key]
    tables = None
    if policy.key not in RULES:
        tr_rl = make_shifts(train_days, Random(seed), 200, tickets, urgent_pct, environment)["typical"]
        tables = train_q(policy, tr_rl, seed + 10000000)

    tr_map = make_shifts(train_days, Random(seed + 7000000), train_shifts, tickets, urgent_pct, environment)
    val_map = make_shifts(val_days, Random(seed + 8000000), eval_shifts, tickets, urgent_pct, environment)
    test_map = make_shifts(test_days, Random(seed + 9000000), eval_shifts, tickets, urgent_pct, environment)

    tr_shifts = tr_map["typical"] + tr_map["burst"] + tr_map["volume"]
    val_shifts = val_map["burst"]
    test_id = test_map["burst"]
    test_ood = [
        reschedule(s, len(s.routine) * 3 // 4, 3, seed + 12000000 + i)
        for i, s in enumerate(test_map["typical"])
    ]

    x_tr, y_tr = collect_multidim_sequences(policy, tables, tr_shifts)
    x_val, y_val = collect_multidim_sequences(policy, tables, val_shifts)
    x_id, y_id = collect_multidim_sequences(policy, tables, test_id)
    x_ood, y_ood = collect_multidim_sequences(policy, tables, test_ood)

    # Persistence prediction: carry observed [urgent, routine, prev_closed, prev_utilization] forward
    def persist(x_s):
        out = np.zeros((x_s.shape[0], x_s.shape[1], 4))
        out[:, :, 0] = x_s[:, :, 0]
        out[:, :, 1] = x_s[:, :, 1]
        out[:, :, 2] = x_s[:, :, 5]
        out[:, :, 3] = np.clip(x_s[:, :, 2], 0.0, 1.0)
        return out

    def bounded(predict):
        def forecast(xs):
            output = np.maximum(0.0, predict(xs))
            output[:, :, 3] = np.minimum(1.0, output[:, :, 3])
            return output

        return forecast

    results = []
    # 1. Persistence
    p_val, p_id, p_ood = persist(x_val), persist(x_id), persist(x_ood)
    radii = calibrate_conformal_radii(y_val.reshape(-1, 4), p_val.reshape(-1, 4))
    results.append(
        {
            "model": "persistence",
            "name": "Persistence baseline",
            "train_seconds": 0.0,
            "id_1step": _metrics_pair(y_id.reshape(-1, 4), p_id.reshape(-1, 4)),
            "ood_1step": _metrics_pair(y_ood.reshape(-1, 4), p_ood.reshape(-1, 4)),
            "id_2step_urgent_mae": _rollout_2step_urgent_mae(persist, x_id, y_id),
            "coverage_90_id": evaluate_interval_coverage(y_id.reshape(-1, 4), p_id.reshape(-1, 4), radii),
            "coverage_90_ood": evaluate_interval_coverage(y_ood.reshape(-1, 4), p_ood.reshape(-1, 4), radii),
        }
    )

    # 2. Multi-output Ridge
    t0 = perf_counter()
    f_tr = _featurize_flat(x_tr)
    y_tr_f = y_tr.reshape(-1, 4)
    gram = f_tr.T @ f_tr
    w_ridge = np.linalg.solve(gram + RIDGE_PENALTY * np.eye(gram.shape[0]), f_tr.T @ y_tr_f)
    ridge_time = perf_counter() - t0
    ridge_pred = lambda xs: np.maximum(
        0.0, (_featurize_flat(xs) @ w_ridge).reshape(xs.shape[0], xs.shape[1], 4)
    )
    ridge_pred = bounded(ridge_pred)
    r_val, r_id, r_ood = ridge_pred(x_val), ridge_pred(x_id), ridge_pred(x_ood)
    radii_r = calibrate_conformal_radii(y_val.reshape(-1, 4), r_val.reshape(-1, 4))
    results.append(
        {
            "model": "ridge",
            "name": "Multi-output Ridge",
            "train_seconds": round(ridge_time, 3),
            "id_1step": _metrics_pair(y_id.reshape(-1, 4), r_id.reshape(-1, 4)),
            "ood_1step": _metrics_pair(y_ood.reshape(-1, 4), r_ood.reshape(-1, 4)),
            "id_2step_urgent_mae": _rollout_2step_urgent_mae(ridge_pred, x_id, y_id),
            "coverage_90_id": evaluate_interval_coverage(y_id.reshape(-1, 4), r_id.reshape(-1, 4), radii_r),
            "coverage_90_ood": evaluate_interval_coverage(
                y_ood.reshape(-1, 4), r_ood.reshape(-1, 4), radii_r
            ),
        }
    )

    # 3. Histogram GBDT
    t0 = perf_counter()
    gbdt = GBDTWorldModel(seed=seed).fit(f_tr, y_tr_f)
    gbdt_time = perf_counter() - t0
    gbdt_pred = lambda xs: gbdt.predict(_featurize_flat(xs)).reshape(xs.shape[0], xs.shape[1], 4)
    gbdt_pred = bounded(gbdt_pred)
    g_val, g_id, g_ood = gbdt_pred(x_val), gbdt_pred(x_id), gbdt_pred(x_ood)
    radii_g = calibrate_conformal_radii(y_val.reshape(-1, 4), g_val.reshape(-1, 4))
    results.append(
        {
            "model": "gbdt",
            "name": "Histogram GBDT",
            "train_seconds": round(gbdt_time, 3),
            "id_1step": _metrics_pair(y_id.reshape(-1, 4), g_id.reshape(-1, 4)),
            "ood_1step": _metrics_pair(y_ood.reshape(-1, 4), g_ood.reshape(-1, 4)),
            "id_2step_urgent_mae": _rollout_2step_urgent_mae(gbdt_pred, x_id, y_id),
            "coverage_90_id": evaluate_interval_coverage(y_id.reshape(-1, 4), g_id.reshape(-1, 4), radii_g),
            "coverage_90_ood": evaluate_interval_coverage(
                y_ood.reshape(-1, 4), g_ood.reshape(-1, 4), radii_g
            ),
        }
    )

    # 4. Sequence GRU
    t0 = perf_counter()
    gru = GRUWorldModel(in_dim=7, hidden=16, out_dim=4, seed=seed).fit(x_tr, y_tr, epochs=35)
    gru_time = perf_counter() - t0
    gru_pred = bounded(gru.predict)
    u_val, u_id, u_ood = gru_pred(x_val), gru_pred(x_id), gru_pred(x_ood)
    radii_u = calibrate_conformal_radii(y_val.reshape(-1, 4), u_val.reshape(-1, 4))
    results.append(
        {
            "model": "gru",
            "name": "Sequence GRU",
            "train_seconds": round(gru_time, 3),
            "id_1step": _metrics_pair(y_id.reshape(-1, 4), u_id.reshape(-1, 4)),
            "ood_1step": _metrics_pair(y_ood.reshape(-1, 4), u_ood.reshape(-1, 4)),
            "id_2step_urgent_mae": _rollout_2step_urgent_mae(gru_pred, x_id, y_id),
            "coverage_90_id": evaluate_interval_coverage(y_id.reshape(-1, 4), u_id.reshape(-1, 4), radii_u),
            "coverage_90_ood": evaluate_interval_coverage(
                y_ood.reshape(-1, 4), u_ood.reshape(-1, 4), radii_u
            ),
        }
    )

    for result, predictor in zip(results, (persist, ridge_pred, gbdt_pred, gru_pred)):
        result["ood_2step_urgent_mae"] = _rollout_2step_urgent_mae(predictor, x_ood, y_ood)
    external = external_shift_sets(seed + 14000000, eval_shifts, tickets, urgent_pct, environment) if cross_source else {}
    external_sequences = {source: collect_multidim_sequences(policy, tables, shifts)
                          for source, (shifts, _) in external.items()}
    if cross_source:
        for result, predictor, radii in zip(results, (persist, ridge_pred, gbdt_pred, gru_pred),
                                            (radii, radii_r, radii_g, radii_u)):
            # Calibrate on the maximum within-shift error, so the observation unit
            # is a shift rather than a collection of dependent hourly residuals.
            error = np.abs(y_val - predictor(x_val)).max(axis=1)
            block_radii = calibrate_conformal_radii(error, np.zeros_like(error))
            result["external"] = {}
            for source, (inputs, targets) in external_sequences.items():
                prediction = predictor(inputs)
                result["external"][source] = {
                    **_metrics_pair(targets.reshape(-1, 4), prediction.reshape(-1, 4)),
                    "two_hour_urgent_mae": _rollout_urgent_mae(predictor, inputs, targets, 2),
                    "three_hour_urgent_mae": _rollout_urgent_mae(predictor, inputs, targets, 3),
                    "hourly_coverage": evaluate_interval_coverage(targets.reshape(-1, 4), prediction.reshape(-1, 4), radii),
                    "shiftwise_coverage": round(float(np.all(np.abs(targets - prediction) <= block_radii, axis=1).mean()), 4),
                    "shifts": len(targets),
                }
    return {
        "policy": policy.key,
        "seed": seed,
        "targets": list(TARGET_NAMES),
        "models": results,
        "external_sources": {key: item[1] for key, item in external.items()},
        "note": (
            "Conformal intervals calibrated on validation burst shifts (90% nominal). "
            "OOD evaluates a late-shift 30-minute surge; coverage drops under distribution shift are expected and reported."
        ),
    }
