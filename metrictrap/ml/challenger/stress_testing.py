"""Apply frozen validation-selected challenger surge window to evaluation shifts."""
from ...simulation.workload import reschedule


def apply_challenge(shifts, chosen: dict, seed_base: int):
    return [
        reschedule(s, chosen["start"], chosen["width"], seed_base + i)
        for i, s in enumerate(shifts)
    ]
