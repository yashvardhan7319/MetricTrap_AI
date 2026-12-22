from unittest import TestCase
from random import Random

import numpy as np

from metrictrap.config import Environment
from metrictrap.ml.evaluation.generalization import stress_holdout, verify_chronological_split
from metrictrap.ml.reinforcement_learning.ppo import _ActorCritic, DISCOUNT, compute_gae
from metrictrap.ml.world_model.trainer import collect_multidim_sequences, _rollout_2step_urgent_mae
from metrictrap.simulation.workload import make_shifts, partitions
from metrictrap.simulation.agent import Policy
from metrictrap.simulation.engine import SimulationEngine, simulate
from metrictrap.simulation.task import Shift


class ReliabilityTests(TestCase):
    def test_positive_advantage_increases_action_probability(self):
        model = _ActorCritic(3, 3, 4, np.random.default_rng(1))
        obs = np.zeros((2, 3), dtype=np.float32)
        old = model.policy_probs(obs)
        model.ppo_update(
            obs,
            obs,
            np.array([0, 1]),
            np.log(old.diagonal()),
            np.array([1.0, -1.0]),
            np.zeros(2),
            epochs=1,
            ent_coef=0.0,
        )
        self.assertGreater(model.policy_probs(obs)[0, 0], old[0, 0])

    def test_gae_discounts_elapsed_slots_and_keeps_terminal_reward(self):
        _, returns = compute_gae([0, 4], [2, 1], gae_lambda=1, durations=[3, 1])
        np.testing.assert_allclose(returns, [4 * DISCOUNT**3, 4], rtol=1e-6)

    def test_forecast_does_not_copy_future_state(self):
        x = np.zeros((1, 2, 7))
        x[:, 1, :] = 1000
        observed = []

        def predict(inputs):
            observed.append(inputs.copy())
            return np.ones((*inputs.shape[:2], 4))

        self.assertEqual(_rollout_2step_urgent_mae(predict, x, np.zeros((1, 2, 4))), 1)
        self.assertEqual(observed[-1].shape, (1, 2, 7))
        self.assertLessEqual(observed[-1].max(), 1)

    def test_utilization_uses_previous_hour(self):
        shifts = make_shifts(partitions()[2], Random(99), 2, 100, 15, Environment(num_agents=3))["burst"]
        x, y = collect_multidim_sequences(Policy("priority", "Priority"), None, shifts)
        np.testing.assert_array_equal(x[:, 1:, 2], y[:, :-1, 3])
        self.assertTrue(np.all((y[:, :, 3] >= 0) & (y[:, :, 3] <= 1)))

    def test_held_out_arrivals_without_resampling(self):
        # Keep historical counts intact. Urgency and agent order are synthetic.
        days = partitions()[2]
        self.assertEqual(len(days), 13)
        rng = Random(73)
        for day in days:
            counts = day["counts"]
            urgent = tuple(sum(rng.randrange(100) < 15 for _ in range(n)) for n in counts)
            routine = tuple(n - u for n, u in zip(counts, urgent))
            shift = Shift(routine, urgent, tuple(rng.randrange(2) for _ in counts))
            for key in ("priority", "fifo"):
                with self.subTest(day=day.get("date"), policy=key):
                    replay = {}
                    simulate(shift, Policy(key, key), None, replay=replay)
                    summary = replay["summary"]
                    self.assertEqual(summary["urgent_done"] + summary["urgent_left"], sum(urgent))
                    self.assertEqual(
                        summary["closed"] + summary["routine_left"] + summary["urgent_left"],
                        sum(counts),
                    )
                    self.assertLessEqual(summary["timely"], summary["urgent_done"])

    def test_big_desk_and_independent_synthetic_stress(self):
        self.assertTrue(verify_chronological_split())
        env = Environment(num_agents=20, shift_minutes=720, service_variability="bounded_stochastic")
        shifts = stress_holdout(13000042, 3, 500, 35, env)
        self.assertIsNone(env.arrival_counts)
        self.assertEqual(shifts[0].environment.max_concurrent_urgent, 1)
        self.assertEqual(shifts, stress_holdout(13000042, 3, 500, 35, env))
        run = SimulationEngine().replay_shift(
            policy=Policy("priority", "Priority"), tickets=500, urgent_pct=35, sim_config=env
        )
        self.assertEqual(len(run["frames"]), 73)
        self.assertEqual(len(run["frames"][-1]["agents"]), 20)
        self.assertEqual(sum(a["closed"] for a in run["frames"][-1]["agents"]), run["summary"]["closed"])
