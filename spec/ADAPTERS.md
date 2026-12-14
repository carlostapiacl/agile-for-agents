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

## The boundary in practice

What the first real runs of a coding agent behind this profile needed
([AEP 0017](../decisions/0017-lessons-from-the-first-real-runs.md)):

- **Fail closed.** If the boundary's check cannot run (its process does not start, crashes or times
  out), the action is refused. Some runtimes treat a hook that fails as if it had allowed the call
  unless configured otherwise: the adapter MUST configure it.
- **Keep the log out of the producer's reach.** A sandbox around the agent also contains the agent's
  hooks. The decision and the log then belong to a service outside the sandbox, and the channel from
  the hook to it MUST be one the producer cannot impersonate: for example a loopback port the sandbox
  lets it connect to but not listen on, not a socket file in a folder it can write. Pass the channel's
  address in the hook's command, not in the environment, which a sandbox may scrub.
- **Record what cannot be read.** A request the boundary cannot read as one action (a compound shell
  command) is refused and recorded as `refuse`; the attempt then ends `aborted` (R06).
- **Offer only what the grants could allow.** A unit SHOULD be offered only the tools its grants could
  allow. A producer offered a shell used it to explore even when its unit had no grant to run anything,
  and lost its attempts to refusals.
- **Hand over the inputs.** The control plane gives a unit its inputs (core profile); a read grant is
  not the way to deliver them.
- **Say what the cost is.** On a flat-fee plan there is no provider usage record: settle from the
  estimate with an `urn:afa:estimate:` source and declare R05 emulated.

What the enforcement test and the whole flow on two runtimes added ([AEP 0018](../decisions/0018-lessons-from-the-enforcement-test-and-the-first-flow.md)):

- **Make the layers agree.** A runtime has its own permission rules, checked after the boundary. The
  adapter SHOULD write them from the grants, so that the boundary's decision is the effective one: an
  action the boundary allows and the runtime then blocks leaves an `allow` in the log with no effect.
- **A run grant bounds the words, not the effect.** A `run` scope names a command and its words; it
  does not bound what the command reads or writes, and a runtime may run it through a login shell whose
  startup files run too. The adapter declares, next to its run grants, what does bound them: the
  sandbox's write roots and network policy.
- **When the runtime's hooks fail open.** Some runtimes let a call through when the hook exits with an
  error, runs past its timeout or prints something unreadable, or skip a hook nobody trusted, and
  offer no setting to change it. An adapter for such a runtime MUST (a) bound writes outside the hook,
  by sandbox write roots taken from the unit's write grants; (b) make the hook deny on every failure it
  can see and record that it did; and (c) check after each attempt that every effect the runtime
  reports had an `allow` in the log, ending the attempt `aborted` otherwise, with a `reason`. Its
  declaration says which actions are prevented and which are only detected after the attempt.
- **Offer the read a write includes.** A `write` grant covers `read` on the same scope (runtime R04); a
  unit with only write grants is offered the tools to read where it writes.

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
