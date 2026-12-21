"""Progress reporting and cancellation guard for background worker jobs."""


class Cancelled(Exception):
    """Raised when a queued/running experiment is cancelled in SQLite."""


def make_progress_reporter(store, run_id: str):
    def progress(stage: str) -> None:
        if not store.execute(
            "UPDATE runs SET stage=:stage WHERE id=:id AND status='running'",
            stage=stage,
            id=run_id,
        ):
            raise Cancelled()

    return progress
