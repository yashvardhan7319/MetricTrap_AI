"""World-model capability disclosure, multi-model benchmark, and counterfactual routes."""

from random import Random
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from ...ml.causal.effect_estimation import estimate_heterogeneous_effects
from ...ml.reinforcement_learning.q_learning import train as train_q
from ...ml.world_model.trainer import benchmark_world_models
from ...simulation.agent import Policy
from ...simulation.workload import make_shifts, partitions

router = APIRouter(prefix="/api/predictions", tags=["predictions"])


class WorldModelBenchmarkRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    policy_key: Literal[
        "custom", "deadline", "always", "priority", "fifo", "volume", "late1", "late2", "late3"
    ] = "deadline"
    seed: int = Field(default=42, ge=1, le=999999)
    train_shifts: int = Field(default=80, ge=30, le=300)
    eval_shifts: int = Field(default=40, ge=20, le=150)


class CounterfactualRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    seed: int = Field(default=42, ge=1, le=999999)
    timely_b: int = Field(default=4, ge=0, le=8)
    overdue_b: int = Field(default=2, ge=-8, le=8)
    eval_shifts: int = Field(default=60, ge=20, le=200)


@router.get("/capabilities")
def capabilities():
    return {
        "implemented": [
            "persistence_baseline",
            "ridge_multi_output",
            "histogram_gbdt",
            "sequence_gru",
            "conformal_90_intervals",
            "two_step_rollout",
            "matched_counterfactuals",
        ],
        "planned": [],
    }


@router.post("/benchmark")
def run_benchmark(body: WorldModelBenchmarkRequest):
    return benchmark_world_models(**body.model_dump())


@router.post("/counterfactual")
def run_counterfactual(body: CounterfactualRequest):
    train_days, _, test_days = partitions()
    tr = make_shifts(train_days, Random(body.seed), 200, 66, 15)["typical"]
    te = make_shifts(test_days, Random(body.seed + 9000000), body.eval_shifts, 66, 15)["burst"]
    pa = Policy("deadline", "Deadline bonus", 4, 0)
    pb = Policy("custom", f"+{body.timely_b}/{body.overdue_b:+d}", body.timely_b, body.overdue_b)
    qa = train_q(pa, tr, body.seed + 10000000)
    qb = train_q(pb, tr, body.seed + 10000000)
    return estimate_heterogeneous_effects(pa, qa, pb, qb, te)
