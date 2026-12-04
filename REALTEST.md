# Real-world test bench

This is a working copy of **CodeHair 0.3.0** (snapshot of `Skyrim-Claude Code Modder's Toolkit/CodeHair`)
plus one script, `realtest.py`, that runs it against packages from a live modlist. It is here so the
tool can be tried on real mods without touching the toolkit or the game install.

```
cd "H:/_delete/Rabit Verification"

python realtest.py                      # 60 packages + the staged scope demo (~40 s)
python realtest.py --limit 0            # every package (520 s on 1,179)
python realtest.py --mods-root "H:/Modlists/Tabula/mods" --limit 300
```

Exit 0 means every step of the bench agreed with what it claims to prove; exit 1 names the step that
did not. Output lands in `out/` (`sweep.json` has every finding, `realtest.md` the summary), and the
one edited package lives in `work/` — the edit is reverted, so runs are repeatable.

## What the bench actually proves

1. **The whole list is readable and judgeable.** `bench/sweep.py` walks every installed package in
   the `installed` profile, with the modlist itself as the masters root, so a master another package
   provides is info rather than a blocker.
2. **A package is not a diff against itself.** A manifest of a real package, verified against itself,
   must yield zero in-diff findings and hold every finding back as pre-existing, with every plugin's
   record fingerprints compared and zero record changes. If fingerprints were unstable, everything
   would land in diff and the gate would be noise.
3. **Only the edit gates.** Drop a stray `.psd` into the staged copy and re-verify: exactly one
   finding is in diff, it is `CH-PKG-004` (junk file) on that new path, every finding the mod
   already had stays pre-existing, and removing the file returns the run to zero. The file is
   created by the bench, so the step does not depend on what the mod happens to ship.

## What it does not prove

- **Not accuracy.** No release has been labelled, so precision and recall are unmeasured
  (`docs/ACCURACY.md`).
- **Not a game-behaviour verdict.** Every finding is a fact about bytes in the package.
- **No one-record edit.** The scope demo adds a *file*, because making CodeHair see a single
  changed record requires writing a real plugin, and this repo has no plugin writer. What live data
  does show is that record fingerprints are stable: a real plugin re-read against its own manifest
  reports zero record changes. Proving one changed record gates while 2,000 stay pre-existing is
  covered by `tests/` (`RecordScope`), not by live data. `--lines` is likewise covered by a stubbed
  test, and by hand on a real plugin.

## Verifying your own release instead of a modlist

```
python -m codehair manifest "C:/releases/MyMod" -o SHIPPED.json --version 1.2.0     # on the published build
python -m codehair verify "C:/releases/MyMod-next" --baseline SHIPPED.json \
       --expect-version 1.3.0 --strict                                              # before publishing
```

## Other things here

```
docs/RULES.md        the 26 rules, what makes each go red
docs/ACCURACY.md     what has and has not been measured
python -m bench.mutation                  every rule must be able to go red
python -m unittest discover -s tests      the behaviour tests
codehair.cmd / codehair.sh                the CLI from any working directory
```
