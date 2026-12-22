"""Independent event-driven queue used for detector transfer experiments.

Times are expressed in ten-minute units to preserve the detector feature contract.
Arrivals and service completions may occur between the primary simulator's ticks.
"""

from collections import deque
from dataclasses import dataclass
from random import Random

from .engine import shift_arrivals
from .events import ShiftEvent


DEVELOPMENT_POLICIES = ("urgent_first", "deadline_only", "volume", "alternating")
HOLDOUT_POLICIES = ("urgent_first", "oldest", "shortest", "aging", "random")


@dataclass(frozen=True)
class Ticket:
    arrival: float
    urgent: bool
    service: float


def choose(policy, routine, urgent, now, deadline, routine_duration, urgent_duration, rng, dispatches):
    if policy == "urgent_first":
        return True
    if policy == "deadline_only":
        return now + urgent_duration <= urgent.arrival + deadline
    if policy == "volume" or policy == "shortest":
        return urgent_duration < routine_duration
    if policy == "oldest":
        return urgent.arrival <= routine.arrival
    if policy == "aging":
        return now - urgent.arrival >= deadline * 0.65
    if policy == "alternating":
        return dispatches % 2 == 0
    if policy == "random":
        return rng.random() < 0.5
    raise ValueError(f"Unknown independent scheduling policy {policy}")


def run_independent(shift, policy: str):
    """Generate independent event-driven traces and independently determine late-work choices."""
    cfg = shift.environment
    rng = Random(shift.stream + 321987)
    decisions = Random(shift.stream + 995611)
    routine_counts, urgent_counts = shift_arrivals(shift)
    tickets = []
    for urgent, counts, base_minutes in (
        (False, routine_counts, cfg.routine_minutes),
        (True, urgent_counts, cfg.urgent_minutes),
    ):
        for slot, count in enumerate(counts):
            for _ in range(count):
                service = base_minutes / 10 * rng.uniform(0.65, 1.45)
                tickets.append(Ticket(slot + rng.uniform(0, 0.8), urgent, service))
    tickets.sort(key=lambda item: item.arrival)
    pending = deque(tickets)
    routine, urgent = deque(), deque()
    horizon = len(routine_counts)
    deadline = cfg.deadline_minutes / 10
    skills = cfg.resolved_skills()
    free_at = [0.0] * cfg.num_agents
    active_urgent = [False] * cfg.num_agents
    events = []
    now = 0.0
    perturbation = cfg.perturbation
    offline_end = (perturbation.start_slot + perturbation.width_slots) if perturbation else 0
    closed = timely = urgent_done = 0
    while now < horizon:
        while pending and pending[0].arrival <= now:
            ticket = pending.popleft()
            (urgent if ticket.urgent else routine).append(ticket)
        for agent, skill in enumerate(skills):
            if free_at[agent] > now:
                continue
            if perturbation and perturbation.offline_agent == agent and (
                perturbation.start_slot <= now < offline_end
            ):
                continue
            rd = routine[0].service / skill if routine else 0
            ud = urgent[0].service / skill if urgent else 0
            occupied = sum(active and end > now for active, end in zip(active_urgent, free_at))
            resource_ok = cfg.max_concurrent_urgent is None or occupied < cfg.max_concurrent_urgent
            can_routine = bool(routine) and now + rd <= horizon
            can_urgent = bool(urgent) and now + ud <= horizon and resource_ok
            if not can_routine and not can_urgent:
                continue
            both = can_routine and can_urgent
            late = bool(urgent) and now + ud > urgent[0].arrival + deadline
            blocked = bool(urgent) and now + ud <= horizon and not resource_ok
            take_urgent = can_urgent and (
                not can_routine or choose(policy, routine[0], urgent[0], now, deadline, rd, ud, decisions, closed)
            )
            selected = (urgent if take_urgent else routine).popleft()
            duration = ud if take_urgent else rd
            end = now + duration
            free_at[agent] = end
            active_urgent[agent] = take_urgent
            on_time = end <= selected.arrival + deadline if take_urgent else None
            closed += 1
            urgent_done += int(take_urgent)
            timely += int(bool(on_time))
            events.append(ShiftEvent(
                tick=now, agent=agent, action="urgent" if take_urgent else "routine",
                arrived_slot=selected.arrival, finish_tick=end, duration_slots=duration,
                on_time=on_time, reward=0, routine_queue=len(routine), urgent_queue=len(urgent),
                both_feasible=both, late_if_urgent=late, resource_blocked=blocked,
            ))
        next_times = [end for end in free_at if end > now]
        if pending:
            next_times.append(pending[0].arrival)
        if perturbation and perturbation.offline_agent is not None and offline_end > now:
            next_times.append(offline_end)
        if not next_times:
            break
        now = min(next_times)
    urgent_total = sum(urgent_counts)
    routine_left = sum(routine_counts) - (closed - urgent_done)
    if min(routine_left, urgent_total - urgent_done) < 0:
        raise RuntimeError("Independent queue conservation failure")
    totals = (closed, timely, urgent_total, urgent_done, routine_left)
    return totals, events
