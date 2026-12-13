# 0010. Hidden checks must discriminate, and approvals bind to what was seen

- Status: Accepted (2026-12-12)
- Author: maintainer
- Affects: method/01-artifacts.md, method/04-gates.md, method/09-adoption.md, method/glossary.md,
  spec/THREAT-MODEL.md
- Supersedes: (none)

## Context

On 2026-12-12 the maintainer compared AFA with a working multi-agent setup (private, not named here)
whose reviewer writes held-out checks before the work runs. Two lessons held after checking its code:

1. **A hidden check that passes without the change proves nothing.** That setup refuses a held-out
   check that also passes on the base the work started from, and sustains a reviewer's veto only when
   its check fails twice on the submitted commit. AFA required hidden checks to exist, be committed and
   be run at G3, but never that they tell a correct change from no change at all. A suite of checks
   that pass on the base satisfies C17 and accepts anything.
2. **Approving an identifier is not approving its content.** In several tools of the same setup an
   approval was recorded against an id or a status, so it stayed valid after what it covered changed:
   content edited after a person approved it went out with that approval, and an approval was carried
   to a candidate whose base had changed. AFA's gates already bind evidence to digests (C09), but the method gave no guidance for
   the human approval step that feeds them.

## Decision

- **Discriminating hidden checks** (method): a hidden check that tests a new or changed behaviour MUST
  fail on the base the work starts from, and the holder records that run when committing the suite at
  G0. A check that guards behaviour the intent must not change passes on the base and after; its
  contract says so. G0 checks it; G3 does not accept a committed check that was never shown to fail
  where it should.
- **Checks added after submission** are exploratory: a verifier may run more checks on the subject,
  but the committed suite is the one G0 judged. Changing it is a new intent revision.
- **Approving what was seen** (adoption guidance): the approval command carries the digest of what the
  person saw, and the system compares it with the current content before recording the decision; a
  mismatch is refused, not silently applied. Added with three other patterns from the same review:
  precedents before escalating, owner amendments to a contract, and measuring how much a person
  corrects as well as whether they approved.

The core profile does not change: the bundle has no field for the base run, so the core evaluator
cannot check discrimination offline. It is listed as open in the threat model, with a recorded base
run per hidden check as a candidate field for a later version.

## Alternatives considered

- A new core rule now. Rejected for v0.4: it needs a schema field, vectors and a decision on how a
  holder proves a run on the base without revealing the check; that is a proposal of its own.
- Leaving it to the verifier's judgement. Rejected: a suite that cannot fail is exactly the fitting
  that hidden checks exist to prevent.

## Consequences

No conformance vector changes. Adopters who commit suites without a base run are not conforming to the
method, though their bundles still pass the core evaluator; the threat model says so.
