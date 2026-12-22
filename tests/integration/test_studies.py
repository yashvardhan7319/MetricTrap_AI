"""Exercise the saved study lifecycle with a non-default desk and independent checkpoints."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import time

from fastapi.testclient import TestClient

from metrictrap.api.app import create_app


class StudyTests(TestCase):
    def test_studies_replay_and_export(self):
        with (
            TemporaryDirectory() as directory,
            patch.dict("os.environ", METRICTRAP_DB=str(Path(directory) / "test.sqlite3")),
            TestClient(create_app()) as client,
        ):

            def submit(path, body):
                response = client.post(path, json=body)
                self.assertEqual(response.status_code, 202, response.text)
                job = response.json()["id"]
                deadline = time.monotonic() + 90
                while time.monotonic() < deadline:
                    row = client.get("/api/runs/" + job).json()
                    if row["status"] in ("failed", "completed", "interrupted"):
                        self.assertEqual(row["status"], "completed", row)
                        return job
                    time.sleep(0.15)
                self.fail(f"Timed out {job}")

            self.assertEqual(client.get("/api/missing").status_code, 404)
            self.assertEqual(
                client.post("/api/predictions/benchmark", json={"policy_key": "wrong"}).status_code, 422
            )
            parent = submit(
                "/api/runs",
                dict(
                    name="Custom study",
                    settings=dict(training=100, evaluation=50, runs=1, timely=8, overdue=-3, tickets=110),
                    environment=dict(
                        num_agents=3,
                        shift_minutes=250,
                        agent_skills=[0.8, 1.0, 1.2],
                        routine_minutes=20,
                        max_concurrent_urgent=2,
                        cooperation_mode="team_shared_bonus",
                        service_variability="bounded_stochastic",
                        arrival_counts=[1] * 42,
                    ),
                ),
            )
            base = "/api/runs/" + parent
            log = client.get(base + "/events").json()
            self.assertEqual(log[0]["status"], "queued")
            self.assertEqual(log[-1]["status"], "completed")
            self.assertTrue(any(item["stage"] == "Validating results" for item in log))
            report = client.get(base + "/report").json()
            self.assertEqual(len(report["policies"][0]["scenarios"]["burst"]["curve"]), 26)
            self.assertEqual(report["manifest"]["split_dates"], [])
            self.assertEqual(report["manifest"]["dataset_source"], "Custom CSV counts")
            self.assertEqual(report["settings"]["overdue"], -3)
            for policy in report["policies"]:
                result = client.post(
                    "/api/simulation/replay", json=dict(run_id=parent, policy_key=policy["key"])
                )
                self.assertEqual(result.status_code, 200, result.text[:100])
                replay = result.json()
                self.assertEqual(len(replay["frames"][0]["agents"]), 3)
                self.assertEqual(replay["policy"]["overdue"], policy["overdue"])
                self.assertEqual(replay["policy"]["timely"], policy["timely"])
            for kind in ("forecast", "optimizer", "analytics", "challenger", "tournament"):
                job = submit(
                    "/api/studies",
                    dict(
                        parent=parent,
                        kind=kind,
                        training_shifts=50,
                        eval_shifts=20,
                        runs=1,
                        policy_key="custom" if kind == "forecast" else "deadline",
                    ),
                )
                result = client.get("/api/runs/" + job + "/report").json()["result"]
                if kind == "forecast":
                    self.assertEqual(result["policy"], "custom")
                if kind == "challenger":
                    self.assertEqual([row["validation_budget"] for row in result["methods"]], [144] * 3)
            for model in ("q_learning", "double_dqn", "ppo", "mappo"):
                replay = client.post(
                    "/api/simulation/replay",
                    json=dict(run_id=parent, policy_key="custom", tournament_id=job, algorithm=model),
                )
                self.assertEqual(replay.status_code, 200, replay.text[:200])
            self.assertEqual(len(client.get("/api/runs").json()), 1)
            self.assertEqual(len(client.get("/api/studies/" + parent).json()), 5)
            self.assertEqual(len(client.get(base + "/export/json").json()["studies"]), 5)
            self.assertEqual(client.post("/api/studies", json={
                "parent": parent, "kind": "validation", "model_run": job,
            }).status_code, 409)
            detector_run = submit("/api/studies", dict(
                parent=parent, kind="reliability", training_shifts=50, eval_shifts=20,
            ))
            detector_models = client.get("/api/runs/" + detector_run + "/models").json()
            self.assertTrue({"legacy_detector", "robust_detector"}.issubset(detector_models))
            validated_run = submit("/api/studies", dict(
                parent=parent, kind="validation", model_run=detector_run,
                external_source="integration_fixture",
                external_csv="date,slot,count\n2025-01-01,0,41\n2025-01-02,1,51\n",
            ))
            validated = client.get("/api/runs/" + validated_run + "/report").json()
            self.assertEqual(validated["result"]["model_run"], detector_run)
            self.assertEqual(len(validated["result"]["evaluations"]), 8)
            self.assertEqual(validated["result"]["model_ids"]["robust_detector"],
                             detector_models["robust_detector"]["model_id"])
            self.assertIsNone(validated["manifest"]["study"]["external_csv"])
            self.assertEqual(len(client.get(base + "/export/json").json()["studies"]), 7)
            for fmt in ("pdf-technical", "docx-executive", "html-technical", "xlsx", "csv"):
                export = client.get(base + "/export/" + fmt)
                self.assertEqual(export.status_code, 200, fmt)
                if fmt == "html-technical":
                    self.assertIn("Additional analyses", export.text)
                    self.assertIn("Custom CSV", export.text)
                    self.assertIn("Frozen detector evaluation", export.text)
