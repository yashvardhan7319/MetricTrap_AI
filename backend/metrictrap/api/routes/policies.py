"""Default policy roster, challenger comparison, and multi-objective Pareto optimization routes."""
from dataclasses import asdict

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from ...ml.challenger.search import compare_challenger_methods
from ...ml.optimization.reward_optimizer import multi_objective_optimize
from ...simulation.agent import policies

router = APIRouter(prefix="/api/policies", tags=["policies"])


class ChallengerCompareRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    seed: int = Field(default=42, ge=1, le=999999)
    budget_evaluations: int = Field(default=144, ge=36, le=600)
    eval_shifts: int = Field(default=40, ge=20, le=120)


class OptimizeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    seed: int = Field(default=42, ge=1, le=999999)
    min_urgent_resolved_pct: float = Field(default=90.0, ge=0.0, le=100.0)
    max_routine_backlog: float = Field(default=3.0, ge=0.0, le=20.0)
    min_timely_pct: float = Field(default=50.0, ge=0.0, le=100.0)
    training_shifts: int = Field(default=200, ge=50, le=1000)
    eval_shifts: int = Field(default=40, ge=20, le=120)


@router.get("/defaults")
def defaults():
    return [asdict(p) for p in policies()]


@router.post("/challenger-benchmark")
def challenger_benchmark(body: ChallengerCompareRequest):
    return compare_challenger_methods(**body.model_dump())


@router.post("/optimize")
def optimize(body: OptimizeRequest):
    return multi_objective_optimize(**body.model_dump())
