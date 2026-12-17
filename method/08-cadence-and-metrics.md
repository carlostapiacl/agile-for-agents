# 8. Cadence and metrics

Agents work in flow: a work unit starts when its dependencies are met, not when a sprint begins.
People still need rhythm, to decide what matters next and to look at how the system is doing.
AFA keeps the human cadence and drops the agent timebox.

## Human cadence

| Practice | When | Who | Purpose |
|---|---|---|---|
| **Intent intake** | Continuously, reviewed at a fixed rhythm (weekly is common) | Intent owners, approvers | Write and prioritise intents; reject untestable ones early |
| **Gate queue review** | Daily or as queues form | Verifiers, release authorities | Keep G1, G3 and G4 from becoming the bottleneck |
| **Escalation handling** | As they occur | Operator | Budget, attempt and guardrail escalations, waivers |
| **Signal triage** | When a production signal arrives | Operator, intent owner, verifier | Severity, resolution to intent, capability and objective, regression check, risk floor ([production feedback](10-production-feedback.md)) |
| **Learning review** | At a fixed rhythm (every two to four weeks) | Everyone involved | Look at telemetry, decide process changes, check past changes |
| **Outcome review** | After the window set in each intent | Intent owner | Close or reopen |

The **execution cycle** is the planning horizon for people: which intents will be authorised before
the next intake review. It is not a commitment the agents work against.

## Learning loop

Telemetry replaces the stand-up as a status report and feeds the retrospective. Replanning stays a
human decision, at the intent intake and the gate queue review. A learning record has:

1. **Observation** from data: "G3 rejects 40 % of medium-risk intents for missing edge cases."
2. **Hypothesis**: "the verification contracts do not list edge cases."
3. **Change**: "G0 requires an edge-case section for medium risk."
4. **Expected evidence**: "G3 rejection rate for that reason halves within two cycles."
5. **Result**, recorded when the window closes. Changes that did not help are reverted.

## Metrics

Report each with its denominator and the period. Never report a rate without the count behind it.

| Metric | Definition | Signals |
|---|---|---|
| **Accepted within budget** (primary) | Intents accepted at G3 with spend ≤ limit, over intents authorised | Overall health |
| First-pass yield | Intents accepted without entering Repair | Clarity of intents and contracts |
| Cost per accepted intent | All spend, failures included, over accepted intents | Efficiency |
| Failure share of spend | Spend on failed or aborted attempts over total spend | Wasted effort |
| Human intervention rate | Escalations and manual edits per accepted intent | Autonomy actually achieved |
| Gate rejection rate | Per gate and reason | Where quality is really decided |
| Gate wait time | Time in queue before G1, G3, G4 | Human bottlenecks |
| Waivers | Count per gate and tier | Gates that are wrong or ignored |
| Escaped defects | Defects found after G3, per tier | Whether gates and risk tiers work |
| Lead time | Proposed to Released | Flow |
| Outcome achievement | Outcome reviews positive over reviews done | Whether the right things were built |
| Signals per capability | Production signals over intents released, per capability | Where the system is fragile |
| Escape point | Signals by the gate that should have caught them | Which gate to fix first |
| Cost per objective | All intent spend plus signal handling, per objective | What an outcome really cost |

Gate wait time, lead time and the gate queue review do for the gates what work in progress, work item
age and cycle time do in Kanban ([Kanban Guide](https://kanbanguides.org/the-kanban-guide/)). Lead time
here runs from Proposed to Released. DORA's change lead time, one of its five software delivery metrics,
measures a different span, so a comparison has to say which clock it uses
([DORA metrics](https://dora.dev/guides/dora-metrics/), checked 2026-12-17).

Lines of code, number of commits and code survival are not quality metrics. Removed code is not
evidence of a defect, and added code is not evidence of value.
