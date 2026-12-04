# service/ — Tier 3 (design only)

Not built, and it should not be built before Tiers 1 and 2 are trusted. The engine is a pure
function of `(package, config, baseline) -> codehair.report/2`, so the service adds no rule logic
and must never add any.

What it needs when the time comes:

| Piece | Why | Constraint |
|---|---|---|
| Job queue | a package takes seconds; a corpus run takes minutes | idempotent per (repo, commit, package hash) |
| Object storage | releases are large (BSAs, meshes); the engine reads a zip or an extracted folder | never store extracted trees; never serve a package publicly |
| Auth | per-repo tokens, no shared credentials | scope writes to the repo the token names |
| Per-repo config | `codehair.json` lives in the repo, not in the service | the service may not inject rules |
| Cost ceiling | LLM tiers only; Tier 0 is free | a review that exceeds its budget reports COULD-NOT-CHECK, not a partial pass |

Hard rules carried up from the engine:

1. **Never extract a submitted archive** — the unsafe-path rule would otherwise make the service
   the vulnerability.
2. **A timed-out check is a Note**, so the report cannot look clean when the run was cut short.
3. **The JSON schema is the API.** Comment text is rendered from it; nothing parses prose.
4. **Two-account isolation is tested before launch**, not after: one repo's package must never be
   readable through another's job.
