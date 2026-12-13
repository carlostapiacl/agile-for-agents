# 0002. Generic method, manifesto first, local verification

- Status: accepted (2026-12-11)
- Affects: whole repository

## Context

v0.1 was a research proposal: a compressed methodology note, a candidate spec and a set of lab
protocols. Three things made it hard to use:

1. It named specific products as candidate components, including unpublished ones. That tied a
   vendor-neutral method to particular tools, and exposed names that are not public.
2. Its example intent described a domain-specific service with named frameworks, which read as a
   template for one organisation.
3. Its checks and paper acquisition ran in hosted CI on every push, for a repository that only one
   person edits.

## Decision

- The repository leads with a **manifesto** (English and Spanish), followed by a **developed method**
  in numbered chapters. Research is kept, but as the evidence programme behind the method, not its
  front page.
- The method and spec are **generic**: they name roles (coding agent runtime, authorisation layer,
  sandbox, verifier…), not products. Public standards and comparators are cited where relevant.
  Examples are fictional and domain-neutral.
- **Verification is local**: `scripts/check.sh` runs the tests, validates the examples and verifies
  any papers present against their recorded hashes. Hosted workflows were removed. Papers are
  downloaded locally with `scripts/fetch_papers.py`; they stay out of Git until each licence is
  reviewed.

## Consequences

- Anyone can adopt or criticise the method without knowing the tools it was first explored with.
- Mapping the method onto specific tools is done in each tool's own repository, through the adapter
  profile.
- Nothing verifies the repository automatically; `scripts/check.sh` must be run before each commit.
