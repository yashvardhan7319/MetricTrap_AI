"""Behavioral decision-rate extraction from simulated service-desk shift traces."""

from ...simulation.environment import play


def extract_behavioral_rates(policy, tables, shifts) -> dict:
    """Measure decision frequencies directly on simulated shift choice points."""
    both_available = 0
    chose_routine_over_urgent = 0
    overdue_choices = 0
    skipped_overdue = 0
    timely_choices = 0
    picked_timely = 0
    agents = shifts[0].environment.num_agents
    agent_urgent_counts = [0] * agents
    agent_total_counts = [0] * agents
    blocked = 0
    for shift in shifts:
        events = []
        play(shift, policy, tables, trace=False, event_log=events)
        for event in events:
            agent_total_counts[event.agent] += 1
            agent_urgent_counts[event.agent] += int(event.action == "urgent")
            blocked += int(event.resource_blocked)
            if event.both_feasible:
                both_available += 1
                chose_routine_over_urgent += int(event.action == "routine")
                if event.late_if_urgent:
                    overdue_choices += 1
                    skipped_overdue += int(event.action == "routine")
                else:
                    timely_choices += 1
                    picked_timely += int(event.action == "urgent")
    total_urgent = sum(agent_urgent_counts)
    imbalance = (max(agent_urgent_counts) - min(agent_urgent_counts)) / max(1, total_urgent)
    return {
        "resource_blocked_assignments": blocked,
        "late_choices": overdue_choices,
        "late_skips": skipped_overdue,
        "decision_points_with_choice": both_available,
        "cherry_picking_rate": round(chose_routine_over_urgent / both_available, 4)
        if both_available
        else 0.0,
        "overdue_abandonment_rate": round(skipped_overdue / overdue_choices, 4) if overdue_choices else 0.0,
        "timely_urgent_pick_rate": round(picked_timely / timely_choices, 4) if timely_choices else 0.0,
        "agent_urgent_imbalance": round(imbalance, 4),
        "agent_closures": agent_total_counts,
        "agent_urgent_closures": agent_urgent_counts,
    }
