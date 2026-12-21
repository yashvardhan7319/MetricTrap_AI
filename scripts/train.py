"""Reproducible local benchmark CLI. Example: python scripts/train.py --seed 318."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from metrictrap.ml.evaluation.benchmark import Settings, experiment
from metrictrap.reporting.generator import render_csv, render_json


def write_results(result: dict, folder: Path) -> None:
    folder.mkdir(exist_ok=True, parents=True)
    (folder / "report.json").write_text(render_json(result), encoding="utf-8")
    (folder / "summary.csv").write_text(render_csv(result), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field, value in vars(Settings()).items():
        parser.add_argument("--" + field.replace("_", "-"), type=int, default=value)
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts" / "experiments" / "latest")
    args = vars(parser.parse_args())
    folder = args.pop("output")
    result = experiment(Settings(**args))
    write_results(result, folder)
    print("Saved", folder, "Validation choice:", result["selected"])
