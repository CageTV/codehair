"""The mutation gate: every rule must be able to fail.

For each Tier 0 rule, take a copy of the clean fixture, break exactly the thing that rule exists to
catch, and require that rule's id to appear. A rule with no case here is reported as UNCOVERED and
fails the gate -- a check nobody has seen go red is decoration.

The clean baseline runs first. If it is not green, no mutation result means anything.
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from bench import fixtures  # noqa: E402
from codehair import config, inventory  # noqa: E402
from codehair.checks import Context, run_all  # noqa: E402
from codehair.checks import baseline as baseline_mod  # noqa: E402
from codehair.rules import RULES  # noqa: E402


def _zip(root, extra=None):
    """The package as a zip plus extra entries. A case-only collision and a `..` path can exist in
    an archive but never on an NTFS folder, where the two names are one file."""
    out = root + ".zip"
    with zipfile.ZipFile(out, "w") as z:
        for base, _, files in os.walk(root):
            for name in files:
                full = os.path.join(base, name)
                z.write(full, os.path.relpath(full, root).replace(os.sep, "/"))
        for name, data in (extra or {}).items():
            z.writestr(name, data)
    return out


def _zip_with_escape(root):
    return {"package": _zip(root, {"../escape.txt": b"x"})}


def _m_pkg001(root):
    return _zip_with_escape(root)


def _m_pkg002(root):
    return {"package": _zip(root, {"Textures/Test.DDS": b"DDS " + b"\0" * 8})}


def _m_pkg003(root):
    fixtures.write(root, "Source/main.cpp", b"int main(){return 0;}")


def _m_pkg004(root):
    fixtures.write(root, ".DS_Store", b"\0" * 8)


def _m_pkg005(root):
    xml = fixtures.MODULE_XML.replace(b"options\\optional.esp", b"options\\missing.esp")
    fixtures.write(root, "fomod/ModuleConfig.xml", xml)


def _m_pkg006(root):
    xml = fixtures.MODULE_XML.replace(b'destination=""', b'destination="..\\..\\evil"')
    fixtures.write(root, "fomod/ModuleConfig.xml", xml)


def _m_pkg007(root):
    empty = os.path.join(os.path.dirname(root), "empty")
    os.makedirs(empty, exist_ok=True)
    return {"package": empty}


def _m_pkg008(root):
    fixtures.write(root, "fomod/ModuleConfig.xml", b"<config><unclosed>")


def _m_pkg009(root):
    fixtures.remove(root, "readme.txt")
    fixtures.remove(root, "License.txt")
    return {}


def _m_pkg011(root):
    fixtures.write(root, "DevOnly.esp", fixtures.plugin(records=[(0x02000A00, "Dev")]))
    return {"cfg": {"private_plugins": ["devonly.esp"]}}


def _m_pkg012(root):
    fixtures.write(root, "SKSE/Plugins/Test.pdb", b"\0" * 8)


def _m_plg001(root):
    fixtures.write(root, "TestMod.esp", b"NOTATES4" + b"\0" * 32)


def _m_plg002(root):
    fixtures.write(root, "TestMod.esp",
                   fixtures.plugin(masters=("Skyrim.esm", "UnknownMod.esp"),
                                   records=[(0x02000800, "TestSword")]))


def _m_plg003(root):
    fixtures.write(root, "TestMod.esp",
                   fixtures.plugin(flags=0x200, records=[(0x02001234, "BadRange")]))


def _m_plg004(root):
    fixtures.write(root, "TestMod.esp",
                   fixtures.plugin(records=[(0x02000800, "A"), (0x02000800, "B")]))


def _m_plg005(root):
    # Below 0x800 is legal in the 12-bit space (measured on shipped ESLs), so only info.
    fixtures.write(root, "TestMod.esp",
                   fixtures.plugin(flags=0x200, records=[(0x02000001, "LowId")]))


def _m_scr001(root):
    fixtures.remove(root, "Scripts/TestScript.pex")


def _m_scr002(root):
    fixtures.remove(root, "Scripts/Source/TestScript.psc")


def _m_scr003(root):
    fixtures.write(root, "Scripts/TestScript.pex", b"garbage!")


def _m_scr004(root):
    return {}  # the note is produced by any .pex; the clean fixture already has one


def _m_nif001(root):
    fixtures.write(root, "meshes/test.nif", fixtures.NIF + b"\x0aPreWEAPON" + b"\0" * 4)
    return {"cfg": {"target": "vr"}}


def _m_nif002(root):
    fixtures.write(root, "meshes/test.nif", b"NOT A NIF AT ALL")


def _m_clm001(root):
    return {"expect_version": "9.9.9"}


def _m_clm002(root):
    fixtures.write(root, "fomod/Info.xml",
                   b'<?xml version="1.0"?>\n<fomod><Name>Test Mod</Name></fomod>\n')
    return {"expect_version": "1.0.0"}


def _m_bl001(root):
    def with_extra_entry(package):
        data = baseline_mod.build_manifest(package)
        data["files"]["textures/gone.dds"] = {"sha256": "0" * 64, "size": 1}
        return data

    return {"baseline": with_extra_entry}


def _m_bl002(root):
    def with_removed_record(package):
        data = baseline_mod.build_manifest(package)
        data["plugins"]["TestMod.esp"]["records"].append("00009999:WEAP:" + "0" * 12)
        return data

    return {"baseline": with_removed_record}


CASES = {
    "CH-PKG-001": _m_pkg001, "CH-PKG-002": _m_pkg002, "CH-PKG-003": _m_pkg003,
    "CH-PKG-004": _m_pkg004, "CH-PKG-005": _m_pkg005, "CH-PKG-006": _m_pkg006,
    "CH-PKG-007": _m_pkg007, "CH-PKG-008": _m_pkg008, "CH-PKG-009": _m_pkg009,
    "CH-PKG-011": _m_pkg011, "CH-PKG-012": _m_pkg012,
    "CH-PLG-001": _m_plg001, "CH-PLG-002": _m_plg002, "CH-PLG-003": _m_plg003,
    "CH-PLG-004": _m_plg004, "CH-PLG-005": _m_plg005,
    "CH-SCR-001": _m_scr001, "CH-SCR-002": _m_scr002, "CH-SCR-003": _m_scr003,
    "CH-SCR-004": _m_scr004,
    "CH-NIF-001": _m_nif001, "CH-NIF-002": _m_nif002,
    "CH-CLM-001": _m_clm001, "CH-CLM-002": _m_clm002,
    "CH-BL-001": _m_bl001, "CH-BL-002": _m_bl002,
}

# Rules whose expected outcome is a "could not check" Note, not a finding.
NOTE_RULES = {"CH-SCR-004"}


def _run(path, cfg_overrides=None, expect_version=None, baseline=None):
    package = inventory.open_package(path)
    cfg = config.load(None, {"target": cfg_overrides.get("target") if cfg_overrides else None,
                             "private_plugins": (cfg_overrides or {}).get("private_plugins")})
    findings, notes, _ = run_all(Context(package, cfg, baseline, {"expect_version": expect_version}))
    return findings, notes


def run(verbose=False):
    base = tempfile.mkdtemp(prefix="codehair-mut-")
    clean = fixtures.build_clean(os.path.join(base, "clean"))
    green, green_notes = _run(clean)
    problems = []
    if green:
        problems.append("BASELINE: the clean fixture is not green ({} finding(s): {})".format(
            len(green), ", ".join(sorted({f.rule for f in green}))))
        print("  {:<12} BASELINE NOT GREEN -- mutation results below prove nothing".format("-"))

    tier0 = sorted(rid for rid, r in RULES.items() if r.tier == 0)
    for rid in tier0:
        case = CASES.get(rid)
        if case is None:
            problems.append("UNCOVERED: {} has no mutation case".format(rid))
            print("  {:<12} UNCOVERED".format(rid))
            continue
        root = os.path.join(base, "case-" + rid)
        shutil.copytree(clean, root)
        opts = case(root) or {}
        path = opts.get("package", root)
        baseline = opts.get("baseline")
        package = inventory.open_package(path)
        findings, notes = _run(path, opts.get("cfg"), opts.get("expect_version"),
                               baseline(package) if baseline else None)
        hit = (rid in {n.rule for n in notes}) if rid in NOTE_RULES else (rid in {f.rule for f in findings})
        if not hit:
            problems.append("{} did not fire for its own mutation".format(rid))
        print("  {:<12} {}".format(rid, "red" if hit else "STAYED GREEN -- check is decoration"))
        shutil.rmtree(root, ignore_errors=True)
        if path != root and os.path.isfile(path):
            os.remove(path)

    shutil.rmtree(base, ignore_errors=True)
    print("")
    if problems:
        for p in problems:
            print("  !! " + p)
        print("MUTATION GATE: {} problem(s) across {} Tier 0 rule(s)".format(len(problems), len(tier0)))
        return 1
    print("MUTATION GATE: {} of {} Tier 0 rules went red for their own mutation".format(len(tier0), len(tier0)))
    if verbose:
        print("  (baseline notes: {})".format(", ".join(sorted({n.rule for n in green_notes})) or "none"))
    return 0


if __name__ == "__main__":
    sys.exit(run(verbose="-v" in sys.argv))
