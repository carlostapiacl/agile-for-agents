# AFA Enhancement Proposals (AEPs)

Every normative change to AFA, and every design decision worth explaining later, is a numbered file in
this folder: an **AFA Enhancement Proposal (AEP)**. Accepted proposals stay here as the record of why
the specification looks the way it does, including what each one replaced.

## When one is needed

A proposal is required for anything that changes what a conforming implementation must do: a rule, a
field, a schema, an expected decision in the conformance vectors, a profile or a version. Editorial
changes do not need one ([GOVERNANCE.md](../GOVERNANCE.md#decisions)).

## Lifecycle

| Status | Meaning |
|---|---|
| Draft | Open for discussion; may change completely |
| Accepted | Decided; the change is being made across the layers |
| Final | Implemented in the text, schemas, vectors and reference checkers, and released in a version |
| Superseded | Replaced by a later proposal, named in the file |
| Withdrawn | Dropped by its author or rejected, with the reason |

The status line of each file carries the date of its last change of status.

## How to write one

Copy [TEMPLATE.md](TEMPLATE.md) to the next free number in the index below (`NNNN-short-title.md`), fill it in, and open it
for review. Number and title stay for life; a later change is a new proposal that supersedes it.

## Index

| AEP | Title | Status |
|---|---|---|
| [0001](0001-gates.md) | Five gates instead of eight | Accepted (2026-12-11) |
| [0002](0002-generic-and-local.md) | Generic method, manifesto first, local verification | Accepted (2026-12-11) |
| [0003](0003-production-feedback.md) | Production feedback through the capability | Accepted (2026-12-11) |
| [0004](0004-bundle-v0.4.md) | The bundle carries what the gates judged, and C14 gets a log profile | Accepted (2026-12-11) |
| [0005](0005-v0.4-second-review.md) | v0.4 after the second review | Accepted (2026-12-11) |
| [0006](0006-standard-form.md) | Standard form: conventions, schemas, RFC 8785, conformance vectors, governance | Accepted (2026-12-12) |
| [0007](0007-bindings.md) | Bindings to in-toto, OpenTelemetry and the AAIF stack | Accepted (2026-12-12) |
| [0008](0008-precedence-and-names.md) | Which requirement is reported first, and one name per concept | Accepted (2026-12-12) |
| [0009](0009-consistency-review.md) | What the consistency review changed | Accepted (2026-12-12) |
| [0010](0010-discriminating-checks-and-approving-what-was-seen.md) | Hidden checks must discriminate, and approvals bind to what was seen | Accepted (2026-12-12) |
| [0011](0011-enforcement-test-and-pinned-actions.md) | A protocol for the C14 enforcement test, and pinned action definitions | Accepted (2026-12-12) |
| [0012](0012-unstable-checks-base-runs-findings-and-rejected-runs.md) | Unstable checks, base runs, exploratory findings, and audits of rejected runs | Accepted (2026-12-12) |
| [0013](0013-rejection-history.md) | Rejection history per gate | Accepted (2026-12-12) |
| [0014](0014-human-decisions-during-the-work.md) | A record of human decisions during the work | Accepted (2026-12-12) |
| [0015](0015-criteria-trace.md) | A trace from each acceptance criterion to the checks that prove it | Accepted (2026-12-12) |
| [0016](0016-second-review-of-the-field-review-aeps.md) | Fixes from the review of AEP 0013 to 0015 | Accepted (2026-12-12) |
| [0017](0017-lessons-from-the-first-real-runs.md) | Lessons from the first real runs: refused requests, estimated costs, inputs, the boundary | Accepted (2026-12-13) |
| [0018](0018-lessons-from-the-enforcement-test-and-the-first-flow.md) | Lessons from the first enforcement test and the first whole flow, on Claude Code and Codex | Accepted (2026-12-14) |
| [0019](0019-gates-that-cannot-decide-escalations-and-delegation.md) | Gates that cannot decide, escalations, and delegated answers: a week with one owner | Draft (2026-12-14); point 3 implemented |
