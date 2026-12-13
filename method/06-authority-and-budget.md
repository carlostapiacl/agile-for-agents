# 6. Authority and budget

## Authority

A **grant** is an action on a scope: `write` on `repo:app/src`, `open-pr` on `repo:app`,
`call` on `api:payments-sandbox`. Grants flow from the intent to the plan to each work unit.

**Narrowing rule.** A delegated grant must be covered by a grant its delegator holds: the same action,
on the same scope or a sub-scope of it. Scopes are paths separated by `/`; `repo:app/src` is inside
`repo:app`, but `repo:app-legacy` is not. No wildcard ever expands at delegation time.

Rules:

1. Default deny. An action without a covering grant is refused by the guardrails.
2. Grants are issued per work unit, for its lifetime, and revoked when it ends. A grant revoked
   during an attempt stays revoked for the rest of the unit's life.
3. An agent cannot request more authority from inside a run. It escalates; a person decides. Any
   change to a grant changes the plan digest, so the plan returns to G1, however small the change.
4. Authority to merge, deploy, spend outside the budget or change policy is never delegated to a
   producer. Acceptance (G3) does not grant it either. The action names are the adapter's, so the
   core profile cannot tell a `deploy` grant from any other; keeping these actions out of producer
   grants is the adapter's and the G1 approver's job (open: [threat model](../spec/THREAT-MODEL.md)).
5. Identity comes from the runtime, not from what an agent says about itself. A string in a file is
   a claim, not an identity.

## Budget

Money is the honest unit of agent effort. The intent sets a **limit**; each work unit in the plan has
a **maximum number of attempts**; G1 approves how the money is split across the plan. The limit
covers verification too: running hidden checks or a reviewer agent costs money and is recorded.

**Accounting.** The ledger records every attempt: work unit, attempt number, cost, outcome
(succeeded, failed, aborted). Cost includes model usage, tools, compute and paid services.
Failures and retries count exactly like successes. A report that shows only the successful run
understates cost by however many tries it took.

**Where the numbers come from.** Cost is what the provider charges, read from its usage records, not
what an agent reports. The control plane reserves budget before dispatching an attempt, settles the
actual cost from the provider record afterwards, and stops reserving when the limit is used.
Verification is set aside from the same budget before the first attempt, so the work cannot use the
money the gates need. The reservation is the bound for its attempt: an attempt that cost more than was
reserved is a violation. If a runtime cannot cap spend inside a single attempt, the adapter says so and
reserves for the worst case. The [runtime profile](../spec/RUNTIME.md) states what the decision log must show.

**Stopping.**

- Reaching the money limit or a work unit's attempt limit stops that work and escalates.
- A person may raise the budget. The limit is part of the intent, so raising it is a new intent
  revision: G0 and G1 are decided again on it, and the earlier evidence is stale.
- Acceptance is denied if recorded spend exceeds the limit, even if the work is good: the budget was
  part of the intent.

**What to watch.** Cost per accepted intent (all attempts included), attempts per work unit, and the
share of spend that went to failed attempts. A rising failure share usually means intents or
verification contracts are unclear, not that agents need more retries.
