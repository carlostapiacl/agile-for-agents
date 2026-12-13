# 0008. Which requirement is reported first, and one name per concept

- Status: Accepted (2026-12-12)
- Author: maintainer
- Affects: spec/CORE.md, spec/RUNTIME.md, spec/THREAT-MODEL.md, spec/README.md, spec/bindings/,
  reference/runtime_check.py, reference/otel.py, adapters/mcp/producer-tools.json, method/ (01, 02, 04,
  05, 06, 07, glossary), spec/examples/intent.yaml, visual/, conformance/, research/
- Supersedes: (none)

## Context

Two independent checks of v0.4, both by OpenAI Codex on 2026-12-12:

- A **second implementation** in JavaScript, written from the specification only, passed 170 of 174
  core and 43 of 45 runtime vectors in its first version (L05).
  All six differences were about which requirement to report when two apply: a malformed evidence
  digest (C01 or C09), a malformed draw time (C01 or C18), a sampling object at low risk without
  `drawnAt` (C01 or C18), a verification cost naming an undefined required gate (C07 or C08), a start
  without a reservation (R02 or R03), and a denied attempt ended `failed` by nobody (R02 or R06). The
  text gave the order of sections but not these cases. It also left leap seconds undecided: the
  reference refused them and the second implementation accepted 23:59:60 on the last day of June and
  December.
- A **naming and consistency review** of the whole repository found 47 points (14 high): a repeated
  `start` reported as a missing reservation; R00 promising a G1 approval time that a waiver or standing
  policy does not have; the OpenTelemetry reader ignoring the scope version; an MCP tool that could
  not submit an empty output list; the method saying a budget raise needs G1 only "if large", though
  the limit is part of the intent digest; the glossary and method still excluding only producers where
  the rules exclude every contributor; the player's costs leaving out verification and its dates
  differing from the example bundle; and one concept under several names (validator, evaluator,
  checker; runtime log, decision log; decision, AEP).

## Decision

- CORE states the precedence: the shape of a nested object is C01, the format of a value belongs to
  the section that owns the field (only the top level is C01); whether verification costs name defined
  gates is checked right after C08 and reported as C07; any non-null sampling at low or high risk is
  C18. Times have seconds 00 to 59. The accept fields `spentMicrousd` and `verificationMicrousd` are
  defined, and `reason` is not part of conformance.
- RUNTIME gains an **order of checking**: the per-event sequence of checks the reference already uses.
  A repeated `start` is R02; R00 compares the `open` time with G0, and with G1 only when G1 has
  evidence (threat model, open case 7).
- The OpenTelemetry reader refuses an unsupported scope version. `afa_submit_outputs` accepts an empty
  list for work units without outputs.
- Method and glossary: contributor rules everywhere (G0, G2, G3, rosters, waivers, holder); budget
  raise is a new intent revision; evidence fields by their wire names; new entries (attempt limit,
  gate evaluator, work unit evaluator, hidden-suite holder, release log, reviewer, scope, strategic
  objective). Names: *core evaluator*, *decision log checker*, *decision log*, *execution bundle*,
  *work unit*, *AEP*. Visual pages: costs include verification, dates match the example, technical
  headings in English, the trace marked as simplified.
- The second implementation is kept, as its final version, in `research/labs/L05-conformance/afa-js/` (note on its two versions).

## Consequences

- Two new vectors (leap second, repeated start). The second implementation, frozen before this AEP,
  fails the leap-second vector and passes every other one.
- Implementations that reported other requirement ids in the six overlapping cases must follow the
  text and the vectors.
