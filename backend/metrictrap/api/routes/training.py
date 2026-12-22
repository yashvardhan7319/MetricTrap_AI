"""Background worker training status and multi-algorithm RL tournament routes."""

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from ...ml.reinforcement_learning.trainer import run_rl_tournament
from ...services.training import worker_status
from ..dependencies import get_supervisor

router = APIRouter(prefix="/api/training", tags=["training"])


class TournamentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    timely_bonus: int = Field(default=4, ge=0, le=8)
    overdue_bonus: int = Field(default=2, ge=-8, le=8)
    tickets: int = Field(default=66, ge=35, le=500)
    urgent_pct: int = Field(default=15, ge=5, le=35)
    seed: int = Field(default=42, ge=1, le=999999)
    training_shifts: int = Field(default=250, ge=50, le=1500)
    eval_shifts: int = Field(default=60, ge=20, le=240)
    runs: int = Field(default=2, ge=1, le=3)


@router.get("/status")
def status():
    return worker_status(get_supervisor())


@router.post("/tournament")
def tournament(body: TournamentRequest):
    return run_rl_tournament(**body.model_dump())
