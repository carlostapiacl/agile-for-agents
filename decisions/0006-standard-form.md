# 0006. Standard form: conventions, schemas, RFC 8785, conformance vectors, governance

- Status: Accepted (2026-12-12)
- Author: maintainer
- Affects: spec/README.md (new), spec/CORE.md, spec/RUNTIME.md, spec/schema/ (new), conformance/ (new),
  reference/validate.py, scripts/export_vectors.py (new), tests/test_standards.py (new), LICENSE,
  LICENSE-SPEC, GOVERNANCE.md, CONTRIBUTING.md, CODE_OF_CONDUCT.md, SECURITY.md, CHANGELOG.md, decisions/
- Supersedes: (none)

## Context

AFA is meant to be a vendor-neutral specification that others implement without asking its authors.
Up to v0.4 it existed as prose plus one Python implementation: the format was defined only in Markdown
and in `validate.py`; the canonical JSON behind the intent and plan digests was AFA's own; conformance
meant "returns what our Python returns on our Python tests"; and the repository had no licence, no
governance and no way to propose a change. The projects of the Agentic AI Foundation (AAIF), such as
MCP, show the shape a specification takes when several organisations implement it: explicit
conventions, machine-readable schemas, conformance scenarios, a proposal process and versioning with
deprecation.

## Decision

- [spec/README.md](../spec/README.md) states which documents are normative, the BCP 14 conventions
  (RFC 2119, RFC 8174), the normative references, the conformance classes and the identifiers.
- JSON Schema 2020-12 for the bundle and for the decision log record, in `spec/schema/`, with URN ids
  carrying the version. They give structure only; the cross-field rules stay in the profiles.
- `canonical(x)` is RFC 8785 (JCS): keys sorted by UTF-16 code units, ECMAScript number formatting,
  JSON.stringify string escaping. For the bundles AFA defines (ASCII keys, integers) this gives the
  same bytes as before, so no digest changed.
- The reference tests are exported as language-neutral vectors (input files and expected decision,
  with the requirement id) in `conformance/`, with a runner that drives any command-line
  implementation. A test fails if the committed vectors are stale. A conformance claim is now
  "passes the vectors", not "agrees with our Python".
- Licences: Apache-2.0 for code, schemas, vectors and examples, so implementations can copy them;
  CC-BY-4.0 for text. Developer Certificate of Origin sign-off for contributions.
- Governance with one maintainer today and the aim of two from different organisations before 1.0;
  lazy consensus; `MAJOR.MINOR` versions, no compatibility before 1.0, twelve-month deprecation after.
- `decisions/` becomes the AFA Enhancement Proposal (AEP) process, with a template and an index.

## Alternatives considered

- **Keep AFA's own canonical JSON.** Simpler, but every implementer would have to reproduce an
  unpublished algorithm exactly; RFC 8785 has implementations in many languages.
- **Date-based versions, like MCP's revisions.** Clear for a protocol that ships often; AFA's bundle
  already carries `afa: "0.4"`, and `MAJOR.MINOR` says whether a change can break a bundle.
- **One licence for everything.** CC-BY-4.0 is not meant for code, and Apache-2.0 is awkward for
  prose; splitting is common for specifications with reference code.
- **Hand-written vectors.** They drift from the tests; generating them from the tests keeps one
  source and lets a check fail when they differ.

## Consequences

- Implementations in other languages can be tested without Python by the vectors and the runner; the
  canonicalization vectors (RFC 8785 cases) are checked in their own unit tests.
- `jsonschema` is needed only for the schema tests, which are skipped without it; the reference
  checkers stay standard-library only.
- Contact addresses for conduct and security reports are to be confirmed before the repository is
  public. (2026-12-12: security reports settled on GitHub private vulnerability reporting; the conduct
  contact is still open, because GitHub has no private messages.)
- Binding AFA to other standards (in-toto attestations for evidence, OpenTelemetry for the decision
  log, AGENTS.md, Agent Skills, MCP and A2A in adapters) is the next proposal; a second
  implementation written only from the specification is the test that this form is enough.
