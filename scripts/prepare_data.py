"""Build the offline, date-ordered arrival profiles from a local copy of UCI 498."""
from collections import Counter, defaultdict
import csv
from datetime import datetime
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile


def prepare(archive: Path) -> dict:
    profiles = defaultdict(lambda: [0] * 42)
    seen = set()
    priorities = Counter()
    with zipfile.ZipFile(archive) as z, z.open("incident_event_log.csv") as source:
        rows = csv.DictReader(io.TextIOWrapper(source, encoding="utf-8-sig"))
        for total, row in enumerate(rows, start=1):
            if row["number"] in seen:
                continue
            seen.add(row["number"])
            priorities[row["priority"]] += 1
            start = datetime.strptime(row["opened_at"], "%d/%m/%Y %H:%M")
            if start.weekday() < 5 and 8 <= start.hour < 15:
                profiles[start.date()][(start.hour - 8) * 6 + start.minute // 10] += 1
    days = [
        {"date": date.isoformat(), "counts": counts}
        for date, counts in sorted(profiles.items())
        if sum(counts) >= 40
    ]
    return dict(
        source="https://doi.org/10.24432/C57S4H",
        events=total,
        incidents=len(seen),
        priority_counts=dict(sorted(priorities.items())),
        days=days,
        sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
    )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python scripts/prepare_data.py <path-to-uci-498.zip>")
    profile = prepare(Path(sys.argv[1]))
    path = Path(__file__).resolve().parents[1] / "data" / "profiles" / "arrivals.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(profile, indent=2) + "\n", encoding="utf-8")
    print(profile["incidents"], "incidents,", len(profile["days"]), "eligible days")
