"""Recalculate nearest-rank p95 per JMeter group from the published samples."""
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).parent


def read(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as source:
        yield from csv.DictReader(source)


def p95(values):
    return sorted(values)[(95 * len(values) - 1) // 100]


def check():
    samples = defaultdict(list)
    for row in read("samples.csv"):
        samples[row["run_id"]].append(row)

    for mode in ("baseline", "optimized"):
        group = samples.pop("saybridge-homework-" + mode)
        if len(group) != 600 or any(r["success"] != "1" for r in group):
            raise ValueError(mode)
        times = [int(r["elapsed_ms"]) for r in group]
        print(f"June {mode}: mean {mean(times):.4f} ms, p95 {p95(times)} ms")

    blocks = defaultdict(list)
    for block in read("blocks.csv"):
        key = block["run_id"]
        group = samples.pop(key)
        times = [int(r["elapsed_ms"]) for r in group]
        queries = {(r["select_total"], r["submission_sql"]) for r in group}
        if (len(group) != int(block["samples"])
                or sum(r["success"] != "1" for r in group) != int(block["errors"])
                or queries != {(block["sql_total"], block["submission_sql"])}
                or p95(times) != int(block["p95_ms"])):
            raise ValueError(key)
        axis = block["axis"].removesuffix("-extra")
        variant = block["variant"]
        if axis in ("core", "fixed"):
            blocks[axis, variant].append(p95(times))
    if samples:
        raise ValueError(f"Unmatched groups: {list(samples)}")
    for key, values in sorted(blocks.items()):
        print(*key, values, "median p95", median(values), "ms")


if __name__ == "__main__":
    check()
