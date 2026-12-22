"""Versioned, strict configuration contracts and local runtime paths."""

import os
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

PACKAGE_ROOT = Path(__file__).resolve().parent
SOURCE_ROOT = PACKAGE_ROOT.parent.parent
IS_SOURCE_CHECKOUT = (
    PACKAGE_ROOT.parent.name == "backend" and (SOURCE_ROOT / "pyproject.toml").is_file()
)
ROOT_DIR = SOURCE_ROOT if IS_SOURCE_CHECKOUT else PACKAGE_ROOT.parent


def default_profiles_path() -> Path:
    configured = os.environ.get("METRICTRAP_PROFILES")
    if configured:
        return Path(configured)
    return ROOT_DIR / "data" / "profiles" / "arrivals.json"


def default_db_path() -> Path:
    configured = os.environ.get("METRICTRAP_DB")
    if configured:
        return Path(configured)
    if not IS_SOURCE_CHECKOUT:
        return Path.home() / ".metrictrap" / "runs.sqlite3"
    runtime = ROOT_DIR / "runtime" / "database" / "runs.sqlite3"
    legacy = ROOT_DIR / "artifacts" / "experiments" / "runs.sqlite3"
    # Existing checkouts retain their history until the store is moved.
    return legacy if legacy.is_file() and not runtime.exists() else runtime


def reference_report_path() -> Path:
    return ROOT_DIR / "artifacts" / "experiments" / "reference" / "report.json"


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class Workload(Contract):
    timely: Annotated[int, Field(ge=0, le=8)] = 4
    overdue: Annotated[int, Field(ge=-8, le=8)] = 2
    tickets: Annotated[int, Field(ge=35, le=500)] = 66
    urgent_pct: Annotated[int, Field(ge=5, le=35)] = 15
    seed: Annotated[int, Field(ge=1, le=999999)] = 42
    training: Annotated[int, Field(ge=100, le=5000)] = 2000
    runs: Annotated[int, Field(ge=1, le=5)] = 3
    evaluation: Annotated[int, Field(ge=50, le=1000)] = 240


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

    arrival_counts: list[Annotated[int, Field(ge=0, le=1000000)]] | None = Field(
        default=None, min_length=42, max_length=42
    )

    @model_validator(mode="after")
    def check_combination(self):
        self.resolved_skills()
        if self.arrival_counts is not None and not sum(self.arrival_counts):
            raise ValueError("Arrival profile requires a positive count")
        if self.perturbation:
            p = self.perturbation
            if p.start_slot + p.width_slots > self.shift_minutes // 10:
                raise ValueError("Perturbation must fit inside the shift")
            if p.offline_agent is not None and p.offline_agent >= self.num_agents:
                raise ValueError("Offline agent must belong to this shift")
        return self


class Environment(SimulationConfig):
    """Managed settings share the replay contract."""


class Submission(Contract):
    schema_version: Literal[1] = 1
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    settings: Workload = Workload()
    environment: Environment = Environment()


PolicyKey = Literal["volume", "deadline", "custom", "always", "priority", "fifo", "late1", "late2", "late3"]
Algorithm = Literal["double_dqn", "ppo", "mappo", "q_learning"]


class Study(Contract):
    parent: Annotated[str, StringConstraints(min_length=1, max_length=64)]
    kind: Literal["tournament", "forecast", "challenger", "optimizer", "analytics", "reliability", "validation"]
    policy_key: PolicyKey = "deadline"
    training_shifts: int = Field(200, ge=50, le=1500)
    eval_shifts: int = Field(60, ge=20, le=240)
    runs: int = Field(2, ge=1, le=5)
    algorithms: list[Algorithm] = Field(
        default=["q_learning", "double_dqn", "ppo", "mappo"], min_length=1, max_length=4
    )
    budget_evaluations: int = Field(144, ge=36, le=600)
    min_urgent_resolved_pct: float = Field(90, ge=0, le=100)
    max_routine_backlog: float = Field(3, ge=0, le=500)
    min_timely_pct: float = Field(50, ge=0, le=100)
    extra_pairs: list[list[Annotated[int, Field(ge=-8, le=8)]]] = Field(default=[], max_length=20)
    model_run: str | None = Field(default=None, max_length=64)
    external_source: str | None = Field(default=None, min_length=1, max_length=80, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
    external_csv: str | None = Field(default=None, max_length=2000000)
    labelled_csv: str | None = Field(default=None, max_length=2000000)
    label_provenance: str | None = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def valid_options(self):
        if any(len(pair) != 2 or pair[0] < 0 for pair in self.extra_pairs):
            raise ValueError("Enter pairs of on-time and late points")
        if len(set(self.algorithms)) != len(self.algorithms):
            raise ValueError("Choose each algorithm once")
        if self.kind == "validation":
            if not self.model_run:
                raise ValueError("Independent validation requires a saved detector run")
            if self.external_csv and self.labelled_csv:
                raise ValueError("Choose one external dataset type per validation run")
            if (self.external_csv or self.labelled_csv) and not self.external_source:
                raise ValueError("External data requires a source identifier")
            if self.labelled_csv and not self.label_provenance:
                raise ValueError("Labelled evaluation data requires label provenance")
        elif any((self.model_run, self.external_csv, self.labelled_csv, self.external_source, self.label_provenance)):
            raise ValueError("External evaluation options belong to independent validation")
        return self

    @property
    def name(self):
        return f"{self.kind.title()} · {self.parent[:8]}"
