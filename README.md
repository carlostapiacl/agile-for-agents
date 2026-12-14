# Agile for Agents (AFA)

**Human-directed. Agent-executed. Policy-governed. Evidence-verified.**

An acceptance profile for software built mostly by agents: a method, and a specification a machine
can check, for deciding **when work done by agents may be accepted**. People own intent, risk and
release; agents execute within delegated authority; gates decide on evidence bound to the exact
artifact; every attempt is counted.

AFA is meant to sit on top of the tools teams already use (spec-driven workflows such as Spec Kit,
OpenSpec or AI-DLC, agent runtimes and gateways, attestation formats), not to replace them. Most of
its mechanisms have prior art; see [what is specific to AFA](#what-is-specific-to-afa).

Status: v0.4 working draft. The method is written; the specification has JSON Schemas, language-neutral
conformance vectors and offline reference checkers for acceptance and for the runtime decision log.
The rules were evaluated read-only over 895 work items an agent team had already accepted
(field review); no controlled trial has been run, and no claim of
effectiveness is made. The research behind it (literature review, lab protocols, the field review
and the agents' adoption reviews) is kept in a separate repository.

## Start here

| If you want to | Read |
|---|---|
| Understand the idea in two minutes | [Manifesto](MANIFESTO.md) · [en español](MANIFESTO.es.md) |
| See it as one picture | [Interactive process map](https://carlostapiacl.github.io/agile-for-agents/) ([en español](https://carlostapiacl.github.io/agile-for-agents/es/)); source in [docs/](docs/index.html) |
| Watch it run, step by step | [Step-by-step player](https://carlostapiacl.github.io/agile-for-agents/play.html): one objective from first line to production incident and back |
| Use the method with a team | [The method](method/README.md), then [adoption](method/09-adoption.md) |
| Write your first intent | [Intent template](spec/examples/intent.yaml) |
| Build tooling for it | [Specification overview](spec/README.md): core, runtime, schemas, conformance classes; then the [conformance vectors](conformance/README.md) |
| Run it with MCP, A2A, AGENTS.md, Agent Skills, in-toto or OpenTelemetry | [Bindings](spec/README.md#status) and [adapters/](adapters/) |
| See whether it fits a coding agent | Adoption reviews by three agents |
| Check the evidence behind it | [What has been measured](https://carlostapiacl.github.io/agile-for-agents/#evidencia) |
| Know why it looks like this, or propose a change | [Enhancement proposals](decisions/README.md), [governance](GOVERNANCE.md), [contributing](CONTRIBUTING.md) |

## The method at a glance

```
Proposed --G0 Ready--> Ready --G1 Planned--> Authorized --> Executing --G2 Verified--> Verified
   --G3 Accepted--> Accepted --G4 Released--> Released --outcome review--> Closed
                         (guardrails enforce authority, scope and budget at every action)

production signal --release digest--> candidate intents --triage--> attributed capabilities
   may add a regression check every later intent must pass, and raise the capability's risk floor
```

Each gate answers one question: G0, is the intent complete and testable; G1, are the plan, the
authority and the budget approved; G2, do the deterministic checks pass on the exact subject; G3, is
it accepted independently, hidden checks included; G4, does it ship, and how. Who decides each one
at each risk tier is in [risk](method/05-risk.md); the transitions are in
[lifecycle](method/03-lifecycle.md).

## Repository

```
MANIFESTO.md, MANIFESTO.es.md   values and principles
method/                         the developed method, ten chapters and a glossary
spec/                           normative specification: overview, core and runtime profiles, JSON Schemas,
                                bindings (in-toto, OpenTelemetry, AAIF), threat model, adapter profile, examples
conformance/                    language-neutral vectors (inputs and expected decisions) and their runner
adapters/                       Agent Skills, AGENTS.md renderer and MCP tool definitions for the AAIF stack
reference/                      offline reference checkers for the core and runtime profiles (standard library only)
tests/                          reference tests: each negative core or runtime case asserts the exact requirement
                                that denies it (the conformance vectors are exported from them); binding tests
                                check round trips and formats
decisions/                      enhancement proposals (AEPs): every normative change and why
visual/                         templates of the website (process map and step-by-step player) and its English dictionary
docs/                           the website, in English and Spanish, built by scripts/build_visual.py and served by GitHub Pages
scripts/                        check.sh (local verification), export_vectors.py, build_visual.py
LICENSE, LICENSE-SPEC           Apache-2.0 for code, schemas and vectors; CC-BY-4.0 for text
```

## Verify

Everything runs locally; there is no hosted CI. The checkers use only the Python standard library;
the schema tests need the `jsonschema` package and are skipped without it.

```sh
scripts/check.sh                                   # tests, vectors, examples, links
python3 conformance/run.py core -- python3 reference/validate.py   # any implementation, any language
python3 reference/validate.py spec/examples/high-risk.json
python3 reference/runtime_check.py spec/examples/medium-risk-waiver.json spec/examples/runtime-log-medium.jsonl
```

## What is specific to AFA

Evidence bound to digests, risk-tiered gates, attempt ledgers and incident-to-control loops already
exist elsewhere: Agile-V, AWS AI-DLC, Agentic OS and BMAD's test architecture among methods; Chainloop
and signed action-record formats for evidence (related work, checked
2026-12-12). What AFA adds, as candidates to be tested rather than claims:

1. **Acceptance checks hidden from the producer.** The suite is committed by digest at G0, held by a
   principal that did not plan or produce, out of reach of every grant, and named check by check in
   the G3 evidence (C17).
2. **Production failures become mandatory checks for the capability.** An incident adds a regression
   check that every later intent on the same capability must pass at G3, and raises the capability's
   risk floor until a date (C15, C16).
3. **The cost of every attempt as an acceptance condition.** Every attempt, failed or not, plus
   verification must stay within the intent's money limit, and the decision log must agree with the ledger (C07, R07).
4. **Who decides each acceptance gate (G0–G3) at each risk tier, as conformance vectors.** The role matrix and its
   separation rules are checked by a reference evaluator that reports the first rule that fails (C11, C18).

None of this has been shown to work better than the alternatives. Lab
L03 is the planned test.

## Scope

AFA does not replace product management, domain-driven design, specification-driven development,
DevSecOps or any tool. It describes how they compose, and what must be enforced, when agents do the
execution. Where a format already exists or is being standardised (in-toto attestations, OpenTelemetry
GenAI conventions), AFA binds to it instead of defining its own; mapping the decision log to a signed
agent action record format is planned, once one is settled. It names roles, not products: any coding agent, orchestrator, policy engine or sandbox can
fill them through an adapter.

## Licence

Code, schemas, conformance vectors and examples are under [Apache-2.0](LICENSE); the manifesto, the
method, the specification text and the rest of the prose under [CC-BY-4.0](LICENSE-SPEC). See
[governance](GOVERNANCE.md#licences).
