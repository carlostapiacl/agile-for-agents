# 9. Adoption

AFA is adopted in levels. Each level is useful on its own; skipping levels usually produces gates
that exist on paper and are ignored in practice.

## Levels

| Level | Name | What is in place | Test that it is real |
|---|---|---|---|
| 1 | **Written** | Intents with non-goals, risk, budget and a verification contract, before work starts | Pick a random merged change: can you find its intent and contract? |
| 2 | **Gated** | G0–G4 with recorded decisions; no self-approval; fail closed | Try to accept a change with a required gate's evidence missing and no waiver: is it refused? |
| 3 | **Enforced** | Guardrails at the action boundary; grants per work unit; evidence bound to subject digests | Have an agent attempt an action outside its grants: is it denied by the system, not by the agent's good manners? |
| 4 | **Measured** | Ledger with every attempt; metrics; learning loop; outcome reviews; production signals resolved to capabilities | Can you state cost per accepted intent, failures included, for last month, and which capability had the most incidents? |
| 5 | **Portable** | The same bundle and the same conformance tests pass on two runtimes; adapters declare gaps | Switch the coding agent: do the gates and evidence still mean the same? |

## A first week

1. Choose one stream of low- and medium-risk work.
2. Write intents for it using the [intent template](../spec/examples/intent.yaml).
3. Write the verification contract before handing work to agents; keep part of it hidden.
4. Run G2 in CI or a local check the producing agent cannot edit.
5. Have someone who did not plan or produce the work decide G3: an agent or a person at low risk; at
   medium risk draw the human-review sample first, as [risk](05-risk.md) says, and a person decides
   G3 when it is drawn. Record decisions.
6. At the end of the week, compute first-pass yield and cost per accepted intent, failures included.

## Start in shadow mode

Before changing how a team works, read its existing records (tasks, check runs, reviews, merges,
approvals) and ask, item by item, what each AFA rule would say. Keep three results apart: **met**, **not
met** and **not recorded**. A rule that fails only because a field is not kept asks for a record, not for
a different way of working; those are usually the cheapest changes, and they come first. Run it
read-only, from a copy or a backup, outside the team's tools, so it cannot slow or change them. The
field review was made this way.

## Patterns that help

From running gates with agents in practice ([AEP 0010](../decisions/0010-discriminating-checks-and-approving-what-was-seen.md)):

- **Approve what was seen.** The approval carries the digest of what the person looked at; the system
  compares it with the current content and refuses on a mismatch. An approval recorded against an id
  or a status follows whatever the content became.
- **Show a hidden check failing first.** Run each new hidden check on the base before committing the
  suite. A check for new or changed behaviour that passes there proves nothing: fix it or drop it. A
  check that guards behaviour the intent must not change passes there, and says so ([artifacts](01-artifacts.md#verification-contract)).
- **Ask once.** Keep the answers people already gave (with their scope: this intent, this repository,
  everywhere; the bundle's `decisions` record only the answers that apply to its work units and gates,
  a wider one is policy) and consult them before escalating the same question again; ask again only on new data.
  Keep what the person was shown with each answer: without it, nobody can later tell what they approved.
  When the person says "you decide", record a delegation and let the answers name it: an agent's answer
  recorded as the person's makes the log claim a judgement nobody made.
- **Amend, do not reinterpret.** When a planner finds a contract clause a person wrote cannot hold, it
  proposes a new wording with its reason and the person accepts or rejects it; a planner never
  rewrites the clause silently.
- **Measure corrections, not only approvals.** Keep what the person changed before approving. How much
  people correct is the evidence for when to give agents more autonomy.
- **Pin what an action does.** Approve tools by the digest of their definition, not by their name, and
  hold a tool whose definition changed until a person looks at it again
  ([AEP 0011](../decisions/0011-enforcement-test-and-pinned-actions.md)).
- **Test enforcement from outside.** Check a guardrail with an action it must refuse next to one it
  must allow, and observe the effect with something the agent's runtime cannot write. A log that says
  "denied" is the runtime's claim.
- **Batch coupled work.** Work units that edit the same files conflict and retry when run apart; plan
  them as one unit, or in sequence.

## Anti-patterns

| Anti-pattern | Why it fails | Instead |
|---|---|---|
| **Markdown as enforcement** | "Never touch production" in a context file is a request | Policy at the action boundary |
| **Green CI means done** | Visible tests can be fitted; they do not check the outcome | G3 with hidden checks |
| **The producer's reviewer** | A reviewer given the producer's context shares its blind spots | Separate context and identity |
| **Gates everywhere** | Every change gets every human gate; people become the queue | Tier by risk; automate low-risk gates |
| **Unbounded retries** | Agents retry until something passes; cost and fitting grow | Attempt limits; escalate |
| **Successful-run accounting** | Reporting only the final run hides the real cost | Ledger with every attempt |
| **Acceptance implies deploy** | An accepted change ships without a release decision | G4 is separate |
| **Story points for agents** | Relative effort estimates for work whose cost is directly measurable | Budgets in money and attempts |
| **Approving the branch** | Evidence about a moving target | Bind to the subject digest |
| **Approving an id** | The content behind the id can change after the person looked | The approval carries the digest that was seen |
| **Permanent waivers** | An exception nobody revisits becomes the rule | Waivers expire; count them |
