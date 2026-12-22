"""Phase 6 tests: equal-budget challenger comparison, multi-objective Pareto optimizer, and hyperparameter tuning."""

import unittest

from metrictrap.ml.challenger.search import compare_challenger_methods
from metrictrap.ml.optimization.hyperparameters import tune_q_learning
from metrictrap.ml.optimization.reward_optimizer import multi_objective_optimize
from metrictrap.ml.optimization.objectives import optimistic_urgent_ceiling
from metrictrap.config import Environment
from metrictrap.simulation.task import Shift


class ChallengerOptimizerTests(unittest.TestCase):
    def test_challenger_methods_equal_budget_comparison(self):
        res = compare_challenger_methods(seed=42, budget_evaluations=96, eval_shifts=25)
        names = [m["method"] for m in res["methods"]]
        self.assertEqual(names, ["grid_search", "random_search", "adaptive_evolutionary"])
        for m in res["methods"]:
            self.assertEqual(m["validation_budget"], 96)
            self.assertIn("start_slot", m["best_scenario"])

    def test_multi_objective_pareto_and_infeasibility(self):
        infeasible = multi_objective_optimize(
            seed=42,
            min_urgent_resolved_pct=99.5,
            max_routine_backlog=0.5,
            training_shifts=80,
            eval_shifts=25,
        )
        self.assertIsNone(infeasible["recommended"])
        self.assertIsNotNone(infeasible["infeasibility_note"])
        self.assertGreater(len(infeasible["pareto_frontier"]), 0)
        self.assertEqual(len(infeasible["pareto_frontier"]), len(infeasible["held_out_pareto"]))

        feasible = multi_objective_optimize(
            seed=42,
            min_urgent_resolved_pct=30.0,
            max_routine_backlog=10.0,
            min_timely_pct=10.0,
            training_shifts=80,
            eval_shifts=25,
        )
        self.assertIsNotNone(feasible["recommended"])
        self.assertIsNone(feasible["infeasibility_note"])

    def test_hyperparameter_validation_tuning(self):
        rows = tune_q_learning(seed=42, training_shifts=80, val_shifts=25)
        self.assertEqual(len(rows), 3)
        self.assertGreaterEqual(rows[0]["val_resolved_pct"], rows[-1]["val_resolved_pct"])

    def test_optimistic_capacity_upper_bound(self):
        env = Environment(num_agents=2, shift_minutes=240, urgent_minutes=60, max_concurrent_urgent=1)
        shift = Shift((0,) * 24, (10,) + (0,) * 23, (0,) * 24, 6, 6, env)
        self.assertEqual(optimistic_urgent_ceiling([shift]), 40.0)
