# 1. Artifacts

Agents do not remember. Whatever must survive between sessions, agents and people is written down
as an artifact with a stable identifier and a revision number. Conversations are inputs; artifacts
are the record.

## From Agile artifacts to AFA artifacts

| Agile | AFA | What changes |
|---|---|---|
| Epic | Strategic objective | Unchanged in purpose; links to the outcome metric it should move |
| Feature | **Capability** | Long-lived record: groups intents and accumulates production signals, regression checks and a risk floor |
| User story | **Intent** | Adds non-goals, constraints, risk, budget and a verification contract |
| Acceptance criteria | **Verification contract** | Executable or checkable; part of it is hidden from producers |
| PRD | Product context | Referenced by intents, versioned |
| Spec / BDD | Specification | Executable where possible |
| ADR | Decision record | Unchanged; agents must cite the ones they rely on |
| Task | **Work unit** | Has inputs, outputs, dependencies, a producer and an attempt limit |
| Sprint backlog | **Plan** | A versioned dependency graph, not a time-boxed list |
| Story points | **Budget** | Money and attempts actually spent, not relative effort |
| Definition of Ready | G0 | A gate with evidence, not a checklist on a wall |
| Definition of Done | G2 + G3 | Two gates bound to the exact artifact |
| Burndown | Ledger and telemetry | Every attempt, its cost and outcome |
| Retrospective | Learning record | Continuous, triggered by telemetry, plus a human review |
| Bug ticket | **Production signal** | Resolved to intent, capability and objective through the release digest |

Story points do not translate. Agent effort is measured directly, in money and attempts, so there is
nothing to estimate relatively. What still needs estimating is the budget a person is willing to
spend for an outcome.

## Capability

The long-lived unit. An intent closes; its capability keeps the history.

| Field | Content |
|---|---|
| id, objective | Stable id and the strategic objective it serves |
| revision | Increments on every change to the record, so a stale copy can be told apart |
| riskFloor, floorUntil | Minimum risk for any intent on it, and until when (raised by production signals) |
| regressionChecks | Checks born from production failures; every intent on it must run them at G3. Keep them out of producers' reach like the hidden checks; the core profile checks that G3 ran them (C16), not where they are kept |
| intents, signals | Its history: what changed it and what went wrong |

See [production feedback](10-production-feedback.md).

## Intent

The unit of value. One intent, one outcome, one owner. The table is what a person writes; the
[intent template](../spec/examples/intent.yaml) shows how it maps to the execution bundle, whose exact
fields are in the [core profile](../spec/CORE.md).

| Field | Required | Content |
|---|---|---|
| id, revision | yes | Stable id; revision increments on any change to the fields below |
| owner | yes | The person accountable for the outcome |
| capability | yes | The one capability it changes (and through it, the objective) |
| outcome | yes | The observable change wanted, in the user's or system's terms |
| context | yes | Links to product context, specifications and decision records |
| scope / non-goals | yes | What is in, and explicitly what is out |
| constraints | yes | Invariants, compatibility, performance, security, compliance |
| risk | yes | low, medium or high, with the factors that set it ([risk](05-risk.md)) |
| budget | yes | Money limit for work and verification. The attempt limit is set per work unit, in the plan |
| verification contract | yes | See below |
| required gates | yes | At least the minimum for the risk tier |

A revision invalidates every piece of evidence bound to the previous revision. That is deliberate:
if the outcome changed, past approvals no longer mean anything.

## Verification contract

Written before execution. It states what evidence will prove the intent satisfied:

- **Visible checks** the producers can run: tests, linters, contract tests, benchmarks.
- **Hidden checks**: acceptance tests and scenarios producers never see, so that passing cannot be
  the result of fitting the test. The suite is committed at G0 by its digest and held by a principal
  that is not a contributor, usually the verifier, where no grant reaches. A hidden check for a new or
  changed behaviour must fail on the base the work starts from, and the holder records that run: a
  check that passes without the change proves nothing. A check that guards behaviour the intent must
  not change passes before and after, and says so.
- **Acceptance criteria**, optionally, each with the checks that prove it. The trace lets a reviewer
  see that every criterion the owner wrote has a check behind it and that the check ran. The wording
  is part of the intent: rewording a criterion is a change to the intent, and earlier evidence does
  not carry over. Write a criterion on hidden checks as the outcome, not as the test.
- **Judgement criteria** for what cannot be automated, with who judges.
- **Evidence list**: which artifacts each gate must receive. It guides the evaluators; the bundle
  records the evidence itself, per gate, not inside the contract.

## Plan and work units

The plan is a directed acyclic graph of work units, versioned like any artifact. Repair loops are
state transitions on a work unit, never cycles in the graph.

| Work unit field | Content |
|---|---|
| id | Unique within the plan |
| dependsOn | Work units whose outputs it needs |
| inputs / outputs | Contracts: what it receives and what it must produce |
| producer | The principal (agent or person) that executes it |
| grants | Authority delegated to it, a subset of the intent's |
| attempt limit | Total attempts for this unit, the first included (`maxAttempts`); exhausting it escalates |
| evaluator | The work unit evaluator: who checks its outputs, and ends each attempt as succeeded or failed, before dependents start |

## Subject

The immutable candidate that G2, G3 and G4 judge (G0 judges the intent, G1 the plan): for code, a Git tree or commit plus a manifest of everything
else that matters (dependency lock, configuration, generated artifacts). Identified by a content
digest. Evidence about "the branch" is meaningless; evidence about a digest is not.

## Evidence, ledger and learning record

- **Evidence**: a gate's verdict bound to the intent revision, the digest of what the gate judged and
  its evaluator. See [evidence](07-evidence.md).
- **Ledger**: every attempt of every work unit, with cost and outcome, failures included.
- **Learning record**: an observed pattern from telemetry, the change proposed to the process, and
  the evidence that will show whether the change helped.

## Execution bundle

The portable package that crosses tool boundaries: the intent, the plan and everything the gates need
to decide acceptance of one intent revision. Its fields, wire format and rules are listed once, in
[spec/CORE.md](../spec/CORE.md#execution-bundle); this chapter does not repeat them.
