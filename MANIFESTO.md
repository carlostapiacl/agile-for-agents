# Manifesto for Agile for Agents

**Human-directed. Agent-executed. Policy-governed. Evidence-verified.**

Software is now built by teams where most of the execution is done by agents. The Agile Manifesto
assumed every contributor was a person who could be trusted to self-organise, remember the
conversation and say "done" honestly. Agents can do much of the work, but they do not carry intent
between sessions, they cannot be held accountable, and their claims of completion are only claims.

We keep what Agile got right: working software, collaboration with the people who need it, and
responding to change. We change what it took for granted.

## Values

Through this work we have come to value:

- **Intent and outcomes** over prescribed sequences of steps
- **Evidence** over declarations of done
- **Durable contracts** over ephemeral conversations
- **Enforced boundaries** over continuous supervision
- **Independent verification** over self-assessment
- **Flow by dependencies** over fixed timeboxes

That is, while there is value in the items on the right, we value the items on the left more.

## Principles

1. Our highest priority is the outcome people asked for, shown by evidence and delivered within
   the budget they set.
2. People own intent, risk and release. Agents own execution, within the authority people
   delegate to them.
3. Work starts from a written intent: outcome, scope, non-goals, constraints, and the verification
   contract that will decide whether it is done. Both exist before execution begins.
4. No one accepts their own work. Whoever produces a change does not author or see the hidden
   acceptance checks that judge it, and the rigour of independent review grows with risk.
5. Authority is delegated explicitly and narrows as it is passed down. It never expands.
6. A rule that is not enforced at the moment of action is a suggestion. Instructions guide agents;
   policy at the action boundary governs them.
7. Evidence is bound to the exact intent revision and the exact artifact it judges. When either
   changes, the evidence expires.
8. Missing, unknown, stale or ambiguous evidence means no. Exceptions are explicit, attributable
   to a person, and expire.
9. Every attempt costs, failures and retries included. Work stops when its budget is spent.
10. Acceptance is not release, and release is not success. Outcomes are checked after delivery, and
    what fails in production is traced back to the capability and objective it served, so the next
    change to it is made more carefully.
11. Methods outlive tools. Contracts are portable across models and runtimes, and every runtime
    declares which guarantees it enforces, which it emulates and which it lacks.
12. The process learns continuously from what actually happened, and changes to the process are held
    to the same evidence standard as changes to the product.

## What this manifesto is not

- Not a new set of ceremonies. Teams keep the planning and review cadence that serves the people
  involved; agents do not need sprints.
- Not a replacement for product management, domain modelling, specification-driven development,
  DevSecOps, or any tool. It describes how those compose when agents execute.
- Not a claim of effectiveness. Every principle here is a hypothesis to be tested; see
  research.

The developed method is in [method/](method/README.md). The normative core, for those who build
tooling, is in [spec/CORE.md](spec/CORE.md).
