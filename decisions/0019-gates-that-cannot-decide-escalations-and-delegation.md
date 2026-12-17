# 0019. Gates that cannot decide, escalations, and delegated answers: a week with one owner

- Status: Draft (2026-12-14); point 3 implemented the same day, the rest waits for field measurements. Context revised the same day after an independent review of the figures; `setup` cause added (point 5); the timed-out checks re-run on the same runner (point 1)
- Author: maintainer
- Affects: method/03-lifecycle.md (Escalated), method/04-gates.md, method/06-authority-and-budget.md,
  method/08-cadence-and-metrics.md, method/09-adoption.md, spec/CORE.md (C11, decision records),
  spec/schema/bundle-0.4.schema.json (decisions), spec/RUNTIME.md and the log record schema (an optional
  `held` record), spec/ADAPTERS.md (escalation tool), reference/validate.py, reference/runtime_check.py,
  conformance vectors
- Supersedes: (none)

## Context

The field review looked at what a working multi-agent team records.
This AEP looks at what one week of that team cost its only owner, and
which part of it AFA's own text caused. The week (seven days, read-only from a backup of the team's
database) was a bad one, which is why it shows where the flow breaks:

- **388 decisions went to the owner for 85 accepted items**, 4.6 per accepted item; the week before,
  383 for 184 (2.1).
- **187 of them (48%) came from the platform, not from the work**: a verification that could not decide
  (104), a producer stopped by an external cause (33), a review that did not conclude (28), a deploy
  target that did not answer (12), others (10). Of the 167 answered, 157 (94%) were approved as
  recommended.
- **Most held verifications were the judging host's load, not a bad check.** Of the 53 checks held as
  invalid on the base, 51 had run out of time there and 2 passed on the base without the change, the one
  failure a planner can be blamed for. The timeouts were all on the remote runner that judges the work.
  The 50 checks behind them were run again on that runner, same commit, command and preparation: with
  the runner not saturated, all 50 fit their time limit and gave the expected result, in 75 s median
  against the 741 s at which they had been cut. The ones that did not fit at first ran while other
  test suites had the runner at a load of 12 to 40 on 8 cores, and fit when repeated at 3 to 5. Of the
  platform decisions, the 10 rejected turned on reading evidence or diagnosing the environment, not on
  anything only the owner knew. Three of them looked like environment failures and were checks that
  assumed the producer's machine: a local path, a missing variable, a full install inside the check.
- **An agent allowed to decide did not.** For three weeks the team ran a decide-then-review policy: an
  architect agent decides questions that only touch product, contracts or unsourced assumptions, and
  the owner reviews afterwards. It escalated 312 of 360 such questions. In the week it escalated 79,
  70 of them with an opinion, citing the very rule the policy says does not block. Across 126
  decisions where it gave an opinion, the final answer matched it 123 times; one was a product rule only
  the owner knew.
- **Many answers were delegated, and the record did not say so.** A large share of the answers were
  given by an agent under a standing instruction from the owner. The record says a person decided.
- **An external answer of "unknown" stopped integration for three days.** Before integrating, the
  control plane asks the deploy platform whether a push deploys. The platform was healthy. The probable
  cause was a configuration of the control plane's own environment. That is an
  inference, because nothing recorded the error type. 109 of 135 integration failures in the week were
  that one cause, retried per group, with no alarm by cause.
- **Most of an item's time was waiting.** For the 85 accepted items, active work (planning, producing,
  checking) was about 8% of their time; 20% was waiting on that external unknown and about 18% on the
  owner's decisions.
- **Much of the week measured the setup, not the method.** That environment configuration, an overloaded runner and the
  checks that assumed another machine were configuration, each fixed once during or after the week. Counted together with the work, they make the method look worse than it is and hide what the
  owner did decide. The figures above include them; point 5 keeps them apart from now on.

What AFA says today that caused or allowed each of these:

