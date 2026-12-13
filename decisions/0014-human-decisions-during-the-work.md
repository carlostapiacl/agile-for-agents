# 0014. A record of human decisions during the work

- Status: Accepted (2026-12-12)
- Author: maintainer
- Affects: spec/CORE.md (C01, C11), spec/RUNTIME.md (R00, through the structure check),
  spec/schema/bundle-0.4.schema.json, reference/validate.py, tests, conformance vectors,
  method/02-roles.md, method/09-adoption.md, method/glossary.md, spec/THREAT-MODEL.md
- Supersedes: (none)

## Context

The method says that every decision that matters has a person attached ([roles](../method/02-roles.md)),
and the adoption guide asks to keep the answers people already gave, with their scope. The bundle
recorded people only as gate evaluators and waiver approvers. A question escalated to a person
while the work ran, and the answer that changed what an agent did, left no trace in it.

The field review (item 6) asked for that record. A read-only look at the same team's records on
2026-12-12 shows what a team keeps without a format. All 2,054 answered decisions had the time of
the answer. 1,328 (65%) named who answered and the channel. In the other 726, the channel is missing, and
only 116 of them name who answered. None recorded what the person was shown when they answered: the
case file was built on the fly and never kept. The free-text note, present in 97%, was the only
clue, and only sometimes.

## Decision

- **`decisions`**, an optional field of the bundle: each
  `{ id, intentId, revision, by, at, question, answer, saw, appliesTo }`. Absent means none; every
  bundle valid before keeps its decision.
- **C11** owns it, since it is about who decides:
  - `id` is a unique identifier.
  - `intentId` is the bundle's, and `revision` runs from 1 to the bundle's (a decision on an earlier
    revision is still part of the history).
  - `by` is a declared person who is not a contributor. An answer an agent gives itself, or that the
    planner or a producer gives, is not a human decision on the work.
  - `at` is no later than `evaluatedAt`.
  - `question` and `answer` are non-empty text.
  - `saw` is the digest of what the person was shown when deciding (the case file, the diff, the
    report), so that what they approved can be compared with what was there.
  - `appliesTo` names at least one work unit or gate of the bundle: the scope of the answer.
- **Structure (R00).** In structure-only mode each decision must be well formed.
- The profile does not check that `saw` matches anything. It is the decider's claim, like the
  `base` of a base run, and it is useful only when the shown content is kept where the digest can
  be recomputed.

## Alternatives considered

- **A free channel field** (command line, console, chat). It tells how the answer arrived, not who
  gave it or what they saw. It stays out of the profile; adapters may keep it in their own records.
- **Scope as text** ("this repository", "everywhere"). It cannot be checked against the bundle. A
  scope wider than the intent belongs in policy, and that is outside the bundle.
- **Requiring decisions.** No offline check can know that a question was asked. Optional, like the
  other history fields.
- **Binding `saw` to the plan or subject digests.** A person is usually shown something else: a
  summary, a failing check, part of a diff. Requiring one of the bundle's digests would push teams to
  record a digest that is not what was seen.

## Consequences

- 19 new core and 1 new runtime reference tests and their vectors. No existing vector changes its
  result.
- Open (threat model, point 12): a decision left out, or a `saw` that does not match what was shown,
  is not detected.
- Still open from the field review: the requirement-to-evidence trace.
