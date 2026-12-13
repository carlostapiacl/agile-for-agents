# 7. Evidence

Gates decide on evidence, never on an agent's statement that something is done.

## What a piece of evidence is

| Field | Purpose |
|---|---|
| `gate` | Which decision it supports |
| `intentId`, `revision` | Which version of the outcome it judges |
| `subject` | The digest of what the gate judged: the intent revision (G0), the plan (G1) or the exact subject (every other gate) |
| `evaluator` | Which principal produced the verdict |
| `verdict` | `pass` or `fail`; nothing else is a pass |
| `reference` | Where the full result lives (URI) |
| `digest` | Content digest of that result, so it cannot be swapped later |
| `checks` | Ids of the checks the evaluator ran; at G3 they must include every hidden check and the capability's regression checks |
| `policy`, `producedAt` | Under which rules and when it was produced; evidence from another policy version is stale |
| `suite` | For G3, the digest of the hidden suite it ran, which must be the one committed at G0 |

## Binding and expiry

Evidence is valid only for the intent revision and the digest it names. G0 and G1 are decided before
any subject exists, so they bind to what they judged: the intent as written and the plan as approved.
A changed plan (a dependency, a grant, a work unit) makes G1 stale; a new commit, a rebase, a changed
lockfile or a new intent revision makes the later evidence stale. A bundle that carries stale evidence
is denied (C09); to accept, the gate is decided again on what it judges now.
Evidence may also carry a time-to-live (for example, a security scan older than the vulnerability
database it used).

## Strength

Not all evidence is equal. From weakest to strongest:

1. A producer's claim ("tests pass").
2. A log the producer could have edited.
3. Output of a check run by the control plane in an environment the producer cannot modify.
4. The same, with a signed attestation of what ran, on what subject, with which tool versions.
5. Independent reproduction of the result.

Level 1 is never evidence. Level 3 is the minimum for G2. Production use should aim at level 4,
using existing attestation standards (for example in-toto or SLSA provenance) rather than new
cryptography.

## Waivers

A waiver lets a gate count as satisfied without passing evidence. It records gate, the person who
granted it, the reason and an expiry, and it is bound like evidence to one intent revision and one
digest: an authentic waiver does not carry over to the next subject. Its grantor must be a person authorised to waive that gate and
must not be a contributor (the planner or a producer). Which gates are waivable depends on the tier ([risk](05-risk.md));
G0 and G3 never are. Every acceptance reports its waivers, and waiver counts are a metric: a gate
that is waived often is either wrong or ignored.

## Traceability

Every clause of the verification contract maps to at least one piece of evidence, and the verifier
checks the map for gaps at G3: an unmapped clause is unverified, whatever the overall verdict says.
Judgement criteria map to the verdict of whoever judges them. When the intent lists its acceptance
`criteria`, the core profile checks part of the map: each criterion names checks of the contract, and
G3, or a G2 that passed without a waiver, ran them (C17, [AEP 0015](../decisions/0015-criteria-trace.md)).
