# Threat model and trust boundary

## What the offline check can and cannot know

The reference core evaluator treats a bundle as facts supplied by its caller. It proves that those facts
are internally consistent and satisfy C01–C12 and C15–C18. It cannot tell:

| It sees | It cannot tell apart from |
|---|---|
| A principal declared as `person` | An agent or script declared as a person |
| An evaluator id on a piece of evidence | A forged evaluator string |
| A risk tier | A tier lowered by the caller to avoid gates |
| A reference URI and digest | A URI to a fabricated result, with its digest |
| A ledger with costs | Costs invented or omitted by the caller |
| `evaluatedAt` | A time chosen to keep a waiver alive |
| A subject digest | A digest of something other than what will be merged |
| A capability's risk floor and regression checks | A capability record trimmed by the caller to skip them, or an authentic but older copy of the same capability from before a signal raised the floor |

So a malicious or careless caller can build a bundle that is consistent and false. **"accept" from
the offline profile means "internally consistent and rule-abiding", not "true" or "authorised".**

## What a production profile must add

Each item names the property and a way to get it with existing standards rather than new
cryptography.

| Property | Means |
|---|---|
| Intent revision and risk are the approved ones | Intent stored by the control plane; signed by the owner; risk changes recorded |
| Principals are who they claim | Identities from the runtime and identity provider (OIDC, workload identity such as SPIFFE) |
| Evidence was produced by that evaluator, on that subject | Signed attestations (in-toto, SLSA provenance, Sigstore) with subject digest |
| Evidence content cannot be swapped | Digest of the stored result, verified on retrieval |
| Spend is real | Ledger written by the control plane from provider telemetry, not by agents |
| Time is real | Trusted clock in the evaluator; waivers checked against it |
| Authority was enforced, not just declared | Guardrails at the action boundary with a decision log (C14) |
| Policy is the approved version | Policy as code (for example OPA) with versioned bundles |
| The accepted subject is what ships | Release (G4) checks the subject digest of the artifact it deploys |
| The capability record is the current one | The control plane supplies the record at G3 time, by id, and rejects a bundle whose capability `revision` is older than the stored one |
| Approvals and waivers are not reused | Each is bound to an intent revision and a subject (or plan) digest, and recorded as used by the control plane |

## Adversarial cases still open

Covered by v0.4 checks, **provided the G0 and G1 evidence is authentic** (otherwise see the table
above):

- Risk lowered, scope or contract edited, or the intent filed under another capability after G0: the
  intent digest changes, so G0 is stale (C09), and the bundle must carry the capability the intent
  names (C15).
- Dependency, input, grant, attempt limit or planner changed after G1: the plan digest changes (C09).
- Hidden suite swapped after G0, or a G3 run against another suite (C09, C17).
- A producer granted access to where the hidden checks are kept (C17).
- Budget exhausted by concurrent attempts, an attempt that spends past its reservation, or work that
  leaves nothing for verification: visible in the control plane's decision log (R03, R05 in the
  [runtime profile](RUNTIME.md)).
- An action allowed after its grant was revoked, or an attempt that keeps acting after a denial (R04,
  R06).
- Work dispatched before G0 (and before G1 when G1 has evidence; see open case 7), work still running
  after G2 or G3 judged the candidate, a log written after the bundle was evaluated, a log from another
  plan presented for this one, or a unit run before the units it depends on succeeded (R00, R02).
- A hidden check id, suite or scope leaking into a producer's assignment through a visible field (A01).
- An attestation that swaps in the bundle's current digest for the one its gate judged (I03).
- A grant of the intent itself reaching the hidden checks, or a scope spelled in another case (C17).
- A planner approving its own plan, or a contributor deciding G0 or listed as a G2 or G3 evaluator,
  at any risk (C11).
- Gate evidence dated out of order, or a sample drawn after G3 (C09, C18).
- An attempt left out of the ledger, if the decision log is complete (R07).
- An evaluator re-run on the same subject until it passes, when the earlier rejection is recorded
  (C10, [AEP 0013](../decisions/0013-rejection-history.md)).
- An acceptance criterion whose checks never ran, or evidence carried over to a criterion reworded in a
  new revision, when the bundle records `criteria` (C17, C09, [AEP 0015](../decisions/0015-criteria-trace.md)).
- A gate rejection with no later verdict, a waived G2 as proof of a criterion, and work run on a G0 or
  G1 approval that no longer holds (C10, C17, R00, [AEP 0016](../decisions/0016-second-review-of-the-field-review-aeps.md)).

