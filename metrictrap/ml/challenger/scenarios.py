"""Candidate adversarial surge window grid and extended bounded stressor scenarios."""
from dataclasses import asdict, dataclass
from random import Random

from ...simulation.task import SLOTS, Shift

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

    def to_dict(self) -> dict:
        return asdict(self)


def apply_stress_scenario(shift: Shift, scenario: StressScenario, seed: int) -> Shift:
    """Apply bounded volume scaling, urgent timing clustering, and service-length stress."""
    rng = Random(seed)
    scaled_urgent_count = max(1, round(sum(shift.urgent) * scenario.volume_scale))
    urgent = [0] * SLOTS
    end = min(SLOTS, scenario.start_slot + scenario.width_slots)
    start = min(scenario.start_slot, max(0, end - 1))
    for _ in range(scaled_urgent_count):
        urgent[rng.randrange(start, end)] += 1
    return Shift(shift.routine, tuple(urgent), shift.first, scenario.urgent_slots, shift.deadline_slots)
