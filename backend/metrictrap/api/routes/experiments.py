"""Experiment management routes preserving verified /api/run and /api/runs contracts."""

from fastapi import APIRouter, HTTPException, Query

from ...config import Submission, Study
from ...services.studies import source_report
from ...services.experiment import run_legacy_sync
from ..dependencies import get_store, get_supervisor, training
from ..schemas.requests import Run

router = APIRouter()


@router.post("/api/run")
def run(body: Run):
    if not training.acquire(blocking=False):
        raise HTTPException(409, "A benchmark is already running. Retry once it finishes.")
    try:
        return run_legacy_sync(body.model_dump(), get_supervisor(), get_store)
    except BlockingIOError as exc:
        raise HTTPException(409, str(exc)) from exc
    except LookupError as exc:
        status, message = str(exc).split(":", 1)
        raise HTTPException(409 if status == "cancelled" else 500, message) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    finally:
        training.release()


@router.post("/api/runs", status_code=202)
def submit(config: Submission):
    database = get_store()
    return database.get(database.submit(config))


@router.get("/api/runs")
def history(limit: int = Query(25, ge=1, le=100), offset: int = Query(0, ge=0)):
    return get_store().history(limit, offset)


@router.post("/api/studies", status_code=202)
def submit_study(study: Study):
    store = get_store()
    try:
        source_report(store, study.parent)
        if study.kind == "validation":
            model = store.get(study.model_run)
            if (model["status"] != "completed" or model["configuration"].get("kind") != "reliability"
                    or model["configuration"].get("parent") != study.parent):
                raise ValueError("Select a completed detector training study for this experiment")
    except KeyError as exc:
        raise HTTPException(404, "Unknown experiment") from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    return store.get(store.submit(study))


@router.get("/api/studies/{parent}")
def study_history(parent: str, kind: str | None = None):
    return get_store().studies(parent, kind)


@router.get("/api/runs/{run_id}")
def detail(run_id: str):
    try:
        return get_store().get(run_id)
    except KeyError:
        raise HTTPException(404, "Unknown run")


@router.post("/api/runs/{run_id}/cancel")
def cancel(run_id: str):
    try:
        return get_store().cancel(run_id)
    except KeyError:
        raise HTTPException(404, "Unknown run")


@router.get("/api/runs/{run_id}/events")
def events(run_id: str):
    rows = get_store().events(run_id)
    if not rows:
        raise HTTPException(404, "Unknown run")
    return rows


@router.get("/api/runs/{run_id}/{artifact}")
def artifact(run_id: str, artifact: str):
    if artifact not in ("report", "models"):
        raise HTTPException(404, "Unknown artifact")
    try:
        return get_store().artifact(run_id, artifact)
    except KeyError:
        raise HTTPException(404, "Unknown run")
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
