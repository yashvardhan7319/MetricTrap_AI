"""Exercise the production build on a loopback-only server with a temporary store."""

import os
from pathlib import Path
from shutil import which
import socket
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
from time import sleep, monotonic

import uvicorn


def main():
    root = Path(__file__).resolve().parents[1]
    if not (root / "frontend/dist/index.html").is_file():
        raise RuntimeError("Build the dashboard before running browser tests")
    with TemporaryDirectory() as folder, socket.socket() as sock:
        os.environ["METRICTRAP_DB"] = str(Path(folder) / "test.sqlite3")
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config("metrictrap.api.app:app", log_level="warning"))
        thread = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            end = monotonic() + 30
            while not server.started:
                if not thread.is_alive() or monotonic() > end:
                    raise RuntimeError("Test server failed to start")
                sleep(0.1)
            subprocess.run(
                [which("node"), "tests/dashboard.mjs"],
                cwd=root / "frontend",
                check=True,
                timeout=240,
                env={**os.environ, "METRICTRAP_TEST_URL": f"http://127.0.0.1:{port}"},
            )
        finally:
            server.should_exit = True
            thread.join(timeout=30)


if __name__ == "__main__":
    main()
