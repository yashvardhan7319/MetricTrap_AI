import unittest
from unittest.mock import patch

from fastapi import HTTPException

from metrictrap.api.dependencies import training
from metrictrap.api.routes.experiments import run
from metrictrap.api.schemas.requests import Run


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.request = Run(tickets=55, urgent_pct=20, timely=4, overdue=2, seed=17)

    def test_rejects_concurrent_training(self):
        with training:
            with self.assertRaises(HTTPException) as raised:
                run(self.request)
            self.assertEqual(raised.exception.status_code, 409)
            self.assertTrue(training.locked())

    def test_invalid_input_releases_lock(self):
        self.request.tickets = -1
        with self.assertRaises(HTTPException) as raised:
            run(self.request)
        self.assertEqual(raised.exception.status_code, 422)
        self.assertFalse(training.locked())

    def test_unexpected_failure_releases_lock(self):
        with patch("metrictrap.services.experiment.experiment", side_effect=RuntimeError("interrupted")):
            with self.assertRaises(RuntimeError):
                run(self.request)
        self.assertFalse(training.locked())
