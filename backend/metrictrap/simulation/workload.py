"""Historical arrival profile loading and paired shift generation."""

from dataclasses import replace
from functools import lru_cache
import hashlib
import json
from random import Random

from ..config import Environment, default_profiles_path
from .task import SLOTS, TRAINING_SCENARIOS, Shift


@lru_cache(maxsize=1)
def profiles():
    return json.loads(default_profiles_path().read_text(encoding="utf-8"))


def partitions():
    days = profiles()["days"]
    return (
        days[: int(0.65 * len(days))],
        days[int(0.65 * len(days)) : int(0.8 * len(days))],
        days[int(0.8 * len(days)) :],
    )


def make_shifts(profiles_pool, rng, count, tickets, urgent_pct, environment=Environment()):
    """Pair interventions. A burst relocates urgent work only, preserving daily totals."""
    result = {name: [] for name in TRAINING_SCENARIOS}
    timing = (environment.urgent_minutes // 10, environment.deadline_minutes // 10)
    length = environment.shift_minutes // 10
    for index in range(count):
        profile = rng.choice(profiles_pool)
        weights = profile["counts"]
        weights = environment.arrival_counts or weights
        total = max(10, round(tickets * rng.uniform(0.85, 1.15)))
        surge = round(total * 1.2)
        slots = rng.choices(range(len(weights)), weights, k=surge)
        slots = [t * length // SLOTS for t in slots]
        routine, urgent = [0] * length, [0] * length
        first = tuple(rng.randrange(2) for _ in range(length))
        stream = int("".join(map(str, first)), 2)
        source = "custom" if environment.arrival_counts else profile.get("source", "uci498")
        date = "" if environment.arrival_counts else profile.get("date", "")
        group = hashlib.sha256(json.dumps([source, date, weights, stream, index]).encode()).hexdigest()
        for i, slot in enumerate(slots, start=1):
            target = urgent if rng.randrange(100) < urgent_pct else routine
            target[slot] += 1
            if i == total:
                base = Shift(tuple(routine), tuple(urgent), first, *timing, environment, stream, source, date, group)
                result["typical"].append(base)
                cluster = [0] * length
                for _ in range(sum(urgent)):
                    cluster[rng.randrange(18, 24)] += 1
                result["burst"].append(
                    replace(base, urgent=tuple(cluster))
                )
        result["volume"].append(Shift(tuple(routine), tuple(urgent), first, *timing, environment, stream,
                                      source, date, group))
    return result


def reschedule(shift: Shift, start: int, width: int, seed: int) -> Shift:
    """Concentrate urgent arrivals in a time window without changing their count."""
    rng = Random(seed)
    urgent = [0] * len(shift.urgent)
    for _ in range(sum(shift.urgent)):
        urgent[rng.randrange(start, start + width)] += 1
    return replace(shift, urgent=tuple(urgent))


def parse_arrival_csv(csv_text: str) -> dict:
    """Parse a 42-slot CSV (columns: slot,count or headerless counts) into normalized weights."""
    import csv as _csv
    import io as _io

    counts = [0] * 42
    reader = _csv.reader(_io.StringIO(csv_text.strip()))
    rows = [r for r in reader if r and any(cell.strip() for cell in r)]
    if not rows:
        raise ValueError("CSV input is empty.")
    header = [cell.strip().lower() for cell in rows[0]]
    start_idx = int(header in (["slot", "count"], ["count"]))
    parsed_rows = rows[start_idx:]
    if not parsed_rows:
        raise ValueError("CSV contains no data rows.")
    for idx, row in enumerate(parsed_rows):
        if len(row) != len(parsed_rows[0]) or len(row) > 2:
            raise ValueError("Use a consistent count or slot,count format")
        if len(row) == 2:
            slot = int(row[0].strip())
            value = int(row[1].strip())
        else:
            slot = idx
            value = int(row[0].strip())
        if not 0 <= slot < 42:
            raise ValueError(f"Slot index {slot} out of valid range 0..41.")
        if value < 0:
            raise ValueError(f"Arrival count cannot be negative at slot {slot}.")
        counts[slot] += value
        if counts[slot] > 1000000:
            raise ValueError("Slot exceeds one million arrivals")
    total = sum(counts)
    if total <= 0:
        raise ValueError("CSV must contain at least one positive arrival count.")
    return {
        "total_arrivals": total,
        "counts": counts,
        "weights": [round(c / total, 6) for c in counts],
    }
