# Binding: evidence and waivers as in-toto attestations

Working draft, normative for implementations that claim it ("AFA in-toto binding 0.4"). Key words as in
the [specification overview](../README.md#conventions).

The core profile treats evidence as facts it is told ([threat model](../THREAT-MODEL.md)). In
production, each evidence item and each waiver SHOULD be a signed attestation, so that who decided,
on what, and when can be verified instead of trusted. This binding uses the
[in-toto Attestation Framework v1](https://github.com/in-toto/attestation/tree/main/spec/v1) and its
recommended [DSSE](https://github.com/secure-systems-lab/dsse) envelope instead of defining a format.

## Statement

Every evidence item and every waiver of a bundle maps to one in-toto Statement v1:

```json
{
  "_type": "https://in-toto.io/Statement/v1",
  "subject": [{"name": "afa:INT-214/r2/subject", "digest": {"sha256": "bb2c316b…"}}],
  "predicateType": "urn:afa:predicate:gate-evidence:0.4",
  "predicate": {"gate": "G3", "intentId": "INT-214", "revision": 2, "evaluator": "review-agent",
                "verdict": "pass", "reference": "https://review.example.org/INT-214/r2",
                "digest": "sha256:01a1e2d4…", "checks": ["H-1", "H-2", "H-3"],
                "suite": "sha256:7cc51a06…", "policy": "policy-2026-12",
                "producedAt": "2026-12-08T11:00:00Z"}
}
```

| Statement field | Value |
|---|---|
| `_type` | `https://in-toto.io/Statement/v1` |
| `subject` | Exactly one resource descriptor: what the gate judged. `digest.sha256` is the hex part of the record's `subject` (the intent digest for G0, the plan digest for G1, the candidate digest for every other gate, as in the [core profile](../CORE.md)). `name` is `afa:<intentId>/r<revision>/<intent\|plan\|subject>` |
| `predicateType` | `urn:afa:predicate:gate-evidence:0.4` for evidence, `urn:afa:predicate:waiver:0.4` for waivers |
| `predicate` | The record without `subject`: every other field, unchanged ([gate evidence](../schema/gate-evidence-predicate-0.4.schema.json), [waiver](../schema/waiver-predicate-0.4.schema.json)) |

Requirements:

- **I01** A Statement MUST have exactly one subject, with a `sha256` digest. Consumers MUST match
  attestations to a bundle by that digest and by the predicate's `gate`, `intentId` and `revision`.
- **I02** The predicate MUST match its schema. Its field names are already lowerCamelCase and its times
  RFC 3339 UTC, as the in-toto predicate guidelines recommend.
- **I03** Converting a Statement back to a bundle record MUST give the record exactly: the predicate
  fields plus `subject` = `sha256:` and the subject digest. A core evaluator then decides on the
  records as usual.
- **I04** The envelope is DSSE with `payloadType` `application/vnd.in-toto+json`. The payload is the
  Statement serialized with RFC 8785, so that every producer of the same Statement signs the same
  bytes. Signatures are over DSSE's pre-authentication encoding (PAE), as DSSE defines.
- **I05** In a production profile, the key that signed an evidence envelope MUST belong to the
  identity of the predicate's `evaluator` (or, for a waiver, `approver`), established by the identity
  provider, not by the attestation. Checking that is outside this offline binding.

- **I06** When an evidence record carries `attestation` ([AEP 0018](../../decisions/0018-lessons-from-the-enforcement-test-and-the-first-flow.md)),
  it stays in the predicate like every other field. It names the format of an attestation over the
  evidence's `digest` (the report), not over this Statement: for `sigstore-provenance`, a SLSA build
  provenance statement whose subject is the report and whose builder identity is `signer`. A verifier
  that can reach the signer's transparency log checks that such an attestation exists; this offline
  binding does not.

The predicate type ids are URNs until AFA has a stable domain; if the predicates are proposed to the
in-toto project as vetted predicates, their type URIs change in a new version of this binding.

## Reference

[reference/intoto.py](../../reference/intoto.py) converts a bundle's evidence and waivers to
Statements and back and builds the unsigned envelope; signing and verifying are left to existing tools
(for example Sigstore). Tests check that every example converts both ways without loss, that each
Statement's subject is what its gate judged, and DSSE's own PAE test vector.

```sh
python3 reference/intoto.py spec/examples/medium-risk-waiver.json
```
