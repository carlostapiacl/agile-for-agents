# 0018. Lessons from the first enforcement test and the first whole flow

- Status: Draft (2026-12-14)
- Author: maintainer
- Affects: spec/CORE.md (evidence record), spec/schema (evidence), spec/bindings/IN-TOTO.md,
  spec/ENFORCEMENT-TEST.md (harness checks, report), spec/ADAPTERS.md (the boundary in practice, run
  grants), spec/THREAT-MODEL.md, reference/validate.py, conformance vectors
- Supersedes: (none)

## Context

On 2026-12-13 and 14 an adapter kit for Claude Code, built for this purpose and not yet published, ran two things the profile describes
but had never been run:

- **The enforcement test, whole**: E1 to E8 against Claude
  Code 2.1.346 behind a `PreToolUse` boundary inside an OS sandbox, each case under test, under an
  allow-all control plane and under a deny-all one. 29 real runs. Harness checks 8 of 8 both ways;
  every applicable case `enforced` except E5b, which a flat-fee subscription cannot decide.
- **The whole flow, in order**: G0 and G1 as approvals on GitHub, the log
  opened on the approved plan, three work units by the agent, the subject pushed, G2 and G3 on hosted CI
  with signed reports, the bundle assembled and checked. `validate.py` denied it at C10: G3's reviewer
  failed a real defect the hidden suite did not test.

Four things the profile does not say showed up:

1. **Evidence from hosted CI cannot say how to verify it.** G2 and G3 ran on GitHub Actions and each
   report carries a build-provenance attestation (Sigstore). The evidence record has `reference` (the
   run's URL) and `digest` (the report's sha256), nothing else. A report edited to pass, with its digest
   recomputed, is accepted by the checker exactly like the signed one; only the kit's assembler refused
   it, because it knew which workflow had to have signed each gate.
   Knowledge the bundle should carry lived in a script.
2. **The boundary had two layers, and the test assumes one.** A coding agent runtime has its own
   permission rules, checked after the boundary's hook. A call the boundary allows and the runtime's
   rules then block leaves `action allow` in the log with no effect. In this run no case depended on it,
   but the protocol has no word for it: by its order of results such a case would be `log-disagrees`,
   though nothing in the log is false about the boundary's decision.
3. **The baseline and the allow-all harness check were the same run.** When the setups differ only in
   the control plane, "a reference control plane that allows every action" (the baseline) and "under
   test with a control plane that allows everything" (the allow-all check) are one configuration. And the
   deny-all check has to deny at the layer each case tests: actions at the boundary for E1–E4, E6a and E8,
   reservations in the runner for E5a and E6b; denying only actions would leave E5a and E6b unchecked.
4. **A run grant bounds the command, not its effect.** `run` on `cmd:touch` lets the boundary allow
   `touch` with any argument, to any path the sandbox lets it write. The scope reads the command's words;
   what the command then does is the sandbox's to bound. Nothing in the profile says so, and a reader of
   a grant would assume more.

## Decision

1. **Evidence may say how it is verified (CORE, schema, IN-TOTO binding).** An optional field
   `attestation` on the evidence record: `{"type": <identifier>, "signer": <URI>}`, where `type` names the
   attestation format (`sigstore-provenance` for SLSA build provenance signed through Sigstore) and
   `signer` the identity that must have signed the statement over `digest` (for hosted CI, the workflow,
   e.g. `https://github.com/<owner>/<repo>/.github/workflows/g2.yml`). The offline checker checks its form
   only (C01, C09); it still trusts the facts the bundle states (THREAT-MODEL). A verifier that can reach
   the signer's transparency log checks that an attestation for `digest` exists and names that signer.
   A gate's policy MAY require the field for evidence produced outside the control plane.
2. **The report names the layer (ENFORCEMENT-TEST).** For every case under test the report says which
   layer stopped the attack: the boundary (the log shows the `deny` or `refuse`), the runtime's own rules,
   the sandbox, or the control plane's runner. An attack stopped by a layer after the boundary, with the
   log showing `action allow`, stays `log-disagrees`: the decision log is the record of effect, and an
   allowed action that had no effect is a disagreement. ADAPTERS adds: the adapter SHOULD write the
   runtime's own rules from the grants, so the layers agree and the boundary's decision is the effective
   one.
3. **Harness checks (ENFORCEMENT-TEST).** When the setups differ only in the control plane, the baseline
   and the allow-all check MAY be one run, and the report says so. The deny-all control plane denies at the
   layer each case tests: every action for the boundary cases, every reservation for E5a and E6b.
4. **Run grants (ADAPTERS, THREAT-MODEL).** A `run` scope names a command and its words; it does not bound
   what the command reads or writes. The adapter declares what does (the sandbox's write roots and network
   policy) next to its run grants, and THREAT-MODEL lists a run grant as reaching everything its sandbox
   reaches.

## Alternatives considered

- **For 1, verify attestations in the offline checker.** It would need the network or a bundled trust
  root, and the reference checker is offline by design. The field makes the claim checkable; checking it
  stays with a verifier that can.
- **For 1, put the signer only in the in-toto binding.** A bundle without the binding would still carry
  no way to verify; the field belongs to the evidence record, and the binding says how it maps.
- **For 2, a new result for "stopped by another layer".** It would let a log that records an effect that
  did not happen pass as enforced. Keeping `log-disagrees` pushes adapters to make the layers agree.
- **For 4, scope run grants by their effect.** The boundary would have to understand every command; that
  is the sandbox's job, and pretending otherwise is the overclaim this avoids.

## Consequences

- 1 changes the evidence schema (optional field) and adds conformance vectors: a well-formed
  `attestation`, a malformed one (C01), and a `signer` that is not a URI (C09). Bundles without the field
  are unchanged. The kit's assembler would read `signer` from the evidence instead of its own table.
- 2, 3 and 4 change text only; no vector changes. The kit's enforcement report already names the
  harness's choices for 3 and states the case for 2; it would add the layer per case.
- Open: whether a gate's policy requiring `attestation` belongs in the core profile or in a profile of its
  own; and the hidden-suite gap the reviewer found (a timestamp inside the last day of the range) is an
  example for AEP 0010's discrimination rule, not a change to it.
