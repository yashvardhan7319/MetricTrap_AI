"""Live HTTP integration tests exercising FastAPI lifespan, SQLite worker, and endpoints."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import unittest

from fastapi.testclient import TestClient

from metrictrap.api.app import create_app


class LiveApiIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db_path = str(Path(self.temp.name) / "api_test.sqlite3")
        self.prev_db = os.environ.get("METRICTRAP_DB")
        os.environ["METRICTRAP_DB"] = self.db_path
        self.addCleanup(self._restore_env)

    def _restore_env(self):
        if self.prev_db is None:
            os.environ.pop("METRICTRAP_DB", None)
        else:
            os.environ["METRICTRAP_DB"] = self.prev_db

    def test_full_http_lifecycle_and_exports(self):
        app = create_app()
        with TestClient(app, base_url="http://127.0.0.1") as client:
            # TrustedHostMiddleware rejects untrusted host
            bad_host = client.get("/api/health", headers={"host": "evil.example.com"})
            self.assertEqual(bad_host.status_code, 400)

            # Metadata & capability endpoints
            self.assertEqual(client.get("/api/health").status_code, 200)
            profiles = client.get("/api/environments/profiles").json()
            self.assertEqual(profiles["eligible_days"], 64)
            self.assertEqual(profiles["split_counts"], [41, 10, 13])
            self.assertEqual(len(client.get("/api/policies/defaults").json()), 6)
            self.assertTrue(client.get("/api/training/status").json()["worker_alive"])

            # Submit async managed run
            payload = {
                "schema_version": 1,
                "name": "HTTP Integration Run",
                "settings": {
                    "timely": 4,
                    "overdue": 2,
                    "tickets": 66,
                    "urgent_pct": 15,
                    "seed": 42,
                    "training": 100,
                    "runs": 1,
                    "evaluation": 50,
                },
                "environment": {"urgent_minutes": 30, "deadline_minutes": 60},
            }
            created = client.post("/api/runs", json=payload)
            self.assertEqual(created.status_code, 202)
            run_id = created.json()["id"]

            # Poll until completed
            deadline = time.monotonic() + 40
            status = "queued"
            while time.monotonic() < deadline:
                detail = client.get(f"/api/runs/{run_id}").json()
                status = detail["status"]
                if status in ("completed", "failed", "cancelled"):
                    break
                time.sleep(0.1)
            self.assertEqual(status, "completed")

            # History lists the run
            history = client.get("/api/runs?limit=10&offset=0").json()
            self.assertEqual(history[0]["id"], run_id)

            # Artifacts & findings & exports resolve cleanly (no route shadowing!)
            report = client.get(f"/api/runs/{run_id}/report")
            self.assertEqual(report.status_code, 200)
            self.assertEqual(report.json()["version"], 3)

            models = client.get(f"/api/runs/{run_id}/models")
            self.assertEqual(models.status_code, 200)
            self.assertIn("deadline", models.json())

            findings = client.get(f"/api/runs/{run_id}/findings")
            self.assertEqual(findings.status_code, 200)
            self.assertEqual(findings.json()["run_id"], run_id)

            for fmt in (
                "csv",
                "json",
                "html-executive",
                "html-technical",
                "pdf-executive",
                "pdf-technical",
                "docx-executive",
                "docx-technical",
                "xlsx",
            ):
                exp = client.get(f"/api/runs/{run_id}/export/{fmt}")
                self.assertEqual(exp.status_code, 200, f"Export failed for {fmt}")
                self.assertGreater(len(exp.content), 100)

            # Reference export shortcut works without a run_id
            ref_pdf = client.get("/api/runs/reference/export/pdf-executive")
            self.assertEqual(ref_pdf.status_code, 200)
            self.assertTrue(ref_pdf.content.startswith(b"%PDF-"))

            # Phase 2 CSV arrival profile import
            csv_ok = client.post(
                "/api/environments/profiles/import",
                json={"name": "Test CSV", "csv_text": "slot,count\n0,5\n12,15\n"},
            )
            self.assertEqual(csv_ok.status_code, 200)
            self.assertEqual(csv_ok.json()["total_arrivals"], 20)

            # Phase 3-6 live ML endpoints
            tourn = client.post(
                "/api/training/tournament",
                json={"training_shifts": 60, "eval_shifts": 25, "runs": 1, "seed": 42},
            )
            self.assertEqual(tourn.status_code, 200)
            self.assertEqual(len(tourn.json()["standings"]), 8)

            wm = client.post(
                "/api/predictions/benchmark",
                json={"policy_key": "deadline", "seed": 42, "train_shifts": 40, "eval_shifts": 20},
            )
            self.assertEqual(wm.status_code, 200)
            self.assertEqual(len(wm.json()["models"]), 4)

            chal = client.post(
                "/api/policies/challenger-benchmark",
                json={"seed": 42, "budget_evaluations": 72, "eval_shifts": 20},
            )
            self.assertEqual(chal.status_code, 200)
            self.assertEqual(len(chal.json()["methods"]), 3)

            opt = client.post(
                "/api/policies/optimize",
                json={"seed": 42, "training_shifts": 60, "eval_shifts": 20},
            )
            self.assertEqual(opt.status_code, 200)
            self.assertGreater(len(opt.json()["pareto_frontier"]), 0)

            anom = client.post(
                "/api/runs/anomaly-benchmark",
                json={"seed": 42, "train_shifts": 60, "eval_shifts": 25},
            )
            self.assertEqual(anom.status_code, 200)
            self.assertIn("isolation_forest", anom.json())

            # Single-shift deterministic replay with saved Q-table checkpoint
            replay = client.post(
                "/api/simulation/replay",
                json={
                    "policy_key": "deadline",
                    "scenario": "burst",
                    "seed": 42,
                    "tickets": 66,
                    "urgent_pct": 15,
                    "urgent_minutes": 30,
                    "deadline_minutes": 60,
                    "shift_index": 0,
                    "run_id": run_id,
                },
            )
            self.assertEqual(replay.status_code, 200)
            data = replay.json()
            self.assertEqual(len(data["urgent_backlog"]), 49)
            self.assertGreater(len(data["events"]), 0)

            # Rule-only replay without run_id works; learned replay without run_id rejects cleanly
            bad_replay = client.post("/api/simulation/replay", json={"policy_key": "deadline"})
            self.assertEqual(bad_replay.status_code, 422)
            rule_replay = client.post("/api/simulation/replay", json={"policy_key": "priority"})
            self.assertEqual(rule_replay.status_code, 200)
