#!/usr/bin/env python3
"""Real-world bench: CodeHair against packages from a live MO2 modlist.

    python realtest.py                             # 60 packages, then the staged baseline diff
    python realtest.py --limit 0                    # every package (520 s on 1,179)
    python realtest.py --mods-root "H:/Modlists/Tabula/mods" --limit 200

The modlist is only ever read. The one package that gets edited for the scope demo is a copy in
work/, and the edit is reverted afterwards, so a second run starts where the first did.

Each step is an assertion, not a demonstration: the run exits 1 and says why when the tool
disagrees with what the step claims to prove.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
PLUGIN_EXT = (".esp", ".esm", ".esl")
STATE = os.path.join(HERE, "work")
OUT = os.path.join(HERE, "out")


def run(*args, quiet=False):
    """A CodeHair CLI call, captured. Returns (exit code, stdout, stderr)."""
    proc = subprocess.run([PY] + list(args), cwd=HERE, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    if not quiet and proc.returncode not in (0, 1):
        sys.stderr.write(proc.stderr)
    return proc.returncode, proc.stdout, proc.stderr


def verify(package, baseline=None, json_path=None):
    args = ["-m", "codehair", "verify", package, "--profile", "installed"]
    if baseline:
        args += ["--baseline", baseline]
    if json_path:
        args += ["--json", json_path]
    code, text, err = run(*args, quiet=True)
    if code not in (0, 1, 3):
        raise SystemExit("verify failed on {}: {}".format(package, err.strip() or text.strip()))
    with open(json_path, "r", encoding="utf-8") as handle:
        return json.load(handle), text


def shallow_files(root, depth=3):
    """Paths up to `depth` levels down, so a pick does not walk a 40,000-file texture set."""
    for base, dirs, files in os.walk(root):
        level = base[len(root):].count(os.sep)
        if level >= depth:
            dirs[:] = []
        for name in files:
            yield os.path.join(base, name)


def package_size(root, cap=60 * 1024 * 1024):
    total = 0
    for path in shallow_files(root, depth=2):
        try:
            total += os.path.getsize(path)
        except OSError:
            pass
        if total > cap:
            return total
    return total


def candidates(root):
    for name in sorted(os.listdir(root)):
        path = os.path.join(root, name)
        if os.path.isdir(path) and "separator" not in name.lower():
            yield name, path


def choose(root, sweep):
    """A package the sweep already saw findings in, that also ships a plugin.

    Picking by eye over 1,179 folders costs more than the run itself, and the sweep has already
    walked them: its rows name the packages that are worth a second look.
    """
    counts = {}
    for row in sweep["rows"]:
        counts[row["mod"]] = counts.get(row["mod"], 0) + 1
    for name in sorted(counts, key=lambda n: -counts[n]):
        path = os.path.join(root, name)
        if not os.path.isdir(path) or package_size(path) > 60 * 1024 * 1024:
            continue
        names = [os.path.basename(p) for p in shallow_files(path, depth=2)]
        if any(n.lower().endswith(PLUGIN_EXT) for n in names):
            return name, path
    raise SystemExit("no package in {} has a plugin and a script source".format(root))


def step(name, ok, detail):
    print("  {:<5} {}{}".format("PASS" if ok else "FAIL", name, "" if ok else "  <-- " + detail))
    return {"step": name, "ok": ok, "detail": detail}


def sweep_step(root, limit, results):
    print("1. whole-modlist sweep (read-only, profile=installed)")
    args = [os.path.join("bench", "sweep.py"), root, "--json", os.path.join(OUT, "sweep.json")]
    if limit:
        args += ["--limit", str(limit)]
    code, text, err = run(*args)
    if code != 0:
        results.append(step("sweep runs", False, (err or text).strip()[:200]))
        return
    with open(os.path.join(OUT, "sweep.json"), "r", encoding="utf-8") as handle:
        data = json.load(handle)
    print("     " + text.strip().splitlines()[0])
    top = sorted(data["by_rule"].items(), key=lambda kv: -kv[1]["count"])[:5]
    for rule, cell in top:
        print("     {:<12} {:7} {:6} in {:4} package(s)".format(rule, cell["severity"], cell["count"], cell["mods"]))
    results.append(step("sweep scanned >= 10 packages", data["scanned"] >= 10, "scanned {}".format(data["scanned"])))
    results.append(step("sweep reported numbers, not just a list", bool(data["by_rule"]) or data["scanned"] == 0,
                        "no rules grouped"))


def scope_step(root, sweep, results):
    print("\n2. baseline + scope split on one real package")
    name, path = choose(root, sweep)
    stage = os.path.join(STATE, "stage")
    if os.path.isdir(stage):
        shutil.rmtree(stage)
    os.makedirs(STATE, exist_ok=True)
    shutil.copytree(path, stage)
    plain, _ = verify(stage, json_path=os.path.join(OUT, "v0.json"))
    print("     staged {!r}, {} finding(s) before any baseline".format(name, len(plain["findings"])))

    manifest = os.path.join(OUT, "baseline.json")
    code, text, err = run("-m", "codehair", "manifest", stage, "-o", manifest, "--version", "0.0.0")
    if code != 0:
        results.append(step("manifest of a real package", False, (err or text).strip()[:200]))
        return
    print("     " + text.strip())

    data, _ = verify(stage, manifest, os.path.join(OUT, "v1.json"))
    fresh = len(data["findings"])
    pre = data["pre_existing"]["count"]
    # `records` holds only the plugins that changed; `record_baseline` holds every plugin whose
    # fingerprints were compared, which is what "were they even looked at" needs.
    compared = data["diff"].get("record_baseline") or []
    records = sum(len(v.get("changed", [])) + len(v.get("new", [])) + len(v.get("removed", []))
                  for v in (data["diff"].get("records") or {}).values())
    print("     unchanged package vs its own manifest: {} in-diff, {} pre-existing, "
          "{} record change(s) across {} plugin(s) compared".format(fresh, pre, records, len(compared)))
    results.append(step("a package is not a diff against itself", fresh == 0, "{} in-diff".format(fresh)))
    results.append(step("every plugin's records were compared and none changed",
                        bool(compared) and records == 0,
                        "{} plugins compared, {} record changes".format(len(compared), records)))
    results.append(step("pre-existing findings are held back from the gate", pre == len(plain["findings"]),
                        "{} pre-existing vs {} found".format(pre, len(plain["findings"]))))

    # An editor artefact the author forgot to delete. Invented here rather than taken from the mod,
    # so the step works on any package and shows a finding ENTERING the gate: one new file, one
    # finding, everything the mod already shipped still pre-existing.
    artefact = "zz-codehair-bench.psd"
    stray = os.path.join(stage, artefact)
    with open(stray, "wb") as handle:
        handle.write(b"8BPS" + b"\0" * 64)
    try:
        data, text = verify(stage, manifest, os.path.join(OUT, "v2.json"))
    finally:
        os.remove(stray)
    named = [f for f in data["findings"] if f["file"] == artefact]
    print("\n     added {} and re-ran against the same baseline:".format(artefact))
    for line in text.strip().splitlines():
        stripped = line.strip()
        if stripped.startswith(("RESULT:", "changes   :", "records   :")) or artefact in stripped:
            print("       " + stripped)
    results.append(step("the new file is the only thing in diff", len(data["findings"]) == 1 and bool(named),
                        "{} in-diff finding(s)".format(len(data["findings"]))))
    results.append(step("it is judged as a junk file", bool(named) and named[0]["rule"] == "CH-PKG-004",
                        named[0]["rule"] if named else "not named"))
    results.append(step("the baseline saw a new file, not a changed one",
                        artefact in (data["diff"].get("new") or []), "not in diff.new"))
    results.append(step("everything else stayed pre-existing", data["pre_existing"]["count"] == pre,
                        "{} pre-existing, expected {}".format(data["pre_existing"]["count"], pre)))
    after, _ = verify(stage, manifest, os.path.join(OUT, "v3.json"))
    results.append(step("removing it puts the run back on its baseline", len(after["findings"]) == 0,
                        "{} in-diff finding(s) left".format(len(after["findings"]))))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run CodeHair against real installed packages.")
    parser.add_argument("--mods-root", default="H:/Modlists/Tabula/mods")
    parser.add_argument("--limit", type=int, default=60, help="0 = every package in the modlist")
    args = parser.parse_args(argv)

    if not os.path.isdir(args.mods_root):
        sys.stderr.write("realtest: no modlist at {}\n".format(args.mods_root))
        return 2
    os.makedirs(OUT, exist_ok=True)
    print("CodeHair real-world bench - {}\n".format(args.mods_root))

    results = []
    sweep_step(args.mods_root, args.limit, results)
    with open(os.path.join(OUT, "sweep.json"), "r", encoding="utf-8") as handle:
        scope_step(args.mods_root, json.load(handle), results)

    failed = [r for r in results if not r["ok"]]
    print("\n{} step(s), {} passed, {} failed".format(len(results), len(results) - len(failed), len(failed)))
    with open(os.path.join(OUT, "realtest.md"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write("# CodeHair real-world bench\n\nModlist: `{}`, limit {}.\n\n| step | result |\n|---|---|\n".format(
            args.mods_root, args.limit or "all"))
        for row in results:
            handle.write("| {} | {} |\n".format(row["step"], "PASS" if row["ok"] else "FAIL: " + row["detail"]))
    print("wrote out/realtest.md")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
