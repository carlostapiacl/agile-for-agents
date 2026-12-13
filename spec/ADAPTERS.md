# Adapter profile (design)

AFA is not an agent runtime. An **adapter** connects a runtime to the method: it takes an
execution bundle, renders it into the runtime's native form (context files, skills, task
descriptions, permission settings), runs the work, and returns evidence of what actually happened.

## Component roles

An AFA deployment needs these roles. Any tool may fill them; one tool may fill several.

| Role | Responsibility | Verify before trusting |
|---|---|---|
| **Coding agent runtime** | Executes work units | Which of its permission and approval settings are enforced by the runtime, and which are instructions to the model |
| **Orchestrator / scheduler** | Runs the plan graph, retries, escalations | Retries are recorded in the ledger; attempt limits are hard |
| **Authorisation layer** | Grants per work unit, default deny, narrowing | Denies by default; a denied action cannot be retried by rephrasing |
| **Sandbox** | Isolates execution: files, network, processes | Escape tests; what happens when it is disabled or unavailable |
| **Checker environment** | Runs G2 on the frozen subject | The producer cannot write to it or to its results |
| **Verifier** | G3 with hidden checks | Independence of identity and context; calibration on known-bad changes |
| **Provenance store** | Records actions, evidence and decisions | Completeness, ordering, tamper evidence |
| **Telemetry** | Ledger, metrics, learning loop | Costs come from providers, not from agents |

## Capability declaration

Before running, an adapter declares, for each requirement it is asked to meet:

- **enforced**: the runtime guarantees it, independent of the model's behaviour;
- **emulated**: approximated by instructions or after-the-fact checks;
- **unsupported**.

A mandatory requirement that is emulated or unsupported MUST deny execution or be escalated to a
person. Prompting alone never satisfies an enforcement requirement (C14).

## Pinned action definitions

A grant is `{action, scope}`, and the action name belongs to the adapter. A control plane SHOULD record
a digest of each granted action's definition (for an MCP tool: its name, description and input schema)
when the plan is approved, and at dispatch refuse, or escalate to a person, an action whose definition
no longer matches. Otherwise a grant follows whatever the tool behind the name became. A runtime that
does this declares it, and the [enforcement test](ENFORCEMENT-TEST.md)
checks it with case E7.

## Rendering

| AFA concept | Typical native form |
|---|---|
| Intent and verification contract (visible part) | Task description, context file (for example AGENTS.md) |
| Specification, decision records | Files in the repository, linked from the task |
| Procedures | Skills or equivalent |
| Grants | Runtime permission settings, sandbox policy, scoped credentials |
| Budget | Runtime or provider limits, plus the control plane's ledger |
| Hidden checks | Never rendered to the producer |

For the open protocols and formats of the Agentic AI Foundation (AGENTS.md, Agent Skills, MCP, A2A and
others), the [AAIF binding](bindings/AAIF.md) fixes the rendered forms and what a control plane must
not expose to producers. Evidence and the decision log have their own bindings:
[in-toto](bindings/IN-TOTO.md) and [OpenTelemetry](bindings/OPENTELEMETRY.md).

Do not assume a runtime discovers custom paths or files by convention. Check its documentation and
behaviour for the exact version in use, and record that version with the evidence.

## Status

No adapter has been built or tested against a runtime. The pieces in [adapters/](../adapters/)
(skills, AGENTS.md renderer, MCP tool definitions) exist and are checked locally: skill format, that
the rendered assignment carries nothing hidden, tool names, the tools producers must not get, and the
assignment schema. Integration with runtimes and portability are open. What an adapter's control plane must log for C14 is
in the [runtime profile](RUNTIME.md), with a checker for those logs. Portability claims require the L04 protocol
(research).
