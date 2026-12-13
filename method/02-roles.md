# 2. Roles

Roles are responsibilities, not job titles. One person can hold several; the constraints below say
which combinations are forbidden for the same subject.

## People

| Role | Owns | Decides at |
|---|---|---|
| **Intent owner** | The outcome. Writes or approves the intent, sets risk and budget, judges the outcome review, sets how long a capability's risk floor lasts | G0 at medium and high risk ([risk](05-risk.md)), outcome review |
| **Approver** | Authorising the plan, the authority it delegates and the money it may spend | G1 |
| **Verifier** | Independent acceptance against the verification contract; holds the hidden checks and the capability's regression checks. A person, or at low and medium risk an independent reviewer agent ([risk](05-risk.md)) | G3 |
| **Release authority** | Whether, when and how an accepted subject ships | G4 |
| **Operator** | Running the system: escalations, waivers within policy, budgets, incidents; records production signals | Escalations, signals |

## Agents

| Role | Does | Never |
|---|---|---|
| **Planner** | Proposes the plan graph, contracts per work unit and needed grants | Authorises its own plan, or decides G0, G2, G3 or a waiver on the work it planned |
| **Producer** | Executes work units inside its grants | Sees hidden checks, approves its own output, raises its own authority |
| **Checker** | Runs deterministic verification (G2) in an environment the producer does not control | Modifies the subject |
| **Reviewer** | Semantic review against the verification contract. At low and medium risk an independent reviewer agent may hold the verifier role and decide G3; at high risk it is input to a person | Counts as independent if it shares the producer's identity, context or instructions |

## Control plane

A system role, not a person or an agent. It keeps state, schedules the plan, issues and narrows
grants, enforces guardrails at the action boundary, records the ledger and refuses illegal state
transitions. It is the only thing allowed to move an intent between states, and it does so only on
the decision of an authorised principal.

## Separation rules

A *contributor* is the planner or a producer of any work unit of the subject.

1. No contributor decides G0, G2 or G3, or is listed as a G2 or G3 evaluator.
2. The planner never decides G1; for medium and high risk no contributor does, and G1 is a person's.
3. For high risk, the G3 evaluator and the G4 release authority are people.
4. A waiver is granted by a person, listed as a waiver approver for that gate, who is not a
   contributor.
5. The hidden checks are held by a principal that is not a contributor.
6. Independence is about identity, context and incentives, not only names. A reviewer agent that
   received the producer's prompt and transcript is not independent of it.

## Accountability

Agents cannot be accountable. Every decision that matters has a person attached: the intent owner
for the outcome, the approver for the plan and spend, the verifier for acceptance, the release
authority for shipping, the operator for exceptions. If no person can be named for a decision, the
decision cannot be taken. A decision a person takes while the work runs is recorded in the bundle's
`decisions`: who, when, the question and answer, a digest of what they were shown, and the work units
or gates it covers.
