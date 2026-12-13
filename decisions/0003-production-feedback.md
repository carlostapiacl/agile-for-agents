# 0003. Production feedback through the capability

- Status: accepted (2026-12-11)
- Affects: method/10-production-feedback.md, method/01-artifacts.md, method/05-risk.md, spec/CORE.md
  (v0.3), reference/validate.py, visual/

## Context

v0.2 followed work until release and an outcome review. Production failures appeared only as an
"escaped defects" metric. Nothing connected a failure to the objective it affected, and nothing made
a failure change how the next change to the same area was made.

Tracking by objective, capability and intent, with releases bound to subject digests, already holds
the links needed to do both.

## Decision

- Introduce **production signals** (incident, defect, regression, outcome-miss), resolved through
  the release log to intents, capability and objective.
- Make the **capability the long-lived record** that accumulates intents, signals and cost.
- Add two rules to the acceptance profile, raising it to v0.3:
  - **C15**: an intent's risk cannot be below its capability's risk floor.
  - **C16**: G3 evidence must list every regression check of the capability.
- The bundle gains a `capability` object and evidence gains a `checks` list.

## Consequences

- A failure in production makes later changes to the same capability stricter, automatically and
  checkably, until a person decides otherwise.
- v0.2 bundles are not valid v0.3 bundles (`afa` version, new fields). Migration is mechanical: add
  the capability with floor `low` and no regression checks, and an empty `checks` list per evidence.
- Prior art: P12 (Agile-V Assurance Spine) already uses risk floors, for minimum verifier
  independence per claim, and feeds incidents into ex post controls. AFA's floor applies to the risk
  tier of all later work on a capability; see related work.
- The checker still trusts its input: a caller could omit a regression check from the capability.
  Production use needs the capability record to come from the control plane (threat model).
