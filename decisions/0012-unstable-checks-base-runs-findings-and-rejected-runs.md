# 0012. Unstable checks, base runs, exploratory findings, and audits of rejected runs

- Status: Accepted (2026-12-12)
- Author: maintainer
- Affects: spec/CORE.md (C01, C09, C10, C17), spec/RUNTIME.md (R00), spec/schema/bundle-0.4.schema.json,
  reference/validate.py, reference/runtime_check.py, tests, conformance vectors, method/04-gates.md,
  method/09-adoption.md, method/glossary.md, spec/THREAT-MODEL.md, adoption/README.md
- Supersedes: (none)

## Context

The field review ran AFA's rules over 895 accepted work items of a
working multi-agent team and listed changes for AFA. Five were small enough to make now:

1. **Unstable checks.** AFA said nothing about a check that passes and fails on the same subject. The
   team sustains a reviewer's veto only when its check fails twice, and marks unstable checks. Without
   a rule, one noisy check decides acceptance either way.
2. **The base run of hidden checks.** AEP 0010 asks a behaviour hidden check to fail on the base, but
   the bundle could not show that run (threat model, point 9). In the team, base runs are stored but
   not tied to the hidden suite (corrected 2026-12-12: the 22 checks first reported as passing on the
   base were regression vetoes, which pass there by design).
3. **Exploratory findings.** In 68 of the 75 items with a check kept from the producer, every such
   check was a reviewer veto written after seeing the change (corrected 2026-12-12: first read as late
   hidden checks). The method already treats those as exploratory (AEP 0010); the bundle
   had no place for them.
4. **Audits of rejected runs.** R00 required an accepted bundle, so a run that G3 rejected could not
   have its decision log checked: reviews of v0.4 left this open, and it is when an audit matters most.
5. **Shadow mode** as the first step of adoption.

## Decision

- **Optional fields.** A record may carry fields marked optional; absent means none. Every bundle
  valid before stays valid, with the same decision.
- **`unstable`** on any evidence: checks that passed and failed on the subject. They MUST be among
  `checks` (C09). A gate MUST NOT pass with one (C10). Method: a failing check is re-run on the same
  subject, and a failure counts only when it reproduces.
- **`baseRun`** on G0 evidence: `{ base, failed, passed }`, the hidden checks run on the base, none in
  both lists (C09). When present it MUST name every hidden check and no other (C17); the checks in
  `passed` are those that guard behaviour the intent must not change. It does not require a failure:
  a refactor's checks all pass on the base. It stays optional in 0.4: requiring it would deny every
  bundle written before. The `base` digest is a claim: the profile has no base of the plan to compare
  it with.
- **`findings`** on G3 evidence: failing exploratory checks. None may be a visible or hidden check
  (C09), and G3 MUST NOT pass with one (C17). A finding never helps acceptance.
- **R00** needs the bundle's structure, not acceptance: C01 to C08 and C15 without the rules that
  judge how the work went (attempt outcomes and limits, spend, the risk floor), and every evidence
  record and waiver well formed. It still requires that G0 passed and that G1 did not fail without a
  waiver. The checker reports the core decision in `core` next to its own, so a log can conform for a
  run that was stopped, overspent or rejected.
- **R04** denies any action on the hidden check scope whatever the grants say, since R00 now audits
  bundles that C17 denied.
- **Shadow mode** in the adoption guide: read existing records, evaluate rule by rule, and keep "not
  recorded" apart from "not met".

## Alternatives considered

- **Making `baseRun` required.** It closes threat model 9 fully, but breaks every bundle and vector
  written for 0.4. Kept for a later version, once adapters produce it.
- **Re-running unstable checks inside the evaluator.** The evaluator is offline and judges records;
  how many re-runs to make is the verifier's procedure. The bundle records the outcome.
- **R00 on C01 alone.** The log is checked against the plan, grants, budget and principals; a bundle
  denied for those (C02 to C08, C15) is no reference for a log.

## Consequences

- 15 new core and 15 new runtime reference tests, and 5 on bindings (296 in all, after the review
  below); vectors exported again (193 core, 68 runtime). A runtime vector names `core` when the core
  denied the bundle. No existing vector changed its expected result; one runtime vector was renamed
  (`test_bundle_must_be_acceptable` is now `test_bundle_structure_must_be_valid`).
- Threat model 9 is narrowed: a bundle can now show the base run; one that leaves it out still cannot.
- An implementation that rejected unknown evidence fields must accept these three; afa-js, frozen,
  does not.
- Open: rejection history per gate, a record of human decisions during the work, and the
  requirement-to-evidence trace (field review, items 4, 6 and 8). Each changes the bundle and needs
  its own AEP.

## Revision after an adversarial review

An outside review of the first version of this AEP, before release, found holes it had opened. All
are fixed here; each fix was undone once to see its test turn red.

- R00 had taken "structure" as "the first core denial is for C01 to C08 or C15". A stopped run (its
  last attempt aborted) was denied by C07 and never audited, and a malformed `baseRun` hid behind an
  earlier C09 denial. The core evaluator now has a structure-only mode, which R00 uses.
- With acceptance no longer required, a log could conform with no G0, a failed G0 or a rejected G1,
  and R04 could allow a read of the hidden scope that a grant reached. R00 and R04 now say so
  themselves.
- `baseRun` required at least one failing check, which denied a refactor whose checks all guard
  behaviour that must not change. It now records the run and requires nothing of its result; AEP
  0010's rule for new behaviour stays a method rule.
- The in-toto binding emitted the new fields and refused them on import; the predicate schema did not
  list them. Both now carry them, with a round-trip test.
- AAIF M01 did not stop an MCP server from serving evidence to a producer; `baseRun`, `unstable` and
  `findings` name hidden checks. It now does. The AGENTS.md renderer let a hidden id through when a
  full stop followed it.
- The C14 enforcement test (AEP 0011) asked the log to record denials its format cannot hold (a
  refused reservation, an action after the attempt ended). Each case now says what the log shows;
  witnesses exclude stores the runtime can append to and must see reads; results have a precedence;
  E3's control runs after the revocation; E5 and E6 have a second attack each (spend over the
  reservation, retry without `resume`).

