"""Supervise one CPU process at a time. SQLite owns the queue and results."""
import multiprocessing
import sqlite3
from threading import Event, Thread

from ..database.repositories import Store, now
from .jobs import execute_run


class Supervisor:
    def __init__(self, path):
        self.store = Store(path)
        self.stop = Event()
        self.thread = Thread(target=self.loop, name="experiment-queue", daemon=True)

    def start(self):
        path = self.store.path
        path.parent.mkdir(parents=True, exist_ok=True)
        # A separate SQLite lock file releases automatically if the owner exits.
        self.owner = sqlite3.connect(str(path) + ".owner", timeout=0, check_same_thread=False)
        try:
            self.owner.execute("BEGIN EXCLUSIVE")
            self.store.migrate()
            self.store.recover()
            self.thread.start()
        except BaseException:
            self.owner.close()
            raise

    def close(self):
        self.stop.set()
        self.thread.join()
        self.owner.close()

    def loop(self):
        while not self.stop.is_set():
            rows = self.store.rows(
                "SELECT id FROM runs WHERE status='queued' ORDER BY created,id LIMIT 1"
            )
            if not rows:
                self.stop.wait(0.15)
                continue
            run_id = rows[0]["id"]
            if self.store.execute(
                """UPDATE runs SET status='running',stage='Starting worker',started=:now
                WHERE id=:id AND status='queued'""",
                id=run_id,
                now=now(),
            ):
                self.supervise(run_id)

    def supervise(self, run_id: str):
        process = multiprocessing.get_context("spawn").Process(
            target=execute_run, args=(self.store.path, run_id), daemon=True
        )
        try:
            process.start()
            while process.is_alive():
                if self.stop.wait(0.1) or self.store.get(run_id)["status"] == "cancelling":
                    process.terminate()
                    break
            process.join()
            error = f"Worker exited with code {process.exitcode}"
        except Exception as exc:
            error = str(exc)
        finally:
            if process.is_alive():
                process.terminate()
                process.join()
            process.close()
        self.store.execute(
            """UPDATE runs SET status='cancelled',stage='Cancelled',finished=:now
            WHERE id=:id AND status='cancelling'""",
            now=now(),
            id=run_id,
        )
        status = "interrupted" if self.stop.is_set() else "failed"
        self.store.execute(
            """UPDATE runs SET status=:status,stage=:status,error=:error,finished=:now
            WHERE id=:id AND status='running'""",
            status=status,
            now=now(),
            error=error,
            id=run_id,
        )
