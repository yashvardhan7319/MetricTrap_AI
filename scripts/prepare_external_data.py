"""Generate aggregate evaluation-only timing profiles from public BPI event logs."""

import argparse
from collections import defaultdict
import csv
from datetime import datetime
import gzip
import hashlib
import io
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

from metrictrap.ml.evaluation.datasets import timing_dataset


def xes_starts(path):
    first = {}
    with gzip.open(path, "rb") as stream:
        for _, trace in ET.iterparse(stream, events=("end",)):
            if trace.tag.split("}")[-1] != "trace":
                continue
            identity = next((item.get("value") for item in trace if item.get("key") == "concept:name"), None)
            times = [
                datetime.fromisoformat(item.get("value").replace("Z", "+00:00"))
                for event in trace if event.tag.split("}")[-1] == "event"
                for item in event if item.get("key") == "time:timestamp"
            ]
            if identity and times:
                first[identity] = min(times + ([first[identity]] if identity in first else []))
            trace.clear()
    return list(first.values())


def csv_starts(path, member, identity_column, timestamp_column, timestamp_format, delimiter):
    first = {}
    with zipfile.ZipFile(path) as archive, archive.open(member) as stream:
        reader = csv.DictReader(io.TextIOWrapper(stream, encoding="utf-8-sig"), delimiter=delimiter)
        if identity_column not in reader.fieldnames or timestamp_column not in reader.fieldnames:
            raise ValueError(f"Required columns absent: {reader.fieldnames}")
        for row in reader:
            identity = row[identity_column].strip()
            stamp = row[timestamp_column].strip()
            if identity and stamp:
                time = datetime.strptime(stamp, timestamp_format)
                first[identity] = min(time, first.get(identity, time))
    return list(first.values())


def prepare(path, starts, source, citation):
    dates = defaultdict(lambda: [0] * 42)
    for stamp in starts:
        if stamp.weekday() < 5 and 8 <= stamp.hour < 15:
            dates[stamp.date().isoformat()][(stamp.hour - 8) * 6 + stamp.minute // 10] += 1
    days = [{"date": key, "counts": counts} for key, counts in dates.items() if sum(counts) >= 10]
    dataset = timing_dataset(source, days, citation=citation,
                             raw_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    dataset["preprocessing"] = "Earliest recorded timestamp per incident; recorded local clock; weekdays 08:00–15:00; at least 10 first records per date. Timing only."
    dataset["unique_incidents"] = len(starts)
    return dataset


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--source", choices=["bpi2013", "bpi2014"], required=True)
    parser.add_argument("--member")
    parser.add_argument("--id-column", default="Incident ID")
    parser.add_argument("--time-column", default="Open Time")
    parser.add_argument("--time-format", default="%d-%m-%Y %H:%M:%S")
    parser.add_argument("--delimiter", default=";")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.source == "bpi2013":
        starts = xes_starts(args.archive)
        citation = "https://doi.org/10.4121/uuid:500573e6-accc-4b0c-9576-aa5468b10cee"
    else:
        if not args.member:
            parser.error("--member is required for a BPI 2014 CSV archive")
        starts = csv_starts(args.archive, args.member, args.id_column, args.time_column,
                            args.time_format, args.delimiter)
        citation = "https://doi.org/10.4121/uuid:3cfa2260-f5c5-44be-afe1-b70d35288d6d"
    result = prepare(args.archive, starts, args.source, citation)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(result["source"], result["unique_incidents"], len(result["days"]), result["sha256"])


if __name__ == "__main__":
    main()
