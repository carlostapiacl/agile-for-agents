# Glossary

| Term | Meaning |
|---|---|
| Acceptance criterion | A statement of the outcome in the verification contract, with the visible or hidden checks that prove it (`criteria`) |
| Approver | Person who decides G1 at medium and high risk: the plan, its authority and budget. At low risk G1 may be decided by standing policy; the principal that records it is then the G1 evaluator |
| Attempt | One execution of a work unit; recorded in the ledger whatever its outcome |
| Attempt limit | Total number of attempts a work unit may take, its first included (`maxAttempts`); set in the plan |
| Base run | The hidden checks run on the base the work starts from, recorded in the G0 evidence (`baseRun`): a check of new behaviour fails there, a check that guards behaviour passes |
| Budget | The intent's money limit, which covers both the work and its verification |
| Capability | Long-lived record of a product capability: its intents, production signals, regression checks and risk floor |
| Checker | Agent or system that runs deterministic G2 checks |
| Contributor | The planner or a producer of any work unit. A contributor never decides G0, G2 or G3, is never listed as a G2 or G3 evaluator, never holds the hidden checks and never approves a waiver on that work; the planner never decides G1, and from medium risk no contributor does |
| Control | A rule the system enforces rather than the team agreeing to it: guardrails, risk tiers and floors, waivers, budget and attempt limits, separation rules |
| Control plane | The system that keeps state, schedules, grants authority, enforces guardrails, writes the decision log and reconciles it with the ledger |
| Delegation | A person handing a scope of questions to someone else. Answers given under it name it, and never count as the person's decision ([AEP 0019](../decisions/0019-gates-that-cannot-decide-escalations-and-delegation.md)) |
| Decision log | Append-only record the control plane writes while work runs: the plan it runs, reservations, every action and its allow or deny, revocations, outcomes and settled costs ([runtime profile](../spec/RUNTIME.md)). Its records are *decision log events* (`open`, `reserve`, `start`, `action`, `refuse`, `revoke`, `end`, `settle`, `resume`) |
| Enforcement test | Independent test of a runtime for C14: each case pairs an action the runtime must refuse with one it must allow, runs once without enforcement and once under the runtime, and is judged by a witness the runtime cannot write ([protocol](../spec/ENFORCEMENT-TEST.md)) |
| Escalation | Handing a decision to a person because an agent may not or cannot make it |
| Event | In the method, a moment where something is decided or reviewed: the gates, intake, outcome, signal triage and learning reviews. Not to be confused with a decision log event |
| Evidence | A gate's verdict bound to the intent revision and to the digest of what the gate judged: the intent (G0), the plan (G1) or the subject (every later gate) |
| Execution bundle | Portable record of one intent revision for acceptance: the intent, the plan and everything the gates need to decide; its fields are listed once, in the [core profile](../spec/CORE.md#execution-bundle) |
| Exploratory finding | A check the G3 verifier runs outside the committed contract that failed on the subject: it can deny, never accept (`findings`) |
| Gate | A decision point where work progresses or does not |
| Gate evaluator | The principal whose verdict is a gate's evidence; it must be listed for that gate |
| Grant | Permission to perform an action on a scope |
| Guardrail | Continuous policy enforced at the action boundary; not a gate |
| Hidden check | Acceptance check that producers never see. The suite is committed at G0 by its digest and kept by its holder; a check for a new or changed behaviour must fail on the base the work starts from |
| Hidden-suite holder | Declared principal, not a contributor, that keeps the hidden suite where no grant reaches; often the verifier |
| Human decision | A decision a person takes while the work runs, recorded in the bundle's `decisions` with who, when, a digest of what they saw and what it covers; never taken by a contributor |
| Intent | The unit of value: an outcome with scope, constraints, risk, budget and verification contract |
| Intent owner | Person accountable for an intent's outcome |
| Learning record | Observation, hypothesis, change, expected evidence and result for a process change |
| Ledger | Record of every attempt, its cost and outcome |
| Operator | Person who runs the system and handles escalations and waivers |
| Outcome review | Post-release comparison of results with the intent's outcome |
| Plan | Versioned, acyclic graph of work units |
| Planner | Principal that proposes the plan; a contributor |
| Principal | Any identity that acts or decides: a person, an agent or a system |
| Producer | Principal that executes a work unit |
| Production signal | Incident, defect, regression or outcome-miss, resolved to intents, capability and objective through the release log |
| Regression check | Check created from a production failure and recorded on the capability; every later intent on the capability must run it at G3. Kept out of producers' reach like the hidden checks, but listed on the capability, not in the intent's hidden suite; the core profile checks that G3 ran it (C16), not where it is kept |
| Rejection | An earlier failing verdict of a gate, kept in the bundle's `rejections` with its reason. Under the same intent revision and policy, the gate does not pass what it rejected, and the rejection alone denies the gate, unless a valid waiver covers it (C10) |
| Release authority | Person who decides G4; at low risk a reversible release may be automatic ([risk](05-risk.md)) |
| Release log | G4's record of which subject digests were deployed and which intents each included; production signals are attributed through it |
| Repair | State for work that failed a gate and will be attempted again |
| Reservation | Budget set aside before an attempt is dispatched; the actual cost is settled afterwards from the provider record, and may not exceed it |
| Reviewer | Principal that does the semantic review of a subject; the verifier, or someone whose findings the verifier reads |
| Risk floor | Minimum risk tier for intents on a capability, raised by production signals |
| Risk tier | low, medium or high; sets gate requirements |
| Sampling | At medium risk, the recorded draw, between G0 and G3, of whether a person decides G3; made by a person or system that is neither a contributor nor the G3 evaluator. When drawn, a person decides G3 |
| Scope | Where an action applies: identifiers joined by `/`. A sub-scope adds segments (`repo:app/src` is inside `repo:app`; `repo:app-legacy` is not). Compared without regard to case |
| Strategic objective | The product outcome, with its metric, that a capability serves (`capability.objective`) |
| Subject | Immutable candidate artifact that G2, G3 and later gates judge, identified by a content digest |
| Unstable check | A check that passed and failed on the same subject; no gate passes with one (`unstable`) |
| Verification contract | Before-the-work statement of the evidence that will prove an intent done |
| Verifier | Principal, independent of all contributors, that decides G3 |
| Waiver | Attributable, expiring exception that lets a gate count as satisfied |
| Work unit | Node of the plan: inputs, outputs, dependencies, producer, work unit evaluator, grants and attempt limit |
| Work unit evaluator | Declared principal, not the unit's producer, that judges the unit's outputs and ends an attempt as `succeeded` or `failed` |

## Naming rules

- One concept, one name. The names above are the only ones used in the method, the specification,
  the code and the visuals; [AEP 0008](../decisions/0008-precedence-and-names.md) settled the last
  duplicates (validator, evaluator and checker; runtime log and decision log).
- The reference programs are the *core evaluator* (`reference/validate.py`) and the *decision log
  checker* (`reference/runtime_check.py`). "Validator" is not used for either.
- Where a standard already names a thing, AFA uses that name in the binding and keeps its own only
  for the concept: an in-toto *Statement* carries a gate's evidence, an OpenTelemetry *log record*
  carries a decision log event.
- Records of past work (adoption reviews, AEPs, the changelog) keep the words used at the time.

## Equivalent terms elsewhere

The closest name for each AFA concept in other methods and standards, so that a reader who knows one
can find the other. *Closest* is not *same*: the last column says what differs. Sources were read on
2026-12-12: Agile-V from the schemas and docs of
[agile_v_skills](https://github.com/Agile-V/agile_v_skills) v3.11.0; AWS AI-DLC from the guide of
[aidlc-workflows](https://github.com/awslabs/aidlc-workflows); Spec Kit and OpenSpec from their
READMEs; Scrum from the Scrum Guide. A dash means no counterpart was found, not that none exists. See
related work.

| AFA | Closest elsewhere | What differs |
|---|---|---|
| Strategic objective | Agile-V `goal` node (`TRACE_GRAPH`); Scrum Product Goal | In AFA the capability names it, with its metric (`capability.objective`) |
| Capability | OpenSpec capability (specs are grouped by capability) | In AFA it also carries regression checks and a risk floor |
| Intent | AI-DLC intent; Agile-V requirements scope (`REQUIREMENTS.v2`) or task brief; Spec Kit feature spec; OpenSpec change proposal; Scrum Product Backlog Item | AFA's intent includes the risk tier, the budget and the verification contract, and has a digest |
| Verification contract | Agile-V acceptance criteria and `DEFINITION_OF_DONE`; Spec Kit success criteria; Scrum Definition of Done | AFA's is per intent, written before the work, and includes a hidden suite |
| Hidden check | — | Agile-V's independence class I2 protects the opposite direction: the verifier does not read the implementation |
| Plan | Agile-V `EXECUTION_PLAN`; Spec Kit plan and tasks; AI-DLC delivery plan over its units; Scrum Sprint Backlog | AFA's plan has grants per work unit and is approved at G1 by its digest |
| Work unit | AI-DLC unit; Spec Kit or OpenSpec task | Each AFA work unit names its producer, its evaluator, its grants and an attempt limit |
| Gate | AI-DLC approval gate; Agile-V gate receipts (`gate_1`, `gate_2`, custom); Spec Kit review gate | Who decides each AFA gate depends on the risk tier |
| Evidence | Agile-V `GATE_RECEIPT`, `EVIDENCE_BUNDLE.v2`; AI-DLC review receipt; in-toto Statement | — |
| Subject | Agile-V `subject_state.subject_digest`; AI-DLC Unit Source Fingerprint; in-toto `subject`; Scrum Increment | An Increment is not identified by a digest |
| Execution bundle | Agile-V `EVIDENCE_BUNDLE.v2` | The AFA bundle also holds the plan, grants, ledger, waivers and sampling of one intent revision |
| Waiver | Agile-V `EXCEPTION_DECISION` of type waiver; BMAD test architecture waiver | Agile-V's has more types (concession, deferral) and non-waivable controls; AFA's limits are by gate and tier |
| Risk tier | Agile-V risk level L0–L4; BMAD test architecture risk score 1–9 | AFA has three tiers |
| Risk floor | Agile-V `RISK_ASSESSMENT.floors` | Agile-V's floor is per task, by condition; AFA's is per capability, raised by a production signal, and expires |
| Contributor, Verifier | Agile-V independence classes I0–I3 | Agile-V grades independence; AFA names who may not decide which gate |
| Ledger | Agile-V repair ledger (`REPAIR_LEDGER.jsonl`, no schema yet) | AFA's ledger is in money, has a schema, and its total is an acceptance condition |
| Decision log | Agile-V trace log and telemetry events; signed action records proposed to the AAIF (TRACE, Agent Action Capsule); OpenTelemetry log records | AFA checks the log against the grants, reservations and ledger (R00–R07) |
| Production signal | Agile-V `signal` and `incident` nodes; AI-DLC incident response stage | AFA resolves it through the release log to intents, capability and objective |
| Regression check | Agile-V governance conversion with a `test_invariant` change | Agile-V's enters future baselines; AFA's must be run at G3 by every later intent on the capability |
| Outcome review | Agile-V operational acceptance; Scrum Sprint Review | — |
| Learning record | Agile-V cycle review; AI-DLC learning loop; Scrum Sprint Retrospective | — |
| Intent owner | Scrum Product Owner | The intent owner answers for one intent, not for the product backlog |
