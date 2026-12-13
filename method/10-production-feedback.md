# 10. Production feedback

Release is where most methods stop tracking. A story is "Done", a ticket is closed, and when
something breaks in production a new bug is filed that is linked to nothing. Six months later nobody
can say which objective cost how many incidents.

AFA tracks work by **objective → capability → intent**, and every release is bound to a subject
digest. That makes a production failure traceable back to the outcome it was meant to serve, and
lets it change how the next change to the same capability is made.

## The chain

```
signal in production → release (subject digest) → intents accepted into that digest → capability → objective
```

- The **release log** (G4 decisions) maps each deployed digest to the intents it contains.
- Each intent names exactly one **capability**; each capability serves one **strategic objective**.
- So any signal observed while a digest was running resolves to its **candidate** intents,
  capabilities and objectives by lookup, not by memory. When a digest carries several intents on
  different capabilities, the lookup narrows the search but does not name the cause: signal triage
  attributes the signal to one or more capabilities, and each capability it is attributed to receives
  the regression check and the risk floor. Until triage decides, every candidate capability is
  treated as affected.

The intent closes. The **capability is the long-lived record**: it accumulates intents, signals,
cost and outcomes for as long as the capability exists.

## Production signals

| Field | Content |
|---|---|
| id, kind | `incident`, `defect`, `regression` or `outcome-miss` (an outcome review that failed) |
| severity | low, medium or high, using the same factors as [risk](05-risk.md) |
| observedAt, releaseSubject | When it was seen and which digest was running |
| description | What happened, in observable terms |
| candidates | Intents, capabilities and objectives the release log maps to that digest |
| attributedTo | The capabilities triage decides the signal belongs to; each receives the actions |
| escapedPast | The last gate that should have caught it: G0, G1, G2, G3 or guardrails |
| actions | Regression checks added, risk floor change, learning record |

Signals are written by the operator or by monitoring, never by the producing agent. Severity is
decided by a person. Handling a signal is an event of its own, **signal triage**
([cadence](08-cadence-and-metrics.md)): the operator records it, the verifier writes the regression
check, the intent owner sets how long the risk floor lasts.

## What a signal changes

Every signal produces up to four actions. None of them is optional for medium and high severity.

1. **A regression check.** The failure is written as a check and added to the capability's
   `regressionChecks`. It is held by the verifier like any hidden check. From then on, **every intent
   on that capability must run it at G3** (spec rule C16). The system remembers the failure even when
   nobody involved does.
2. **A risk floor.** The capability's `riskFloor` rises to at least the signal's severity, until a
   date set by the intent owner (60 or 90 days is common). Any intent on the capability below the
   floor is denied (spec rule C15), so the next change gets more human attention exactly where
   production showed it was needed. The floor drops when its date passes with no new signals.
3. **A learning record.** `escapedPast` says which gate should have caught it. The learning record
   asks why it did not: a missing clause in the verification contract (G0), a missing check (G2), a
   hidden check that did not cover the case (G3), a grant that was too wide (guardrails). The process
   change is then checked like any other ([cadence](08-cadence-and-metrics.md)).
4. **A repair intent**, when the fix is not a rollback. It is a normal intent on the same capability,
   so it inherits the new floor and must pass the new regression check.

## Knowing more than "it shipped"

Because signals land on capabilities and objectives, these questions have answers:

| Question | Computed from |
|---|---|
| What did this objective cost, failures and incidents included? | Ledgers of all its intents + signals |
| Which capabilities break most, and after which kind of change? | Signals per capability, by intent risk tier |
| Which gate lets the most failures through? | `escapedPast` across signals |
| Are low-risk changes really low risk? | Signals from intents accepted at low risk |
| Did the outcome move, and was it worth it? | Outcome reviews against the objective's metric, with cost |

## Rules

1. A signal is resolved to intents through the release log, never by asking an agent.
2. Regression checks are never removed by a producer. Removing one is a recorded decision of the
   intent owner, with a reason.
3. A risk floor is never lowered before its date except by the intent owner, with a reason.
4. An outcome-miss is a signal too: a release that worked perfectly and moved nothing is
   information about the capability and the objective.
