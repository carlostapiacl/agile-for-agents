# 0007. Bindings to in-toto, OpenTelemetry and the AAIF stack

- Status: Accepted (2026-12-12)
- Author: maintainer
- Affects: spec/bindings/ (new), spec/schema/ (two predicate schemas), spec/README.md, spec/ADAPTERS.md,
  reference/intoto.py and reference/otel.py (new), adapters/ (new), conformance/bindings (new),
  tests/test_bindings.py (new), AGENTS.md
- Supersedes: (none)

## Context

The core and runtime profiles say what must be true, but leave open how evidence, logs and
assignments travel between real tools. Every adopter would invent its own forms, and the threat model's
biggest open cases (forged evidence, an agent's word taken as fact) need signed, attributable records.
Public standards already cover the transport: in-toto attestations in DSSE envelopes for signed
claims about an artifact, OpenTelemetry for operational telemetry, and the Agentic AI Foundation's
projects (AGENTS.md, Agent Skills, MCP, A2A) for how agents receive work and reach tools and each
other. Their current versions were checked at their primary sources on 2026-12-12: in-toto Statement
v1, DSSE v1.0.2, the OpenTelemetry GenAI conventions (in development, moved to their own repository),
Agent Skills, AGENTS.md, MCP 2026-07-28 and A2A 1.0.0.

## Decision

- **in-toto** ([IN-TOTO.md](../spec/bindings/IN-TOTO.md)): each evidence item and waiver is a Statement
  v1 whose single subject is the digest its gate judged and whose predicate is the record without
  `subject`; predicate types `urn:afa:predicate:gate-evidence:0.4` and `urn:afa:predicate:waiver:0.4`
  with schemas; DSSE envelope with an RFC 8785 payload; in production the signing key belongs to the
  evaluator's or approver's identity (I01–I05).
- **OpenTelemetry** ([OPENTELEMETRY.md](../spec/bindings/OPENTELEMETRY.md)): each decision log record
  is a log record in scope `afa.decision_log`, event `afa.decision_log.<event>`, with `afa.*`
  attributes; lossless both ways; no sampling of the log; GenAI spans correlate through
  `afa.work_unit.id` and `afa.attempt`, and token usage is not cost (O01–O04).
- **AAIF** ([AAIF.md](../spec/bindings/AAIF.md)): an AGENTS.md section per work unit with nothing
  hidden (A01–A02); three Agent Skills for planner, producer and verifier (S01–S02); three MCP tools a
  control plane offers producers and the tools it must never offer them (M01–M02); an informative
  mapping to A2A and the other AAIF projects.
- Reference converters and adapter pieces, tests, and binding vectors generated from the examples.

## Alternatives considered

- **AFA's own signature format.** Rejected: in-toto and DSSE already have signers, verifiers and
  policy engines; an AFA format would need all of them again.
- **Decision log as OpenTelemetry spans.** Spans fit the attempt, but the log's unit is the decision
  (reserve, allow, deny, settle), and spans are routinely sampled; log records keep one record per
  decision, and the binding forbids sampling them.
- **`gen_ai.*` attributes for AFA fields.** Rejected: OpenTelemetry advises against reusing its
  namespaces for application attributes, and the GenAI conventions are still in development.

## Consequences

- Predicate type URNs and the `afa.` attribute prefix are provisional until AFA has a domain; changing
  them is a new version of the bindings.
- The bindings are checked for format and round trips only. No runtime, gateway, signer or collector
  has been run against them; that belongs to the open runtime test (L05) and to a production profile.
