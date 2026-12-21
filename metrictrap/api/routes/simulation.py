"""Single-shift deterministic simulation replay endpoint."""
from fastapi import APIRouter, HTTPException

from ...services.simulation import replay_shift_trace
from ..dependencies import get_store
from ..schemas.requests import ReplayRequest

router = APIRouter(prefix="/api/simulation", tags=["simulation"])


@router.post("/replay")
def replay(body: ReplayRequest):
    store = get_store() if body.run_id else None
    try:
        return replay_shift_trace(
            policy_key=body.policy_key,
            scenario=body.scenario,
            seed=body.seed,
            tickets=body.tickets,
            urgent_pct=body.urgent_pct,
            num_agents=body.num_agents,
            agent_skills=body.agent_skills,
            shift_minutes=body.shift_minutes,
            routine_minutes=body.routine_minutes,
            urgent_minutes=body.urgent_minutes,
            deadline_minutes=body.deadline_minutes,
            max_concurrent_urgent=body.max_concurrent_urgent,
            cooperation_mode=body.cooperation_mode,
            service_variability=body.service_variability,
            perturbation=body.perturbation.model_dump() if body.perturbation else None,
            shift_index=body.shift_index,
            run_id=body.run_id,
            store=store,
        )
    except KeyError:
        raise HTTPException(404, "Unknown run")
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
