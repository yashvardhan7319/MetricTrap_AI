"""Policy representation, Q-table state encoding, and semi-Markov TD updates."""

from dataclasses import dataclass

from .task import DUE, SLOTS

DISCOUNT = 0.90
LEARNING_RATE = 0.045
STATE_COUNT = 3 * 4 * 4


@dataclass(frozen=True)
class Policy:
    key: str
    name: str
    timely: int = 0
    overdue: int = 0


def policies(on_time: int = 4, overdue: int = 2) -> list[Policy]:
    return [
        Policy("volume", "Closure count"),
        Policy("deadline", "Deadline bonus", 4, 0),
        Policy("always", "Urgency bonus", 4, 4),
        Policy("custom", "Your policy", on_time, overdue),
        Policy("priority", "Urgent first"),
        Policy("fifo", "Oldest first"),
    ]


def new_tables(count=2):
    return [[[0.0, 0.0] for _ in range(STATE_COUNT)] for _ in range(count)]


def state_id(routine, urgent, tick: int, last_timely_age: int = DUE - 3, slots: int = SLOTS) -> int:
    age = tick - urgent[0] if urgent else -1
    age_bin = 0 if age < 0 else 3 if age > last_timely_age else 1 if age < 2 else 2
    remaining = slots - tick
    phase = 0 if remaining > 12 else 1 if remaining > 6 else 2 if remaining > 3 else 3
    return 16 * min(2, len(routine)) + 4 * age_bin + phase


def learn(previous, tick: int, next_value: float) -> None:
    if previous is None:
        return
    values, action, start, duration, points = previous
    # A reward is received at completion. Idle intervals also discount the next decision.
    target = (DISCOUNT ** (duration - 1)) * points + (DISCOUNT ** (tick - start)) * next_value
    values[action] += LEARNING_RATE * (target - values[action])
