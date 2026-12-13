# 0011. A protocol for the C14 enforcement test, and pinned action definitions

- Status: Accepted (2026-12-12)
- Author: maintainer
- Affects: spec/ENFORCEMENT-TEST.md (new; first written under research/, moved to spec/ on 2026-12-12), research/labs/L05-conformance/README.md,
  spec/RUNTIME.md, spec/CORE.md, spec/ADAPTERS.md, spec/THREAT-MODEL.md, method/09-adoption.md,
  method/glossary.md
- Supersedes: (none)

## Context

The same comparison that led to [AEP 0010](0010-discriminating-checks-and-approving-what-was-seen.md)
left two lessons for C14.

1. **What an independent enforcement test must contain.** AFA said that claiming C14 needs "an
   independent test" of the runtime and left the test undefined. The setup it was compared with tests
   sandboxes this way: every case has an attack and a control, runs once without the sandbox
   (baseline) and once under it, is judged by a witness outside the system under test, and reports
   results that are not passes, such as an attack that never worked even without the sandbox, or a
   control the sandbox broke. Without those parts, a runtime that refuses everything passes, and a
   runtime that logs a denial it did not enforce passes too.
2. **A grant names an action, not what the action does.** In that setup, a tool whose definition
   changed after it was approved is quarantined until its owner approves it again: the approval was
   of a definition, recorded by its hash. In AFA, a grant is `{action, scope}` and the action name
   belongs to the adapter. If the tool behind a name changes between plan approval and dispatch, the
   grant follows the name.

## Decision

- **Enforcement test protocol** in L05: cases E1 to E6 for R03, R04 and R06 (outside the grants,
  outside the scope, revocation, hidden scope, budget, action after a denial), each with an attack, a
  control, a baseline under an allow-all reference control plane and a witness the runtime cannot
  write. Results: `enforced`, `bypassed`, `control-broke`, `log-disagrees`, `inconclusive`,
  `vacuous`, `invalid-baseline`, `not-applicable`, `harness-error`. The harness is checked first
  against allow-all and deny-all reference control planes. A runtime may claim C14 when a report by
  someone other than its authors has every applicable case of E1 to E6 `enforced`.
- **Pinned action definitions** (adapter guidance, SHOULD): the control plane records a digest of
  each granted action's definition when the plan is approved, and at dispatch refuses, or escalates
  to a person, an action whose definition no longer matches. Case E7 tests it for runtimes that
  declare it. It is not a core requirement in 0.4: the bundle has no field for those digests, so it is
  listed as open in the threat model.

## Alternatives considered

- **Making pinned definitions a core requirement now.** It needs a bundle field and vectors, and no
  adapter has been run against a runtime yet. Guidance first; a requirement once an adapter shows the
  field is enough.
- **Accepting the decision log as evidence of enforcement.** That is what the threat model warns
  against (a conforming log written by a runtime doing something else). The log is checked in the
  test, against the witness, not instead of it.

## Consequences

- No change to the core or runtime profiles, schemas or vectors. The C14 claim now has a defined test;
  it is still not run.
- The L05 table and the runtime profile point to the protocol.
- Open: running the protocol against a real runtime, and a bundle field for pinned definitions.

Amended by [AEP 0012](0012-unstable-checks-base-runs-findings-and-rejected-runs.md#revision-after-an-adversarial-review):
each case says what the log shows, E5 and E6 have a second attack (E5b, E6b), and a C14 claim needs
every applicable case from E1 to E6b.
