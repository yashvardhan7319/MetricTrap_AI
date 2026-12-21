"""Phase 2 verification tests: multi-agent desk, skills, resources, perturbations, CSV import."""
import unittest

from metrictrap.config import SimulationConfig, WorkloadPerturbation
from metrictrap.simulation.agent import Policy
from metrictrap.simulation.engine import SimulationEngine
from metrictrap.simulation.workload import parse_arrival_csv


class MultiAgentSimulationTests(unittest.TestCase):
    def setUp(self):
        self.engine = SimulationEngine()

    def test_multi_agent_conservation_and_determinism(self):
        for n_agents in (1, 2, 5, 10):
            cfg = SimulationConfig(num_agents=n_agents, shift_minutes=480)
            a = self.engine.replay_shift(policy=Policy("priority", "Urgent first"), sim_config=cfg, scenario="burst", seed=42)
            b = self.engine.replay_shift(policy=Policy("priority", "Urgent first"), sim_config=cfg, scenario="burst", seed=42)
            self.assertEqual(a, b)
            s = a["summary"]
            self.assertEqual(s["closed"] + s["urgent_left"] + s["routine_left"], s["routine_total"] + s["urgent_total"])
            self.assertEqual(len(a["frames"]), 49)
            self.assertEqual(len(a["frames"][0]["agents"]), n_agents)

    def test_resource_cap_never_exceeded(self):
        cfg = SimulationConfig(num_agents=6, max_concurrent_urgent=2)
        res = self.engine.replay_shift(policy=Policy("priority", "Urgent first"), sim_config=cfg, scenario="burst", seed=42)
        for frame in res["frames"]:
            self.assertLessEqual(frame["active_urgent_resources"], 2)

    def test_perturbation_and_offline_agent(self):
        base_cfg = SimulationConfig(num_agents=3)
        pert_cfg = SimulationConfig(
            num_agents=3,
            perturbation=WorkloadPerturbation(start_slot=12, width_slots=6, extra_urgent=8, extra_routine=5, offline_agent=0),
        )
        base = self.engine.replay_shift(policy=Policy("priority", "Urgent first"), sim_config=base_cfg, scenario="typical", seed=42)
        pert = self.engine.replay_shift(policy=Policy("priority", "Urgent first"), sim_config=pert_cfg, scenario="typical", seed=42)
        self.assertEqual(pert["summary"]["urgent_total"], base["summary"]["urgent_total"] + 8)
        self.assertEqual(pert["summary"]["routine_total"], base["summary"]["routine_total"] + 5)
        for ev in pert["events"]:
            if ev["agent"] == 0:
                self.assertFalse(12 <= ev["tick"] < 18)

    def test_agent_skills_and_cooperation_mode(self):
        cfg = SimulationConfig(
            num_agents=3,
            agent_skills=[0.5, 1.0, 2.0],
            cooperation_mode="team_shared_bonus",
            service_variability="bounded_stochastic",
        )
        res = self.engine.replay_shift(policy=Policy("priority", "Urgent first", 4, 2), sim_config=cfg, scenario="burst", seed=99)
        self.assertAlmostEqual(sum(res["summary"]["agent_points"]), res["summary"]["total_reward"], places=1)
        self.assertEqual(len(res["summary"]["agent_utilization"]), 3)

    def test_all_four_rule_baselines(self):
        for key, name in (("priority", "Urgent first"), ("fifo", "FIFO"), ("edf", "EDF"), ("sjf", "SJF")):
            res = self.engine.replay_shift(policy=Policy(key, name), scenario="burst", seed=42)
            s = res["summary"]
            self.assertEqual(s["closed"] + s["urgent_left"] + s["routine_left"], s["routine_total"] + s["urgent_total"])

    def test_csv_arrival_profile_import(self):
        csv_text = "slot,count\n0,5\n6,10\n12,15\n"
        parsed = parse_arrival_csv(csv_text)
        self.assertEqual(parsed["total_arrivals"], 30)
        self.assertEqual(parsed["counts"][6], 10)
        self.assertAlmostEqual(sum(parsed["weights"]), 1.0, places=5)
        with self.assertRaises(ValueError):
            parse_arrival_csv("slot,count\n50,1\n")
        with self.assertRaises(ValueError):
            parse_arrival_csv("slot,count\n0,-3\n")
