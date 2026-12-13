# The AFA method

Working draft v0.4. This is the developed form of the [manifesto](../MANIFESTO.md): what the
artifacts are, who decides what, how work moves, and where it is stopped. It is vendor-neutral by
design. Nothing here requires a particular model, coding agent, orchestrator or CI system.

## The method in one page

1. A person writes an **intent**: the outcome, its scope and non-goals, constraints, a risk tier, a
   budget, and a **verification contract** describing the evidence that will prove it done.
2. **G0 Ready** checks that the intent is complete and testable.
3. A planner (person or agent) decomposes it into **work units** arranged as a dependency graph, and
   proposes the authority and budget each needs. **G1 Planned** authorises that plan.
4. Agents execute. While they do, **guardrails** enforce authority, scope and budget at every action.
   Guardrails are not a gate: they are never "passed", only respected or violated.
5. The result is frozen as an immutable **subject** (for example a Git tree plus a manifest).
   **G2 Verified** runs deterministic checks against that exact subject.
6. **G3 Accepted**: a verifier independent of every producer judges the subject against the
   verification contract, including acceptance checks the producers never saw.
7. **G4 Released**: someone with release authority decides whether and how it ships. Acceptance never
   implies release.
8. An **outcome review** after release compares what happened with what the intent promised, and
   may reopen the work.
9. Anything that goes wrong in production is a **signal**. Through the release digest it resolves
   to candidate intents; triage attributes it to a **capability** and its **objective**, and by
   severity it may add a regression check every later intent on that capability must run, and raise
   the capability's risk floor ([production feedback](10-production-feedback.md)).
10. Everything that happened (attempts, costs, gate results, waivers, interventions, signals) feeds
   the **learning loop**, which changes the process only on evidence.

Rigour scales with risk: a low-risk change can pass G0–G4 automatically; a high-risk change needs
people at G0, G1, G3 and G4. See [risk](05-risk.md).

## Roles, artifacts, events and controls

Scrum is built from three accountabilities, five events and three artifacts, each artifact with a
commitment. AFA keeps that structure, changes what is inside it, and adds a fourth category Scrum did
not need because it relied on self-organisation: **controls**, which the system enforces.

**Who acts.** Every principal is a person, an agent or a system. Roles are responsibilities; a
principal can hold several, within the [separation rules](02-roles.md#separation-rules).

| Role | Usually held by ([roles](02-roles.md) has who may) | In Scrum |
|---|---|---|
| Intent owner | person | Product Owner |
| Approver | person (from medium risk) | part of the Product Owner and the team in Sprint Planning |
| Verifier | person, or an independent agent at low and medium risk | nothing equivalent: work becomes an Increment when it meets the Definition of Done, applied by the same Developers |
| Release authority | person, or policy for reversible low-risk changes | outside Scrum |
| Operator | person | Scrum Master, in removing impediments |
| Planner, producer | agents, or people | Developers |
| Checker | system, or an agent | CI, outside Scrum |
| Reviewer | agent, or a person | peer review, outside Scrum |
| Control plane | system | what the Scrum Master asked people to respect, now enforced |

**Artifacts and their commitments.** The commitment is what the artifact is measured against.

| Artifact | Commitment | In Scrum |
|---|---|---|
| Strategic objective | metric target with a date | Product Backlog → Product Goal |
| Capability | risk floor and regression checks | nothing equivalent |
| Intent | verification contract | Product Backlog item, acceptance criteria |
| Plan | budget and grants approved at G1 | Sprint Backlog → Sprint Goal |
| Subject | acceptance at G3 | Increment → Definition of Done |
| Evidence, ledger | (records) | nothing equivalent; burndown is not official Scrum |
| Production signal | (record) | a bug in the Product Backlog, with no required link to the Product Goal or to what caused it |
| Learning record | expected evidence for the change | retrospective actions |

**Events.**

| Event | When | In Scrum |
|---|---|---|
| Intake review | fixed rhythm, often weekly | Product Backlog refinement, part of Sprint Planning |
| G0 Ready | per intent | Definition of Ready (not official Scrum) |
| G1 Planned | per intent | Sprint Planning |
| G2 Verified | per subject | part of the Definition of Done |
| G3 Accepted | per subject | Definition of Done (the Sprint Review inspects the outcome but is not a gate) |
| G4 Released | per subject | outside Scrum |
| Outcome review | after the window set in the intent | part of the Sprint Review |
| Signal triage | when a production signal arrives | nothing equivalent |
| Learning review | every two to four weeks | Sprint Retrospective |
| (telemetry) | continuous | covers the part of the Daily Scrum that shows status; adapting the plan stays with the control plane and people |
| (none) | | the Sprint: agents work in flow; people keep their own cadence |

**Controls**, enforced by the system rather than agreed by the team: guardrails at every action,
risk tiers, capability risk floors, waivers, budget and attempt limits, and the separation rules.

## Reading order

| # | Document | Answers |
|---|---|---|
| 1 | [Artifacts](01-artifacts.md) | What gets written down, and what replaces stories, tasks and points |
| 2 | [Roles](02-roles.md) | Who owns intent, execution, verification and release |
| 3 | [Lifecycle](03-lifecycle.md) | The states of an intent and who may move it |
| 4 | [Gates](04-gates.md) | The five decision points, guardrails and outcome review |
| 5 | [Risk](05-risk.md) | How risk is classified and what each tier requires |
| 6 | [Authority and budget](06-authority-and-budget.md) | Delegation, narrowing, cost accounting, stopping |
| 7 | [Evidence](07-evidence.md) | What counts as evidence, binding, expiry, waivers |
| 8 | [Cadence and metrics](08-cadence-and-metrics.md) | The human rhythm and what to measure |
| 9 | [Adoption](09-adoption.md) | Maturity levels, a first week, anti-patterns |
| 10 | [Production feedback](10-production-feedback.md) | Tracing production failures to objectives, and making them change the next change |
| — | [Glossary](glossary.md) | Terms used throughout |

The normative profile for tooling is [spec/CORE.md](../spec/CORE.md). Design decisions and why they
changed are in [decisions/](../decisions/).

## Layers

AFA describes six layers. A team may implement each with whatever tools it already has.

| Layer | Holds | Typical tools (examples, not requirements) |
|---|---|---|
| Product | strategic objectives, capabilities, intents | PRDs, roadmaps, issue trackers |
| Specification | behaviour, invariants, non-functional requirements, decisions | specs, BDD, ADRs, contract tests |
| Control plane | plan graph, authority, budgets, identities, policy, state | schedulers, policy engines, identity providers |
| Runtime | agents and what they can touch | coding agents, skills, rules, MCP servers, hooks, sandboxes |
| Verification | deterministic and semantic checks, independent review | CI, test suites, static analysis, reviewer agents, people |
| Delivery | attestations, merge, release, monitoring | VCS, CI/CD, provenance attestations, observability |

## Separation of concerns

- **Intent** says what outcome is wanted. **Specification** says what observable behaviour satisfies
  it. A **skill** says how to do a kind of task. A **rule** is an instruction to an agent.
- **Policy** decides whether an action is authorised, and is enforced outside the agent.
- A **gate** decides whether work may progress. **Evidence** is what a gate decides on.
- Text in a context file does not enforce anything. If a restriction matters, it is policy.
