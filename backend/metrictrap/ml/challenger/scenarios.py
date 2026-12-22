"""Candidate adversarial surge window grid and extended bounded stressor scenarios."""

from dataclasses import asdict, dataclass, replace
from ...config import WorkloadPerturbation
from random import Random

from ...simulation.task import Shift

WINDOW_STARTS = (0, 8, 16, 24, 30, 36)
WINDOW_WIDTHS = (3, 6)
HALVING_ROUNDS = (8, 20, 44, 90)


def candidate_windows() -> list[tuple[int, int]]:
    return [(start, width) for start in WINDOW_STARTS for width in WINDOW_WIDTHS]


@dataclass(frozen=True)
class StressScenario:
    start_slot: int
    width_slots: int
    volume_scale: float = 1.0
    urgent_slots: int = 3
    absence: bool = False
    resource_cap: int | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def apply_stress_scenario(shift: Shift, scenario: StressScenario, seed: int) -> Shift:
    """Apply bounded volume scaling, urgent timing clustering, and service-length stress."""
    rng = Random(seed)
    scaled_urgent_count = round(sum(shift.urgent) * scenario.volume_scale)
    urgent = [0] * len(shift.urgent)
    end = min(len(shift.urgent), scenario.start_slot + scenario.width_slots)
    start = min(scenario.start_slot, max(0, end - 1))
    for _ in range(scaled_urgent_count):
        urgent[rng.randrange(start, end)] += 1
    env = shift.environment
    if scenario.absence:
        env = env.model_copy(
            update={
                "perturbation": WorkloadPerturbation(
                    start_slot=start, width_slots=end - start, offline_agent=0
                )
            }
        )
    if scenario.resource_cap:
        env = env.model_copy(update={"max_concurrent_urgent": scenario.resource_cap})
    return replace(shift, urgent=tuple(urgent), urgent_slots=scenario.urgent_slots, environment=env)
