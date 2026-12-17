# AFA Core v0.4: acceptance profile

Working draft, normative. Key words follow BCP 14 (RFC 2119, RFC 8174) as stated in the
[specification overview](README.md#conventions), which also lists the normative references and
conformance classes. The structure of the bundle is also given as a
[JSON Schema](schema/bundle-0.4.schema.json). This document is the normative form of the [method](../method/README.md) for one decision:
**may this subject be accepted for this intent?** (the G3 transition, with everything that must hold
before it). Release (G4) and outcome review are separate decisions, outside this profile.

## Execution bundle

The wire format is JSON (UTF-8, no duplicate keys). Authors may write YAML or Markdown and normalise.
Every object has exactly the fields listed; unknown fields are an error, so a tool that does not
understand a field cannot silently ignore it. Fields marked *optional* may be absent, and absent means
none; when present they follow the same rules.

```
bundle
  afa              "0.4"
  evaluatedAt      RFC 3339 UTC time of evaluation, e.g. "2026-12-11T15:00:00Z"
  policy           id of the policy version the evaluation applies
  intent           { id, revision, owner, capability, outcome, context, scope, nonGoals,
                     constraints, risk, budget, contract, requiredGates }
    context        [ URI ]                   product context, specifications, decision records
    scope          [ text ]                  at least one; nonGoals and constraints: [ text ]
    budget         { limitMicrousd }         covers work and verification
    contract       { visible, hidden, criteria?, judgement }
      visible      [ check id ]              checks the producers can run
      hidden       { checks, suite, holder, scope }
        checks     [ check id ]              ids only; their content stays with the holder
        suite      "sha256:…"                digest of the hidden suite, committed at G0
        holder     principal                 who keeps the suite
        scope      scope                     where it is kept, e.g. vault:verifier/INT-7
      criteria?    [ { id, statement, checks } ]   ? optional (AEP 0015): each acceptance
                                             criterion and the contract checks that prove it
      judgement    [ text ]                  criteria that are not automated, with who judges
  capability       { id, revision, objective, riskFloor, regressionChecks }
  subject          "sha256:<64 hex>"         digest of the immutable candidate
  principals       [ { id, kind } ]          kind: person | agent | system
  authority        { grants: [ grant ] }     grants held by the intent
  planner          principal                 who proposed the plan
  workUnits        [ { id, dependsOn, inputs, outputs, producer, evaluator, maxAttempts, grants } ]
  ledger           [ { workUnit, attempt, costMicrousd, outcome } ]   outcome: succeeded | failed | aborted
  verificationCosts [ { gate, costMicrousd } ]   what running the gates cost
  gates            [ { id, evaluators, waiverApprovers } ]
  evidence         [ { gate, intentId, revision, subject, evaluator, verdict, reference, digest,
                       checks, suite, policy, producedAt,
                       unstable?, baseRun?, findings?, attestation? } ]
                                                       ? optional (AEP 0012; attestation AEP 0018)
  waivers          [ { gate, intentId, revision, subject, approver, reason, expires } ]
  rejections?      [ { gate, intentId, revision, subject, evaluator, reference, digest,
                       checks, policy, producedAt, reason } ]       ? optional (AEP 0013)
  decisions?       [ { id, intentId, revision, by, at, question, answer, saw, appliesTo, under? } ]
                                                                     ? optional (AEP 0014, 0019)
  delegations?     [ { id, intentId, revision, by, at, instruction, saw, appliesTo } ]
                                                                     ? optional (AEP 0019)
  sampling         { drawnBy, drawnAt, selected } at medium risk; null at low and high
grant              { action, scope }
baseRun            { base, failed, passed }   G0 only: the hidden checks run on the base
attestation        { type, signer }           how the evidence is verified (AEP 0018)
```

Identifiers match `[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}`. Scopes are identifiers joined by `/`.
Money is integer micro-USD. Gate ids are the core gates `G0` to `G3` or custom gates `X-<name>`.
`capability.objective` is the id of the strategic objective the capability serves; `capability.revision`
increments on every change to the record. `checks` lists the ids of the checks an evaluator ran (may
be empty). `suite` is the digest of the hidden suite a G3 run used, and null on every other gate.
A work unit's `inputs` and `outputs` are artifact ids: an input that another unit outputs ties the two
units together; an input nobody outputs comes from outside the plan. The control plane hands a unit its
inputs: a grant is needed only for what the unit fetches itself (AEP 0017). A planner SHOULD give a unit,
as inputs or as read grants, everything its outputs build on (AEP 0018). A `write` grant also allows `read`
on the same scope; the hidden scope stays out of reach whatever covers it (C17, runtime R04). The work
unit's `evaluator` checks its output before dependents start.

`attestation`, when present, says how a verifier that can reach the signer checks the evidence: `type`
names the attestation format (`sigstore-provenance` for SLSA build provenance signed through Sigstore) and
`signer` the identity that must have signed a statement over `digest` (for hosted CI, the workflow's URI).
The offline checker checks its form only and still trusts the facts the bundle states
([threat model](THREAT-MODEL.md)). A gate's policy MAY require it for evidence produced outside the
control plane.

Times are `YYYY-MM-DDTHH:MM:SSZ`: ASCII digits, UTC, whole seconds, a valid calendar date, and
seconds from 00 to 59 (no leap second, so that every implementation orders times the same way). Digests are `sha256:` and 64
**lowercase** hex digits. Integers are between 0 and 2^53−1, the range every JSON implementation
represents exactly, written without a fraction or exponent (`310000`, not `310000.0`; the JSON Schema
sees parsed values and cannot tell them apart). `NaN` and `Infinity` are not JSON. Strings MUST NOT
contain lone surrogates (I-JSON, RFC 7493), because they have no UTF-8 form to digest. Nesting deeper
than 64 levels is refused. These parse-level checks are C01.
"Non-empty" text means text with at least one non-whitespace character.
A URI (context, evidence `reference`, cost `source`) is a scheme, `:`, then one or more characters
RFC 3986 allows in a URI, in ASCII, with well-formed percent-escapes and at most one `#` fragment.
That is all this profile checks: it does not parse the authority or host (`https://[` passes), so a
consumer that dereferences a URI still validates it.

**What each gate judged.** Evidence and waivers carry, in `subject`, the digest of what their gate
judged. G0 judges the intent revision; G1 judges the plan; every other gate judges the subject:

```
intent digest   sha256 of canonical(intent)
plan digest     sha256 of canonical({ intent: <intent digest>, authority, planner, workUnits })
canonical(x)    the JSON Canonicalization Scheme (RFC 8785) of x, UTF-8 encoded
```

The intent digest covers the whole intent: scope, non-goals, constraints and the verification
contract, hidden suite commitment included. So an intent edited in place makes G0 stale, and a plan
changed after G1 (a dependency, an input, a grant, the planner, an attempt limit) makes G1 stale,
without anyone having to remember to re-run them. G0 and G1
are decided before the subject exists, which is why they cannot be bound to it.

## Requirements

| Id | Requirement |
|---|---|
| **C01 Format** | `afa` MUST be `"0.4"`; `policy` MUST be an identifier. Objects MUST have exactly their listed fields; optional fields may be absent. JSON keys MUST be unique. Times, digests, integers and nesting MUST follow the formats above. Unknown versions or fields MUST deny; an unknown enum value denies under the requirement of the section that owns the field. |
| **C02 Intent** | Id, owner and capability MUST be identifiers; revision an integer ≥ 1; outcome non-empty; context URIs; at least one scope item; scope, non-goal, constraint and judgement items non-empty; risk `low`, `medium` or `high`; `limitMicrousd` integer ≥ 0; visible check ids unique identifiers. Each of the optional `criteria` MUST have a unique identifier as `id`, non-empty text as `statement` and at least one unique identifier in `checks`. `requiredGates` MUST be unique valid gate ids and MUST NOT include `G4` (release is not acceptance). |
| **C03 Risk minimum** | `requiredGates` MUST include `G0`, `G2`, `G3`, and for medium and high risk also `G1`. |
| **C04 Principals** | Principal ids MUST be unique, compared case-insensitively. Every principal referenced anywhere MUST be declared. The intent owner MUST be a person. |
| **C05 Plan** | The planner MUST be a declared agent or person. Work unit ids MUST be unique and there MUST be at least one. A work unit's dependencies MUST be unique and MUST resolve, and the graph MUST be acyclic. Inputs and outputs MUST be unique identifiers; no output may be produced by two units; an input that another unit outputs MUST come from a unit it directly depends on (listed in its `dependsOn`, not reached through another unit). Every producer MUST be a declared agent or person; every unit's evaluator MUST be declared and MUST NOT be its producer. `maxAttempts` MUST be an integer ≥ 1. |
| **C06 Authority** | Every work unit grant MUST be covered by an intent grant: same action and the same scope or a sub-scope of it (`a/b` is inside `a`; `ab` is not). Grants MUST NOT repeat: two grants with the same action and scopes that differ only in case are the same grant. Scopes compare case-insensitively, like principal ids. |
| **C07 Cost** | Every ledger entry MUST reference a work unit. Attempts per work unit MUST be numbered 1..n without gaps or repeats, with n ≤ that unit's `maxAttempts`. Costs MUST be integers ≥ 0. Verification costs MUST name a gate defined in `gates`, at most once each, and MUST include G3 (its cost may be 0). The sum of all work costs, failures included, plus all verification costs MUST NOT exceed the limit. Every work unit's last attempt MUST be `succeeded`. |
| **C08 Gates** | Every required gate MUST be defined. Gate ids MUST be unique and valid. Each gate MUST list at least one evaluator. Evaluators and waiver approvers MUST be declared principals. |
| **C09 Evidence binding** | At most one evidence item per gate. Each MUST name a defined gate, the bundle's intent id and revision, the digest of what its gate judged (the intent digest for G0, the plan digest for G1, the subject for every other gate), and an evaluator listed for that gate. Verdict MUST be `pass` or `fail`. Reference MUST be a URI as defined under conventions. Digest MUST be `sha256:<64 hex>`. `checks` MUST be unique identifiers. `policy` MUST equal the bundle's `policy`: evidence produced under another policy version is stale. `producedAt` MUST NOT be later than `evaluatedAt`, and the core gates' evidence MUST follow each other in time: G0 no later than G1, G1 no later than G2, G2 no later than G3. `suite` MUST be a digest on G3 evidence and null on every other gate. `unstable`, when present, MUST be unique identifiers among `checks`. `baseRun` is only for G0: `base` a digest, `failed` and `passed` unique identifiers, none in both. `findings` is only for G3: unique identifiers, none of them a visible or hidden check of the contract. `attestation`, when present, MUST have exactly `type` and `signer` (else C01); `type` MUST be an identifier and `signer` a URI. Each of the optional `rejections` (earlier failing verdicts) MUST name a defined gate, the bundle's intent id, a revision from 1 to the bundle's, a digest as `subject`, and an evaluator listed for that gate; `reference` a URI, `digest` a digest, `checks` unique identifiers, `policy` an identifier and `reason` non-empty text; its `producedAt` MUST NOT be later than `evaluatedAt` nor than the evidence of the same gate. |
| **C10 Fail closed** | Every required gate MUST have passing evidence or a valid waiver. Any recorded evidence that fails MUST deny, unless a valid waiver covers that gate, even for gates that are not required. A gate MUST NOT pass with an `unstable` check: a check that passed and failed on the same subject decides nothing. A gate MUST NOT pass what it rejected: a rejection with the bundle's revision and policy and the digest its gate judges now denies a passing verdict of that gate, unless a valid waiver covers it; such a rejection with no later evidence for the gate denies too, required gate or not, unless a valid waiver covers it. |
| **C11 Separation** | A *contributor* is the planner or the producer of any work unit. The G0, G2 and G3 evaluators MUST NOT be contributors, and the G2 and G3 gates MUST NOT list a contributor among their evaluators. At any risk, the G1 evaluator MUST NOT be the planner. The G3 evaluator MUST be a person or an agent, not a system. For medium and high risk, the G1 evaluator MUST be a person and MUST NOT be a contributor. For medium and high risk, the G0 evaluator MUST be the intent owner. For high risk, the G3 evaluator MUST be a person. Each of the optional `decisions` (human decisions during the work) MUST have a unique identifier as `id`, the bundle's intent id, a revision from 1 to the bundle's, and as `by` a declared person who is not a contributor; `at` MUST NOT be later than `evaluatedAt`; `question` and `answer` are non-empty text; `saw` is the digest of what the person was shown; `appliesTo` names at least one work unit or gate of the bundle. Each of the optional `delegations` (a scope of questions a person handed to someone else, AEP 0019) MUST meet the same rules, with `instruction` (non-empty text, what the person told) in place of `question` and `answer`. Identifiers are unique across decisions and delegations. A decision MAY name in `under` a delegation of the bundle; then `by` MAY be a person or an agent, MUST be neither a contributor nor the delegation's `by`, the decision MUST NOT be dated before the delegation nor be on an earlier revision, and its `appliesTo` MUST be within the delegation's. A decision with `under` records an answer given in a person's place: it is never a person's decision. |
| **C12 Waivers** | At most one waiver per gate. `G0` and `G3` MUST NOT be waived. Low risk MAY waive `G1`, `G2` and custom gates; medium MAY waive `G1` and custom gates; high MUST NOT waive any gate. A waiver MUST be bound, like evidence, to the bundle's intent id and revision and to the digest of what its gate judges, so it cannot be reused on another revision or subject. The approver MUST be a person listed in the gate's `waiverApprovers` and MUST NOT be a contributor; whoever waives G1 approves the plan without its usual review and answers for it. Reason MUST be non-empty. `expires` MUST be later than `evaluatedAt`. |
| **C13 No implied authority** | Acceptance MUST NOT be treated as authority to merge, release or deploy. |
| **C14 Runtime enforcement** | Authority, scope and budget MUST be enforced at the action boundary while work executes. Checking a bundle afterwards is not enforcement. The [runtime profile](RUNTIME.md) states what the control plane's decision log must show for this, R00–R07. |
| **C15 Capability risk floor** | Capability and objective ids MUST be identifiers; `revision` an integer ≥ 1; `riskFloor` a risk tier; `regressionChecks` unique identifiers. The bundle's capability MUST be the one the intent names. The intent's risk MUST NOT be lower than the capability's `riskFloor`. |
| **C16 Regression coverage** | The G3 evidence MUST list, in `checks`, every id in the capability's `regressionChecks`. `checks` lists the checks the G3 run executed; a check that ran and failed makes the G3 verdict `fail`, so a `pass` verdict asserts that every listed check passed. A production failure that became a regression check cannot be skipped by a later intent on the same capability. The offline profile verifies the listing, not the run: that the run happened is what the G3 report, bound to its digest, attests. |
| **C17 Hidden checks** | The verification contract MUST have at least one hidden check, and no check may be both visible and hidden. The suite MUST be a digest, committed in the intent (so G0 judged it). The holder MUST be declared and MUST NOT be a contributor. No grant, of the intent or of a work unit, may reach the hidden scope: its scope MUST neither cover nor lie inside it. The G3 evidence MUST name the committed suite in `suite` and list every hidden check in `checks`. When G0 evidence records a `baseRun`, it MUST name every hidden check and no other; a check in `passed` is one that guards behaviour the intent must not change. G3 `findings` are exploratory checks outside the contract, and G3 MUST NOT pass with one. Every check a criterion names MUST be a visible or hidden check of the contract and MUST be among the `checks` of the G3 evidence or of a G2 evidence that passed without a waiver. |
| **C18 Sampling** | At medium risk the bundle MUST record the human review sample: `drawnBy` a declared person or system that is not a contributor and not the G3 evaluator, `drawnAt` a time no earlier than the G0 evidence and no later than the G3 evidence, `selected` true or false. When selected, the G3 evaluator MUST be a person. At low and high risk `sampling` MUST be null (low has no human sample; high always has a person at G3). |

## Decision

An evaluator returns either

```json
{"decision": "accept", "profile": "afa-core-0.4-offline", "intent": "INT-7", "revision": 2,
 "subject": "sha256:…", "spentMicrousd": 840000, "verificationMicrousd": 120000, "waived": ["G1"],
 "capability": "CAP-7", "capabilityRevision": 6, "regressionChecks": ["REG-1"], "sampled": false,
 "intentDigest": "sha256:…", "planDigest": "sha256:…"}
```

`spentMicrousd` is the sum of the ledger (every attempt, failures included); `verificationMicrousd`
the sum of the verification costs. What the intent consumed of its budget is their sum. `sampled` is
true only when a medium-risk subject was drawn for human review.

or

```json
{"decision": "deny", "requirement": "C10", "reason": "required gate G3 has no evidence"}
```

The `reason` is for people and is not part of conformance; `decision` and `requirement` are.

A denial names the first requirement that failed, in this order of sections: C01 to C03, C15, C04 to
C09, C12 (waivers must be known before fail-closed can be decided), C10, C17, C16, C11 and C18. The bundle's
top level, version, time and subject are checked first. Within that order:

- **Shape and values.** The shape of each nested object (exactly its fields) is C01, checked when its
  section is reached; the declaration of each principal it names is C04, also when its section is
  reached. So a malformed ledger entry is reported after an intent error, and an undeclared gate
  evaluator after a ledger error. The format of a value (an identifier, a digest, a time, a URI) is
  the requirement of the section that owns the field: a malformed evidence `digest` is C09, a
  malformed `sampling.drawnAt` is C18, a malformed `intent.context` URI is C02. The values reported as C01
  are only those of the bundle's top-level fields (`afa`, `evaluatedAt`, `policy`, `subject`).
- **Verification costs** are checked in C07 for their own shape, amounts and duplicates, and for
  naming G3; whether each names a defined gate is checked right after C08 has read the gates, and
  reported as C07. A required gate that is not defined is C08 even if a verification cost names it.
- **Sampling** at low or high risk: any non-null value is C18, whatever its shape. At medium risk a
  null value is C18, and a non-null value is checked for shape (C01) and then for its values (C18).
A conforming evaluator MUST report the same decision and requirement as the
[conformance vectors](../conformance/README.md) for the same bundle.

## Production records (informative)

These records are not part of the acceptance bundle. They carry production feedback back to the
capability ([method chapter 10](../method/10-production-feedback.md)). The rules that act on
acceptance are C15 and C16; the bundle carries the capability's id, revision, floor and checks.

```
signal           { id, kind, severity, observedAt, releaseSubject, description,
                   candidates: { intents, capabilities, objectives },
                   attributedTo: [ capability ids ], escapedPast, actions }
  kind           incident | defect | regression | outcome-miss
  severity       low | medium | high
  escapedPast    the last gate that should have caught it (G0 to G3, or "guardrails")
  actions        regression check ids added, risk floor change, learning record id
capability       { id, revision, objective, riskFloor, floorUntil, regressionChecks, intents, signals }
```

`releaseSubject` is the digest of what was running when the signal was observed. The release log (G4
decisions) gives the `candidates`; `attributedTo` is decided in signal triage, and every capability in
it receives the actions. The record's `revision` increments on every change and travels in the
bundle, so a control plane can reject a bundle built on a stale copy (see the threat model).

## Conformance

- The [reference core evaluator](../reference/validate.py) implements C01–C12 and C15–C18 offline.
- C13 is a rule for consumers of the decision. C14 needs a runtime; the [runtime profile](RUNTIME.md)
  and its [decision log checker](../reference/runtime_check.py) check a decision log offline, which is not the
  same as testing the runtime that wrote it.
- A tool MAY claim "AFA Core 0.4 offline evaluator" if it returns the expected decision and
  requirement id on every vector in [conformance/core](../conformance/README.md) and reproduces the
  [canonicalization vectors](../conformance/canonical/vectors.json).
- Nobody may claim full conformance until C14 is tested against a runtime by someone other than its
  author, with the [enforcement test](ENFORCEMENT-TEST.md). See the [threat model](THREAT-MODEL.md) for what an offline check cannot know.
