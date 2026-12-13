# 0004. The bundle carries what the gates judged, and C14 gets a log profile

- Status: accepted (2026-12-11)
- Affects: spec/CORE.md (v0.4), spec/RUNTIME.md (new), spec/THREAT-MODEL.md, reference/validate.py,
  reference/runtime_check.py (new), tests/, spec/examples/, method/01, 02, 04, 06, 07, glossary, visual/

## Context

Three coding agents reviewed v0.3 independently (adoption). All three found
that G0 and G1 were bound to a projection: the bundle's intent had no scope, non-goals, constraints,
verification contract or capability, and work units had none of the inputs, outputs, evaluator or
attempt limit the method gives them. So the parts of an intent that matter most could change without
making G0 stale. They also found that hidden checks were not committed before execution, that the
medium-risk human sample left no trace, that a planner could accept the work it planned, that the
capability record had no revision in the bundle, that verification cost was outside the budget, and
that C14 had no contract an adapter could be tested against.

## Decision

- The bundle (v0.4) carries the whole intent: capability, outcome, context, scope, non-goals,
  constraints, budget and the verification contract, whose hidden part is committed by the digest of
  the suite, with its holder and where it is kept. The intent digest that G0 judges covers all of it.
- The plan carries its planner, and work units their inputs, outputs, evaluator and attempt limit.
  The plan digest that G1 judges covers all of it.
- The capability carries its revision and must be the one the intent names (C15).
- Evidence carries the policy version and time it was produced, and G3 evidence the suite it ran.
- Verification costs count against the same budget (C07).
- The planner is a contributor like the producers: it never decides G2, G3, G1 from medium risk, or a
  waiver on that work (C11, C12).
- New rule **C17 Hidden checks**: at least one, committed at G0, held by a non-contributor, out of
  reach of every producer grant, and all of them run by G3 on the committed suite.
- New rule **C18 Sampling**: at medium risk the sample is drawn before G3 by a person or system that
  did not work on the subject, and a sampled G3 is decided by a person.
- A **runtime profile** (R00–R07) states what a control plane's decision log must show for C14:
  reservation before dispatch, every action decided against grants and revocations, denials that stop
  the attempt until a person resumes it, costs settled from provider records, and a ledger that
  matches the log. A reference checker implements it offline.

## Consequences

- v0.3 bundles are not valid v0.4 bundles. Migration needs information v0.3 did not have (scope,
  contract, planner, work unit contracts), so it is not mechanical; the examples were migrated by hand.
- Offline acceptance now detects a changed scope or contract, a swapped hidden suite, a planner acting
  as verifier and a missing sample. It still trusts what it is told: forged evidence, identities or
  logs remain the production profile's problem ([threat model](../spec/THREAT-MODEL.md)).
- C14 has a testable target for logs. Testing that a runtime really enforces what its log says is
  still open (L05).