1. [Lifecycle](../method/03-lifecycle.md): **Escalated** is entered when "a gate cannot decide", and a
   person moves it on. Applied as written, every invalid check, unstable suite and broken environment
   becomes a decision for a person. With several people it is noise; with one, it is the queue.
2. [Authority](../method/06-authority-and-budget.md): an agent that lacks authority escalates. Nothing
   says what happens when it escalates a question it has authority for. Actions outside a grant are
   refused; escalations inside one are not.
3. [AEP 0014](0014-human-decisions-during-the-work.md): a decision's `by` is a person who is not a
   contributor. It does not say what a decision is when the person delegated it in bulk to an agent. The
   record then claims a human judgement no human made.
4. Nothing says how a gate treats an external system that answers "unknown", or that such failures are
   counted by cause rather than by intent.
5. [Metrics](../method/08-cadence-and-metrics.md) count escalations per accepted intent, without telling
   the ones the work needed from the ones the platform caused, and without the time items wait.

What is **not** a gap: 43% of the items the team took from an exploratory scanner were cancelled, nine
because the defect was already fixed on the base. AEP 0010 and 0012 already ask a behaviour check to fail
on the base, and that run belongs before planning. The team ran it after the work. The adoption guide
says so more plainly (point 6).

## Decision

1. **A gate that cannot decide is `held`, and its cause sets the route** (method/03, method/04). A held
   gate names one cause:
   - `check`: a check is invalid on the base, not discriminating, or unstable (AEP 0012). It goes back to
     the check's author with the evidence. A rewritten or removed check is a plan revision and passes
     G1 again under the risk tier: at low risk under standing policy, at medium and high by the approver.
     The person sees the revised plan, not a held gate. Removing a check that leaves a criterion with
     no check is a revision that never passes under standing policy.
   - `environment` or `base`: the checking environment failed, or the base already fails. One incident
     per cause goes to the operator, not one decision per intent. Held intents wait and are judged
     again on the same subject when the cause clears.

   Before routing, the control plane tells a check that does not run on the host that judges it (a path,
   a variable or a preparation that only exists elsewhere, or a run that cannot fit the check's time
   limit there) from a failure of that host. The first is `setup` (point 5): fixed once in the
   check's environment or limits, and not sent to the planner as if the check's intent were wrong. A
   check cut by time on the base says nothing about the check until it is cut again with the judging
   host under its load threshold: the control plane runs it again then, and records the host's load
   with every cut.
   - `external`: a system outside the control plane answered "unknown" (point 4).
   - `ambiguity`: the evidence is valid but the gate's criteria do not settle it. Only this cause goes to
     a person as a decision on that intent.
   An incident that stays open past the deadline set in policy escalates once, to a person, with every
   intent it holds. **Escalated** in the lifecycle keeps its other entries (attempts, budget, guardrails,
   ambiguity); "a gate cannot decide" is replaced by "a gate is held for `ambiguity`, or an incident
   passed its deadline".
2. **An escalation says why the decision is outside the agent's authority** (method/06, ADAPTERS). It
   names the rule: risk tier, scope, budget, authority, policy, or a conflict with an earlier human
   answer. The control plane refuses an escalation whose cited rules are all inside the agent's standing
   authority, unless the agent declares it has no opinion. **Decide-then-review** is a standing policy
   mode for questions during the work: the agent decides, the decision is recorded as due for review,
   and a person reviews them within a set period. A reversal narrows the policy. It never applies to a
   gate a tier requires a person for.
