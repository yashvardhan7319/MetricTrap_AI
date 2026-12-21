"""Validate a saved report.json and print evidence-backed findings summary."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from metrictrap.config import Workload
from metrictrap.reporting.findings import build_findings
from metrictrap.reporting.validation import validate


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, nargs="?", default=ROOT / "artifacts/experiments/reference/report.json")
    args = parser.parse_args()
    data = json.loads(args.report.read_text(encoding="utf-8"))
    validate(data, Workload(**data["settings"]))
    summary = build_findings(data)
    print(json.dumps(summary, indent=2))
