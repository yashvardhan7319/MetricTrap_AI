"""Action selection for fixed scheduling rules and tabular/learned policies."""

from .agent import Policy, state_id
from .task import EXTENDED_RULES, RULES


def select_action(
    policy: Policy,
    agent: int,
    tables,
    routine,
    urgent,
    tick: int,
    can_start: bool,
    last_timely_age: int,
    *,
    slots: int = 48,
    routine_slots: int = 1,
    urgent_slots: int = 3,
    deadline_slots: int = 6,
):
    """Return (take_urgent, q_values_or_none). Ties favor routine tickets."""
    if policy.key in RULES or policy.key in EXTENDED_RULES:
        if not can_start:
            return False, None
        if not routine:
            return True, None
        if policy.key == "priority":
            return True, None
        if policy.key == "fifo":
            return urgent[0] <= routine[0], None
        if policy.key == "edf":
            # Urgent tickets carry an explicit SLA deadline; routine tickets only face shift closing.
            urgent_due = urgent[0] + deadline_slots
            # Prioritize urgent tickets still approaching/near deadline before routine tickets.
            if urgent_due <= slots:
                return True, None
            return urgent[0] <= routine[0], None
        if policy.key == "sjf":
            # Shortest feasible job first (routine wins ties).
            return urgent_slots < routine_slots, None
    values = tables[agent % len(tables)][state_id(routine, urgent, tick, last_timely_age, slots)]
    take_urgent = can_start and (not routine or values[1] > values[0])
    return take_urgent, values
