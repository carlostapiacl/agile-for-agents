# 4. Gates

A gate is a **decision point**: something is allowed to progress or it is not. Each gate has a
question, an evaluator, required evidence, a failure action and a rule for when people are involved.
Gates are not checklists; a gate passes only on evidence bound to the digest of what it judged: the
intent revision for G0, the plan for G1, the subject for every other gate ([evidence](07-evidence.md)).

AFA has five gates, one continuous control and one post-release review. Why this changed from
the eight gates of v0.1 is in [AEP 0001](../decisions/0001-gates.md).

## Overview

| Gate | Question | Transition | Evaluator | Fails to |
|---|---|---|---|---|
| **G0 Ready** | Is the intent complete and testable? | Proposed → Ready | By risk tier: an automated completeness check at low risk, the intent owner at medium and high ([risk](05-risk.md)) | Proposed |
| **G1 Planned** | Is this plan, with this authority and budget, approved? | Ready → Authorized | Approver | Ready |
| *Guardrails* | Is this action allowed, right now? | (continuous) | Control plane policy | Action denied; escalate |
| **G2 Verified** | Does the exact subject pass every deterministic check? | Executing → Verified | Checker the producer does not control | Repair |
| **G3 Accepted** | Does an independent verifier accept it against the contract? | Verified → Accepted | Verifier independent of every contributor | Repair or Rejected |
| **G4 Released** | Should this accepted subject ship, how, and with what rollback? | Accepted → Released | Release authority | Accepted (held) |
| *Outcome review* | Did the release achieve the outcome? | Released → Closed / Reopened | Intent owner | Reopened |

## G0 Ready

- **Evidence**: the intent with every required field; the verification contract; the risk factors.
- **Checks**: outcome is observable; non-goals stated; every constraint is checkable; the hidden part
  of the verification contract exists, committed by the digest of its suite, and is held by a
  principal that is not a contributor (usually the verifier); every hidden check for a new or changed
  behaviour was shown to fail on the base, recorded as the G0 evidence's `baseRun`; budget and risk set.
- **Automatable**: completeness checks always; the decision itself for low risk.
- **Common failure**: an outcome nobody can verify ("improve the UX"). Rewrite until it is testable.

## G1 Planned

- **Evidence**: the plan graph (acyclic, every dependency resolved); impact on contracts, APIs and
  architecture decisions; the grants each work unit needs; budget split and attempt limits.
- **Checks**: delegated grants are a subset of the intent's; nothing in the plan touches what the
  non-goals exclude; budget covers the plan with room for retries; architecture impact reviewed.
- **Separation**: the planner never approves its own plan; for medium and high risk the approver is
  a person and not a contributor.
- **Automatable**: for low risk, when the plan stays inside a standing policy (pre-approved scope,
  grants and spend).

## Guardrails (not a gate)

Enforced by the control plane at every tool call, file write, network request and command:
authority, scope, budget, rate and sandbox boundaries. They produce a **decision log** that later
gates can use as evidence, but they never "pass": a run either stayed inside them or it did not.
A guardrail violation denies the action and escalates; it is never silently retried.

## G2 Verified

- **Evidence**: build, unit and contract tests, static analysis, security scanning, dependency and
  licence checks, each run against the frozen subject digest, with output digests.
- **Integration is part of G2.** The subject is the candidate as it would be merged, so checks run on
  the integrated tree, not on an isolated branch.
- **Separation**: the checker runs in an environment the producer cannot modify. A producer's own
  report that "tests pass" is not G2 evidence.
- **Automatable**: always.

## G3 Accepted

- **Evidence**: results of the hidden acceptance checks and of every regression check of the
  capability ([production feedback](10-production-feedback.md)); the verifier's review that every
  clause of the verification contract has evidence ([traceability](07-evidence.md#traceability)); semantic review findings; for UI work, observed behaviour.
- **Separation**: the evaluator planned and produced no part of the subject and was not given the
  producers' context as instructions. For high risk the evaluator is a person, who may use agents as tools.
- **Automatable**: by an independent agent for low risk; by an independent agent plus sampled human
  review for medium risk; never fully for high risk. The sample is drawn **before** G3 is decided. For a
  subject in the sample, a person decides G3 and is the G3 evaluator; the independent agent's review is
  part of what that person reads (in the report the evidence references), and the person's verdict is
  the gate's. The sampling rate and who draws the sample are policy, not the verifier's choice; the draw
  is recorded with its time, between G0 and G3, by a person or system that neither worked on the
  subject nor decides its G3 (spec rule C18).
- **Hidden checks**: committed at G0 by the digest of the suite, held by someone who did not plan or
  produce the work, kept where no grant of the intent or of a work unit reaches; G3 runs that suite and all of its checks
  (spec rule C17). Checks the verifier adds after seeing the subject are exploratory: they can deny,
  but they are not the committed suite, and changing that suite is a new intent revision. A failing
  one is recorded in the G3 evidence's `findings`, and G3 cannot pass with it.
- **Unstable checks**: a failing check is run again on the same subject before the verdict, and a
  failure counts only when it reproduces. A check that passed and failed on the same subject is
  unstable: it is listed in the evidence's `unstable`, and no gate passes with one (spec rule C10). Fix
  or replace the check (for a hidden check, in a new intent revision); do not run it until it passes.
- **Rejections are kept**: a failing verdict goes into the bundle's `rejections`, with its reason. A
  gate that rejected a subject does not pass that same subject later under the same revision and
  policy, and a rejection with no later verdict still denies the gate (spec rule C10): change the
  subject, or, where the risk allows a waiver, a person waives it.
- **Acceptance is not authority to merge or deploy.** That is G4.

## G4 Released

- **Evidence**: G3 acceptance for this subject; release plan; rollback plan for medium risk, and its
  test for high risk; change window and notification where required.
- **Automatable**: for low risk when the change is reversible and policy allows continuous delivery.
- **Failure**: the subject stays Accepted and can be released later while its evidence is valid.

## Outcome review (not a gate)

After release, the intent owner compares observed results with the outcome the intent promised,
over a window set in the intent. Required for high risk, sampled for medium, optional for low. A
negative review reopens the intent as a new revision; it never "un-releases" by itself (rollback is
an operational decision).

## Rules for every gate

1. **Fail closed.** A required gate without passing, current evidence, or a valid waiver where the
   tier allows one, denies progression; so does unknown, stale, ambiguous or failing evidence on any
   gate ([core](../spec/CORE.md) C03, C10, C12).
2. **Declared means binding.** If a gate that is not required still records evidence, and that
   evidence fails, progression is denied. Do not run a check you are prepared to ignore.
3. **No self-approval.** See the separation rules in [roles](02-roles.md).
4. **Waivers are exceptional.** A waiver names the gate, the person granting it, the reason and an
   expiry, and is granted by a person, authorised to waive that gate, who planned and produced no part
   of the subject. G0 and G3 are never
   waivable; which other gates may be waived depends on the tier ([risk](05-risk.md)). Waivers are
   reported with every acceptance.
5. **Recorded.** Every decision records evaluator, evidence, policy version and time.
6. **Custom gates** may be added (security review, data protection, accessibility). They use the
   same rules and are named `X-<name>` so tools can tell them from the core gates.
