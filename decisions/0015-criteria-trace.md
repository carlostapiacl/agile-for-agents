# 0015. A trace from each acceptance criterion to the checks that prove it

- Status: Accepted (2026-12-12)
- Author: maintainer
- Affects: spec/CORE.md (C01, C02, C17), spec/RUNTIME.md (R00, through the structure check),
  spec/schema/bundle-0.4.schema.json, reference/validate.py, tests, conformance vectors,
  method/01-artifacts.md, method/glossary.md, spec/THREAT-MODEL.md
- Supersedes: (none)

## Context

The verification contract lists check ids (visible and hidden) and judgement criteria in text. It
does not say which check proves which part of the outcome. A reviewer reading a passing G3 sees
that every check ran, not that every criterion the owner wrote has a check behind it, and an
acceptance criterion without any check passes unnoticed.

The field review (item 8) asked for that trace. A read-only look at the same team's records on
2026-12-12 shows what a team gets when the trace is kept by id only. They hold 4,256 acceptance
criteria, and every criterion run points to its criterion: none is orphaned. None of the 401 active
criteria without a run belongs to a delivered task (all are in tasks cancelled, drafted, waiting or
blocked), so coverage at delivery held. What the link does not carry is the wording: 132 criteria
were rewritten from an earlier one that already had runs, and a run records the criterion's id,
not the text it checked. After a rewrite, nothing in the record tells which wording a run proved.

## Decision

- **`criteria`**, an optional field of `intent.contract`: each `{ id, statement, checks }`. Absent
  means none; every bundle valid before keeps its decision.
- **C02** checks its form: `id` a unique identifier, `statement` non-empty text, `checks` at least
  one unique identifier.
- **C17** checks the trace:
  - every check a criterion names is a visible or hidden check of the contract (a regression check
    of the capability, or an exploratory finding, does not prove a criterion of this intent);
  - every such check was run by evidence that passed: the G3 evidence, or the G2 evidence when it
    passed without a waiver. A waived G2 proves nothing, whatever its verdict (AEP 0016).
- **Content binding comes from where the field lives.** The criteria are part of the intent, so the
  intent digest that G0 judges covers their wording, and the plan digest that G1 judges covers it
  too. Rewording a criterion under the same revision leaves G0 and G1 stale (C09). Under a new
  revision, all the evidence is stale. G2 and G3 evidence binds the revision number, not the intent
  digest: if a team rewords a criterion, keeps the revision and records a new G0 and G1, the old G2
  and G3 evidence still binds, and only the order of the gates (G0 no later than G3, C09) shows it,
  as far as the recorded times can be trusted. Reword in a new revision ([AEP 0016](0016-second-review-of-the-field-review-aeps.md)).
- **Structure (R00).** In structure-only mode each criterion must be well formed (C02 is part of
  the structure).

## Alternatives considered

- **A digest of the criterion in each evidence item.** It repeats what the intent digest already
  binds, and it adds a second place that can disagree with the first.
- **Requiring every check of the contract to belong to a criterion.** Teams keep checks that guard
  behaviour rather than prove the outcome (lint, contract tests). The trace runs from the criterion
  to its checks, not the other way round.
- **Requiring criteria.** A bundle that predates the field, or a team that writes the outcome as a
  single check, would be denied for a gap the profile cannot judge. Optional, like the other fields
  of the field review.
- **Moving judgement criteria into `criteria` with an empty `checks`.** They are judged by a person,
  not run; they stay in `judgement`, with who judges.

## Consequences

- 19 new core and 1 new runtime reference tests and their vectors. No existing vector changes its
  result.
- A criterion that names only hidden checks says, through its id, what a hidden check is for. The
  statement is in the intent, which producers read; write it as the outcome, not as the test.
- afa-js, frozen since AEP 0008, does not know the field: it passes 4 of the 19 new core vectors
  and the new runtime one, because both deny an unknown field.
