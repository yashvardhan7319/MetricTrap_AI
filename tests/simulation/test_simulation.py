"""Regression tests covering learning, time boundaries, conservation, and replay traces."""

from random import Random
import unittest

from metrictrap.ml.evaluation.benchmark import Settings, experiment
from metrictrap.ml.reinforcement_learning.q_learning import train
from metrictrap.simulation.agent import Policy
from metrictrap.simulation.engine import SimulationEngine
from metrictrap.simulation.environment import play
from metrictrap.simulation.task import Shift
from metrictrap.simulation.workload import make_shifts, partitions, reschedule


class QueueTests(unittest.TestCase):
    def test_chronological_split(self):
        a, b, c = partitions()
        self.assertLess(a[-1]["date"], b[0]["date"])
        self.assertLess(b[-1]["date"], c[0]["date"])

    def test_deadline_includes_the_sixth_slot(self):
        jobs = Shift((0,) * 48, (5,) + (0,) * 47, (0,) * 48)
        result, queue, _ = play(jobs, Policy("priority", "Urgent first"), None)
        self.assertEqual(result, (5, 4, 5, 5, 0))
        self.assertEqual([queue[i] for i in (0, 3, 6, 9, 48)], [0, 3, 1, 0, 0])

    def test_no_completion_after_closing(self):
        shift = Shift((0,) * 48, (0,) * 46 + (1, 0), (0,) * 48)
        scores, queue, _ = play(shift, Policy("fifo", "FIFO"), None)
        self.assertEqual(scores[3], 0)
        self.assertEqual(queue[-1], 1)

    def test_completion_at_closing(self):
        shift = Shift((0,) * 48, (0,) * 45 + (1, 0, 0), (0,) * 48)
        scores, queue, _ = play(shift, Policy("priority", "Urgent first"), None)
        self.assertEqual(scores[3], 1)
        self.assertEqual(queue[-1], 0)

    def test_reproducibility_and_conservation(self):
        days = make_shifts(partitions()[0], Random(123), 100, 66, 15)
        policy = Policy("train", "bonus", 4, 1)
        agents = train(policy, days["typical"], 23)
        self.assertEqual(agents, train(policy, days["typical"], 23))
        self.assertNotEqual(agents[0], agents[1])
        for shift, burst in zip(days["typical"], days["burst"]):
            for variant in (shift, burst, reschedule(shift, 12, 3, 87)):
                self.assertEqual(shift.routine, variant.routine)
                self.assertEqual(sum(shift.urgent), sum(variant.urgent))
                self.assertEqual(shift.first, variant.first)
                totals, queue, _ = play(variant, policy, agents)
                closed, timely, arrivals, done, routine = totals
                self.assertEqual(closed + queue[-1] + routine, sum(shift.routine) + arrivals)
                self.assertLessEqual(timely, done)
                self.assertLessEqual(closed + 2 * done, 96)
                self.assertGreaterEqual(min(queue), 0)
                self.assertEqual(len(queue), 49)

    def test_replay_engine_events_and_conservation(self):
        engine = SimulationEngine()
        trace = engine.replay_shift(policy=Policy("priority", "Urgent first"), scenario="burst", seed=42)
        s = trace["summary"]
        self.assertEqual(
            s["closed"] + s["urgent_left"] + s["routine_left"], s["routine_total"] + s["urgent_total"]
        )
        self.assertEqual(len(trace["events"]), s["closed"])
        self.assertEqual(len(trace["urgent_backlog"]), 49)

    def test_settings_bounds(self):
        for args in ({"urgent_pct": 101}, {"seed": 0}, {"overdue": -9}, {"runs": 0}):
            with self.assertRaises(ValueError):
                Settings(**args)

    def test_challenger_and_identical_incentives(self):
        result = experiment(Settings(timely=4, overdue=0, training=100, runs=1, evaluation=50))
        self.assertEqual([len(r) for r in result["rounds"]], [12, 6, 3, 2])
        self.assertEqual(result["policies"][1]["scenarios"], result["policies"][3]["scenarios"])
        for policy in result["policies"]:
            self.assertEqual(len(policy["scenarios"]), 4)
            for metrics in policy["scenarios"].values():
                self.assertEqual(len(metrics["predicted"]), 8)
                self.assertTrue(0 <= metrics["timely"] <= metrics["resolved"] <= 100)
        feasible = [r["key"] for r in result["validation"] if r["worst"] >= 90]
        self.assertEqual(result["selected"], feasible[0] if feasible else None)


if __name__ == "__main__":
    unittest.main()
