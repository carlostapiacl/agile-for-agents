# 0016. Fixes from the review of AEP 0013 to 0015

- Status: Accepted (2026-12-12)
- Author: maintainer
- Affects: spec/CORE.md (C10, C17, R00 structure), spec/RUNTIME.md (R00), reference/validate.py,
  reference/runtime_check.py, tests, conformance vectors, decisions 0014 and 0015, method/03, 04, 07,
  09 and the glossary, README.md, adoption/README.md
- Supersedes: (none)

## Context

An adversarial review of the branch, the same day AEP 0013 to 0015 were accepted, built bundles from
the examples and ran both checkers on them. Four cases changed a decision; the rest were wording.

1. A rejection moved out of `evidence` into `rejections` let an optional gate accept with no waiver:
   C10 consulted the rejection only when a later pass existed.
2. A G2 that passed after a rejection, and was then waived, counted as proof of a criterion under C17.
3. R00 accepted a log run on a G0 or G1 approval that no longer held (bound to another digest or
   policy, on an unstable check, a pass after a rejection, or a G1 failure under an expired waiver or
   a waiver of another plan). The core decision reported next to R00 denied each case; R00 did not.
4. In structure-only mode a rejection, a human decision or a base run with values of the wrong type
   (an empty reason, a `saw` that is not a digest, `failed` as an object) passed R00.

## Decision

- **C10.** A rejection bound to the bundle's revision, policy and the digest its gate judges now
  denies the gate when no later evidence decides it, whether the gate is required or not, unless a
  valid waiver covers it.
- **C17.** A G2 proves a criterion only when it passed without a waiver.
- **R00.** Work runs only on approvals that still hold: G0 and G1 evidence bound to the intent id,
  revision, policy and judged digest, with no `unstable` check, and not a pass of what a rejection of
  the same gate, revision, policy and digest rejected; a G1 waiver bound the same way and not expired.
- **Structure.** Structure-only mode checks the format of every value of rejections, human decisions
  and evidence (`checks`, `unstable`, `findings`, `baseRun`), not only their fields.
- **AEP 0015, wording.** G2 and G3 evidence binds the revision number, not the intent digest. A
  criterion reworded under the same revision, with G0 and G1 decided again, keeps the old G2 and G3
  evidence; only the gate order (C09) shows it, as far as recorded times can be trusted. The method
  asks for a new revision; AEP 0015 no longer says the carry-over is impossible.

## Alternatives considered

- **Binding G2 and G3 evidence to the intent digest.** It closes the wording case for good, but every
  bundle and vector would change its binding. Left for a later version; the threat model records it.
- **Leaving R00 to the core decision it reports.** R00 exists so that an audit of a run does not
  depend on acceptance; a run dispatched on a stale approval is a runtime fault, not only an
  acceptance one.

## Consequences

- 3 new core and 14 new runtime reference tests, and 3 core and 11 runtime vectors (some runtime
  tests export the same input pair). No existing vector changes its result.
- Each new rule was undone once; all 12 undos turned a test red.
- Open: `appliesTo` cannot tell a work unit from a gate with the same id; the schema does not encode
  the per-gate limits of `suite`, `baseRun` and `findings`; the text pattern of the schema and the
  checkers' notion of white space differ on a few characters. Recorded for the next review.
