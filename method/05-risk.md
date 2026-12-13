# 5. Risk

Risk sets how much human attention a change gets. Too little and agents ship damage; too much and
people become the bottleneck that agents were meant to remove. AFA uses three tiers.

## Classifying

Rate each factor; **the highest factor sets the tier**.

| Factor | Low | Medium | High |
|---|---|---|---|
| Blast radius | One component, internal | Several components or users | Many users, other teams, external parties |
| Reversibility | Instant and complete | Reversible with effort | Hard or impossible (data migration, sent messages, money moved) |
| Data | No personal or sensitive data | Personal data, internal confidential | Sensitive, regulated, credentials |
| Authority surface | No change to permissions | Changes within a component | Authentication, authorisation, secrets, infrastructure |
| External contracts | None | Internal APIs | Public APIs, partner integrations, regulatory obligations |
| Novelty | Well-trodden path | New to this codebase | New to the team, no precedent |

Rules:

- Anyone may raise the tier. Only the intent owner may lower it, with a recorded reason.
- A change of tier is a new intent revision, so existing evidence expires.
- An agent's own assessment of risk is an input, never the decision.
- An intent can never be below its capability's **risk floor**. Production signals raise the floor
  for a period ([production feedback](10-production-feedback.md)); the spec enforces it (C15).

## What each tier requires

| | Low | Medium | High |
|---|---|---|---|
| G0 Ready | Automated completeness check | Intent owner decides, with the automated check | Intent owner decides |
| G1 Planned | Automatic inside standing policy (never the planner) | Approver (a person, not a contributor) | Approver (a person, not a contributor) + architecture review |
| Guardrails | Enforced | Enforced | Enforced, sandboxed, narrowest grants |
| G2 Verified | Required | Required | Required, including security checks |
| G3 Accepted | Independent agent | Independent agent; a **person** decides when the subject is drawn in the sample | Independent **person**, agents as tools |
| G4 Released | Automatic if reversible | Release authority, rollback plan | Release authority, tested rollback |
| Outcome review | Optional | Sampled | Required |
| Waivable gates | G1, G2, custom | G1, custom | none before acceptance |

G0 and G3 are never waivable: an intent that cannot be checked, or a subject nobody independent
accepted, has nothing left to accept. G4 is outside the acceptance decision; its release authority
may hold or expedite at any tier under release policy.

Minimum required gates for an acceptance decision: low G0, G2, G3; medium and high G0, G1, G2, G3.
(G1 is still a state transition at low risk, decided automatically by standing policy. From medium up
it needs passing evidence, or at medium risk a valid waiver.)

## Calibration

The tiers are a starting hypothesis. Measure escaped defects and human time per tier
([metrics](08-cadence-and-metrics.md)). When low-risk work produces an escaped defect, signal triage
asks which of three things failed: the classification (a factor was misjudged), a missing check (G2
or the contract), or the tier itself (the work was classified correctly and the tier's controls were
not enough). One defect rarely tells them apart. Set, per team, the escape rate per tier that is
tolerable; if correctly classified low-risk work stays above it over a learning review period, the
tier table changes, not only the factors.
