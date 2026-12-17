# AFA specification

This folder is the normative part of AFA. The [manifesto](../MANIFESTO.md) and the
[method](../method/README.md) explain why and how; they are informative. Where they and this folder
disagree, this folder decides, and the disagreement is a bug to report.

## Status

Working draft, version **0.4**. Nothing here is a ratified standard. Until 1.0, any version may change
anything; see [versioning](../GOVERNANCE.md#versioning-and-deprecation).

| Document | Status | What it specifies |
|---|---|---|
| [CORE.md](CORE.md) | Normative | The execution bundle and the acceptance decision (C01–C18) |
| [RUNTIME.md](RUNTIME.md) | Normative | The decision log a control plane writes while work runs (R00–R07) |
| [schema/bundle-0.4.schema.json](schema/bundle-0.4.schema.json) | Normative | Structure of the execution bundle (JSON Schema 2020-12) |
| [schema/log-record-0.4.schema.json](schema/log-record-0.4.schema.json) | Normative | Structure of a decision log record |
| [../conformance/](../conformance/README.md) | Normative | Test vectors: inputs and the decision each MUST produce, plus canonicalization and binding outputs |
| [ADAPTERS.md](ADAPTERS.md) | Normative for adapters | How a runtime claims what it enforces |
| [bindings/IN-TOTO.md](bindings/IN-TOTO.md) | Normative if claimed | Evidence and waivers as in-toto Statements in DSSE envelopes (I01–I05) |
| [bindings/OPENTELEMETRY.md](bindings/OPENTELEMETRY.md) | Normative if claimed | The decision log as OpenTelemetry log records (O01–O04) |
| [bindings/AAIF.md](bindings/AAIF.md) | Normative if claimed, partly informative | AGENTS.md, Agent Skills, MCP (A01–A02, S01–S02, M01–M02); A2A and other AAIF projects, informative |
| [schema/gate-evidence-predicate-0.4.schema.json](schema/gate-evidence-predicate-0.4.schema.json), [schema/waiver-predicate-0.4.schema.json](schema/waiver-predicate-0.4.schema.json) | Normative if claimed | in-toto predicates |
| [THREAT-MODEL.md](THREAT-MODEL.md) | Informative | What the offline profiles prove and what they do not |
| [examples/](examples/) | Informative | Valid bundles, a valid log and an intent template |
| [../reference/](../reference/README.md) | Informative | Reference checkers; they pass the vectors, but the text and the vectors define the rules |

The JSON Schemas give structure only. A bundle that matches the schema can still be denied by the
core profile: by its cross-field rules, and by format checks a schema cannot express (a calendar date
that does not exist, `310000.0` written for an integer, which a schema sees after parsing, or a
duplicate grant whose scopes differ only in case). Their `pattern`s are ECMA-262 regular expressions,
as JSON Schema says; a validator that uses another dialect may differ at the edges (Python's `re`
lets `$` match before a final newline). The vectors are what settles a disagreement between the
prose, the schemas and an implementation.

## Conventions

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD", "SHOULD NOT",
"RECOMMENDED", "NOT RECOMMENDED", "MAY", and "OPTIONAL" in the normative documents are to be
interpreted as described in BCP 14 ([RFC 2119](https://www.rfc-editor.org/rfc/rfc2119),
[RFC 8174](https://www.rfc-editor.org/rfc/rfc8174)) when, and only when, they appear in all capitals,
as shown here.

## Normative references

| Reference | Used for |
|---|---|
| [RFC 8259](https://www.rfc-editor.org/rfc/rfc8259) JSON | Wire format of bundles and log records |
| [RFC 8785](https://www.rfc-editor.org/rfc/rfc8785) JSON Canonicalization Scheme | The bytes hashed into the intent and plan digests |
| [FIPS 180-4](https://csrc.nist.gov/pubs/fips/180-4/upd1/final) SHA-256 | Every digest (`sha256:` and 64 lowercase hex digits) |
| [RFC 3339](https://www.rfc-editor.org/rfc/rfc3339) | Times (UTC, `Z`, whole seconds) |
| [RFC 3986](https://www.rfc-editor.org/rfc/rfc3986) | URIs in context, evidence references and cost sources |
| [JSON Schema 2020-12](https://json-schema.org/draft/2020-12) | The schemas in `schema/` |
| [JSON Lines](https://jsonlines.org/) | The decision log: one JSON object per line, UTF-8 (a community convention, not an RFC) |
| [in-toto Attestation Framework v1](https://github.com/in-toto/attestation/tree/main/spec/v1), [DSSE](https://github.com/secure-systems-lab/dsse) | In-toto binding |
| [OpenTelemetry logs data model and OTLP](https://opentelemetry.io/docs/specs/otel/) | OpenTelemetry binding |
| [AGENTS.md](https://agents.md/), [Agent Skills](https://agentskills.io/specification), [MCP 2026-07-28](https://modelcontextprotocol.io/specification) | AAIF binding, normative rows |

## Informative references

Mapped in a binding but never required: no rule of this specification depends on them.

| Reference | Used for |
|---|---|
| [A2A 1.0.0](https://a2a-protocol.org/latest/specification/) | AAIF binding: how a control plane dispatches a work unit attempt to an agent it reaches over A2A |

## Conformance classes

An implementation claims one or more of these, with the version, for example "AFA Core 0.4 offline
evaluator". A claim is valid only if the implementation passes every vector of its class.

| Class | Requirement | Vectors |
|---|---|---|
| **Core evaluator** | Given a bundle, returns `accept`, or `deny` with the first failing requirement in the order the [core profile](CORE.md#decision) fixes | `conformance/core` |
| **Decision log checker** | Given a bundle and a decision log, returns `conform`, or `violation` with the requirement | `conformance/runtime` |
| **Execution bundle producer** | Emits bundles that match the bundle schema and that a core evaluator accepts when the work met the rules | schema, `conformance/core` accepted inputs as models |
| **Runtime (control plane)** | Writes decision logs that a decision log checker finds conforming for the conformance scenarios; claiming C14 needs the [enforcement test](ENFORCEMENT-TEST.md), run by someone other than the runtime's authors; not run yet | `conformance/runtime` conforming inputs as models |
| **Adapter** | States per control whether it is enforced, emulated or unsupported ([adapters](ADAPTERS.md)) | — |
| **Binding** | Implements one of the bindings as its document states: [in-toto](bindings/IN-TOTO.md) and [OpenTelemetry](bindings/OPENTELEMETRY.md) both ways without loss; the [AAIF pieces](bindings/AAIF.md) as projections that leave hidden information out | `conformance/bindings` for in-toto and OpenTelemetry; the AAIF pieces are checked by `tests/test_bindings.py` |

Every implementation MUST also reproduce the canonicalization vectors in
[conformance/canonical](../conformance/canonical/vectors.json), since digests computed differently
make G0 and G1 evidence stale everywhere else.

## Identifiers

| Thing | Identifier |
|---|---|
| Bundle format version | `afa: "0.4"` |
| Core profile | `afa-core-0.4-offline` |
| Runtime profile | `afa-runtime-0.4-offline` |
| Bundle schema | `urn:afa:schema:bundle:0.4` |
| Log record schema | `urn:afa:schema:log-record:0.4` |
| in-toto predicate types | `urn:afa:predicate:gate-evidence:0.4`, `urn:afa:predicate:waiver:0.4` |
| OpenTelemetry scope and event names | `afa.decision_log` (version `0.4`), `afa.decision_log.<event>` |

URNs are used until the project has a stable domain of its own; changing them is a versioned change.
