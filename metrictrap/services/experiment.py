"""Experiment submission and synchronous benchmark compatibility helpers."""
from time import sleep

from ..config import Submission, Workload
from ..ml.evaluation.benchmark import Settings, experiment


def format_v2_report(report: dict) -> dict:
    """Restore v2 rounding fields for backward compatibility with POST /api/run."""
    out = dict(report)
    metadata = out.pop("manifest", None)
    if metadata and "v2_backlog_rounding" in metadata:
        policies = {p["key"]: p for p in out["policies"]}
        for key, scenario, value in metadata["v2_backlog_rounding"]:
            policies[key]["scenarios"][scenario]["left"] = value
    out["version"] = 2
    return out


def run_legacy_sync(body_dict: dict, supervisor, store_getter):
    settings = Settings(**body_dict)
    if supervisor is None:
        return experiment(settings)
    database = store_getter()
    config = Submission(name=f"Seed {settings.seed}", settings=Workload(**body_dict))
    run_id = database.submit(config, require_idle=True)
    while True:
        if not supervisor.thread.is_alive():
            raise RuntimeError("Local worker stopped.")
        record = database.get(run_id)
        if record["status"] == "completed":
            return format_v2_report(database.artifact(run_id, "report"))
        if record["status"] in ("cancelled", "failed", "interrupted"):
            raise LookupError(f"{record['status']}:{record['error'] or record['stage']}")
        sleep(0.15)
