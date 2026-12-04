"""Sweep a whole mods folder: every installed package, findings grouped by rule.

    python bench/sweep.py H:/Modlists/Tabula/mods --json out.json

Read-only. Runs in the installed profile by default (a modlist folder is not a release) and uses
the folder itself as the installed-masters root, so a master another package provides is info.

The JSON keeps every finding, not just the counts: a grouped false-positive claim is only worth
something if the rows behind it can be re-read.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from codehair import config, inventory  # noqa: E402
from codehair.checks import Context, run_all  # noqa: E402


SEVERITIES = ("blocker", "major", "minor", "info")


def _worst(counts):
    for severity in SEVERITIES:
        if counts.get(severity):
            return severity
    return "info"


def sweep(root, profile="installed", limit=None, progress=None):
    cfg = config.load(None, {"profile": profile, "installed_masters_root": root})
    mods = sorted(name for name in os.listdir(root) if os.path.isdir(os.path.join(root, name)))
    if limit:
        mods = mods[:limit]

    rows, errors = [], []
    notes = collections.Counter()
    by_rule = {}
    started = time.time()
    for index, name in enumerate(mods, 1):
        try:
            package = inventory.open_package(os.path.join(root, name))
        except Exception as exc:  # noqa: BLE001 -- one unreadable folder must not end the sweep
            errors.append({"mod": name, "error": "{}: {}".format(type(exc).__name__, exc)})
            continue
        findings, run_notes, _ = run_all(Context(package, cfg, None, {}))
        for f in findings:
            rows.append({"mod": name, "rule": f.rule, "severity": f.severity,
                         "file": f.file, "title": f.title, "detail": f.detail[:400]})
            cell = by_rule.setdefault(f.rule, {"counts": collections.Counter(), "mods": set()})
            cell["counts"][f.severity] += 1
            cell["mods"].add(name)
        for note in run_notes:
            notes[note.rule] += 1
        if progress and index % 100 == 0:
            print("  ... {}/{} {:.0f}s".format(index, len(mods), time.time() - started),
                  file=sys.stderr, flush=True)

    return {
        "root": root,
        "profile": profile,
        "scanned": len(mods) - len(errors),
        "errors": errors,
        "seconds": round(time.time() - started, 1),
        "by_rule": {rule: {"severity": _worst(cell["counts"]),
                           "count": sum(cell["counts"].values()),
                           "mods": len(cell["mods"])}
                    for rule, cell in sorted(by_rule.items())},
        "notes": dict(notes),
        "rows": rows,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Sweep a mods folder; findings grouped by rule.")
    parser.add_argument("root")
    parser.add_argument("--json", help="write the full result here")
    parser.add_argument("--profile", default="installed", choices=("release", "installed"))
    parser.add_argument("--limit", type=int)
    args = parser.parse_args(argv)

    if not os.path.isdir(args.root):
        sys.stderr.write("sweep: not a folder: {}\n".format(args.root))
        return 2
    result = sweep(args.root, args.profile, args.limit, progress=True)
    if args.json:
        with open(args.json, "w", encoding="utf-8", newline="\n") as f:
            json.dump(result, f, indent=1)
        print("wrote {}".format(args.json))
    print("{scanned} package(s) in {seconds}s; {n} finding(s) across {r} rule(s)".format(
        n=len(result["rows"]), r=len(result["by_rule"]), **result))
    for rule, cell in sorted(result["by_rule"].items(), key=lambda kv: -kv[1]["count"]):
        print("  {:<12} {:7} {:6} finding(s) in {:5} package(s)".format(
            rule, cell["severity"], cell["count"], cell["mods"]))
    if result["notes"]:
        print("  not applied / could not check: " + ", ".join(
            "{} x{}".format(k, v) for k, v in sorted(result["notes"].items())))
    for err in result["errors"]:
        print("  ERROR {}: {}".format(err["mod"], err["error"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
