"""Validated timing and labelled-feature contracts for independent evaluation."""

import csv
from datetime import date
import hashlib
import io
import json
import re

import numpy as np

from ...config import ROOT_DIR


FEATURE_NAMES = (
    "closures", "urgent_resolution", "urgent_timely", "urgent_unresolved",
    "routine_left", "urgent_arrivals", "max_urgent_wait", "mean_urgent_wait",
    "concurrent_routine_count", "concurrent_ticks", "last_concurrent_relative_tick",
    "peak_concurrent_urgent", "summed_concurrent_urgent", "resource_blocked_count",
)


def fingerprint(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def timing_dataset(source: str, days: list[dict], *, citation: str = "", raw_sha256: str = "") -> dict:
    """Validate a multi-day profile library. Only aggregate arrival timing is retained."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", source) or len(days) < 2 or len(days) > 5000:
        raise ValueError("A timing dataset requires a source and 2–5000 dated profiles")
    normalized = []
    dates = set()
    for day in days:
        key = date.fromisoformat(day["date"]).isoformat()
        counts = day["counts"]
        if key in dates or len(counts) != 42 or any(
            type(x) is not int or x < 0 or x > 1000000 for x in counts
        ) or not sum(counts):
            raise ValueError("Duplicate date or invalid 42-slot arrival counts")
        dates.add(key)
        normalized.append({"date": key, "counts": counts, "source": source})
    normalized.sort(key=lambda row: row["date"])
    return {
        "source": source, "citation": citation, "raw_sha256": raw_sha256,
        "role": "external_arrival_timing", "label_source": "simulator",
        "days": normalized, "sha256": fingerprint(normalized),
    }


def parse_timing_csv(text: str, source: str) -> dict:
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != ["date", "slot", "count"]:
        raise ValueError("Timing CSV must have date,slot,count columns")
    profiles = {}
    seen = set()
    for row in reader:
        day, slot, count = row["date"], int(row["slot"]), int(row["count"])
        if not 0 <= slot < 42 or not 0 <= count <= 1000000 or (day, slot) in seen:
            raise ValueError("Duplicate or invalid timing row")
        seen.add((day, slot))
        profiles.setdefault(day, [0] * 42)[slot] = count
    return timing_dataset(source, [{"date": k, "counts": v} for k, v in profiles.items()],
                          raw_sha256=hashlib.sha256(text.encode()).hexdigest())


def public_datasets() -> list[dict]:
    """The packaged aggregate profiles have no employee identifiers or inferred labels."""
    datasets = []
    for path in sorted((ROOT_DIR / "data" / "profiles").glob("external_*.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        checked = timing_dataset(raw["source"], raw["days"], citation=raw["citation"],
                                 raw_sha256=raw["raw_sha256"])
        if checked["sha256"] != raw["sha256"]:
            raise ValueError(f"External profile hash mismatch: {path.name}")
        datasets.append(checked)
    return datasets


def dataset_summary(dataset: dict) -> dict:
    days = dataset["days"]
    return {key: val for key, val in dataset.items() if key != "days"} | {
        "date_count": len(days), "date_range": [days[0]["date"], days[-1]["date"]],
        "arrivals": sum(sum(d["counts"]) for d in days),
    }


def parse_labelled_csv(text: str, source: str, label_provenance: str) -> dict:
    """Accept externally prepared shift features with explicit labels and grouping."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", source) or not label_provenance.strip():
        raise ValueError("An external labelled dataset requires source and label provenance")
    reader = csv.DictReader(io.StringIO(text))
    expected = ["group_id", "observation_id", *FEATURE_NAMES, "label"]
    if reader.fieldnames != expected:
        raise ValueError("External labelled CSV columns must match the versioned feature schema")
    ids, groups, features, labels = set(), [], [], []
    for row in reader:
        key, group = row["observation_id"].strip(), row["group_id"].strip()
        if not key or not group or key in ids:
            raise ValueError("Observation and group IDs must be nonempty and observation IDs unique")
        ids.add(key)
        vector = [float(row[name]) for name in FEATURE_NAMES]
        label = int(row["label"])
        if label not in (0, 1) or not np.isfinite(vector).all():
            raise ValueError("Labels must be 0 or 1 and features must be finite")
        if any(v < 0 for i, v in enumerate(vector) if i != 10) or any(
            not 0 <= vector[i] <= 1 for i in (1, 2, 3)
        ) or vector[10] < -1:
            raise ValueError("Feature values violate the documented ranges")
        groups.append(group)
        features.append(vector)
        labels.append(label)
    if len(labels) < 2 or len(set(groups)) < 2:
        raise ValueError("At least two independent groups are required")
    return {
        "source": source, "label_provenance": label_provenance,
        "sha256": hashlib.sha256(text.encode()).hexdigest(),
        "groups": groups, "ids": list(sorted(ids)), "features": np.array(features),
        "labels": np.array(labels, dtype=int),
    }


def check_disjoint(*groups) -> None:
    seen = set()
    for group in groups:
        current = set(group)
        if current & seen:
            raise ValueError("Dataset groups overlap across evaluation splits")
        seen.update(current)
