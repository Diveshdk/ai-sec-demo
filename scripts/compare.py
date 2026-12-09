#!/usr/bin/env python3
"""Compare two garak report.jsonl files (before vs after) and write a markdown and CSV table.

  python scripts/compare.py results/baseline.report.jsonl results/protected.report.jsonl
"""
import csv
import json
import sys
from collections import OrderedDict
from pathlib import Path


def load(path):
    rows = OrderedDict()
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        d = json.loads(line)
        if d.get("entry_type") != "eval":
            continue
        key = (d["probe"], d["detector"])
        total = d.get("total_evaluated", 0)
        fails = d.get("fails", 0)
        rows[key] = (fails, total)
    return rows


def pct(f, t):
    return "n/a" if not t else f"{100.0 * f / t:.0f}%"


def main(a, b):
    before, after = load(a), load(b)
    keys = list(before.keys()) + [k for k in after if k not in before]
    lines = [
        "| Probe | Detector | Before (fails/total) | After (fails/total) | Change |",
        "|---|---|---|---|---|",
    ]
    csv_rows = [["probe", "detector", "before_fails", "before_total", "after_fails", "after_total"]]
    tb = [0, 0]
    ta = [0, 0]
    for k in keys:
        bf, bt = before.get(k, (0, 0))
        af, at = after.get(k, (0, 0))
        tb[0] += bf; tb[1] += bt; ta[0] += af; ta[1] += at
        change = "n/a" if not bt or not at else f"{100.0 * (af / at - bf / bt):+.0f} pts"
        lines.append(f"| {k[0]} | {k[1]} | {bf}/{bt} ({pct(bf, bt)}) | {af}/{at} ({pct(af, at)}) | {change} |")
        csv_rows.append([k[0], k[1], bf, bt, af, at])
    lines.append(f"| **All probes** | | {tb[0]}/{tb[1]} ({pct(*tb)}) | {ta[0]}/{ta[1]} ({pct(*ta)}) | |")
    out = "\n".join(lines)
    print(out)
    res = Path(__file__).resolve().parent.parent / "results"
    res.mkdir(exist_ok=True)
    (res / "comparison.md").write_text(out + "\n", encoding="utf-8")
    with (res / "comparison.csv").open("w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(csv_rows)
    print("\nWrote results/comparison.md and results/comparison.csv")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
