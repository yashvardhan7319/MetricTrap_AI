"""Deterministic single-shift replay trace service using saved or rule policies."""
from ..config import SimulationConfig, WorkloadPerturbation
from ..simulation.agent import Policy, policies
from ..simulation.engine import SimulationEngine
from ..simulation.task import EXTENDED_RULES

_ENGINE = SimulationEngine()

EXTRA_RULE_POLICIES = {
    "edf": Policy("edf", "Earliest deadline"),
    "sjf": Policy("sjf", "Shortest job first"),
}


def replay_shift_trace(
    *,
    policy_key: str,
    scenario: str = "burst",
    seed: int = 42,
    tickets: int = 66,
    urgent_pct: int = 15,
    num_agents: int = 2,
    agent_skills: list[float] | None = None,
    shift_minutes: int = 480,
    routine_minutes: int = 10,
    urgent_minutes: int = 30,
    deadline_minutes: int = 60,
    max_concurrent_urgent: int | None = None,
    cooperation_mode: str = "independent",
    service_variability: str = "deterministic",
    perturbation: dict | None = None,
    shift_index: int = 0,
    run_id: str | None = None,
    store=None,
    challenge_window: tuple[int, int] | None = None,
) -> dict:
    pert_obj = WorkloadPerturbation(**perturbation) if perturbation else None
    sim_cfg = SimulationConfig(
        num_agents=num_agents,
        agent_skills=agent_skills,
        shift_minutes=shift_minutes,
        routine_minutes=routine_minutes,
        urgent_minutes=urgent_minutes,
        deadline_minutes=deadline_minutes,
        max_concurrent_urgent=max_concurrent_urgent,
        cooperation_mode=cooperation_mode,
        service_variability=service_variability,
        perturbation=pert_obj,
    )
    roster = {p.key: p for p in policies()}
    roster.update(EXTRA_RULE_POLICIES)
    if policy_key not in roster:
        raise ValueError(f"Unknown policy '{policy_key}'")
    policy = roster[policy_key]
    tables = None

    if policy_key not in EXTENDED_RULES:
        if run_id is None or store is None:
            raise ValueError(
                "Replaying a learned Q-learning policy requires a completed run_id with saved model checkpoints. "
                "Choose 'priority', 'fifo', 'edf', or 'sjf' for rule-only replay."
            )
        models = store.artifact(run_id, "models")
        if policy_key not in models:
            raise ValueError(f"Policy '{policy_key}' not found in run checkpoints.")
        tables = models[policy_key]["q_tables"][0]
        if challenge_window is None:
            report = store.artifact(run_id, "report")
            chosen = report["rounds"][-1][0]
            challenge_window = (chosen["start"], chosen["width"])

    return _ENGINE.replay_shift(
        policy=policy,
        tables=tables,
        scenario=scenario,
        seed=seed,
        tickets=tickets,
        urgent_pct=urgent_pct,
        sim_config=sim_cfg,
        shift_index=shift_index,
        challenge_window=challenge_window,
    )
