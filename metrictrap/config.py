"""Versioned, strict configuration contracts and local runtime paths."""
import os
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

ROOT_DIR = Path(__file__).resolve().parents[1]


def default_profiles_path() -> Path:
    configured = os.environ.get("METRICTRAP_PROFILES")
    if configured:
        return Path(configured)
    return ROOT_DIR / "data" / "profiles" / "arrivals.json"


def default_db_path() -> Path:
    configured = os.environ.get("METRICTRAP_DB")
    if configured:
        return Path(configured)
    return ROOT_DIR / "artifacts" / "experiments" / "runs.sqlite3"


def reference_report_path() -> Path:
    return ROOT_DIR / "artifacts" / "experiments" / "reference" / "report.json"


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class Environment(Contract):
    urgent_minutes: Annotated[int, Field(ge=10, le=60, multiple_of=10)] = 30
    deadline_minutes: Annotated[int, Field(ge=10, le=120, multiple_of=10)] = 60


class Workload(Contract):
    timely: Annotated[int, Field(ge=0, le=8)] = 4
    overdue: Annotated[int, Field(ge=0, le=8)] = 2
    tickets: Annotated[int, Field(ge=35, le=100)] = 66
    urgent_pct: Annotated[int, Field(ge=5, le=35)] = 15
    seed: Annotated[int, Field(ge=1, le=999999)] = 42
    training: Annotated[int, Field(ge=100, le=5000)] = 2000
    runs: Annotated[int, Field(ge=1, le=5)] = 3
    evaluation: Annotated[int, Field(ge=50, le=1000)] = 240


class Submission(Contract):
    schema_version: Literal[1] = 1
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    settings: Workload = Workload()
    environment: Environment = Environment()


class WorkloadPerturbation(Contract):
    start_slot: Annotated[int, Field(ge=0, le=71)] = 18
    width_slots: Annotated[int, Field(ge=1, le=24)] = 6
    extra_urgent: Annotated[int, Field(ge=0, le=50)] = 0
    extra_routine: Annotated[int, Field(ge=0, le=100)] = 0
    offline_agent: Annotated[int | None, Field(ge=0, le=19)] = None


class SimulationConfig(Contract):
    num_agents: Annotated[int, Field(ge=1, le=20)] = 2
    agent_skills: list[Annotated[float, Field(ge=0.5, le=2.0)]] | None = None
    shift_minutes: Annotated[int, Field(ge=240, le=720, multiple_of=10)] = 480
    routine_minutes: Annotated[int, Field(ge=10, le=30, multiple_of=10)] = 10
    urgent_minutes: Annotated[int, Field(ge=10, le=60, multiple_of=10)] = 30
    deadline_minutes: Annotated[int, Field(ge=10, le=120, multiple_of=10)] = 60
    max_concurrent_urgent: Annotated[int | None, Field(ge=1, le=20)] = None
    cooperation_mode: Literal["independent", "team_shared_bonus"] = "independent"
    service_variability: Literal["deterministic", "bounded_stochastic"] = "deterministic"
    perturbation: WorkloadPerturbation | None = None

    def resolved_skills(self) -> tuple[float, ...]:
        if self.agent_skills is None:
            return tuple(1.0 for _ in range(self.num_agents))
        if len(self.agent_skills) != self.num_agents:
            raise ValueError("agent_skills length must equal num_agents")
        return tuple(float(s) for s in self.agent_skills)

