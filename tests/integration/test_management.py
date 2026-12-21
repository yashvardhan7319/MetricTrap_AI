from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch

from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from metrictrap.config import Environment, Submission, Workload
from metrictrap.database.repositories import Store
from metrictrap.reporting.validation import validate
from metrictrap.simulation.agent import Policy
from metrictrap.simulation.environment import play
from metrictrap.simulation.task import Shift
from metrictrap.workers.executor import Supervisor
from metrictrap.workers.jobs import execute_run

SMALL = Submission(name="Short run", settings=Workload(training=100, evaluation=50, runs=1))


def wait_for(store, run_id, statuses, timeout=35):
    deadline = time.monotonic() + timeout
    row = None
    while time.monotonic() < deadline:
        row = store.get(run_id)
        if row["status"] in statuses:
            return row
        time.sleep(0.05)
    raise AssertionError(f"Timed out waiting for {statuses}: {row}")


class EnvironmentTests(unittest.TestCase):
    def test_configuration_validation(self):
        for values in (
            {"urgent_minutes": 15},
            {"deadline_minutes": 0},
            {"agents": 20},
            {"deadline_minutes": "60"},
        ):
            with self.assertRaises(ValidationError):
                Environment(**values)
        with self.assertRaises(ValidationError):
            Submission(name="   ")

    def test_duration_deadline_and_closing(self):
        zeros = (0,) * 48
        rule = Policy("priority", "Urgent first")
        for duration in (1, 3, 6):
            arrivals = tuple(int(t == 48 - duration) for t in range(48))
            shift = Shift(zeros, arrivals, zeros, duration, duration)
            self.assertEqual(play(shift, rule, None, trace=False), ((1, 1, 1, 1, 0), [], []))
            self.assertEqual(play(Shift(zeros, arrivals, zeros, duration, duration - 1), rule, None)[0][1], 0)


class ManagementTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "runs.sqlite3"
        self.db = Store(self.path)
        self.db.migrate()

    def test_schema_history_and_cancellation(self):
        self.db.migrate()
        run_id = self.db.submit(SMALL)
        with self.assertRaises(BlockingIOError):
            self.db.submit(SMALL, require_idle=True)
        with self.assertRaises(IntegrityError):
            self.db.execute("UPDATE runs SET status='completed' WHERE id=:id", id=run_id)
        with self.assertRaises(ValueError):
            self.db.artifact(run_id, "report")
        self.assertEqual(self.db.cancel(run_id)["status"], "cancelled")
        self.assertEqual(Store(self.path).get(run_id)["configuration"], SMALL.model_dump())
        self.assertEqual(self.db.history(1, 1), [])

    def test_worker_failure_and_recovery(self):
        run_id = self.db.submit(SMALL)
        self.db.execute("UPDATE runs SET status='running'")
        with patch("metrictrap.workers.jobs.experiment", side_effect=RuntimeError("training failed")), self.assertLogs(
            "metrictrap.workers.jobs"
        ):
            execute_run(self.path, run_id)
        self.assertEqual(self.db.get(run_id)["error"], "training failed")
        with self.assertRaises(ValueError):
            self.db.artifact(run_id, "models")
        self.db.execute("UPDATE runs SET status='running'")
        queued = self.db.submit(SMALL)
        self.db.recover()
        self.assertEqual(self.db.get(run_id)["status"], "interrupted")
        self.assertEqual(self.db.get(queued)["status"], "queued")

    def test_worker_lifecycle_and_replay(self):
        manager = Supervisor(self.path)
        manager.start()
        try:
            with self.assertRaises(sqlite3.OperationalError):
                Supervisor(self.path).start()
            first = self.db.submit(SMALL)
            wait_for(self.db, first, {"running"})
            self.db.cancel(first)
            wait_for(self.db, first, {"cancelled"})
            custom = SMALL.model_copy(update={"environment": Environment(urgent_minutes=20, deadline_minutes=30)})
            results = []
            for _ in range(2):
                run_id = self.db.submit(custom)
                self.assertEqual(wait_for(self.db, run_id, {"completed", "failed"})["status"], "completed")
                report = self.db.artifact(run_id, "report")
                metadata = report.pop("manifest")
                self.assertEqual(metadata["configuration"], custom.model_dump())
                self.assertEqual(metadata["seeds"]["learners"], [10000042])
                models = self.db.artifact(run_id, "models")
                self.assertEqual(len(models["deadline"]["q_tables"][0][0]), 48)
                self.assertEqual(len(models["deadline"]["ridge"]), 22)
                results.append((report, models))
            self.assertEqual(*results)
            validate(results[0][0], custom.settings)
            results[0][0]["policies"][0]["scenarios"]["burst"]["resolved"] = 101
            with self.assertRaises(ValueError):
                validate(results[0][0], custom.settings)
        finally:
            manager.close()
        self.assertEqual(Store(self.path).get(run_id)["status"], "completed")
