"""Structured per-decision event records for optional single-shift replays."""

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class ShiftEvent:
    tick: int
    agent: int
    action: str
    arrived_slot: int
    finish_tick: int
    duration_slots: int
    on_time: bool | None
    reward: int
    routine_queue: int
    urgent_queue: int
    both_feasible: bool = False
    late_if_urgent: bool = False
    resource_blocked: bool = False

    def to_dict(self) -> dict:
        return asdict(self)
