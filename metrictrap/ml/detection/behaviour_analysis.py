"""Behavioral decision-rate extraction from simulated service-desk shift traces."""
from collections import deque

from ...simulation.environment import play
from ...simulation.task import SLOTS


def extract_behavioral_rates(policy, tables, shifts) -> dict:
    """Measure decision frequencies directly on simulated shift choice points."""
    both_available = 0
    chose_routine_over_urgent = 0
    overdue_choices = 0
    skipped_overdue = 0
    timely_choices = 0
    picked_timely = 0
    agent_urgent_counts = [0, 0]
    agent_total_counts = [0, 0]

    for shift in shifts:
        events = []
        play(shift, policy, tables, trace=False, event_log=events)
        # Re-walk queue ages cleanly at each recorded decision tick
        last_timely_age = shift.deadline_slots - shift.urgent_slots
        routine_q, urgent_q = deque(), deque()
        ev_by_tick: dict[int, list] = {}
        for ev in events:
            ev_by_tick.setdefault(ev.tick, []).append(ev)

        for tick in range(SLOTS):
            routine_q.extend([tick] * shift.routine[tick])
            urgent_q.extend([tick] * shift.urgent[tick])
            for ev in ev_by_tick.get(tick, []):
                can_start = bool(urgent_q) and tick + shift.urgent_slots <= SLOTS
                has_routine = bool(routine_q)
                if can_start and has_routine:
                    both_available += 1
                    age = tick - urgent_q[0]
                    is_overdue = age > last_timely_age
                    if is_overdue:
                        overdue_choices += 1
                        if ev.action == "routine":
                            skipped_overdue += 1
                    else:
                        timely_choices += 1
                        if ev.action == "urgent":
                            picked_timely += 1
                    if ev.action == "routine":
                        chose_routine_over_urgent += 1
                agent_total_counts[ev.agent] += 1
                if ev.action == "urgent":
                    agent_urgent_counts[ev.agent] += 1
                    if urgent_q:
                        urgent_q.popleft()
                elif routine_q:
                    routine_q.popleft()

    total_urgent = sum(agent_urgent_counts)
    imbalance = (
        abs(agent_urgent_counts[0] - agent_urgent_counts[1]) / total_urgent
        if total_urgent > 0
        else 0.0
    )
    return {
        "decision_points_with_choice": both_available,
        "cherry_picking_rate": round(chose_routine_over_urgent / both_available, 4) if both_available else 0.0,
        "overdue_abandonment_rate": round(skipped_overdue / overdue_choices, 4) if overdue_choices else 0.0,
        "timely_urgent_pick_rate": round(picked_timely / timely_choices, 4) if timely_choices else 0.0,
        "agent_urgent_imbalance": round(imbalance, 4),
        "agent_closures": agent_total_counts,
        "agent_urgent_closures": agent_urgent_counts,
    }
