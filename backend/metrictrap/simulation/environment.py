"""Independent semi-Markov Q-learners sharing one finite service queue."""

from collections import deque

from .engine import simulate
from .agent import learn
from .events import ShiftEvent
from .rewards import compute_reward
from .scheduler import select_action
from .task import SLOTS


def play(shift, policy, tables, rng=None, epsilon=0.0, trace=True, event_log=None):
    """Simulate one 8-hour shift (48 ten-minute slots).

    Pass ``event_log=[]`` to record per-decision ShiftEvent items without
    affecting the baseline return contract or hot-path speed.
    """
    cfg = shift.environment
    if (
        cfg.num_agents != 2
        or cfg.routine_minutes != 10
        or len(shift.routine) != SLOTS
        or cfg.agent_skills
        or cfg.perturbation
        or cfg.max_concurrent_urgent
        or cfg.service_variability != "deterministic"
        or cfg.cooperation_mode != "independent"
    ):
        return simulate(shift, policy, tables, rng, epsilon, trace, event_log)
    routine, urgent = deque(), deque()
    previous, free_at = [None, None], [0, 0]
    closed = timely = urgent_done = 0
    learning = rng is not None
    record_events = event_log is not None
    if trace:
        finished = [0] * (SLOTS + 1)
        backlog, features = [], []
        pending = 0
    last_timely_age = shift.deadline_slots - shift.urgent_slots
    for tick in range(SLOTS):
        if trace:
            pending -= finished[tick]
            backlog.append(pending)
            if tick % 6 == 0:
                # Only information available just before the hour starts.
                features.append(
                    [
                        pending,
                        len(routine),
                        sum(max(0, t - tick) for t in free_at),
                        sum(shift.urgent[max(0, tick - 6) : tick]),
                        tick // 6,
                    ]
                )
        routine.extend([tick] * shift.routine[tick])
        urgent.extend([tick] * shift.urgent[tick])
        if trace:
            pending += shift.urgent[tick]
        first = shift.first[tick]
        for agent in (first, 1 - first):
            if free_at[agent] > tick:
                continue
            can_start = bool(urgent) and tick + shift.urgent_slots <= SLOTS
            if not routine and not can_start:
                continue
            take_urgent, values = select_action(
                policy,
                agent,
                tables,
                routine,
                urgent,
                tick,
                can_start,
                last_timely_age,
                urgent_slots=shift.urgent_slots,
                deadline_slots=shift.deadline_slots,
            )
            if learning and values is not None:
                learn(previous[agent], tick, values[int(take_urgent)])
                if can_start and routine and rng.random() < epsilon:
                    take_urgent = rng.random() < 0.5
            if record_events:
                choice = can_start and bool(routine)
                late = bool(urgent) and tick - urgent[0] > last_timely_age
            duration = shift.urgent_slots if take_urgent else 1
            end = tick + duration
            if take_urgent:
                arrived = urgent.popleft()
                on_time = (end - arrived) <= shift.deadline_slots
                reward = compute_reward(True, on_time, policy)
                timely += on_time
                urgent_done += 1
                if trace:
                    finished[end] += 1
            else:
                arrived = routine.popleft()
                on_time = None
                reward = compute_reward(False, False, policy)
            free_at[agent] = end
            closed += 1
            if record_events:
                event_log.append(
                    ShiftEvent(
                        tick=tick,
                        agent=agent,
                        action="urgent" if take_urgent else "routine",
                        arrived_slot=arrived,
                        finish_tick=end,
                        duration_slots=duration,
                        on_time=on_time,
                        reward=reward,
                        routine_queue=len(routine),
                        urgent_queue=len(urgent),
                        both_feasible=choice,
                        late_if_urgent=late,
                    )
                )
            if learning:
                previous[agent] = (values, int(take_urgent), tick, duration, reward)
    if learning:
        for record in previous:
            learn(record, SLOTS, 0)
        return
    if not trace:
        return (closed, timely, sum(shift.urgent), urgent_done, len(routine)), [], []
    backlog.append(pending - finished[-1])
    return (closed, timely, sum(shift.urgent), urgent_done, len(routine)), backlog, features
