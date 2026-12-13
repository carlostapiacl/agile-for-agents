# Governance

AFA is a vendor-neutral method and specification. This file says who decides what, how the
specification changes, and how versions are numbered. It is written for the project as it is now: one
maintainer, a working draft, no hosted infrastructure.

## Principles

- **Vendor-neutral.** The specification names roles, not products. Products appear only as examples
  of a role, in adapters and in informative documents, never as a requirement.
- **Built on existing standards.** Where a public standard already does the job (JSON, RFC 8785,
  JSON Schema, in-toto, OpenTelemetry, the Agentic AI Foundation's protocols and formats), AFA uses it
  instead of defining its own.
- **Checkable.** Every rule an offline profile checks has a conformance vector, and every vector has a
  rule. A change that adds such a rule adds its vectors; rules that need a runtime test (C14) say so.
- **Open about evidence.** Claims about effectiveness need measurements; the research
  says what has and has not been tested.

## Roles

| Role | Who | Can |
|---|---|---|
| Contributor | Anyone who opens an issue or a change | Propose changes and enhancement proposals, review |
| Maintainer | Listed below | Merge changes, accept or reject enhancement proposals, cut versions |

Current maintainer: Carlos Tapia (GitHub: carlostapiacl).

The project aims for at least two maintainers from different organisations before version 1.0. A
contributor with sustained, substantive contributions over several months may be proposed as a
maintainer by any maintainer; existing maintainers decide by consensus.

## Decisions

- Editorial changes (wording, typos, links, examples that do not change a decision) are merged by a
  maintainer after review.
- Normative changes (anything that changes what a conforming implementation must do: a rule, a
  field, a vector's expected decision, a schema) go through an enhancement proposal in
  [decisions/](decisions/README.md).
- Maintainers decide by lazy consensus: a proposal open for at least seven days with no unresolved
  objection from a maintainer is accepted. While there is one maintainer, that maintainer decides,
  and records the reasons in the proposal.
- The manifesto changes only by explicit decision of the maintainers, recorded as a proposal.

## Versioning and deprecation

- The specification has one version for the bundle format, the profiles, the schemas and the
  vectors: `MAJOR.MINOR` (`afa: "0.4"`).
- **Before 1.0**, any version may change anything, and the previous version is not supported. Each
  change is recorded in [CHANGELOG.md](CHANGELOG.md) and in its proposal.
- **From 1.0**:
  - A MINOR version only adds: new optional profiles, new informative documents, clarifications.
    Every bundle and log valid in `X.Y` stays valid, with the same decision, in `X.Y+1`.
  - A MAJOR version may change or remove rules and fields.
  - A rule or field to be removed is first marked deprecated in a MINOR version and removed no
    earlier than twelve months later, in a MAJOR version.
- Profile ids and schema ids carry the version (`afa-core-0.4-offline`, `urn:afa:schema:bundle:0.4`),
  so an implementation states exactly which version it conforms to.

## Licences

- Code, schemas, conformance vectors and examples: [Apache-2.0](LICENSE).
- Text (manifesto, method, specification prose, research notes, decisions, reviews): [CC-BY-4.0](LICENSE-SPEC).
- Contributions are accepted under the same licences, with a Developer Certificate of Origin
  sign-off ([CONTRIBUTING.md](CONTRIBUTING.md)).
- Third-party papers are cited, not redistributed ([AGENTS.md](AGENTS.md)).

## Conduct and security

- [Code of conduct](CODE_OF_CONDUCT.md).
- [Security policy](SECURITY.md): how to report a flaw in the specification or in a reference checker.