Still open, not covered by any test and not claimed to pass:

1. Forged identities, evidence, decision logs or capability records (needs authenticated identities
   and signed attestations).
2. Evidence URI that does not resolve, or resolves to different content.
3. Hidden checks leaked into a producer's context by a channel other than its grants (a shared
   model session, a copied file, a person).
4. A reviewer agent that is "independent" by name but shares the producer's context.
5. A runtime that writes a conforming log while doing something else (C14 needs an independent test
   of the runtime, not only of its log: the [enforcement test](ENFORCEMENT-TEST.md),
   which reports it as `log-disagrees`).
6. A producer granted release-only actions (merge, deploy). Action names belong to the adapter, so
   the core profile cannot tell them apart; a vocabulary of release-only actions per adapter is open.
7. Plan approval without G1 evidence (a G1 waiver, or standing policy at low risk) has no approval
   time, so R00 can only check that work started after G0.
8. Times are the evaluators' claims: the gate order (C09) and the draw time (C18) prove ordering only
   with a trusted clock.
9. A hidden suite whose checks pass without the change. The method requires each check for a new or
   changed behaviour to fail on the base ([AEP 0010](../decisions/0010-discriminating-checks-and-approving-what-was-seen.md)),
   A bundle can record that run (`baseRun` in the G0 evidence, [AEP 0012](../decisions/0012-unstable-checks-base-runs-findings-and-rejected-runs.md)),
   but it is optional in 0.4, so a bundle that leaves it out still hides it. And the core evaluator
   cannot tell a check of new behaviour (which must fail there) from one that guards behaviour (which
   passes), nor check that `base` is the base the plan started from: both are the holder's claims.
10. An action whose definition changed after the plan was approved. A grant names an action, and the
    tool behind the name may change. Adapters SHOULD pin each granted action's definition by digest
    ([adapters](ADAPTERS.md#pinned-action-definitions), [AEP 0011](../decisions/0011-enforcement-test-and-pinned-actions.md));
    the bundle has no field for those digests yet.
11. A rejection left out of the bundle. `rejections` is optional and nothing checks that it is
    complete, so a re-run that passes after an unrecorded rejection looks like a first pass. Closing it
    needs a signed log of every evaluator run.
12. A human decision left out of the bundle, or one whose `saw` digest is not what the person was
    shown ([AEP 0014](../decisions/0014-human-decisions-during-the-work.md)). The profile checks who
    decided and on what; that the record is complete and the digest honest needs the shown content kept.
13. A check that does not test what its criterion states. `criteria` ties a statement to check ids
    ([AEP 0015](../decisions/0015-criteria-trace.md)); whether the check proves the statement is the
    G0 evaluator's judgement, and for hidden checks only the holder can see it.
14. A criterion reworded under the same intent revision. G2 and G3 evidence binds the revision
    number, not the intent digest, so it survives a reworded criterion when G0 and G1 are decided
    again; only the gate order, with trusted times, shows it ([AEP 0016](../decisions/0016-second-review-of-the-field-review-aeps.md)).
15. A boundary the producer can talk around. A hook inside the producer's sandbox that writes the log,
    or that asks a decision service over a channel the producer can replace, lets the producer write or
    forge decisions; a hook that fails open lets calls through when it breaks. The profile checks the
    log, not how it was written ([adapters](ADAPTERS.md#the-boundary-in-practice),
    [AEP 0017](../decisions/0017-lessons-from-the-first-real-runs.md)).
16. A runtime whose own enforcement fails open. When the runtime lets a call through because its hook
    failed, or skips the hook, the boundary holds only while nothing goes wrong. Sandbox write roots
    prevent writes outside the grants; anything else is detected only by the check after the attempt,
    which needs the runtime to report every effect ([AEP 0018](../decisions/0018-lessons-from-the-enforcement-test-and-the-first-flow.md)).
17. A run grant reaches everything its sandbox reaches. The boundary reads a command's words, not what
    the command does: a grant to run `touch` writes wherever the sandbox lets it. What bounds a run
    grant is the sandbox's write roots and network policy, declared by the adapter.
18. Evidence whose attestation is not checked. `attestation` names the signer an evidence item must
    have; the offline checker checks its form only. Until a verifier checks the signature against the
    signer's transparency log, an edited report with a recomputed digest passes like the signed one.

## Rules for implementers

- Never let caller-supplied grants be the root of trust.
- Run verifiers and producers in separate environments; restrict who can read hidden checks.
- Reject stale and replayed evidence; record revocations.
- Treat any field an agent can write as a claim.
