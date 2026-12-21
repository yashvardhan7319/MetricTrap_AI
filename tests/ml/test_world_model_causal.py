"""Phase 5 tests: multi-dim world models (Persistence, Ridge, GBDT, GRU), conformal coverage, and causal analysis."""
from random import Random
import unittest

from metrictrap.ml.causal.effect_estimation import estimate_heterogeneous_effects
from metrictrap.ml.reinforcement_learning.q_learning import train as train_q
from metrictrap.ml.world_model.trainer import benchmark_world_models
from metrictrap.simulation.agent import Policy
from metrictrap.simulation.workload import make_shifts, partitions


class WorldModelCausalTests(unittest.TestCase):
    def test_multidim_world_model_benchmark(self):
        res = benchmark_world_models(policy_key="deadline", seed=42, train_shifts=40, eval_shifts=25)
        names = [m["model"] for m in res["models"]]
        self.assertEqual(names, ["persistence", "ridge", "gbdt", "gru"])
        for m in res["models"]:
            self.assertGreaterEqual(m["id_1step"]["urgent_mae"], 0.0)
            self.assertGreaterEqual(m["ood_1step"]["urgent_mae"], 0.0)
            self.assertGreaterEqual(m["id_2step_urgent_mae"], 0.0)
            self.assertTrue(0.0 <= m["coverage_90_id"]["overall_coverage"] <= 1.0)
            self.assertTrue(0.0 <= m["coverage_90_ood"]["overall_coverage"] <= 1.0)

    def test_heterogeneous_counterfactual_effects(self):
        train_days, _, test_days = partitions()
        tr = make_shifts(train_days, Random(42), 100, 66, 15)["typical"]
        te = make_shifts(test_days, Random(99), 40, 66, 15)["burst"]
        pa = Policy("deadline", "Deadline bonus", 4, 0)
        pb = Policy("custom", "+4/+2", 4, 2)
        qa = train_q(pa, tr, 42)
        qb = train_q(pb, tr, 43)
        res = estimate_heterogeneous_effects(pa, qa, pb, qb, te)
        self.assertEqual(res["overall"]["matched_shifts"], 40)
        self.assertEqual(len(res["overall"]["delta_urgent_resolved_pp"]), 3)
        self.assertEqual(len(res["overall"]["mean_backlog_diff_curve"]), 49)
        self.assertIsNotNone(res["light_load"])
        self.assertIsNotNone(res["heavy_load"])
