"""Run the MetricTrap dashboard on this computer only."""
import os
import threading
import webbrowser

import uvicorn

if __name__ == "__main__":
    host = os.environ.get("METRICTRAP_HOST", "127.0.0.1")
    port = int(os.environ.get("METRICTRAP_PORT", "8765"))
    threading.Timer(1.5, webbrowser.open, args=(f"http://{host}:{port}/",)).start()
    uvicorn.run("metrictrap.api.app:app", host=host, port=port)
