"""Train and freeze locally, then evaluate a trusted detector artifact in a separate command."""

import argparse
import json
from pathlib import Path

from metrictrap.ml.evaluation.reliability import evaluate_independent, train_reliable_detectors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["train", "evaluate"])
    parser.add_argument("--checkpoint", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--training-shifts", type=int, default=150)
    parser.add_argument("--evaluation-shifts", type=int, default=60)
    args = parser.parse_args()
    if args.action == "train":
        result, models = train_reliable_detectors(seed=args.seed, train_shifts=args.training_shifts,
                                                  eval_shifts=args.evaluation_shifts, progress=print)
        args.checkpoint.write_text(json.dumps(models, allow_nan=False), encoding="utf-8")
    else:
        # Only provide a checkpoint produced locally by the train command or the worker.
        models = json.loads(args.checkpoint.read_text(encoding="utf-8"))
        result = evaluate_independent(models, progress=print)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print("Saved", args.output)


if __name__ == "__main__":
    main()
