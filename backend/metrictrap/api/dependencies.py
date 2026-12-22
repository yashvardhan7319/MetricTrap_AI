"""Shared FastAPI runtime dependencies (worker supervisor and sync lock)."""
from threading import Lock

from fastapi import HTTPException

supervisor = None
training = Lock()


def get_supervisor():
    return supervisor


def set_supervisor(instance) -> None:
    global supervisor
    supervisor = instance


def get_store():
    if supervisor is None or not supervisor.thread.is_alive():
        raise HTTPException(503, "Local worker is unavailable.")
    return supervisor.store
