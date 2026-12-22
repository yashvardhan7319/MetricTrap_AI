"""Single-shift deterministic simulation replay endpoint."""

from fastapi import APIRouter, HTTPException

from ...services.simulation import replay_shift_trace
from ..dependencies import get_store
from ..schemas.requests import ReplayRequest

router = APIRouter(prefix="/api/simulation", tags=["simulation"])


@router.post("/replay")
def replay(body: ReplayRequest):
    store = get_store() if body.run_id or body.tournament_id else None
    try:
        return replay_shift_trace(**body.model_dump(exclude_unset=True), store=store)
    except KeyError:
        raise HTTPException(404, "Unknown run")
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
