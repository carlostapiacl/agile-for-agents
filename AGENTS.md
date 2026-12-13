# Instructions for agents working on this repository

## What this repository is

A vendor-neutral method (manifesto, method chapters, normative spec) plus the research behind it.
The method is the product; the reference checkers and tests make the spec checkable.

## Rules

- **Keep it generic.** Name roles (coding agent runtime, authorisation layer, sandbox, verifier), not
  products. Public standards and published comparators may be cited. Never add unpublished tools,
  employer or client material, or private datasets. `spec/bindings/` and `adapters/` name public standards and open-foundation projects on
  purpose (in-toto, OpenTelemetry, AAIF projects), never a vendor's product; everything else stays
  generic.
- **Keep layers consistent.** A change to a rule is one change across every layer, in the same
  commit, following the checklist in [CONTRIBUTING.md](CONTRIBUTING.md#what-a-change-includes). Never
  edit conformance vectors by hand. The manifesto changes only by explicit decision of the maintainer.
- **Use existing standards.** Before defining a format, a canonical form or a protocol, check whether
  a public standard does it (RFCs, JSON Schema, in-toto, OpenTelemetry, the Agentic AI Foundation's
  projects) and use it.
- **Tests assert the requirement id.** Every negative core or runtime test states which requirement (C01–C12, C15–C18; R00–R07 for decision logs) must deny it.
- **Run `scripts/check.sh` before committing.** There is no hosted CI. Do not add workflows.
- **The website is built, not edited.** Change `visual/template.html` or `visual/play-template.html`
  (and `visual/i18n/en.json` for the English pages), then run `scripts/build_visual.py`, which writes
  `docs/`; it fails if the core evaluator's decisions on the scenario stop matching the story.

## Research discipline

- Treat AFA as a hypothesis; look for refutation and negative results.
- Distinguish observed data, source claims, proposals, assumptions and limitations.
- Verify citations at the original source; never invent authors, titles, metrics or results.
- Do not label preprints as peer reviewed without confirmation.
- Preserve reproducibility: immutable inputs, exact model and harness versions, settings, budgets,
  traces and evidence.
- Removed code is not evidence of defects, cost or rework.
- Research tasks never authorise production deployment, merging or external publication.
- Every lab states its question, protocol and baseline from the start; evidence, results, threats to
  validity and independent review are added as it runs, and a lab without them says it is a protocol
  (research protocol).