3. **A delegated answer is recorded as delegated** (C11, extends AEP 0014). **Implemented on 2026-12-14.**
   A new optional bundle field, `delegations`, each `{ id, intentId, revision, by, at, instruction, saw,
   appliesTo }`: bound to the intent and a revision like a decision, given by a declared person who is not a
   contributor, with the time, their instruction as text, the digest of what they were shown, and the work
   units or gates it covers. Identifiers are unique across decisions and delegations. A decision may name
   one in `under`; then its `by` may be a person or an agent, neither a contributor nor the person who
   delegated, the decision is not dated before the delegation nor on an earlier revision, and it covers
   nothing outside the delegation's scope. A delegated decision never counts as a person's decision. In the
   core today no decision stands in for a gate evaluation, a waiver or a resume, so that holds by
   construction; any later rule that lets a person's decision satisfy something must exclude decisions
   with `under`. Vectors (19): an agent's answer without `under` is denied (C11); under an unknown
   delegation, outside its scope, before it, by the delegating person or by a contributor, denied; a
   delegation by an agent or a contributor, malformed, or out of scope, denied; delegation and answer
   within the rules, accepted.
4. **An external "unknown" records its cause and is counted once** (method/04 G4, method/10). The
   evidence or log names the external system and the kind of failure (timeout, refused, error status,
   unexpected answer). Intents waiting on it are held for `external` (point 1), not escalated one by one.
5. **Measures** (method/08). Escalations per accepted intent are reported split by cause (work, check,
   environment, external, delegation), with the time intents waited by cause, the share of escalations
   answered as recommended, and the owner's active minutes where they are measured. A kind of question
   answered as recommended nearly every time is a candidate for standing policy, and the metric says so.
   **Setup is not measured as work.** A held gate, an escalation or a wait whose cause was the
   configuration of the environment (the control plane's own variables, a runner's time limits, a check
   that assumes another host) is recorded with cause `setup` and the change that fixed it. It is
   reported apart, as setup debt, and left out of the method's measures (escalations per accepted
   intent, first-pass rate, wait by cause) for the period it lasted. A setup cause that comes back after
   its fix stops being setup and counts as `environment`.
6. **Adoption guide** (method/09): for an intent that fixes a defect, run its behaviour check on the base
   before planning. If it passes there, the intent goes back to its owner instead of to a planner.
7. **Runtime record.** A new optional log record, `held { gate, cause, route }`, with `cause` one of
   `check`, `environment`, `base`, `external`, `ambiguity` or `setup`, and `route` one of `author`,
   `operator`, `person`. Its runtime rule is left for the
   implementation step: whether the checker can tie a `held` to the gate evidence that follows it.

## Alternatives considered

- **Keep every held gate with a person.** It is what the text says today. With one owner it produced
  nearly half the decisions of the week, almost all approved as recommended.
- **Let a held gate pass when the failure looks environmental.** It trades a decision for a false
  acceptance. A held gate waits; it never passes.
- **Let the check's author fix a check after G1 without passing G1 again.** It is faster, but the
  author would be deciding what verifies their own plan. The revision goes through G1 under the tier.
- **Record delegation as a note in the decision.** Free text cannot be checked, and the record would
  keep claiming a person decided.
- **Count setup failures as ordinary environment failures.** The cause is the same in the moment, but a
  configuration fixed once is not a property of the method. Mixed with the work, a bad setup week reads
  as a bad method week, and the fix never shows in the measures.
- **Forbid delegation.** A single owner will delegate. Recording it keeps the log honest and
  keeps delegated answers out of the places that need a person.

## Consequences

- Optional fields and records only: every bundle and log valid before stays valid with the same
  decision. New vectors for C11 (point 3) and, when its rule is written, for the `held` record.
- The method changes where a person spends time, not where a person is required. Every gate a tier
  requires a person for still has one.
- This complements the design note
  AFA Solo with field measurements. Its
  L06 study remains the way to know whether the change saves human time without losing quality.
- What stays open: the measured effect. The field team is implementing points 1, 2 and 4 in its own
  platform; the weeks after that change, against this one and the one before, are the evidence this
  AEP needs before it is accepted. A week where the team was stopped for other reasons does not count,
  and every week is compared with its `setup` causes taken out (point 5).
