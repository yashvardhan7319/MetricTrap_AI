"""High-level configurable multi-agent simulation engine with 2D frame snapshots."""
from collections import deque
from random import Random

from ..config import Environment, SimulationConfig
from .agent import Policy
from .events import ShiftEvent
from .rewards import compute_reward
from .scheduler import select_action
from .task import SLOTS, Shift, clock_label
from .workload import make_shifts, partitions, reschedule


def _effective_duration(base_slots: int, skill: float, variability: str, rng: Random) -> int:
    scaled = max(1, round(base_slots / skill))
    if variability == "bounded_stochastic" and scaled >= 2:
        delta = rng.choice((-1, 0, 1))
        return max(1, scaled + delta)
    return scaled


def _build_multi_agent_arrivals(
    *,
    scenario: str,
    seed: int,
    tickets: int,
    urgent_pct: int,
    config: SimulationConfig,
    shift_index: int,
    challenge_window: tuple[int, int] | None,
) -> tuple[list[int], list[int], list[list[int]]]:
    slots = config.shift_minutes // 10
    _, _, test_pool = partitions()
    rng = Random(seed + 9000000)
    env = Environment(urgent_minutes=config.urgent_minutes, deadline_minutes=config.deadline_minutes)
    batch = make_shifts(test_pool, rng, shift_index + 1, tickets, urgent_pct, env)
    base_scenario = "typical" if scenario == "challenge" else scenario
    if base_scenario not in batch:
        raise ValueError(f"Unknown scenario: {scenario}")
    base_shift: Shift = batch[base_scenario][shift_index]
    if scenario == "challenge":
        start, width = challenge_window or (36, 3)
        base_shift = reschedule(base_shift, start, width, seed + 12000000 + shift_index)

    routine = [0] * slots
    urgent = [0] * slots
    copy_len = min(slots, SLOTS)
    for t in range(copy_len):
        routine[t] = base_shift.routine[t]
        urgent[t] = base_shift.urgent[t]

    # Apply bounded mid-shift workload perturbation if configured
    pert = config.perturbation
    if pert is not None:
        p_rng = Random(seed + 15000000 + shift_index)
        end_slot = min(slots - 1, pert.start_slot + pert.width_slots)
        span_start = min(pert.start_slot, max(0, end_slot - 1))
        if end_slot > span_start:
            for _ in range(pert.extra_urgent):
                urgent[p_rng.randrange(span_start, end_slot)] += 1
            for _ in range(pert.extra_routine):
                routine[p_rng.randrange(span_start, end_slot)] += 1

    # Deterministic randomized agent turn order per slot
    order_rng = Random(seed + 16000000 + shift_index)
    orders = []
    for t in range(slots):
        if config.num_agents == 2 and t < SLOTS:
            first = base_shift.first[t]
            orders.append([first, 1 - first])
        else:
            perm = list(range(config.num_agents))
            order_rng.shuffle(perm)
            orders.append(perm)
    return routine, urgent, orders


