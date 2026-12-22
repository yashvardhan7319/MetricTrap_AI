"""Validate the research output and generate reproducibility manifests."""

import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import platform

from ..config import default_profiles_path
from ..ml.evaluation.benchmark import seed_manifest
from ..simulation.task import RULES, SCENARIOS
from ..simulation.workload import partitions, profiles


def validate(report: dict, config, environment=None) -> None:
    env = report.get("manifest", {}).get("configuration", {}).get("environment", {})
    slots = (environment.shift_minutes if environment else env.get("shift_minutes", 480)) // 10
    # Strict JSON encoding also rejects non-finite numbers throughout nested arrays.
    json.dumps(report, allow_nan=False)
    keys = ["volume", "deadline", "always", "custom", "priority", "fifo", "late1", "late2", "late3"]
    if report["settings"] != config.model_dump() or [p["key"] for p in report["policies"]] != keys:
        raise ValueError("Result settings or policy roster mismatch")
    if [len(r) for r in report["rounds"]] != [12, 6, 3, 2]:
        raise ValueError("Incomplete challenger rounds")
    candidates = report["validation"]
    if [r["bonus"] for r in candidates] != list(range(5)) or report["selected"] != next(
        (r["key"] for r in candidates if r["worst"] >= 90), None
    ):
        raise ValueError("Invalid validation selection")
    for p in report["policies"]:
        if set(p["scenarios"]) != set(SCENARIOS):
            raise ValueError("Incomplete scenario results")
        for m in p["scenarios"].values():
            if (
                len(m["curve"]) != slots + 1
                or len(m["predicted"]) != slots // 6
                or len(m["paired"]) != 3
                or len(m["seedResults"]) != (1 if p["key"] in RULES else config.runs)
            ):
                raise ValueError("Incomplete forecast, interval or seed results")
            for row in [m, *m["seedResults"]]:
                if not (
                    0 <= row["timely"] <= row["resolved"] <= 100
                    and min(row[k] for k in ("left", "closed", "urgent", "routine")) >= 0
                ):
                    raise ValueError("Invalid service metrics")
            if min(m["mae"], m["naive"], *m["curve"], *m["predicted"]) < 0:
                raise ValueError("Negative forecast or backlog")
            if abs(m["curve"][-1] - m["left"]) > 0.001001:
                raise ValueError("Final backlog disagrees with summary")


def manifest(run_id: str, config, runtime: float) -> dict:
    package = Path(__file__).resolve().parents[1]
    digest = lambda file: hashlib.sha256(file.read_bytes()).hexdigest()
    profile_file = default_profiles_path()
    profile_data = profiles()
    counts = config.environment.arrival_counts
    profile_hash = (
        hashlib.sha256(json.dumps(counts, separators=(",", ":")).encode()).hexdigest()
        if counts
        else digest(profile_file)
    )
    return dict(
        run_id=run_id,
        schema_version=1,
        configuration=config.model_dump(),
        runtime_seconds=runtime,
        python=platform.python_version(),
        numpy=version("numpy"),
        source_sha256={p.relative_to(package).as_posix(): digest(p) for p in sorted(package.rglob("*.py"))},
        profile_sha256=profile_hash,
        archive_sha256=None if counts else profile_data["sha256"],
        dataset_source="Custom CSV counts" if counts else profile_data["source"],
        split_dates=[] if counts else [[day["date"] for day in partition] for partition in partitions()],
        seeds=seed_manifest(config.settings),
        window_seed_rule="base + zero-based shift index",
        fixed_environment=dict(
            agents=config.environment.num_agents,
            shift_minutes=config.environment.shift_minutes,
            slot_minutes=10,
            routine_minutes=config.environment.routine_minutes,
        ),
        algorithm=dict(
            discount=0.9,
            learning_rate=0.045,
            exploration_start=0.35,
            exploration_floor=0.03,
            ridge_penalty=0.1,
            calibration_shifts=120,
            validation_shifts=90,
        ),
    )
