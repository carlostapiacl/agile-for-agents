# Changelog

Changes to the specification (bundle format, profiles, schemas, conformance vectors). Before 1.0 any
version may break the previous one ([versioning](GOVERNANCE.md#versioning-and-deprecation)). Nothing
has been released yet; all of this is the working draft.

## 0.4 (working draft)

Delegated answers ([AEP 0019](decisions/0019-gates-that-cannot-decide-escalations-and-delegation.md), point 3; the rest of the AEP is a draft):
- Optional bundle field `delegations` `{id, intentId, revision, by, at, instruction, saw, appliesTo}`, and
  optional `under` on a decision: an answer given under a person's delegation, by a person or an agent
  that did not contribute, within its scope and after it. Such an answer is never a person's decision
  (C11). Every bundle valid before keeps its decision. 19 new core vectors.

Lessons from the first enforcement test and the first whole flow, on two runtimes ([AEP 0018](decisions/0018-lessons-from-the-enforcement-test-and-the-first-flow.md)):
- Optional evidence field `attestation` `{type, signer}`: how a verifier that can reach the signer
  checks the evidence. The checker checks its form (C01, C09); every bundle valid before keeps its
  decision. Schemas and the in-toto binding (I06) updated.
- R04: a `write` grant also allows `read` on the same scope; the hidden scope stays denied. A log that
  denied such a read no longer conforms.
- Runtime: optional `reason` on an `end` that aborted (R01 refuses it anywhere else); log record schema
  updated.
- Enforcement test: the report names the layer that stopped each attack; baseline and allow-all check
  may be one run; deny-all denies at the layer each case tests.
- Adapters: make the runtime's rules agree with the boundary, declare what bounds run grants, and what
  an adapter must add when the runtime's hooks fail open. Threat model items 16 to 18.

Lessons from the first real runs of a coding agent behind the runtime profile ([AEP 0017](decisions/0017-lessons-from-the-first-real-runs.md)):
- Runtime event `refuse`: a request the boundary cannot read as one action is recorded, and stops the
  attempt like a denial (R06). Enforcement test case E8.
- R05: a settlement with no provider record uses an `urn:afa:estimate:` source; the checker reports it
  as `estimatedMicrousd`.
- Core: the control plane hands a unit its inputs; a grant covers only what the unit fetches itself.
- Adapters: the boundary fails closed, keeps the log out of the producer's reach over a channel it
  cannot impersonate, and offers a unit only the tools its grants could allow. Threat model item 15.

Fixes from the review of AEP 0013 to 0015 ([AEP 0016](decisions/0016-second-review-of-the-field-review-aeps.md)):
- C10: a rejection with no later verdict denies the gate, required or not, unless waived.
- C17: a waived G2 proves no criterion.
- R00: work runs only on G0 and G1 approvals that still hold, and on a G1 waiver that is bound and
  not expired; structure-only mode checks the format of rejections, human decisions and evidence values.

Criteria trace ([AEP 0015](decisions/0015-criteria-trace.md)); every bundle valid before keeps its decision:
- Optional contract field `criteria`: each acceptance criterion with the checks that prove it (C02).
  Each check is a visible or hidden check of the contract and was run by G3 or by a passing G2 (C17).
  The wording is part of the intent, so rewording a criterion leaves G0 and G1 stale.

Human decisions ([AEP 0014](decisions/0014-human-decisions-during-the-work.md)); every bundle valid before keeps its decision:
- Optional bundle field `decisions`: who (a person, not a contributor), when, the question and answer,
  a digest of what was seen, and the work units or gates it covers (C11).

Rejection history ([AEP 0013](decisions/0013-rejection-history.md)); every bundle valid before keeps its decision:
- Optional bundle field `rejections`: earlier failing verdicts of a gate, bound to the intent and to an
  authorised evaluator, dated before the evidence that decides the gate (C09).
- A gate cannot pass a subject it rejected under the same revision and policy without a waiver (C10).

Field review changes ([AEP 0012](decisions/0012-unstable-checks-base-runs-findings-and-rejected-runs.md)); every
bundle valid before keeps its decision:
- Optional evidence fields: `unstable` (no gate passes on an unstable check, C10), `baseRun` on G0 (must
  cover exactly the hidden checks, C17), `findings` on G3 (exploratory checks
  that failed; G3 cannot pass with one, C17).
- R00 needs the bundle's structure (C01–C08, C15 without their judgement rules), not acceptance, plus
  a passing G0 and a G1 not rejected without a waiver; the checker reports the core decision in
  `core`, so a stopped or rejected run can be audited. R04 denies the hidden scope whatever the grants.
- in-toto predicate schema and binding carry the optional fields; AAIF M01 forbids serving evidence
  to a producer.
- C14 enforcement test: what the log shows per case, stricter witnesses, result precedence, E5b and E6b.
- Method: re-run a failing check before the verdict; shadow mode as the first step of adoption.

Protocol and guidance, no change to the profiles ([AEP 0011](decisions/0011-enforcement-test-and-pinned-actions.md)):
- The C14 enforcement test is defined: cases E1–E7, attack and control, baseline, witnesses outside
  the runtime, results other than pass. Not run against a runtime yet.
- Adapters should pin granted action definitions by digest; open in the threat model.

Method only, no change to the core profile ([AEP 0010](decisions/0010-discriminating-checks-and-approving-what-was-seen.md)):
- A hidden check for a new or changed behaviour must fail on the base; checks added after submission
  are exploratory. Listed as open in the threat model (the bundle does not record the base run).
- Adoption patterns: approve what was seen, show a hidden check failing first, ask once, amend
  instead of reinterpreting, measure corrections, batch coupled work.

Consistency review ([AEP 0009](decisions/0009-consistency-review.md)):
- RUNTIME R00: the work ends before G2 and G3 judge the candidate, and the log before evaluation;
  an unacceptable bundle is reported before an unreadable log. R01: no empty lines; action and scope
  in grant form; `by` a principal id or null.
- CORE: duplicate grants compare scopes case-insensitively; lone surrogates are C01; integers without
  fraction; what is checked of a URI is stated.
- Bindings: in-toto keeps the judged digest and checks the predicate type; AGENTS.md and MCP refuse an
  assignment that would reveal hidden information; A2A states are input, not outcomes.
- Method, map, player and AAIF draft aligned with the profiles; repeated tables replaced by links.

Precedence and names ([AEP 0008](decisions/0008-precedence-and-names.md)), after a second
implementation written from the text alone:
- Which requirement is reported first when two apply (CORE), and the order of checking (RUNTIME).
- No leap seconds; a repeated `start` is R02; R00 compares with G1 only when G1 has evidence.
- OpenTelemetry reader checks the scope version; MCP `afa_submit_outputs` accepts an empty list.
- One name per concept across method, glossary, specification and visual pages.

Bindings ([AEP 0007](decisions/0007-bindings.md)):
- Evidence and waivers as in-toto Statements v1 in DSSE envelopes, with predicate schemas (I01–I05).
- The decision log as OpenTelemetry log records, lossless both ways (O01–O04).
- AAIF stack: AGENTS.md section per work unit, Agent Skills for planner, producer and verifier, MCP
  tools for producers and what must never be exposed to them (A01–A02, S01–S02, M01–M02); A2A mapping.

Standard form ([AEP 0006](decisions/0006-standard-form.md)):
- Specification overview with BCP 14 conventions, normative references, conformance classes and
  identifiers ([spec/README.md](spec/README.md)).
- JSON Schema 2020-12 for the bundle and the decision log record ([spec/schema/](spec/schema/)).
- Intent and plan digests use the JSON Canonicalization Scheme (RFC 8785). Digests of bundles whose
  keys and values are ASCII strings and integers are unchanged.
- Language-neutral conformance vectors and a runner ([conformance/](conformance/README.md)).
- Licences (Apache-2.0 for code, schemas and vectors; CC-BY-4.0 for text), governance, contribution,
  code of conduct and security policy; decisions become enhancement proposals.

After the second review by three coding agents ([AEP 0005](decisions/0005-v0.4-second-review.md)):
- Decision log opens with the approved plan digest and the verification set aside (`open`), after G0
  and G1; units start only after their dependencies succeeded; `end` names the unit evaluator;
  reservations are at least 1 and bound their attempt; nothing after a denial (R00–R06).
- C07 verification costs name defined gates, once, including G3; C09 gate evidence in time order and
  one URI fragment at most; C11 at every risk; C17 intent grants and case-insensitive scopes; C18
  `drawnAt`.

First v0.4 draft ([AEP 0004](decisions/0004-bundle-v0.4.md)): the bundle carries the whole intent,
the verification contract with a committed hidden suite, the planner, complete work units,
verification costs, policy and time of evidence, and the medium-risk sample; rules C17 and C18; the
runtime profile R00–R07.

## 0.3 (not released)

Production feedback through the capability: risk floor and regression checks (C15, C16)
([AEP 0003](decisions/0003-production-feedback.md)); adversarial review fixes.

## 0.2 (not released)

The repository rewritten as a generic method with a manifesto, five gates instead of eight
([AEP 0001](decisions/0001-gates.md), [AEP 0002](decisions/0002-generic-and-local.md)), the offline
core profile and its reference validator.

## 0.1 (not released)

Initial research programme: eight gates, research labs, paper catalogue.
