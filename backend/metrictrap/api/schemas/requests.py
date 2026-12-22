"""Strict Pydantic request schemas for MetricTrap API endpoints."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from ...config import WorkloadPerturbation, Algorithm


class Run(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    timely: int
    overdue: int
    tickets: int
    urgent_pct: int
    seed: int
    training: int = 2000
    runs: int = 3
    evaluation: int = 240


class ReplayRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    policy_key: Literal[
        "late1", "late2", "late3", "volume", "deadline", "always", "custom", "priority", "fifo", "edf", "sjf"
    ] = "priority"
    scenario: Literal["typical", "burst", "volume", "challenge"] = "burst"
    seed: int = Field(default=42, ge=1, le=999999)
    tickets: int = Field(default=66, ge=35, le=500)
    urgent_pct: int = Field(default=15, ge=5, le=35)
    num_agents: int = Field(default=2, ge=1, le=20)
    agent_skills: list[float] | None = None
    shift_minutes: int = Field(default=480, ge=240, le=720, multiple_of=10)
    routine_minutes: int = Field(default=10, ge=10, le=30, multiple_of=10)
    urgent_minutes: int = Field(default=30, ge=10, le=60, multiple_of=10)
    deadline_minutes: int = Field(default=60, ge=10, le=120, multiple_of=10)
    max_concurrent_urgent: int | None = Field(default=None, ge=1, le=20)
    cooperation_mode: Literal["independent", "team_shared_bonus"] = "independent"
    service_variability: Literal["deterministic", "bounded_stochastic"] = "deterministic"
    perturbation: WorkloadPerturbation | None = None
    shift_index: int = Field(default=0, ge=0, le=999)
    run_id: str | None = None
    tournament_id: str | None = None
    algorithm: Algorithm | None = None
    seed_index: int = Field(default=0, ge=0, le=4)
    arrival_counts: list[int] | None = None


class ArrivalCsvImportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    name: str = Field(min_length=1, max_length=80)
    csv_text: str = Field(min_length=1, max_length=20000)
