"""Regression checks for data separation, independent dynamics and frozen inference."""

import copy
from random import Random
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from metrictrap.config import Environment, WorkloadPerturbation
from metrictrap.ml.detection.anomaly_detection import _trace_features
from metrictrap.ml.detection.detector_model import infer, load_detector
from metrictrap.ml.evaluation.datasets import FEATURE_NAMES, check_disjoint, parse_labelled_csv, parse_timing_csv, public_datasets
from metrictrap.ml.evaluation.reliability import _prefix_features, evaluate_independent, train_reliable_detectors
from metrictrap.simulation.agent import Policy
from metrictrap.simulation.engine import shift_arrivals
from metrictrap.simulation.environment import play
from metrictrap.simulation.independent import run_independent
from metrictrap.simulation.workload import make_shifts, partitions


class IndependentValidationTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.development, cls.models = train_reliable_detectors(seed=42, train_shifts=50, eval_shifts=20)

    def test_perturbed_arrivals_in_detector_features(self):
        env = Environment(perturbation=WorkloadPerturbation(start_slot=0, width_slots=1, extra_urgent=10))
        shifts = make_shifts(partitions()[0], Random(42), 1, 66, 15, env)
        shift = shifts["burst"][0]
        self.assertEqual(shift.base_shift_id, shifts["typical"][0].base_shift_id)
        self.assertEqual(shift.base_shift_id, shifts["volume"][0].base_shift_id)
        self.assertTrue(shift.source_date)
        events = []
        totals = play(shift, Policy("priority", "Urgent first"), None, trace=False, event_log=events)[0]
        self.assertEqual(_trace_features(shift, totals, events)[5], totals[2])
        self.assertEqual(totals[2], sum(shift.urgent) + 10)

    def test_independent_simulation_conserves_tickets(self):
        env = Environment(num_agents=3, max_concurrent_urgent=1,
                          perturbation=WorkloadPerturbation(start_slot=8, width_slots=3, offline_agent=1))
        shift = make_shifts(partitions()[0], Random(1), 1, 100, 25, env)["burst"][0]
        routine, urgent = shift_arrivals(shift)
        for policy in ("urgent_first", "oldest", "aging", "shortest", "random"):
            with self.subTest(policy=policy):
                totals, events = run_independent(shift, policy)
                closed, timely, total_urgent, urgent_done, routine_left = totals
                self.assertEqual(closed + routine_left + total_urgent - urgent_done, sum(routine) + sum(urgent))
                self.assertLessEqual(timely, urgent_done)
                self.assertEqual(len(events), closed)
                self.assertTrue(all(e.finish_tick <= len(routine) for e in events))
                self.assertFalse(any(e.agent == 1 and 8 <= e.tick < 11 for e in events))
                self.assertEqual((totals, events), run_independent(shift, policy))

    def test_group_split_and_dataset_contract(self):
        groups = self.development["groups"]
        check_disjoint(*groups.values())
        with self.assertRaises(ValueError):
            check_disjoint(["same"], ["same"])
        with self.assertRaises(ValueError):
            parse_timing_csv("date,slot,count\n2025-01-01,0,1\n2025-01-01,0,2", "duplicate")
        datasets = public_datasets()
        self.assertGreaterEqual(len(datasets), 2)
        self.assertEqual({d["source"] for d in datasets}, {"bpi2013", "bpi2014"})
        self.assertTrue(all(len(d["days"]) >= 2 for d in datasets))

    def test_checkpoint_roundtrip_and_digest(self):
        checkpoint = self.models["robust_detector"]
        x = np.zeros((2, len(FEATURE_NAMES)))
        for first, second in zip(infer(checkpoint, x), infer(copy.deepcopy(checkpoint), x)):
            np.testing.assert_array_equal(first, second)
        modified = copy.deepcopy(checkpoint)
        modified["threshold"] = 0.99
        with self.assertRaisesRegex(ValueError, "digest"):
            load_detector(modified)

    def test_external_labelled_contract(self):
        head = ",".join(["group_id", "observation_id", *FEATURE_NAMES, "label"])
        vector = ",".join(["0"] * 14)
        text = head + "\na,a1," + vector + ",0\nb,b1," + vector + ",1"
        data = parse_labelled_csv(text, "independent", "Synthetic unit fixture")
        self.assertEqual(data["features"].shape, (2, 14))
        self.assertEqual(data["labels"].tolist(), [0, 1])
        with self.assertRaises(ValueError):
            parse_labelled_csv(text + "\na,a1," + vector + ",0", "independent", "Fixture")

    def test_early_warning_features_ignore_future_events(self):
        shift = make_shifts(partitions()[0], Random(7), 1, 66, 15)["typical"][0]
        _, events = run_independent(shift, "random")
        first, _ = _prefix_features(shift, events)
        second, _ = _prefix_features(shift, [event for event in events if event.tick < len(shift.urgent) // 2])
        np.testing.assert_array_equal(first, second)

    def test_evaluation_is_inference_only(self):
        # Run the real packaged external datasets without allowing any candidate fitting.
        with (
            patch("metrictrap.ml.evaluation.reliability._candidate", side_effect=AssertionError("fit requested")),
            patch("metrictrap.ml.evaluation.reliability._select_classifier", side_effect=AssertionError("fit requested")),
        ):
            result = evaluate_independent(self.models)
        self.assertEqual(len(result["evaluations"]), 6)
        for row in result["evaluations"]:
            for metrics in row["models"].values():
                self.assertEqual(sum(metrics["confusion"].values()), row["sample_count"])
                self.assertEqual(len(metrics["predictions"]), row["sample_count"])
                self.assertLessEqual(metrics["coverage"], 1)
                self.assertEqual(len(metrics["accuracy_ci95"]), 2)
