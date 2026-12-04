# surface/ — Tier 2 (scaffold, not proven)

The PR surface turns a CodeHair JSON report into a review on a pull request: a summary comment
carrying the denominators, and one inline comment per (rule, file, line).

**Status: scaffold.** `action.yml` runs the CLI and uploads the reports. It has not been executed
on a real pull request, has no comment API client yet, and makes no claim to be a working bot.
Tier 2's exit criteria are in `../ROADMAP.md`.

What Tier 1 must deliver first: a finding that names the changed line. Inline comments on
whole-package findings are noise, and a bot that reposts 23 comments per push gets switched off
within a week.

Required pieces, in order:

1. `fingerprint` per finding (rule + file + normalised line/record) so a push updates a comment
   instead of duplicating it.
2. `render_markdown` gains the fingerprint as a hidden marker.
3. Comment client: create/update/resolve, with a per-PR index of fingerprints it owns.
4. Blocking decision from the JSON `result.failed`, never from parsed prose.