class SimulationEngine:
    """Run deterministic 2-agent or configurable N-agent shifts with 2D frame inspection."""

    def replay_shift(
        self,
        *,
        policy: Policy,
        tables=None,
        action_fn=None,
        scenario: str = "typical",
        seed: int = 42,
        tickets: int = 66,
        urgent_pct: int = 15,
        environment: Environment = Environment(),
        sim_config: SimulationConfig | None = None,
        shift_index: int = 0,
        challenge_window: tuple[int, int] | None = None,
    ) -> dict:
        cfg = sim_config or SimulationConfig(
            num_agents=2,
            urgent_minutes=environment.urgent_minutes,
            deadline_minutes=environment.deadline_minutes,
        )
        skills = cfg.resolved_skills()
        slots = cfg.shift_minutes // 10
        routine_base = cfg.routine_minutes // 10
        urgent_base = cfg.urgent_minutes // 10
        deadline_slots = cfg.deadline_minutes // 10
        last_timely_age = deadline_slots - urgent_base

        arr_routine, arr_urgent, orders = _build_multi_agent_arrivals(
            scenario=scenario,
            seed=seed,
            tickets=tickets,
            urgent_pct=urgent_pct,
            config=cfg,
            shift_index=shift_index,
            challenge_window=challenge_window,
        )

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
        dur_rng = Random(seed + 17000000 + shift_index)

        pert = cfg.perturbation
        offline_agent = pert.offline_agent if pert is not None else None
        offline_start = pert.start_slot if pert is not None else -1
        offline_end = (pert.start_slot + pert.width_slots) if pert is not None else -1

        def _is_offline(agent_idx: int, t: int) -> bool:
            return offline_agent is not None and agent_idx == offline_agent and offline_start <= t < offline_end

        def _active_urgent_count(t: int) -> int:
            return sum(1 for a in range(cfg.num_agents) if free_at[a] > t and active_task[a] == "urgent")

        def _record_frame(t: int) -> None:
            overdue_open = sum(1 for arr in urgent_q if (t - arr) > last_timely_age)
            agent_snap = []
            for a in range(cfg.num_agents):
                if free_at[a] <= t:
                    active_task[a] = "idle"
                status = "offline" if _is_offline(a, t) and free_at[a] <= t else active_task[a]
                agent_snap.append({
                    "id": a,
                    "label": f"A{a + 1}",
                    "status": status,
                    "finish_tick": free_at[a] if free_at[a] > t else None,
                    "skill": skills[a],
                    "closed": agent_closed[a],
                    "urgent_done": agent_urgent[a],
                    "points": round(agent_points[a], 2),
                })
            frames.append({
                "slot": t,
                "clock": clock_label(t),
                "routine_queue": len(routine_q),
                "urgent_queue": len(urgent_q),
                "urgent_overdue": overdue_open,
                "pending_urgent": pending_urgent,
                "active_urgent_resources": _active_urgent_count(t),
                "max_concurrent_urgent": cfg.max_concurrent_urgent,
                "agents": agent_snap,
            })

        for tick in range(slots):
            pending_urgent -= finished_urgent[tick]
            backlog.append(pending_urgent)
            for a in range(cfg.num_agents):
                if free_at[a] <= tick:
                    active_task[a] = "idle"
                else:
                    agent_busy_slots[a] += 1

            routine_q.extend([tick] * arr_routine[tick])
            urgent_q.extend([tick] * arr_urgent[tick])
            pending_urgent += arr_urgent[tick]

            for agent in orders[tick]:
                if free_at[agent] > tick or _is_offline(agent, tick):
                    continue
                u_dur = _effective_duration(urgent_base, skills[agent], cfg.service_variability, dur_rng)
                r_dur = _effective_duration(routine_base, skills[agent], cfg.service_variability, dur_rng)
                resource_ok = (
                    cfg.max_concurrent_urgent is None
                    or _active_urgent_count(tick) < cfg.max_concurrent_urgent
                )
                can_start_urgent = bool(urgent_q) and (tick + u_dur <= slots) and resource_ok
                can_start_routine = bool(routine_q) and (tick + r_dur <= slots)
                if not can_start_routine and not can_start_urgent:
                    continue

                if action_fn is not None:
                    take_urgent = bool(
                        can_start_urgent
                        and (not can_start_routine or action_fn(agent, routine_q, urgent_q, tick, free_at, slots))
                    )
                else:
                    take_urgent, _ = select_action(
                        policy,
                        agent,
                        tables,
                        routine_q if can_start_routine else (),
                        urgent_q,
                        tick,
                        can_start_urgent,
                        last_timely_age,
                        routine_slots=r_dur,
                        urgent_slots=u_dur,
                        deadline_slots=deadline_slots,
                    )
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
                    agent_urgent[agent] += 1
                    finished_urgent[end] += 1
                    active_task[agent] = "urgent"
                else:
                    arrived = routine_q.popleft()
                    on_time = None
                    reward = compute_reward(False, False, policy)
                    active_task[agent] = "routine"

                free_at[agent] = end
                closed += 1
                agent_closed[agent] += 1
                total_reward += reward
                if cfg.cooperation_mode == "team_shared_bonus" and take_urgent and reward > 1:
                    bonus = reward - 1
                    agent_points[agent] += 1.0
                    share = bonus / cfg.num_agents
                    for peer in range(cfg.num_agents):
                        agent_points[peer] += share
                else:
                    agent_points[agent] += float(reward)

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
                    )
                )

            _record_frame(tick)

        pending_urgent -= finished_urgent[slots]
        backlog.append(pending_urgent)
        _record_frame(slots)

        routine_total = sum(arr_routine)
        urgent_total = sum(arr_urgent)
        routine_left = len(routine_q)
        if closed + backlog[-1] + routine_left != routine_total + urgent_total:
            raise RuntimeError("Queue conservation check failed during replay")

        utilization = [round(b / slots, 3) for b in agent_busy_slots]
        return {
            "policy": {
                "key": policy.key,
                "name": policy.name,
                "timely": policy.timely,
                "overdue": policy.overdue,
            },
            "config": cfg.model_dump(),
            "scenario": scenario,
            "seed": seed,
            "shift_index": shift_index,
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
                "mean_utilization": round(sum(utilization) / len(utilization), 3),
                "agent_utilization": utilization,
                "agent_points": [round(p, 2) for p in agent_points],
            },
            "frames": frames,
            "events": [e.to_dict() for e in events],
        }
