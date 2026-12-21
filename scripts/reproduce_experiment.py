"""Verify deterministic reproduction of the saved reference report."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from metrictrap.config import reference_report_path
from metrictrap.ml.evaluation.benchmark import Settings, experiment


if __name__ == "__main__":
    expected = json.loads(reference_report_path().read_text(encoding="utf-8"))
    actual = experiment(Settings(**expected["settings"]))
    assert actual == expected, "Reproduced report differs from saved reference report!"
    print("Verified exact deterministic match with reference report (seed", expected["settings"]["seed"], ").")
