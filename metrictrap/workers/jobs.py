"""Worker job execution running inside an isolated spawned CPU process."""
import json
import logging
from time import perf_counter

from ..config import Submission
from ..database.repositories import Store, now
from ..ml.evaluation.benchmark import Settings, experiment
from ..reporting.validation import manifest, validate
from .progress import Cancelled, make_progress_reporter

log = logging.getLogger(__name__)


def execute_run(path, run_id: str) -> None:
    store = Store(path)
    try:
        config = Submission.model_validate(store.get(run_id)["configuration"])
        progress = make_progress_reporter(store, run_id)

        start = perf_counter()
        metadata = manifest(run_id, config, 0)
        models = {}
        report = experiment(
            Settings(**config.settings.model_dump()),
            environment=config.environment,
            progress=progress,
            checkpoints=models,
        )
        progress("Validating results")
        validate(report, config.settings)
        # v3 derives both final backlog displays from the same pooled ticket count.
        legacy_rounding = []
        for policy in report["policies"]:
            for scenario, metrics in policy["scenarios"].items():
                if metrics["left"] != metrics["curve"][-1]:
                    legacy_rounding.append([policy["key"], scenario, metrics["left"]])
                metrics["left"] = metrics["curve"][-1]
        metadata["runtime_seconds"] = perf_counter() - start
        report.update(version=3, manifest=metadata)
        report["manifest"]["v2_backlog_rounding"] = legacy_rounding
        store.execute(
            """UPDATE runs SET status='completed',stage='Completed',finished=:now,
            report=:report,models=:models WHERE id=:id AND status='running'""",
            now=now(),
            id=run_id,
            report=json.dumps(report, allow_nan=False),
            models=json.dumps(models, allow_nan=False),
        )
    except Cancelled:
        pass
    except Exception as exc:
        log.exception("Experiment %s failed", run_id)
        store.execute(
            """UPDATE runs SET status='failed',stage='Failed',error=:error,finished=:now
            WHERE id=:id AND status='running'""",
            error=str(exc),
            now=now(),
            id=run_id,
        )
