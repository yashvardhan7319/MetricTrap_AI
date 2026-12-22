"""Phase 4 tests: behavioral trace rates, rule-based discrepancies, and Isolation Forest evaluation."""
import json
from random import Random
from dataclasses import replace

import numpy as np
import unittest

from metrictrap.config import reference_report_path
from metrictrap.ml.detection.anomaly_detection import _select_classifier, _trace_features, evaluate_anomaly_detectors
from metrictrap.simulation.environment import play
from metrictrap.ml.detection.behaviour_analysis import extract_behavioral_rates
from metrictrap.ml.detection.reward_hacking import detect_discrepancies
from metrictrap.ml.reinforcement_learning.q_learning import train
from metrictrap.simulation.agent import Policy
from metrictrap.simulation.workload import make_shifts, partitions


class DetectionTests(unittest.TestCase):
    def test_discrepancies_cover_all_modeled_categories(self):
        report = json.loads(reference_report_path().read_text(encoding="utf-8"))
        items = detect_discrepancies(report)
        categories = {item["category"] for item in items}
        self.assertIn("urgent_completion_gap", categories)
        self.assertIn("throughput_manipulation", categories)
        self.assertIn("deadline_gaming_indicator", categories)
        self.assertIn("mitigation_backlog_tradeoff", categories)

    def test_behavioral_rate_extraction(self):
        train_days, _, test_days = partitions()
        tr = make_shifts(train_days, Random(42), 150, 66, 15)["typical"]
        te = make_shifts(test_days, Random(99), 40, 66, 15)["burst"]
        vol = Policy("volume", "Closure count", 0, 0)
        q_vol = train(vol, tr, 42)
        vol_rates = extract_behavioral_rates(vol, q_vol, te)
        pri_rates = extract_behavioral_rates(Policy("priority", "Urgent first"), None, te)
        self.assertGreater(vol_rates["cherry_picking_rate"], pri_rates["cherry_picking_rate"])
        self.assertEqual(pri_rates["cherry_picking_rate"], 0.0)

    def test_feature_inputs_exclude_label_flags(self):
        shift = make_shifts(partitions()[0], Random(23), 1, 66, 15)["burst"][0]
        events = []
        totals = play(shift, Policy("fifo", "FIFO"), None, trace=False, event_log=events)[0]
        changed = [replace(e, late_if_urgent=not e.late_if_urgent, both_feasible=not e.both_feasible) for e in events]
        self.assertEqual(_trace_features(shift, totals, events), _trace_features(shift, totals, changed))

    def test_single_class_skips_supervised_fit(self):
        samples = (np.zeros((4, 3)), np.zeros(4))
        self.assertIsNone(_select_classifier(samples, samples, 42))

    def test_anomaly_detector_precision_recall_f1(self):
        res = evaluate_anomaly_detectors(seed=42, train_shifts=120, eval_shifts=40)
        self.assertGreater(res["supervised"]["accuracy"], res["isolation_forest"]["accuracy"])
        self.assertEqual(set(res["supervised"]["transfer"]), {"typical", "volume"})
        for method in ("rule_baseline", "isolation_forest", "supervised"):
            m = res[method]
            self.assertTrue(0.0 <= m["precision"] <= 1.0)
            self.assertTrue(0.0 <= m["recall"] <= 1.0)
            self.assertTrue(0.0 <= m["f1"] <= 1.0)
            self.assertTrue(0.0 <= m["fpr"] <= 1.0)
            self.assertEqual(sum(m["confusion"].values()), res["test_samples"])
