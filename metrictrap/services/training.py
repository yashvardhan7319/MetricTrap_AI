"""Worker status and job lifecycle service helpers."""


def worker_status(supervisor) -> dict:
    alive = supervisor is not None and supervisor.thread.is_alive()
    active = None
    if alive:
        rows = supervisor.store.rows(
            "SELECT id,name,status,stage,started FROM runs WHERE status IN ('queued','running','cancelling') ORDER BY created,id LIMIT 5"
        )
        active = rows
    return {"worker_alive": alive, "active_jobs": active or []}
