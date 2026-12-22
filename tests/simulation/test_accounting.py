import unittest
from metrictrap.config import SimulationConfig
from metrictrap.simulation.agent import Policy
from metrictrap.simulation.engine import SimulationEngine


class AccountingTests(unittest.TestCase):
    def test_work_and_finish_times(self):
        for minutes in (240, 480, 720):
            result = SimulationEngine().replay_shift(
                policy=Policy("priority", "Priority", 4, 2),
                sim_config=SimulationConfig(shift_minutes=minutes),
            )
            summary = result["summary"]
            self.assertEqual(summary["urgent_total"] + summary["routine_total"], 71)
            total = sum(e["duration_slots"] for e in result["events"])
            self.assertAlmostEqual(summary["mean_utilization"], total / (2 * result["slots"]), places=3)
            for frame in result["frames"]:
                finished = [e for e in result["events"] if e["finish_tick"] <= frame["slot"]]
                self.assertEqual(sum(a["closed"] for a in frame["agents"]), len(finished))
                self.assertEqual(
                    sum(a["points"] for a in frame["agents"]), sum(e["reward"] for e in finished)
                )
