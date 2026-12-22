"""Discrete-time shift and task definitions for the service-desk queue."""

from dataclasses import dataclass
from ..config import Environment

SLOTS = 48
DUE = 6
TRAINING_SCENARIOS = ("typical", "burst", "volume")
SCENARIOS = TRAINING_SCENARIOS + ("challenge",)
RULES = ("priority", "fifo")
EXTENDED_RULES = ("priority", "fifo", "edf", "sjf")


def clock_label(slot: int) -> str:
    """Format a 10-minute shift slot (0..48) as HH:MM starting at 08:00."""
    return f"{8 + slot // 6:02d}:{10 * (slot % 6):02d}"


@dataclass(frozen=True)
class Shift:
    routine: tuple[int, ...]
    urgent: tuple[int, ...]
    first: tuple[int, ...]
    urgent_slots: int = 3
    deadline_slots: int = DUE
    environment: Environment = Environment()
    stream: int = 0
    source: str = ""
    source_date: str = ""
    base_shift_id: str = ""
