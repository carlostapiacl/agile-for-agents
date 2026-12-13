# 0001. Five gates instead of eight

- Status: accepted (2026-12-11)
- Affects: method/04-gates.md, method/05-risk.md, spec/CORE.md

## Context

v0.1 defined eight gates: G0 readiness, G1 architecture and contract impact, G2 continuous execution
authorisation, G3 technical verification, G4 independent semantic verification, G5 integration,
G6 release authority, G7 outcome monitoring. Reviewing them against the lifecycle showed four problems.

1. **G2 was not a gate.** It ran continuously during execution, so "G2 passed" had no meaning: a run
   is either inside its authority or not, at every action. Listing it with the gates invited tools
   to record a single "pass" for it, which is exactly the after-the-fact check C09 of v0.1 warned
   against.
2. **G7 could never pass before acceptance.** Outcome monitoring happens after release. Any intent
   that listed G7 as required could not be accepted, so in practice it would be dropped or faked.
3. **G3 and G5 overlapped.** Integration checks are technical checks run on the integrated candidate.
   Once evidence is bound to the subject digest and the subject is the integrated tree, a separate
   integration gate repeats G3 on the same digest.
4. **G1 did not authorise anything.** It reviewed architecture impact, but no gate approved the plan,
   the authority delegated to work units, or the money they could spend. Those are the decisions
   people most need to keep.

There was also no rule for which gates could be waived, and independence was a flag the caller set
on each gate, so a bundle could declare G4 "not independent" and approve itself.

## Decision

| v0.2 | Replaces | Change |
|---|---|---|
| G0 Ready | G0 | Same purpose; owner decides at high risk |
| G1 Planned | G1 | Now approves plan, grants and budget, with architecture impact as evidence |
| Guardrails | G2 | No longer a gate; continuous enforcement with a decision log (C14) |
| G2 Verified | G3 + G5 | Deterministic checks on the integrated subject |
| G3 Accepted | G4 | Independent acceptance; independence defined by the spec, not a flag |
| G4 Released | G6 | Release authority; outside the acceptance profile |
| Outcome review | G7 | No longer a gate; closes or reopens the intent |

Also decided:

- Minimum gates per tier, enforced by the spec (C03).
- G0 and G3 are never waivable; other waivers depend on tier (C12).
- Evidence recorded for a non-required gate is still binding (C10): a failing check cannot be ignored
  by simply not listing its gate as required.
- Custom gates use the `X-` prefix.

## Consequences

- Bundles from v0.1 are not valid v0.2 bundles; gate ids changed meaning. There is no automatic
  migration, since v0.1 had no users beyond its tests.
- Fewer human decision points for low risk, the same or more for high risk.
- Runtime enforcement becomes visibly separate from gate decisions, which makes clear that offline
  validation does not provide it.
