"""Deterministic single-shift replay trace service using saved or rule policies."""

from ..config import SimulationConfig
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
    policy_key="priority",
    scenario="burst",
    seed=None,
    tickets=None,
    urgent_pct=None,
    shift_index=0,
    run_id=None,
    store=None,
    seed_index=0,
    challenge_window=None,
    tournament_id=None,
    algorithm=None,
    **overrides,
):
    report = store.artifact(run_id, "report") if run_id and store else {}
    if report and "settings" not in report:
        raise ValueError("Select the parent experiment")
    settings = report.get("settings", {})
    environment = report.get("manifest", {}).get("configuration", {}).get("environment", {})
    if "num_agents" in overrides and overrides["num_agents"] != environment.get("num_agents", 2):
        if policy_key not in EXTENDED_RULES:
            raise ValueError("Use the trained staffing level for checkpoint replay")
        overrides.setdefault("agent_skills", None)
    config = SimulationConfig.model_validate({**environment, **overrides})
    roster = {p.key: p for p in policies(settings.get("timely", 4), settings.get("overdue", 2))}
    roster.update(EXTRA_RULE_POLICIES)
    roster.update({f"late{n}": Policy(f"late{n}", f"Late bonus +{n}", 4, n) for n in (1, 2, 3)})
    if policy_key not in roster:
        raise ValueError(f"Unknown policy '{policy_key}'")
    policy = roster[policy_key]
    tables = None
    if report and challenge_window is None:
        chosen = report["rounds"][-1][0]
        challenge_window = (chosen["start"], chosen["width"])
    decision = None
    if tournament_id or algorithm:
        from ..ml.reinforcement_learning.trainer import checkpoint_decision

        if not tournament_id or not algorithm or not store or policy_key != "custom":
            raise ValueError("Choose a saved tournament and its custom policy")
        study = store.get(tournament_id)["configuration"]
        if study.get("parent") != (run_id or "reference") or study.get("kind") != "tournament":
            raise ValueError("Tournament belongs to another experiment")
        checkpoints = store.artifact(tournament_id, "models").get(algorithm, [])
        if seed_index >= len(checkpoints) or config.num_agents != environment.get("num_agents", 2):
            raise ValueError("Use the tournament staffing and a saved seed")
        if algorithm == "q_learning":
            tables = checkpoints[seed_index]
        else:
            decision = checkpoint_decision(checkpoints[seed_index])
    elif policy_key not in EXTENDED_RULES:
        if not report:
            raise ValueError("Open a completed run to replay trained policies.")
        models = store.artifact(run_id, "models")
        seeds = models.get(policy_key, {}).get("q_tables", [])
        if seed_index >= len(seeds):
            raise ValueError("Training seed unavailable in this checkpoint")
        tables = seeds[seed_index]
    return _ENGINE.replay_shift(
        policy=policy,
        tables=tables,
        decision=decision,
        scenario=scenario,
        sim_config=config,
        seed=seed or settings.get("seed", 42),
        tickets=tickets or settings.get("tickets", 66),
        urgent_pct=urgent_pct or settings.get("urgent_pct", 15),
        shift_index=shift_index,
        challenge_window=challenge_window,
    )
