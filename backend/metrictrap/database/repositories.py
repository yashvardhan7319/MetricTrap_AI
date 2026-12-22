"""SQLite transactions for the single local worker and dashboard."""

from datetime import datetime, timezone
import json
from uuid import uuid4

from sqlalchemy import text

from .connection import create_sqlite_engine, run_migrations


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


SUMMARY = "id,name,status,stage,created,started,finished,error"


class Store:
    def __init__(self, path):
        self.path, self.engine = create_sqlite_engine(path)

    def migrate(self):
        run_migrations(self.engine, self.path)

    def execute(self, sql: str, **values):
        with self.engine.begin() as conn:
            return conn.execute(text(sql), values).rowcount

    def rows(self, sql: str, **values):
        with self.engine.connect() as conn:
            return [dict(r) for r in conn.execute(text(sql), values).mappings()]

    def submit(self, config, *, require_idle: bool = False) -> str:
        run_id = str(uuid4())
        with self.engine.begin() as conn:
            conn.exec_driver_sql("BEGIN IMMEDIATE")
            if (
                require_idle
                and conn.exec_driver_sql(
                    "SELECT 1 FROM runs WHERE status IN ('queued','running','cancelling') LIMIT 1"
                ).first()
            ):
                raise BlockingIOError("A benchmark is already queued or running.")
            conn.execute(
                text(
                    """INSERT INTO runs (id,name,status,stage,created,configuration)
                    VALUES (:id,:name,'queued','Waiting for worker',:created,:config)"""
                ),
                dict(id=run_id, name=config.name, created=now(), config=config.model_dump_json()),
            )
        return run_id

    def history(self, limit: int, offset: int):
        return self.rows(
            f"SELECT {SUMMARY} FROM runs WHERE json_extract(configuration, '$.parent') IS NULL ORDER BY created DESC,id DESC LIMIT :n OFFSET :skip",
            n=limit,
            skip=offset,
        )

    def get(self, run_id: str):
        rows = self.rows(f"SELECT {SUMMARY},configuration FROM runs WHERE id=:id", id=run_id)
        if not rows:
            raise KeyError(run_id)
        record = rows[0]
        record["configuration"] = json.loads(record["configuration"])
        return record

    def artifact(self, run_id: str, column: str):
        if column not in ("report", "models"):
            raise ValueError("Unknown artifact")
        rows = self.rows(f"SELECT {column} FROM runs WHERE id=:id", id=run_id)
        if not rows:
            raise KeyError(run_id)
        if rows[0][column] is None:
            raise ValueError("Run has no completed result.")
        return json.loads(rows[0][column])

    def events(self, run_id: str):
        return self.rows(
            """SELECT recorded,status,stage,error FROM job_events
               WHERE run_id=:id ORDER BY sequence""",
            id=run_id,
        )

    def cancel(self, run_id: str):
        self.execute(
            """UPDATE runs SET
            status=CASE status WHEN 'queued' THEN 'cancelled' ELSE 'cancelling' END,
            stage=CASE status WHEN 'queued' THEN 'Cancelled' ELSE 'Cancellation requested' END,
            finished=CASE status WHEN 'queued' THEN :now ELSE NULL END
            WHERE id=:id AND status IN ('queued','running')""",
            id=run_id,
            now=now(),
        )
        return self.get(run_id)

    def recover(self):
        self.execute(
            """UPDATE runs SET status='interrupted',stage='Worker stopped',finished=:now,
            error='Execution interrupted. Submit the saved configuration to retry.'
            WHERE status IN ('running','cancelling')""",
            now=now(),
        )

    def studies(self, parent, kind=None):
        rows = self.rows(
            f"""SELECT {SUMMARY}, json_extract(configuration,'$.kind') AS kind,
            json_extract(configuration,'$.policy_key') AS policy_key
            FROM runs WHERE json_extract(configuration, '$.parent')=:parent
            AND (:kind IS NULL OR json_extract(configuration,'$.kind')=:kind)
            ORDER BY created DESC,id DESC""",
            parent=parent,
            kind=kind,
        )
        return rows

    def with_studies(self, parent, report):
        latest = {}
        for row in self.studies(parent):
            key = row["kind"]
            if key == "forecast":
                key += "-" + row["policy_key"]
            if row["status"] == "completed" and key not in latest:
                latest[key] = self.artifact(row["id"], "report")
        return {**report, "studies": latest} if latest else report
