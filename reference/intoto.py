"""AFA evidence and waivers as in-toto attestations (spec/bindings/IN-TOTO.md).

Converts a bundle's gate evidence and waivers to in-toto Statements v1 and back, and wraps a
Statement in an unsigned DSSE envelope. Signing and verifying are left to existing tools (for example
Sigstore); this module only fixes the mapping, so that any signer produces the same payload.

    python3 reference/intoto.py BUNDLE.json      # prints one Statement per evidence item and waiver

Standard library only.
"""
import base64
import json
import sys

from validate import canonical, load

STATEMENT_TYPE = "https://in-toto.io/Statement/v1"
EVIDENCE_PREDICATE = "urn:afa:predicate:gate-evidence:0.4"
WAIVER_PREDICATE = "urn:afa:predicate:waiver:0.4"
PAYLOAD_TYPE = "application/vnd.in-toto+json"
# Predicate fields by type, as in spec/schema/*-predicate-0.4.schema.json (the record without subject).
FIELDS = {
    EVIDENCE_PREDICATE: {"gate", "intentId", "revision", "evaluator", "verdict", "reference", "digest",
                         "checks", "suite", "policy", "producedAt"},
    WAIVER_PREDICATE: {"gate", "intentId", "revision", "approver", "reason", "expires"},
}
# Fields a predicate MAY carry, as the bundle's optional evidence fields (AEP 0012).
OPTIONAL = {EVIDENCE_PREDICATE: {"unstable", "baseRun", "findings"}, WAIVER_PREDICATE: set()}


def _subject(record):
    """What the gate judged, as the record states it: intent revision (G0), plan (G1) or candidate.

    The digest is the record's own `subject`, never recomputed: an attestation says what was judged,
    and a core evaluator decides whether that is still current (C09)."""
    kind = {"G0": "intent", "G1": "plan"}.get(record["gate"], "subject")
    algorithm, _, value = record["subject"].partition(":")
    if algorithm != "sha256" or not value:
        raise ValueError("the record's subject is not a sha256 digest")
    return [{"name": f"afa:{record['intentId']}/r{record['revision']}/{kind}",
             "digest": {"sha256": value}}]


def evidence_statement(bundle, evidence):
    predicate = {k: v for k, v in evidence.items() if k != "subject"}
    return {"_type": STATEMENT_TYPE, "subject": _subject(evidence),
            "predicateType": EVIDENCE_PREDICATE, "predicate": predicate}


def waiver_statement(bundle, waiver):
    predicate = {k: v for k, v in waiver.items() if k != "subject"}
    return {"_type": STATEMENT_TYPE, "subject": _subject(waiver),
            "predicateType": WAIVER_PREDICATE, "predicate": predicate}


def statements(bundle):
    return [evidence_statement(bundle, e) for e in bundle["evidence"]] + \
           [waiver_statement(bundle, w) for w in bundle["waivers"]]


def record_of(statement):
    """Back from a Statement to the bundle record it carries (evidence or waiver)."""
    if statement.get("_type") != STATEMENT_TYPE:
        raise ValueError("not an in-toto Statement v1")
    if statement.get("predicateType") not in (EVIDENCE_PREDICATE, WAIVER_PREDICATE):
        raise ValueError("not an AFA predicate")
    subjects = statement.get("subject")
    if not isinstance(subjects, list) or len(subjects) != 1 or "sha256" not in subjects[0].get("digest", {}):
        raise ValueError("an AFA attestation has exactly one subject with a sha256 digest")
    predicate = statement.get("predicate")
    kind = statement["predicateType"]
    if not isinstance(predicate, dict) or not FIELDS[kind] <= set(predicate) <= FIELDS[kind] | OPTIONAL[kind]:
        raise ValueError("the predicate's fields do not match its predicateType")
    record = dict(statement["predicate"], subject="sha256:" + subjects[0]["digest"]["sha256"])
    return record


def pae(payload_type, body):
    """DSSE v1 pre-authentication encoding: the bytes a signer signs."""
    t = payload_type.encode("utf-8")
    return b"DSSEv1 %d %s %d %s" % (len(t), t, len(body), body)


def envelope(statement):
    """Unsigned DSSE envelope; the payload is the RFC 8785 form of the Statement."""
    return {"payloadType": PAYLOAD_TYPE,
            "payload": base64.b64encode(canonical(statement)).decode("ascii"),
            "signatures": []}


def main(argv):
    if len(argv) != 2:
        print("usage: intoto.py BUNDLE.json", file=sys.stderr)
        return 2
    for s in statements(load(argv[1])):
        print(json.dumps(s, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
