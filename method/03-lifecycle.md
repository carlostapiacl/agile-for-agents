# 3. Lifecycle

An intent moves through states. Only the control plane changes state, and only on the decision of a
principal authorised for that transition.

## Main path

```
Proposed --G0--> Ready --G1--> Authorized --> Executing --G2--> Verified --G3--> Accepted --G4--> Released --review--> Closed
```

| Transition | Decided by | Requires |
|---|---|---|
| Proposed → Ready | G0 evaluator | Complete, testable intent; risk classified; budget set |
| Ready → Authorized | G1 approver | Plan graph, contract impact, grants and budget approved |
| Authorized → Executing | Control plane | Grants issued; scheduler starts work units whose dependencies are met |
| Executing → Verified | G2 checker | All work units done; subject frozen; deterministic checks pass on that subject |
| Verified → Accepted | G3 verifier | Independent acceptance against the verification contract |
| Accepted → Released | G4 release authority | Release decision with rollback plan for the tier |
| Released → Closed | Intent owner | Outcome review completed; or, when the intent does not require one (low risk, or medium not sampled), the outcome window has elapsed with no open signal |

## Side states

| State | Entered when | Leaves to |
|---|---|---|
| **Repair** | A gate fails with a repairable finding | Executing (new attempt, counted in the ledger) |
| **Blocked** | A dependency, input or external decision is missing | The state it came from |
| **Escalated** | Attempts or budget exhausted, guardrail violation, ambiguity, or a gate cannot decide | Any state, by a person. After an aborted attempt, that person did not plan or produce the work, and a `resume` naming the aborted attempt is logged before the next one ([runtime](../spec/RUNTIME.md) R06) |
| **Rejected** | A gate decides the intent cannot be satisfied as written | Proposed (new revision) or Cancelled |
| **Cancelled** | The intent owner withdraws it | Terminal |
| **Reopened** | The outcome review finds the outcome not achieved | Proposed (new revision) |

A production signal does not change the state of a released intent. It acts on the capability and,
unless the fix is a rollback, starts a repair intent ([production feedback](10-production-feedback.md)).

## Invalidation

Evidence and waivers are bound to the digest of what their gate judged: the intent revision for G0,
the plan for G1, the subject for every other gate ([core](../spec/CORE.md) C09 for evidence, C12 for waivers). The control
plane re-evaluates when:

- The **intent revision** changes: every gate's evidence and waivers expire, since the plan and the
  candidate belong to the old revision; the intent returns to Proposed.
- The **plan** changes after G1 (a work unit, a dependency, a grant, the planner): G1 evidence or its
  waiver expires and G1 is decided again.
- The **subject** changes (new commit, rebased tree, different lockfile): evidence and waivers of
  every gate after G1, custom gates included, expire; the intent returns to Executing or Verified as
  appropriate.
- The **policy version** changes: evidence produced under another version does not count for a bundle
  under the new one (C09), stricter or not. Decide each gate again under the new version.
- Evidence or a waiver **expires** by time.

A stale approval is not an approval.

## Rules

1. No state can be skipped. A tier may make a gate automatic, and a permitted waiver may stand in for
   its evidence, but the transition is always decided and recorded. A waiver of G1 is not a way around
   approving the plan: whoever signs it approves the plan, grants and budget without the usual review,
   and answers for them as the approver would.
2. Repair loops are transitions, never edges in the plan graph.
3. Every transition is recorded with who decided it, under which policy version, and on which evidence.
4. Exhausting attempts or budget always escalates to a person. Agents do not decide to keep spending.
