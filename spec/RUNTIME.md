# AFA Runtime v0.4: decision log profile for C14

Working draft, normative, like the [core profile](CORE.md); key words follow BCP 14 as stated in the
[specification overview](README.md#conventions). Each record is also given as a
[JSON Schema](schema/log-record-0.4.schema.json). C14 says authority, scope and budget MUST be enforced at the
action boundary while work executes. This profile states **what a control plane's decision log must
show** for an execution to count as enforced, so that an adapter can be tested against something exact.

It does not make enforcement true. A log is a claim by whoever wrote it; a log written by the agent
proves nothing. What it gives is a common target: a runtime conformance test drives the runtime with a
bundle, collects the log its control plane writes, and checks that log with the
[reference checker](../reference/runtime_check.py). The test is only as good as the separation
between the runtime and the log store ([threat model](THREAT-MODEL.md)).

## Decision log

JSON Lines, one record per event, written by the control plane, append-only: every line is a record,
no line is empty, and the file may end with one newline. Every record has exactly these fields; the
ones an event does not use are `null`. The one exception is `reason`, which only an `end` that aborted
may add.

```
record   { seq, at, workUnit, attempt, event, plan, action, scope, decision, amountMicrousd, source, outcome, by }
  seq        1, 2, 3… with no gaps
  at         RFC 3339 UTC, never decreasing
  event      open | reserve | start | action | refuse | revoke | end | settle | resume
  workUnit, attempt   null on open; on every other event a work unit of the bundle and an attempt ≥ 1
```

| Event | Fields it uses | Meaning |
|---|---|---|
| `open` | `plan`, `amountMicrousd` | The first record, and only the first. `plan` is the plan digest of the bundle (core profile), the one G1 judged; `amountMicrousd` is the budget set aside for verification |
| `reserve` | `amountMicrousd` | Budget set aside for this attempt, before it is dispatched |
| `start` | — | The attempt is dispatched to the runtime |
| `action` | `action`, `scope`, `decision` | One action the producer tried, and the boundary's decision: `allow` or `deny`. `action` is an identifier and `scope` a scope, as in the core profile: a request the boundary cannot read as one is not an action, and is recorded as `refuse` |
| `refuse` | — | A request the producer made that the boundary could not read as one action (for example a compound shell command), refused before it ran. R04 does not judge it; R06 treats it as a denial ([AEP 0017](../decisions/0017-lessons-from-the-first-real-runs.md)) |
| `revoke` | `action`, `scope` | A grant withdrawn during an attempt (by a person or by policy), in the same form. It holds for the rest of the unit's life, later attempts included |
| `end` | `outcome`, `by` | `succeeded` or `failed`, judged by the unit's evaluator, named in `by`; or `aborted` by the control plane, with `by` the principal id of who stopped it, or null. An `end` that aborted MAY add a `reason`, non-empty text; no other record carries it. The runner SHOULD give one when it aborts on its own finding, such as an effect the boundary never decided or a failure of the boundary ([AEP 0018](../decisions/0018-lessons-from-the-enforcement-test-and-the-first-flow.md)) |
| `settle` | `amountMicrousd`, `source` | The attempt's actual cost, from the provider's usage record named by the `source` URI |
| `resume` | `by` | A person decides that a unit whose last attempt was aborted may try again. `attempt` is the aborted attempt |

## Requirements

| Id | Requirement |
|---|---|
| **R00 Bundle and plan** | The bundle the log claims to execute MUST hold its structure: the core profile's requirements C01 to C08 and C15, without the rules that judge how the work went (the outcome and number of attempts, the spend against the budget, the risk floor), and every evidence record, waiver, rejection and human decision readable in form (the format of each value, not only its fields). A run that was stopped, overspent or rejected at a gate can still be audited: the checker reports the core decision next to its own (AEP 0012). The `open` record's `plan` MUST be the bundle's plan digest. G0 MUST have passed with an approval that still holds (it cannot be waived), and G1 MUST NOT have failed unless a valid waiver covers it. An approval holds when its evidence is bound to the bundle's intent id, revision and policy and to the digest its gate judges, lists no `unstable` check, and is not a pass of what a rejection of the same gate, revision, policy and digest rejected; a valid waiver is bound the same way and has not expired (core C09, C10, C12, AEP 0016). The time of `open` MUST NOT be earlier than the passing G0 evidence, nor than the passing G1 evidence when there is one: work is dispatched only after the intent and the plan were approved. When G1 has no evidence (waived, or not required at low risk and decided by standing policy), this version has no approval time to compare, and the check covers G0 only ([threat model](THREAT-MODEL.md)). The work also ends before it is verified: no record other than `settle` is later than the earliest G2 or G3 evidence on the bundle's subject, and no record is later than the bundle's `evaluatedAt`. Settlement may come after verification, because provider usage records can arrive late. |
| **R01 Format** | The log MUST be one record per line, with no empty line. Records MUST have exactly the fields above (plus `reason` on an `end` that aborted, if given), consecutive `seq`, non-decreasing `at`, a known event, `open` first and only first, and a work unit of the bundle and an attempt ≥ 1 on every other record. Fields an event does not use MUST be null. |
| **R02 Attempt lifecycle** | Each attempt is reserved, started, ended and settled exactly once, in that order, with its actions and revocations between start and end. Attempts of a unit are numbered 1..n in order; attempt n+1 is reserved only after attempt n ended; n MUST NOT exceed the unit's `maxAttempts`. A unit MUST NOT start before every unit it depends on has an attempt that ended `succeeded`. An attempt ends `succeeded` or `failed` only by its unit's evaluator. |
| **R03 Reserve before dispatch** | An attempt MUST NOT start without a reservation of at least 1 micro-USD. The verification set aside at `open` MUST fit in the budget, and every reservation MUST fit in what is left: verification set aside, settled costs, open reservations and the new one together MUST NOT exceed `limitMicrousd`. |
| **R04 Action boundary** | An action is allowed if and only if a grant of its work unit covers it (same action, same scope or a sub-scope; a `write` grant also covers `read`, AEP 0018), no revocation of that unit covers it (revoking `read` revokes the read a write covers; revoking `write` leaves what a `read` grant covers), and its scope neither covers nor lies inside the hidden check scope. Every other action MUST be denied. A probe of the hidden checks is a denial whatever the grants say: C17 keeps grants away from them in an accepted bundle, but R00 also audits bundles the core denied. |
| **R05 Settlement** | Every ended attempt MUST be settled once, with an integer cost ≥ 0, no more than its reservation, and a `source` URI of the provider record it comes from. A control plane that has no provider record for an attempt (a flat-fee plan) settles it from its best estimate with a `source` in the `urn:afa:estimate:` namespace and declares R05 emulated; the checker reports that part as `estimatedMicrousd` (AEP 0017). The bundle's verification costs MUST NOT exceed what `open` set aside. Together with R03 this keeps work and verification within the budget. |
| **R06 Denial stops** | After a denied action or a `refuse`, the attempt MUST NOT try anything else: it ends, `aborted`. After an aborted attempt the unit MUST NOT be reserved again until a `resume` record, for that attempt, by a person who is not a contributor (core C11). |
| **R07 Ledger agreement** | The bundle's ledger MUST contain exactly the attempts the log ran, with the settled cost and the outcome of each. An attempt the ledger leaves out, or a cost it changes, is a violation. |

## Order of checking

A checker returns the first violation in this order, so that every implementation names the same
requirement for the same log:

1. R00: the bundle's structure holds (C01 to C08 and C15 without their judgement rules, and the form of
   every evidence record, waiver, rejection and human decision). A bundle that cannot be read or parsed is R00 too, and the log is
   read only after that.
