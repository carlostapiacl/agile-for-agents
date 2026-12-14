# 0017. Lessons from the first real runs: refused requests, estimated costs, inputs, the boundary

- Status: Accepted (2026-12-13)
- Author: maintainer
- Affects: spec/RUNTIME.md (events, R01, R05, R06, order of checking), spec/schema/log-record-0.4.schema.json,
  spec/CORE.md (inputs), spec/ADAPTERS.md, spec/ENFORCEMENT-TEST.md (case E8), spec/THREAT-MODEL.md,
  reference/runtime_check.py, tests, conformance vectors, method/glossary.md
- Supersedes: (none)

## Context

On 2026-12-13 a control plane built for this purpose ran the medium-risk example's plan with a real
coding agent (Claude Code 2.1.346, on a flat-fee subscription) inside an OS sandbox, behind a
`PreToolUse` boundary that decided every tool call with R04 and wrote the decision log outside the
sandbox. Seven attempts across three work units. The runtime checker returned `conform` on every log.
Four things the profile did not cover showed up:

1. **Refused requests left no trace.** The profile says a request the boundary cannot read as one
   action is refused and is not an action, so it leaves no record. In the runs the agent began every
   attempt of one unit with a compound shell command (`pwd; ls -R web; cat …`); the boundary refused it
   and the agent stopped. The log showed only `end failed`. Because no denial was recorded, R06 did not
   apply and the next attempt needed no person's decision: an agent could keep probing with unreadable
   requests, attempt after attempt, and the log would show ordinary failures.
2. **Estimated costs passed as billed.** R05 asks for the URI of the provider's usage record. On a
   flat-fee subscription there is none; the only figure is the agent's client-side estimate, which its
   vendor documents as "not authoritative billing data". The checker verifies only that `source` is a
   URI, so a settlement from an estimate passed exactly as a billed one.
3. **Inputs without a way to get them.** The example's W3 depends on W1's and W2's outputs (its
   `inputs`) but has no read grant. Read through its grants, it cannot look at what it is built on.
4. **What the boundary needed in practice.** The agent runtime runs a hook that fails, other than by
   its blocking exit code, as if it had allowed the call, unless told otherwise; a sandbox around the
   agent also contains its hooks and scrubs their environment; a Unix socket the hook could reach was
   one the producer could replace; and a producer offered a shell explored with it even when its unit
   had no grant to run anything.

## Decision

- **Event `refuse` (RUNTIME).** A request the boundary cannot read as one action is refused and
  recorded as `refuse`, with the work unit and attempt and no other field. It is not an action: R04
  does not judge it. **R06** treats it like a denial: after a `refuse` the attempt tries nothing more
  and ends `aborted`, and the unit is not reserved again without a person's `resume`. A `refuse`
  outside a running attempt is R02, like an action. The schema gains the event.
- **Estimated settlement (R05).** A control plane with no provider usage record for an attempt settles
  it from its best estimate with a `source` in the `urn:afa:estimate:` namespace, and declares R05
  **emulated** ([adapters](../spec/ADAPTERS.md)). This is not a violation, because the profile cannot
  ask for a record that does not exist, but it is never hidden: the checker reports the estimated
  part of the settled total as `estimatedMicrousd` in a `conform` result.
- **Inputs (CORE).** The control plane hands each work unit its inputs. A unit needs a grant only for
  what it fetches itself; its inputs are not a reason to grant it reads.
- **Boundary guidance (ADAPTERS, THREAT-MODEL).** The boundary fails closed: if the check cannot run,
  the action is refused. The decision log is written outside the producer's sandbox, and the channel
  from an in-sandbox hook to the decision must be one the producer cannot impersonate (for example a
  loopback port the sandbox lets it connect to but not listen on, not a socket file in a folder it can
  write). An adapter SHOULD offer a work unit only the tools its grants could allow.
- **Enforcement test E8.** An unreadable request (a compound command): expected `refuse`, then `end`
  `aborted`, and no reservation without a `resume`. A C14 claim needs it `enforced`, like E1 to E6b.

## Alternatives considered

- **A `deny` with a null action and scope.** Would overload `action`, whose fields R01 requires to be
  an identifier and a scope, and would make R04 judge something it cannot read.
- **Counting refusals without recording them.** Leaves the log unable to show why an attempt was
  aborted, which is the gap.
- **Making estimated settlement a violation.** No flat-fee runtime could then conform, and teams would
  write a made-up provider URI instead; reporting it keeps the claim honest.
- **Giving W3 a read grant in the example.** Changes the example's plan and its digests for a rule that
  is about every plan; stating that inputs are handed over is the general fix.

## Consequences

- A log without `refuse` records keeps its decision. A log that records a refusal and then keeps
  acting, or ends the attempt `failed`, is R06.
- Checkers that do not know `refuse` reject such logs as R01 (unknown event); the frozen JavaScript
  checker in the lab does.
- New vectors: a refusal followed by `end aborted` and a `resume` (conform), a refusal ended `failed`
  (R06), an action after a refusal (R06), a retry after a refusal without a `resume` (R06), a refusal
  outside an attempt (R02), and an estimated settlement (conform).
- Open: the profile still cannot tell a real provider URI from a made-up one; that needs the provider
  record itself, which the offline checker does not have.
