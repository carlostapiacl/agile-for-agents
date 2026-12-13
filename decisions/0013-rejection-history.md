# 0013. Rejection history per gate

- Status: Accepted (2026-12-12)
- Author: maintainer
- Affects: spec/CORE.md (C01, C09, C10), spec/RUNTIME.md (R00, through the structure check),
  spec/schema/bundle-0.4.schema.json, reference/validate.py, tests, conformance vectors,
  method/04-gates.md, method/glossary.md, spec/THREAT-MODEL.md
- Supersedes: (none)

## Context

A bundle holds at most one evidence item per gate (C09), the one that decides it. Every rejection
before it is gone. The field review (item 4) found a third of the
team's items reworked (290 of 895, 385 rework cycles), all of them invisible to AFA. A later read of
the same team's records, in the week of 2026-12-07, found one item rejected 25 times by an automated
check of its criteria, always with the same reason, and only the reason code kept.

Two things are lost. A reviewer of the bundle cannot see how hard the gate was to pass. And nothing
stops the roulette: running the same evaluator on the same subject until it says `pass`, then
recording only that run.

## Decision

- **`rejections`**, an optional field of the bundle: earlier failing verdicts, each
  `{ gate, intentId, revision, subject, evaluator, reference, digest, checks, policy, producedAt, reason }`.
  Absent means none; every bundle valid before keeps its decision.
- **C09.** Each rejection MUST name a defined gate, the bundle's intent id, a revision from 1 to the
  bundle's, a digest as `subject`, and an evaluator listed for that gate. `reference` is a URI, `digest`
  a digest, `checks` unique identifiers, `policy` an identifier, `reason` non-empty text. `producedAt`
  MUST NOT be later than `evaluatedAt`, nor later than the evidence that decides the same gate: the
  history comes before the verdict it led to.
- **C10.** A gate MUST NOT pass a subject it rejected under the same intent revision and the same
  policy, unless a valid waiver covers the gate. Passing it again means the evaluator's verdict on
  that subject is not stable: the method's remedy is the one for unstable checks (fix the check or the
  evaluator), or a person waives the gate where the risk allows it.
- **Structure (R00).** In structure-only mode each rejection must be well formed and name a defined
  gate, like evidence and waivers.
- Rejections from earlier revisions or other subjects are history only: they never deny.

## Alternatives considered

- **Several evidence items per gate, the last one deciding** (the field review's first option).
  It changes what "the evidence of a gate" means for every rule, binding and vector written for 0.4.
  A separate list keeps C09 to C18 as they are.
- **Rejected subjects in the ledger.** The ledger records spend per attempt; a gate verdict is not an
  attempt, and G0 and G1 judge digests that are not subjects.
- **Requiring the history.** Nothing could check that it is complete, short of a signed log of every
  evaluator run. Optional, like `baseRun`, until a production profile can attest it.
- **Denying any pass after a rejection, waiver or not.** It would leave no way out when the evaluator
  was wrong. Gates that cannot be waived (G3 at every risk, G2 at medium and high) still have none:
  the subject must change.

## Consequences

- 18 new core and 2 new runtime reference tests (316 in all) and their vectors (211 core, 70 runtime).
  No existing vector changes its result. Each new rule was undone once; every one turned a test red,
  two only after a test was added for them (the evaluation-time bound and the structure check).
- The roulette is closed only for runs that are recorded; leaving a rejection out is still possible
  (threat model, point 11).
- The in-toto binding has no predicate for a rejection yet: open.
- Still open from the field review: a record of human decisions during the work, and the
  requirement-to-evidence trace.