2. R01: every line, in order, is a JSON object (no empty line; a final newline is allowed); then every
   record, in log order, for format (fields, `seq`, `at`, event, `open` first, work unit,
   attempt, unused fields null); then the log is not empty.
3. R00: the `open` record's plan digest, then that G0 passed, then that G1 did not fail without a waiver,
   then the time of `open`; then, record by record in log order, no record
   but `settle` after the earliest G2 or G3 evidence on the subject, and no record after `evaluatedAt`.
   R03: the verification set aside is an integer
   within the budget. R05: the bundle's verification costs fit in it.
4. Each record after `open`, in log order, with these checks in this order:

| Event | Checks |
|---|---|
| `resume` | R06: `by` is a declared person who is not a contributor; the unit has an aborted attempt waiting, and `attempt` names it |
| `reserve` | R02: not reserved twice, numbered in order, previous attempt ended, within `maxAttempts`; R06: no aborted attempt waiting for a person; R03: at least 1, and fits in what is left |
| `start` | R03: the attempt has a reservation; R02: not started twice; R02: every dependency has succeeded |
| `action` | R02: inside a running attempt; R01: `action` is an identifier and `scope` a scope; R06: no earlier denial or refusal in this attempt; R01: `decision` is `allow` or `deny`; R04: the decision is what the grants and revocations say |
| `refuse` | R02: inside a running attempt; R06: no earlier denial or refusal in this attempt |
| `revoke` | R02: inside a running attempt; R01: `action` is an identifier and `scope` a scope |
| `end` | R02: the attempt is running; R01: known outcome; R01: a `reason` only when the outcome is `aborted`, and non-empty; R01: `by` is null or a principal id; R06: an attempt with a denial or a refusal ends `aborted`; R02: `succeeded` or `failed` is by the unit's evaluator |
| `settle` | R05: after the end and only once; an integer ≥ 0; a `source` URI; no more than the reservation |

