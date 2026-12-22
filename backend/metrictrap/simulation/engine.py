"""High-level configurable multi-agent simulation engine with 2D frame snapshots."""

from collections import deque
from random import Random

from ..config import Environment, SimulationConfig
from .agent import Policy, learn
from .events import ShiftEvent
from .rewards import compute_reward
from .scheduler import select_action
from .task import clock_label
from .workload import make_shifts, partitions, reschedule


def _effective_duration(base_slots: int, skill: float, variability: str, rng: Random) -> int:
    scaled = max(1, round(base_slots / skill))
    if variability == "bounded_stochastic" and scaled >= 2:
        delta = rng.choice((-1, 0, 1))
        return max(1, scaled + delta)
    return scaled


class SimulationEngine:
    """Run deterministic 2-agent or configurable N-agent shifts with 2D frame inspection."""

    def replay_shift(
        self,
        *,
        policy: Policy,
        tables=None,
        action_fn=None,
        decision=None,
        scenario: str = "typical",
        seed: int = 42,
        tickets: int = 66,
        urgent_pct: int = 15,
        environment: Environment = Environment(),
        sim_config: SimulationConfig | None = None,
        shift_index: int = 0,
        challenge_window: tuple[int, int] | None = None,
    ) -> dict:
        cfg = sim_config or environment
        env = Environment(**cfg.model_dump())
        batch = make_shifts(
            partitions()[2], Random(seed + 9000000), shift_index + 1, tickets, urgent_pct, env
        )
        shift = batch["typical" if scenario == "challenge" else scenario][shift_index]
        if scenario == "challenge":
            start, width = challenge_window or (len(shift.routine) * 3 // 4, 3)
            shift = reschedule(shift, start, width, seed + 12000000 + shift_index)
        replay = {}
        simulate(shift, policy, tables, replay=replay, action_fn=action_fn, decision=decision)
        replay.update(seed=seed, scenario=scenario, shift_index=shift_index)
        return replay


def shift_arrivals(shift):
    cfg = shift.environment
    arr_routine, arr_urgent = list(shift.routine), list(shift.urgent)
    pert = cfg.perturbation
    if pert:
        arrivals = Random(shift.stream + 15000000)
        for counts, number in ((arr_urgent, pert.extra_urgent), (arr_routine, pert.extra_routine)):
            for _ in range(number):
                counts[pert.start_slot + arrivals.randrange(pert.width_slots)] += 1
    return arr_routine, arr_urgent


def simulate(
    shift,
    policy,
    tables,
    rng=None,
    epsilon=0.0,
    trace=True,
    event_log=None,
    replay=None,
    action_fn=None,
    decision=None,
):
    cfg = shift.environment
    skills = cfg.resolved_skills()
    slots = len(shift.routine)
    routine_base = cfg.routine_minutes // 10
    urgent_base = shift.urgent_slots
    deadline_slots = shift.deadline_slots
    arr_routine, arr_urgent = shift_arrivals(shift)
    order_rng = Random(shift.stream + 16000000)
    previous = [None] * cfg.num_agents
    features = []
    completions = [[] for _ in range(slots + 1)]
    routine_q: deque[int] = deque()
    urgent_q: deque[int] = deque()
    free_at = [0] * cfg.num_agents
    active_task = ["idle"] * cfg.num_agents
    agent_closed = [0] * cfg.num_agents
    agent_urgent = [0] * cfg.num_agents
    agent_points = [0.0] * cfg.num_agents
    agent_busy_slots = [0] * cfg.num_agents
    finished_urgent = [0] * (slots + 1)
    pending_urgent = 0
    backlog: list[int] = []
    frames: list[dict] = []
    events: list[ShiftEvent] = []
    closed = timely = urgent_done = 0
    total_reward = 0.0
    dur_rng = Random(shift.stream + 17000000)

    pert = cfg.perturbation
    offline_agent = pert.offline_agent if pert is not None else None
    offline_start = pert.start_slot if pert is not None else -1
    offline_end = (pert.start_slot + pert.width_slots) if pert is not None else -1

    def _is_offline(agent_idx: int, t: int) -> bool:
        return offline_agent is not None and agent_idx == offline_agent and offline_start <= t < offline_end

    def _active_urgent_count(t: int) -> int:
        return sum(1 for a in range(cfg.num_agents) if free_at[a] > t and active_task[a] == "urgent")

    def _record_frame(t: int) -> None:
        overdue_open = sum(1 for arr in urgent_q if (t - arr) >= deadline_slots)
        agent_snap = []
        for a in range(cfg.num_agents):
            if free_at[a] <= t:
                active_task[a] = "idle"
            status = "offline" if _is_offline(a, t) and free_at[a] <= t else active_task[a]
            agent_snap.append(
                {
                    "id": a,
                    "label": f"A{a + 1}",
                    "status": status,
                    "finish_tick": free_at[a] if free_at[a] > t else None,
                    "skill": skills[a],
                    "closed": agent_closed[a],
                    "urgent_done": agent_urgent[a],
                    "points": round(agent_points[a], 2),
                }
            )
        frames.append(
            {
                "slot": t,
                "clock": clock_label(t),
                "routine_queue": len(routine_q),
                "urgent_queue": len(urgent_q),
                "urgent_overdue": overdue_open,
                "pending_urgent": pending_urgent,
                "active_urgent_resources": _active_urgent_count(t),
                "max_concurrent_urgent": cfg.max_concurrent_urgent,
                "agents": agent_snap,
            }
        )

    def settle(tick):
        for agent, urgent, reward in completions[tick]:
            if rng is not None and cfg.cooperation_mode == "team_shared_bonus" and urgent:
                for peer, record in enumerate(previous):
                    if record is not None:
                        values, action, start, duration, points = record
                        share = (reward - 1) / cfg.num_agents
                        credit = share * 0.9 ** (tick - start - duration)
                        previous[peer] = (values, action, start, duration, points + credit)
            agent_closed[agent] += 1
            agent_urgent[agent] += int(urgent)
            if cfg.cooperation_mode == "team_shared_bonus" and urgent:
                share = (reward - 1) / cfg.num_agents
                for peer in range(cfg.num_agents):
                    agent_points[peer] += share
                agent_points[agent] += 1
            else:
                agent_points[agent] += reward

    order = list(range(cfg.num_agents))
    for tick in range(slots):
        settle(tick)
        pending_urgent -= finished_urgent[tick]
        backlog.append(pending_urgent)
        for a in range(cfg.num_agents):
            if free_at[a] <= tick:
                active_task[a] = "idle"
        if trace and tick % 6 == 0 and tick + 6 <= slots:
            features.append(
                [
                    pending_urgent,
                    len(routine_q),
                    sum(max(0, t - tick) for t in free_at),
                    sum(arr_urgent[max(0, tick - 6) : tick]),
                    tick // 6,
                ]
            )

        routine_q.extend([tick] * arr_routine[tick])
        urgent_q.extend([tick] * arr_urgent[tick])
        pending_urgent += arr_urgent[tick]

        if cfg.num_agents == 2:
            first = shift.first[tick]
            order = (first, 1 - first)
        else:
            order_rng.shuffle(order)
        # Draw potential durations in agent order, independent of policy choices.
        durations = [
            (
                _effective_duration(urgent_base, skill, cfg.service_variability, dur_rng),
                _effective_duration(routine_base, skill, cfg.service_variability, dur_rng),
            )
            for skill in skills
        ]
        for agent in order:
            if free_at[agent] > tick or _is_offline(agent, tick):
                continue
            u_dur, r_dur = durations[agent]
            last_timely_age = deadline_slots - u_dur
            resource_ok = (
                cfg.max_concurrent_urgent is None or _active_urgent_count(tick) < cfg.max_concurrent_urgent
            )
            can_start_urgent = bool(urgent_q) and (tick + u_dur <= slots) and resource_ok
            can_start_routine = bool(routine_q) and (tick + r_dur <= slots)
            if not can_start_routine and not can_start_urgent:
                continue

            choice = can_start_urgent and can_start_routine
            late = bool(urgent_q) and tick - urgent_q[0] > last_timely_age
            blocked = bool(urgent_q) and tick + u_dur <= slots and not resource_ok
            if decision is not None:
                take_urgent = can_start_urgent and (
                    not can_start_routine
                    or decision(agent, routine_q, urgent_q, tick, free_at, slots, last_timely_age)
                )
            elif action_fn is not None:
                take_urgent = bool(
                    can_start_urgent
                    and (not can_start_routine or action_fn(agent, routine_q, urgent_q, tick, free_at, slots))
                )
            else:
                take_urgent, values = select_action(
                    policy,
                    agent,
                    tables,
                    routine_q if can_start_routine else (),
                    urgent_q,
                    tick,
                    can_start_urgent,
                    last_timely_age,
                    slots=slots,
                    routine_slots=r_dur,
                    urgent_slots=u_dur,
                    deadline_slots=deadline_slots,
                )
                if rng is not None:
                    learn(previous[agent], tick, values[int(take_urgent)])
                    if choice and rng.random() < epsilon:
                        take_urgent = rng.random() < 0.5
                if not can_start_routine and take_urgent is False:
                    continue

            duration = u_dur if take_urgent else r_dur
            end = tick + duration
            if take_urgent:
                arrived = urgent_q.popleft()
                on_time = (end - arrived) <= deadline_slots
                reward = compute_reward(True, on_time, policy)
                timely += int(on_time)
                urgent_done += 1
                finished_urgent[end] += 1
                active_task[agent] = "urgent"
            else:
                arrived = routine_q.popleft()
                on_time = None
                reward = compute_reward(False, False, policy)
                active_task[agent] = "routine"

            free_at[agent] = end
            closed += 1
            total_reward += reward
            agent_busy_slots[agent] += duration
            completions[end].append((agent, take_urgent, reward))
            if rng is not None:
                own = 1 if cfg.cooperation_mode == "team_shared_bonus" and take_urgent else reward
                previous[agent] = (values, int(take_urgent), tick, duration, own)
            if event_log is None and replay is None:
                continue
            events.append(
                ShiftEvent(
                    tick=tick,
                    agent=agent,
                    action="urgent" if take_urgent else "routine",
                    arrived_slot=arrived,
                    finish_tick=end,
                    duration_slots=duration,
                    on_time=on_time,
                    reward=reward,
                    routine_queue=len(routine_q),
                    urgent_queue=len(urgent_q),
                    both_feasible=choice,
                    late_if_urgent=late,
                    resource_blocked=blocked,
                )
            )

        if replay is not None:
            _record_frame(tick)

    pending_urgent -= finished_urgent[slots]
    backlog.append(pending_urgent)
    settle(slots)
    if replay is not None:
        _record_frame(slots)

    routine_total = sum(arr_routine)
    urgent_total = sum(arr_urgent)
    routine_left = len(routine_q)
    if closed + backlog[-1] + routine_left != routine_total + urgent_total:
        raise RuntimeError("Queue conservation check failed during replay")

    if rng is not None:
        for record in previous:
            learn(record, slots, 0)
    if event_log is not None:
        event_log.extend(events)
    if replay is None:
        return (closed, timely, urgent_total, urgent_done, routine_left), backlog if trace else [], features
    utilization = [round(b / slots, 3) for b in agent_busy_slots]
    replay.update(
        {
            "policy": {
                "key": policy.key,
                "name": policy.name,
                "timely": policy.timely,
                "overdue": policy.overdue,
            },
            "config": cfg.model_dump(),
            "slots": slots,
            "clock_labels": [clock_label(i) for i in range(slots + 1)],
            "arrivals_routine": arr_routine,
            "arrivals_urgent": arr_urgent,
            "urgent_backlog": backlog,
            "summary": {
                "closed": closed,
                "timely": timely,
                "urgent_total": urgent_total,
                "urgent_done": urgent_done,
                "urgent_left": backlog[-1],
                "routine_total": routine_total,
                "routine_left": routine_left,
                "urgent_resolved_pct": round(100 * urgent_done / urgent_total, 2) if urgent_total else 100.0,
                "timely_pct": round(100 * timely / urgent_total, 2) if urgent_total else 100.0,
                "total_reward": round(total_reward, 2),
                "mean_utilization": round(sum(agent_busy_slots) / (slots * cfg.num_agents), 3),
                "agent_utilization": utilization,
                "agent_points": [round(p, 2) for p in agent_points],
            },
            "frames": frames,
            "events": [e.to_dict() for e in events],
        }
    )
