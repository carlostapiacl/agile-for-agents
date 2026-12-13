# 0009. What the consistency review changed

- Status: Accepted (2026-12-12)
- Author: maintainer
- Affects: spec/CORE.md, spec/RUNTIME.md, spec/README.md, spec/THREAT-MODEL.md, spec/bindings/AAIF.md,
  spec/schema/bundle-0.4.schema.json, reference/, adapters/, method/ (01, 02, 03, 04, 05, 06, 09,
  README, glossary), visual/, governance/, research/, tests/, scripts/
- Supersedes: (none)

## Context

Before going further, the whole repository was reviewed for consistency and redundancy, on
2026-12-12, by three OpenAI Codex tasks: the normative side against its code, the prose against the
specification, and repetition and structure. Each finding was checked against the files, and most
were reproduced by running the code, before anything was changed. The ones that held:

- **Code that disagreed with its text.** The in-toto converter recomputed the digest from the bundle
  instead of keeping the one the gate judged, so stale evidence came out of a round trip accepted; it
  also accepted a gate-evidence predicate labelled as a waiver. The AGENTS.md renderer copied a visible
  field that repeated the hidden scope. The decision log checker read the log before deciding on the
  bundle (R01 before R00), skipped empty lines, accepted any string as an action's scope and any value
  as `by` on an aborted end. The core evaluator let two grants differing only in the case of their
  scope through, and the library raised an exception on a lone surrogate where the command line
  denied.
- **A missing rule.** Nothing checked that the work had ended before G2 and G3 judged the candidate,
  or that the log was written before the bundle was evaluated: a log dated after verification
  conformed.
- **Prose that a careful reader would follow into a denial**: evidence from a previous policy version
  kept "if the new version is not stricter"; a grant change returning to G1 only "if material"; the
  rule "missing evidence blocks" where a waiver or an optional gate is allowed; skills telling a
  verifier agent to decide G3 at high risk and the planner that a person always approves G1; the A2A
  mapping turning `FAILED` into `failed` without the evaluator; the map and the player still excluding
  only producers in several places; the player's budget bar ignoring the verification reserve and its
  repair intent approved before its revision existed.
- **Tests that did not isolate what they named**: two cost vectors that would pass with the sum they
  cover broken, a G1 vector denied for self-approval rather than for needing a person, and a broken
  line vector whose first line was already invalid.
- **Repetition**: a gate table in the README that differed from the risk chapter; three descriptions of
  the reference commands; claims about the decision log, in the AAIF draft, stronger than what the
  checker shows; counts repeated in the thesis.

## Decision

- **RUNTIME.** R00 now also requires that no record other than `settle` is later than the earliest G2
  or G3 evidence on the subject, and that no record is later than `evaluatedAt`; settlement may come
  later, because provider usage records can. An unreadable or unacceptable bundle is R00, checked
  before the log is read. R01: one record per line, no empty line, an optional final newline; an
  action's `action` is an identifier and its `scope` a scope, as in the core profile (a request the
  boundary cannot read is refused before it and is not an action); `by` on `end` is null or a
  principal id.
- **CORE.** Duplicate grants compare scopes case-insensitively. Strings with lone surrogates are not
  I-JSON and are C01, whether the bundle arrives as text or already parsed. Integers are written
  without fraction or exponent. A URI is checked as far as the profile says (scheme, allowed
  characters, escapes, one fragment), and the text now says that is all.
- **Bindings.** in-toto: the Statement carries the record's own digest, and a predicate must have
  exactly the fields of its type. AAIF: an assignment whose visible fields repeat hidden information is
  refused, not rendered; remote A2A states are input for the control plane, never an outcome;
  `afa_escalate` is a notification, not an action of the attempt. The OpenTelemetry vector declares
  the intent id it uses, and the converter shares the checker's parser and fields.
- **Method, map and player** follow the rules: evidence bound to the digest each gate judged, policy
  versions, grant changes, fail closed as "a required gate without evidence or a valid waiver", the
  resume after an aborted attempt, sampling at medium risk in the first week, the second way to Closed,
  contributor rules in every card and step, the verification reserve in the budget bar, the repair
  intent's dates.
- **Single sources.** The README links to the risk and lifecycle chapters instead of its own gate
  table; reference/README is the one place for both commands' outputs; the thesis links to the dated
  counts in research/STATUS.md; `check.sh` checks both generated pages.
- Not changed, after checking: the exporter already writes only expectations the tests assert (every
  `deny` and `violation` helper asserts the requirement); contributor sets are kept local to each
  checker, which compute them the same way and are both covered by tests.

## Consequences

- New vectors for each new rule and parse case; the cost, G1 and broken-line vectors now fail if
  what they name is broken. Every fix was checked by undoing it and watching its test fail.
- The second implementation, frozen before this AEP, fails the two new R00 checks (and the leap
  second of AEP 0008) and passes every other vector.
- The conduct contact is still open: GitHub has no private messages, so the code of conduct waits for
  an address the maintainer chooses.
