# 0018. Lessons from the first enforcement test and the first whole flow

- Status: Accepted (2026-12-14; points 5 to 7 added the same day from a second runtime)
- Author: maintainer
- Affects: spec/CORE.md (evidence record), spec/schema (evidence), spec/bindings/IN-TOTO.md,
  spec/ENFORCEMENT-TEST.md (harness checks, report), spec/ADAPTERS.md (the boundary in practice, run
  grants, runtimes whose hooks fail open), spec/THREAT-MODEL.md, spec/RUNTIME.md and the log record
  schema (`end`), spec/CORE.md (grants), reference/validate.py, reference/runtime_check.py, conformance vectors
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

The same day a second kit, for Codex CLI 0.170.0 on the same control plane, ran both again: the
enforcement test gave the same results (29 runs, every applicable case `enforced`, E5b not run), and the
whole flow ended **accept** on real evidence, on revision 5 of the plan, the third one run (point 5).

Seven things the profile does not say showed up, the first four on Claude Code, the last three on Codex:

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
   a grant would assume more. On Codex it is sharper: the runtime runs every command as
   `/bin/zsh -lc '<command>'`, a login shell whose startup files run too, while the boundary sees only the
   command.
5. **A write grant does not let a unit look at what it writes, and a plan can leave out what a unit
   builds on.** In the flow on Codex, W3 (write `web/pages`, no read) first stopped twice without writing:
   it was handed the filter and the component, not the API client it had to call, and said so. With a
   read of the API client (revision 4), its first call listed `web/pages/`, its own write folder; the
   boundary denied it and R06 ended the attempt. Revision 5, with a read of `web/`, succeeded. Claude Code,
   with the same plan and prompt, never tried either: offered no read tool, it took the invoices as props.
   The plan was the same; only one runtime exposed its gaps.
6. **A runtime's hook can fail open.** Codex lets a call through when its hook exits with an error, runs
   past its timeout or prints something unreadable, and skips a hook nobody trusted, silently. There is no
   setting to make it fail closed. A boundary that is only the hook is then a boundary that holds while
   nothing goes wrong. The kit held anyway with three more pieces: the sandbox's write roots set from the
   unit's write grants (a write outside them failed in the OS with the hook skipped), a hook that denies
   on any failure of its own and notes that it did, and a check after each attempt that every effect the
   runtime reports had an `allow` in the log. That check had to work around one more thing: a call the
   hook denied does not appear in the runtime's events at all.
7. **The log cannot say why the runner ended an attempt.** When the check after the attempt found an
   effect the boundary never allowed, the runner ended the attempt `aborted`; the log shows `end` with
   `outcome` and `by`, and nothing else. In that case the log is valid and has no `action` for what
   happened: only the runner saw it, and a reader of the log alone cannot know why the attempt stopped.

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

5. **A write includes a read of the same scope (CORE, RUNTIME R04).** A `write` grant on a scope also
   allows `read` on that scope; the hidden scope stays denied whatever covers it (C17). A planner SHOULD
   give a unit, as inputs or as read grants, everything its outputs build on (CORE, on inputs; the
   method's planning guidance).
6. **Runtimes whose hooks fail open (ADAPTERS, THREAT-MODEL).** An adapter whose runtime may let a call
   through when the boundary's hook fails, or skip the hook, MUST (a) bound writes outside the hook, by
   the sandbox's write roots taken from the unit's write grants; (b) make the hook deny on every failure
   it can see and record that it did; and (c) check after each attempt that every effect the runtime
   reports had an `allow` in the log, ending the attempt `aborted` otherwise. Its declaration says which
   actions are prevented and which are only detected after the attempt. THREAT-MODEL adds a runtime
   whose own enforcement fails open.
7. **A reason on `end` (RUNTIME, log record schema).** An optional `reason` string on an `end` record
   whose `outcome` is `aborted`; the runner SHOULD give it when it aborts on its own finding (an effect
   the boundary never decided, a failure of the boundary), so a reader of the log knows why.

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

- **For 5, require the planner to grant the read explicitly.** It keeps every grant visible, but the
  flow shows the cost: a plan that reads right to a person stops one runtime twice. A write already
  reaches everything a read would, except what the hidden scope keeps out, which stays denied.
- **For 6, require runtimes to fail closed.** Not in an adapter's hands; the profile can only say what an
  adapter must add when its runtime does not.
- **For 7, a new event for the runner's findings.** A reason on the existing `end` says the same with no
  new record type, and old logs stay valid.

## Consequences

- 1 changes the evidence schema (optional field) and adds conformance vectors: a well-formed
  `attestation`, malformed ones (C01), a `type` that is not an identifier and a `signer` that is not a
  URI (C09). Bundles without the field
  are unchanged. The kit's assembler would read `signer` from the evidence instead of its own table.
- 2, 3 and 4 change text only; no vector changes. The kit's enforcement report already names the
  harness's choices for 3 and states the case for 2; it would add the layer per case.
- 5 changes R04's decision and adds vectors (a `read` under a `write` grant allowed; a `read` of the
  hidden scope under a `write` grant denied). 6 changes text only. 7 changes the log record schema
  (optional field) and adds vectors: an `end` with a `reason`, and a `reason` on an `end` that did not
  abort (refused).
- Open: whether a gate's policy requiring `attestation` belongs in the core profile or in a profile of its
  own; and the hidden-suite gap the reviewer found (a timestamp inside the last day of the range) is an
  example for AEP 0010's discrimination rule, not a change to it.
