# Binding: AFA on the Agentic AI Foundation stack

Working draft. The rows marked normative bind implementations that claim "AFA AAIF binding 0.4"; the
rest is informative. Key words as in the [specification overview](../README.md#conventions).

The [Agentic AI Foundation](https://aaif.io/) (AAIF, a Linux Foundation project) hosts open protocols
and formats for agents. None of them covers what AFA covers (who decides acceptance, on what evidence,
within which authority and budget), and AFA defines none of what they cover. This document says which
AAIF project fills each role of the [adapter profile](../ADAPTERS.md), and fixes the pieces AFA needs
from them. Versions checked: MCP specification revision 2026-07-28, A2A 1.0.0, the Agent Skills
specification and AGENTS.md as published at agentskills.io and agents.md in December 2026.

## Role by role

| AFA role or concept | AAIF project | How |
|---|---|---|
| Producer's assignment (visible intent, unit, grants) | **AGENTS.md** | Normative: one section per work unit, rendered by the control plane ([below](#agentsmd)) |
| Procedures per role | **Agent Skills** | Normative: `afa-planner`, `afa-producer`, `afa-verifier` ([adapters/skills](../../adapters/skills/)) |
| Producer ↔ control plane | **MCP** | Normative: three tools a control plane offers producers, and what it must not offer ([below](#mcp)) |
| Control plane ↔ an agent it reaches remotely | **A2A** | Informative mapping of work unit attempts to tasks ([below](#a2a)); never agent to agent |
| Action boundary, decision log (C14, R04) | **agentgateway**, **Agent Router** | Informative: a gateway in front of MCP and A2A traffic is where grants are enforced and the decision log written |
| Sandbox; keeping the hidden suite away from producers (C17) | **OpenSandbox** | Informative: producers and the verifier run in separate sandboxes; the hidden scope is mounted only in the verifier's |
| Coding agent runtime | **goose** (and any other runtime) | Informative: the adapter of a runtime declares what it enforces ([adapters](../ADAPTERS.md)) |
| Model access across providers | **Open Responses** | Informative: usage per call feeds settlement, but cost still comes from the provider's billing record (R05) |
| Verifier calibration, known-bad candidates (research L03, L05) | **OpenEnv** | Informative: environments to measure verifiers and runtimes, not part of acceptance |

## AGENTS.md

AGENTS.md is plain Markdown with no required structure; the file closest to the edited file wins.

- **A01** A control plane that gives a producer its assignment through AGENTS.md MUST render one
  section per work unit containing the intent's outcome, scope, non-goals, constraints and visible
  checks, and the work unit's inputs, outputs, grants and attempt limit, and MUST NOT render the hidden
  checks, the hidden suite or the hidden scope. If a visible field repeats one of them (a hidden check
  id, the suite digest, the hidden scope or a place inside it), the control plane MUST refuse to render
  the assignment instead of rendering it. The same holds for the MCP assignment (M01).
- **A02** The section MUST be written by the control plane, in the producer's sandbox, and MUST NOT be
  treated as authority: grants are enforced at the boundary, not by what AGENTS.md says.

[adapters/agents_md.py](../../adapters/agents_md.py) renders the section from a bundle.

## Agent Skills

- **S01** The three skills in [adapters/skills](../../adapters/skills/) follow the Agent Skills
  specification: `name` matches the directory, lowercase letters, digits and hyphens, at most 64
  characters; `description` at most 1024 characters. They carry `metadata.afa-version` and
  `metadata.afa-role`.
- **S02** A producer MUST NOT be given the `afa-verifier` skill for work it produced; skills are
  instructions, and separation is enforced by identities and grants (C11, C14), not by which skill is
  loaded.

## MCP

A control plane MAY serve producers over MCP. [adapters/mcp/producer-tools.json](../../adapters/mcp/producer-tools.json)
defines the tools, each with its `inputSchema` and `outputSchema`:

| Tool | Does |
|---|---|
| `afa_get_assignment` | Returns the caller's assignment, the same content as the AGENTS.md section |
| `afa_escalate` | Stops the attempt and asks a person to decide (authority, scope, budget, denial, ambiguity) |
| `afa_submit_outputs` | Hands outputs, with the digest of each, to the work unit's evaluator |

- **M01** An MCP server reachable by a producer MUST NOT offer tools that read the hidden scope, change
  grants, budgets or the ledger, write decision log records, record evidence or waivers, or decide a
  gate. It also MUST NOT serve gate evidence, its attestations or the bundle itself to a producer:
  the checks of G2 and G3 evidence, and its `baseRun`, `unstable` and `findings` fields (AEP 0012),
  name hidden checks. What a producer learns of a failed gate is the verdict and a reason that names
  no hidden check.
- **M02** The identity of the caller MUST come from the MCP session's authorization, not from a tool
  argument; `workUnit` only selects among the work units that identity produces.

## A2A

Informative. When the control plane reaches the planner, a producer or the verifier over A2A. The
control plane stays the only counterpart of every agent: agents do not send each other tasks, and
what one work unit needs from another goes through the plan's inputs and outputs ([roles](../../method/02-roles.md#control-plane)).

| AFA | A2A 1.0.0 |
|---|---|
| A work unit attempt dispatched to a producer | A Task |
| Work unit outputs | Artifacts; their digests go to `afa_submit_outputs` or to the evaluator |
| Escalation | `TASK_STATE_INPUT_REQUIRED` or `TASK_STATE_AUTH_REQUIRED`; the attempt ends and waits for a person (R06) |
| Attempt outcome | A remote task state is input for the control plane, never the outcome itself. `succeeded` and `failed` are the work unit evaluator's judgement (R02), whatever the state; `TASK_STATE_CANCELED` and `TASK_STATE_REJECTED` let the control plane end the attempt `aborted` |
| Agent principal identity | A signed AgentCard (JWS over its RFC 8785 form) identifies the agent; its key is what a production profile checks evidence signatures against ([in-toto binding](IN-TOTO.md), I05) |

## What stays outside AAIF

The control plane itself (plan execution, ledger of record, reservations and settlement), the
gates' decisions and the custody of hidden checks are AFA roles that no AAIF project defines today.
