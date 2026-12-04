"""How much does a per-record fingerprint manifest cost on real plugins?

Prints, per plugin: parse time, record count, and the JSON bytes the fingerprints occupy in three
encodings. Run from CodeHair/:  python bench/measure_manifest.py
"""
from __future__ import annotations

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from codehair import esp  # noqa: E402

ROOT = "H:/Modlists/Tabula/mods"


def biggest(n=8):
    rows = []
    for base, _, files in os.walk(ROOT):
        for name in files:
            if os.path.splitext(name)[1].lower() in esp.PLUGIN_EXT:
                path = os.path.join(base, name)
                try:
                    rows.append((os.path.getsize(path), path))
                except OSError:
                    pass
    rows.sort(reverse=True)
    return rows[:n]


def main():
    print("{:<52} {:>8} {:>8} {:>9} {:>10} {:>10} {:>10}".format(
        "plugin", "MiB", "records", "parse s", "dict16", "dict12", "flat12"))
    totals = [0, 0, 0]
    for size, path in biggest():
        label = path.replace(ROOT + os.sep, "").replace("\\", "/")[-52:]
        data = open(path, "rb").read()
        t0 = time.perf_counter()
        try:
            plugin = esp.parse(data)
        except esp.PluginError as exc:
            print("{:<52} {:>8.1f}  PARSE ERROR: {}".format(label, size / 1048576, exc))
            continue
        parse_s = time.perf_counter() - t0
        keys = [esp.record_key(r) for r in plugin.records]
        hashes = [r.sha1 for r in plugin.records]
        d16 = len(json.dumps({k: h[:16] for k, h in zip(keys, hashes)}).encode())
        d12 = len(json.dumps({k: h[:12] for k, h in zip(keys, hashes)}).encode())
        flat = len(json.dumps([k + ":" + h[:12] for k, h in zip(keys, hashes)]).encode())
        n = max(len(keys), 1)
        print("{:<52} {:>8.1f} {:>8} {:>9.2f} {:>10} {:>10} {:>10}   ({:.1f} B/record)".format(
            label, size / 1048576, len(keys), parse_s, d16, d12, flat, flat / n))
        totals[0] += len(keys)
        totals[1] += flat
        totals[2] += d16
    print("")
    print("{} records total; flat12 {:.1f} MiB, dict16 {:.1f} MiB".format(
        totals[0], totals[1] / 1048576, totals[2] / 1048576))


if __name__ == "__main__":
    main()
