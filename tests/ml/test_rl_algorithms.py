"""Phase 3 tests: Double DQN, Independent PPO, MAPPO, checkpoints, and fair tournament."""

import unittest

from metrictrap.ml.reinforcement_learning.trainer import IMPLEMENTED_ALGORITHMS, run_rl_tournament


class RLAlgorithmTests(unittest.TestCase):
    def test_all_algorithms_train_and_benchmark_deterministically(self):
        res_a = run_rl_tournament(training_shifts=60, eval_shifts=30, runs=2, seed=42)
        res_b = run_rl_tournament(training_shifts=60, eval_shifts=30, runs=2, seed=42)
        # Deterministic evaluation scores across identical seeds
        scores_a = [(s["algorithm"], s["scenarios"]["burst"]["resolved"]) for s in res_a["standings"]]
        scores_b = [(s["algorithm"], s["scenarios"]["burst"]["resolved"]) for s in res_b["standings"]]
        self.assertEqual(scores_a, scores_b)
        algos = {s["algorithm"] for s in res_a["standings"]}
        for expected in (*IMPLEMENTED_ALGORITHMS, "priority", "fifo", "edf", "sjf"):
            self.assertIn(expected, algos)
        for row in res_a["standings"]:
            for sc in ("typical", "burst", "volume", "stress"):
                m = row["scenarios"][sc]
                self.assertTrue(0 <= m["timely"] <= m["resolved"] <= 100)
                self.assertGreaterEqual(m["routine"], 0)
            if row["algorithm"] in ("double_dqn", "ppo", "mappo"):
                self.assertGreater(len(row["learning_curve"]), 0)
