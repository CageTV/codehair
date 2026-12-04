"""Accuracy, measured against labelled releases -- never asserted.

    python bench/run_bench.py bench/labels.jsonl

Each JSONL row is one release whose findings a human has ruled on:

    {"release": "0.9.2", "package": "C:/releases/0.9.2",
     "findings": [{"rule": "CH-PLG-002", "file": "TestMod.esp"}]}

`findings` is the ground truth: the findings a reviewer confirmed for that release. The engine is
run on `package`, and each (rule, file) pair is counted as:
  TP  detected and labelled   FP  detected, not labelled   FN  labelled, not detected

Precision = TP / (TP + FP), recall = TP / (TP + FN), each printed with its denominator. A rule with
no labels at all is UNMEASURED, not 100%. With no label rows the tool prints COULD-NOT-CHECK and
exits 3: an accuracy number nobody measured is worse than none.
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from codehair import config, inventory  # noqa: E402
from codehair.checks import Context, run_all  # noqa: E402
from codehair.rules import RULES  # noqa: E402


def _key(finding):
    return (finding["rule"], finding.get("file", "").lower())


def measure(rows, cfg=None):
    per_rule = {rid: {"tp": 0, "fp": 0, "fn": 0} for rid in RULES}
    skipped = []
    for row in rows:
        path = row.get("package")
        if not path or not os.path.exists(path):
            skipped.append((row.get("release", "?"), "package not found"))
            continue
        try:
            package = inventory.open_package(path)
        except inventory.PackageError as exc:
            skipped.append((row.get("release", "?"), str(exc)))
            continue
        findings, _, _ = run_all(Context(package, cfg or config.load(None), None, {}))
        detected = {(f.rule, f.file.lower()) for f in findings}
        expected = {_key(f) for f in row.get("findings", [])}
        for key in expected:
            if key[0] in per_rule:
                per_rule[key[0]]["tp" if key in detected else "fn"] += 1
        for key in detected - expected:
            if key[0] in per_rule:
                per_rule[key[0]]["fp"] += 1
    return per_rule, skipped


def main(argv):
    path = argv[0] if argv else os.path.join(HERE, "labels.jsonl")
    if not os.path.isfile(path):
        print("BENCH: COULD-NOT-CHECK -- no labels file at {}".format(path))
        print("  Copy bench/labels.example.jsonl and rule on real releases first; the example rows are sample data.")
        return 3
    with open(path, "r", encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    if not rows:
        print("BENCH: COULD-NOT-CHECK -- {} holds no rows".format(path))
        return 3

    per_rule, skipped = measure(rows)
    print("{:<12} {:>4} {:>4} {:>4} {:>10} {:>10}  {}".format(
        "RULE", "TP", "FP", "FN", "PRECISION", "RECALL", "STATUS"))
    totals = {"tp": 0, "fp": 0, "fn": 0}
    for rid in sorted(per_rule):
        cell = per_rule[rid]
        for k in totals:
            totals[k] += cell[k]
        judged = cell["tp"] + cell["fp"] + cell["fn"]
        if judged == 0:
            status = "UNMEASURED"
            prec = rec = "-"
        else:
            prec = "{:.0%} of {}".format(cell["tp"] * 1.0 / (cell["tp"] + cell["fp"]),
                                        cell["tp"] + cell["fp"]) if (cell["tp"] + cell["fp"]) else "n/a (0 flagged)"
            rec = "{:.0%} of {}".format(cell["tp"] * 1.0 / (cell["tp"] + cell["fn"]),
                                       cell["tp"] + cell["fn"]) if (cell["tp"] + cell["fn"]) else "n/a (0 labelled)"
            status = "measured"
        print("{:<12} {:>4} {:>4} {:>4} {:>10} {:>10}  {}".format(
            rid, cell["tp"], cell["fp"], cell["fn"], prec, rec, status))
    print("")
    judged = totals["tp"] + totals["fp"] + totals["fn"]
    if judged:
        print("OVERALL: precision {:.0%} of {} flagged, recall {:.0%} of {} labelled, {} releases".format(
            totals["tp"] * 1.0 / max(totals["tp"] + totals["fp"], 1), totals["tp"] + totals["fp"],
            totals["tp"] * 1.0 / max(totals["tp"] + totals["fn"], 1), totals["tp"] + totals["fn"],
            len(rows)))
    else:
        print("OVERALL: no rule has labels yet -- UNMEASURED")
    for release, why in skipped:
        print("  skipped {}: {}".format(release, why))
    return 0 if judged else 3


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