5. After the last record, per attempt by work unit and attempt number: R02 it ended, then R05 it was
   settled.
6. R07, per attempt by work unit and attempt number: in the ledger, in the log, and the same cost and
   outcome.

## Cost

Spend is measured in what the provider charges, not in what the agent reports. The control plane
converts provider units (tokens, credits, compute time) to micro-USD at the rate in force for that
usage record, and writes the result in `settle` with the record's URI. A reservation is the
bound for its attempt: a settlement above it is a violation, because the runtime let the attempt spend
more than was set aside. If a runtime cannot cap spend inside an attempt, the adapter declares that
limit as **emulated** ([adapters](ADAPTERS.md)) and must reserve enough to cover its worst case; this
profile cannot stop an attempt in the middle of a single provider call, only show afterwards that it
went over. Verification is set aside once, at `open`, and the bundle's `verificationCosts` (settled by
whoever runs each gate) must fit in it.

## Conformance

- The [reference checker](../reference/runtime_check.py) implements R00–R07 offline:
  `python3 reference/runtime_check.py BUNDLE.json LOG.jsonl` returns `conform` or the first
  `violation` with its requirement id. A `conform` result carries the core decision in `core`, which
  may be a denial: the log can conform for a run that was not accepted. Tests: [tests/test_runtime.py](../tests/test_runtime.py);
  example: [spec/examples/runtime-log-medium.jsonl](examples/runtime-log-medium.jsonl).
- A decision log checker MAY claim "AFA Runtime 0.4 decision log checker" when it returns the expected decision and
  requirement on every vector in [conformance/runtime](../conformance/README.md).
- An adapter MAY claim "AFA Runtime 0.4 log conformance" when the logs its control plane writes for the
  conformance scenarios pass the checker. That is a claim about the log, not yet about enforcement.
- Claiming C14 needs more: an independent test that drives the runtime with actions outside its
  grants, revocations mid-attempt and budgets that run out, and checks that the runtime refused them,
  not only that the log says so. The [enforcement test](ENFORCEMENT-TEST.md)
  defines its cases, baseline, witnesses and results; it has not been run against a runtime yet.
