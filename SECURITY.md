# Security policy

AFA is a specification whose purpose is control: a flaw can let work be accepted that should have been
denied. Those flaws are security issues even when no code is involved.

## What to report privately

- A bundle that a conforming evaluator accepts although it breaks a rule the method states, or a
  decision log that conforms although the log itself records a broken grant, budget or denial.
- A way to make G0 or G1 evidence look current after the intent or the plan changed, or to reuse a
  waiver.
- A way for a producer to reach the hidden checks that the rules do not catch.
- A crash or hang of a reference checker on some input (it must always return a decision).
- Anything in the [threat model](spec/THREAT-MODEL.md) that is listed as covered but is not.

## What is not a vulnerability

The cases the [threat model](spec/THREAT-MODEL.md) lists as open (forged identities, evidence or logs;
leaks through channels other than grants; times without a trusted clock) are known limits of the
offline profiles. Proposals to close them are welcome as enhancement proposals.

## How to report

Privately, through GitHub's private vulnerability reporting: the **Report a vulnerability** button in
the repository's **Security** tab. Do not open a public issue. Include the input that shows the problem,
the decision you got and the one you expected.

## What happens next

The maintainers confirm receipt, reproduce the case, and fix the rule, the vectors and the reference
checkers together. The fix is published with a conformance vector for the case, and the reporter is
credited unless they ask not to be.
