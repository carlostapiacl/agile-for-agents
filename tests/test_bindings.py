"""Tests for the bindings (spec/bindings/): in-toto, OpenTelemetry and the AAIF pieces in adapters/.

Run from the repository root: python3 -m unittest discover -s tests -v
"""
import base64
import copy
import json
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reference"))
sys.path.insert(0, str(ROOT / "adapters"))
import intoto  # noqa: E402
import otel  # noqa: E402
from agents_md import assignment, render  # noqa: E402
from runtime_check import parse_log, run  # noqa: E402
from validate import canonical, judged, load  # noqa: E402

try:
    import jsonschema
    from referencing import Registry, Resource
except ImportError:  # pragma: no cover
    jsonschema = None

EXAMPLES = {p.stem: load(p) for p in sorted((ROOT / "spec" / "examples").glob("*.json"))}
LOG_TEXT = (ROOT / "spec" / "examples" / "runtime-log-medium.jsonl").read_text(encoding="utf-8")


def schemas():
    names = ("bundle-0.4", "gate-evidence-predicate-0.4", "waiver-predicate-0.4")
    loaded = {n: json.loads((ROOT / "spec" / "schema" / f"{n}.schema.json").read_text(encoding="utf-8")) for n in names}
    registry = Registry().with_resources((s["$id"], Resource.from_contents(s)) for s in loaded.values())
    return {n: jsonschema.Draft202012Validator(s, registry=registry) for n, s in loaded.items()}


class InToto(unittest.TestCase):
    def test_round_trip_without_loss(self):
        for name, b in EXAMPLES.items():
            for record, statement in zip(b["evidence"] + b["waivers"], intoto.statements(b)):
                with self.subTest(name, gate=record["gate"]):
                    self.assertEqual(intoto.record_of(statement), record)

    def test_subject_is_what_the_gate_judged(self):
        for name, b in EXAMPLES.items():
            for s in intoto.statements(b):
                gate = s["predicate"]["gate"]
                with self.subTest(name, gate=gate):
                    self.assertEqual(len(s["subject"]), 1)
                    self.assertEqual("sha256:" + s["subject"][0]["digest"]["sha256"], judged(gate, b))
                    kind = {"G0": "intent", "G1": "plan"}.get(gate, "subject")
                    self.assertTrue(s["subject"][0]["name"].endswith("/" + kind))

    def test_statement_header(self):
        s = intoto.statements(EXAMPLES["medium-risk-waiver"])
        self.assertEqual({x["_type"] for x in s}, {"https://in-toto.io/Statement/v1"})
        self.assertEqual({x["predicateType"] for x in s},
                         {"urn:afa:predicate:gate-evidence:0.4", "urn:afa:predicate:waiver:0.4"})

    def test_dsse_pae_vector(self):
        # The test vector published with DSSE's protocol.
        self.assertEqual(intoto.pae("http://example.com/HelloWorld", b"hello world"),
                         b"DSSEv1 29 http://example.com/HelloWorld 11 hello world")

    def test_envelope_payload_is_the_canonical_statement(self):
        s = intoto.statements(EXAMPLES["low-risk"])[0]
        env = intoto.envelope(s)
        self.assertEqual(env["payloadType"], "application/vnd.in-toto+json")
        self.assertEqual(base64.b64decode(env["payload"]), canonical(s))
        self.assertEqual(env["signatures"], [])

    def test_rejects_two_subjects(self):
        s = copy.deepcopy(intoto.statements(EXAMPLES["low-risk"])[0])
        s["subject"].append(copy.deepcopy(s["subject"][0]))
        with self.assertRaises(ValueError):
            intoto.record_of(s)

    def test_rejects_another_predicate(self):
        s = dict(intoto.statements(EXAMPLES["low-risk"])[0], predicateType="https://slsa.dev/provenance/v1")
        with self.assertRaises(ValueError):
            intoto.record_of(s)

    def test_stale_evidence_keeps_its_digest(self):
        # The Statement says what the gate judged; it never swaps in the bundle's current digest.
        b = copy.deepcopy(EXAMPLES["low-risk"])
        b["evidence"][0]["subject"] = "sha256:" + "0" * 64
        s = intoto.statements(b)[0]
        self.assertEqual(s["subject"][0]["digest"]["sha256"], "0" * 64)
        self.assertEqual(intoto.record_of(s), b["evidence"][0])

    def test_rejects_predicate_of_the_other_type(self):
        s = intoto.statements(EXAMPLES["low-risk"])[0]
        with self.assertRaises(ValueError):
            intoto.record_of(dict(s, predicateType="urn:afa:predicate:waiver:0.4"))

    @staticmethod
    def with_optional_evidence():
        # AEP 0012: baseRun on G0, unstable and findings on G3.
        b = copy.deepcopy(EXAMPLES["low-risk"])
        g0, g3 = b["evidence"][0], b["evidence"][-1]
        g0["baseRun"] = {"base": "sha256:" + "1" * 64, "failed": ["H-1"], "passed": ["H-2"]}
        g3["unstable"] = []
        g3["findings"] = ["X-1"]
        return b

    def test_round_trip_keeps_optional_evidence(self):
        b = self.with_optional_evidence()
        for record, statement in zip(b["evidence"], intoto.statements(b)):
            with self.subTest(gate=record["gate"]):
                self.assertEqual(intoto.record_of(statement), record)

    def test_rejects_an_unknown_predicate_field(self):
        s = copy.deepcopy(intoto.statements(EXAMPLES["low-risk"])[0])
        s["predicate"]["note"] = "x"
        with self.assertRaises(ValueError):
            intoto.record_of(s)

    @unittest.skipIf(jsonschema is None, "jsonschema not installed")
    def test_optional_evidence_matches_the_schema(self):
        v = schemas()["gate-evidence-predicate-0.4"]
        for s in intoto.statements(self.with_optional_evidence()):
            with self.subTest(gate=s["predicate"]["gate"]):
                self.assertEqual([e.message for e in v.iter_errors(s["predicate"])], [])

    @unittest.skipIf(jsonschema is None, "jsonschema not installed")
    def test_predicates_match_their_schemas(self):
        v = schemas()
        for name, b in EXAMPLES.items():
            for s in intoto.statements(b):
                which = "gate-evidence-predicate-0.4" if s["predicateType"].endswith("gate-evidence:0.4") else "waiver-predicate-0.4"
                with self.subTest(name, gate=s["predicate"]["gate"]):
                    self.assertEqual([e.message for e in v[which].iter_errors(s["predicate"])], [])


class OpenTelemetry(unittest.TestCase):
    def test_round_trip_without_loss(self):
        records = parse_log(LOG_TEXT)
        self.assertEqual(otel.from_otlp(json.loads(json.dumps(otel.to_otlp(records, "INT-214")))), records)

    def test_rebuilt_log_still_conforms(self):
        rebuilt = otel.from_otlp(otel.to_otlp(parse_log(LOG_TEXT)))
        self.assertEqual(run(copy.deepcopy(EXAMPLES["medium-risk-waiver"]), rebuilt)["decision"], "conform")

    def test_nulls_are_left_out(self):
        doc = otel.to_otlp(parse_log(LOG_TEXT))
        start = doc["resourceLogs"][0]["scopeLogs"][0]["logRecords"][2]
        self.assertEqual(start["eventName"], "afa.decision_log.start")
        self.assertEqual({a["key"] for a in start["attributes"]}, {"afa.seq", "afa.work_unit.id", "afa.attempt"})

    def test_integers_and_strings(self):
        doc = otel.to_otlp(parse_log(LOG_TEXT))
        first = doc["resourceLogs"][0]["scopeLogs"][0]["logRecords"][0]
        values = {a["key"]: a["value"] for a in first["attributes"]}
        self.assertEqual(values["afa.seq"], {"intValue": "1"})
        self.assertIn("stringValue", values["afa.plan.digest"])

    def test_other_attributes_are_ignored(self):
        doc = otel.to_otlp(parse_log(LOG_TEXT))
        for lr in doc["resourceLogs"][0]["scopeLogs"][0]["logRecords"]:
            lr["attributes"].append({"key": "gen_ai.agent.id", "value": {"stringValue": "builder-agent"}})
        self.assertEqual(otel.from_otlp(doc), parse_log(LOG_TEXT))

    def test_order_comes_from_seq(self):
        doc = otel.to_otlp(parse_log(LOG_TEXT))
        doc["resourceLogs"][0]["scopeLogs"][0]["logRecords"].reverse()
        self.assertEqual(otel.from_otlp(doc), parse_log(LOG_TEXT))

    def test_unsupported_version_rejected(self):
        doc = otel.to_otlp(parse_log(LOG_TEXT))
        doc["resourceLogs"][0]["scopeLogs"][0]["scope"]["version"] = "0.5"
        with self.assertRaises(ValueError):
            otel.from_otlp(doc)

    def test_fractional_seconds_rejected(self):
        doc = otel.to_otlp(parse_log(LOG_TEXT))
        doc["resourceLogs"][0]["scopeLogs"][0]["logRecords"][0]["timeUnixNano"] += "1"
        with self.assertRaises(ValueError):
            otel.from_otlp(doc)


SKILL_NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*\Z")


def frontmatter(path):
    text = path.read_text(encoding="utf-8")
    head = text.split("---\n")[1]
    fields, current = {}, None
    for line in head.splitlines():
        if line.startswith("  ") and current:
            k, v = line.strip().split(":", 1)
            fields[current][k.strip()] = v.strip().strip('"')
        else:
            k, v = line.split(":", 1)
            current = k.strip()
            fields[current] = v.strip() or {}
    return fields, text


class AgentSkills(unittest.TestCase):
    SKILLS = sorted((ROOT / "adapters" / "skills").iterdir())

    def test_three_skills(self):
        self.assertEqual([p.name for p in self.SKILLS], ["afa-planner", "afa-producer", "afa-verifier"])

    def test_frontmatter_follows_the_specification(self):
        for d in self.SKILLS:
            fields, text = frontmatter(d / "SKILL.md")
            with self.subTest(d.name):
                self.assertTrue(set(fields) <= {"name", "description", "license", "compatibility", "metadata", "allowed-tools"})
                self.assertEqual(fields["name"], d.name)
                self.assertTrue(SKILL_NAME.match(fields["name"]) and len(fields["name"]) <= 64)
                self.assertTrue(0 < len(fields["description"]) <= 1024)
                self.assertEqual(fields["metadata"]["afa-version"], "0.4")
                self.assertEqual("afa-" + fields["metadata"]["afa-role"], d.name)
                self.assertLess(len(text.splitlines()), 500)


class AgentsMd(unittest.TestCase):
    def test_refuses_visible_text_that_repeats_hidden_information(self):
        b = EXAMPLES["medium-risk-waiver"]
        hidden = b["intent"]["contract"]["hidden"]
        for leak in (hidden["checks"][0], hidden["scope"] + "/H-1", hidden["suite"]):
            with self.subTest(leak=leak):
                changed = copy.deepcopy(b)
                changed["intent"]["constraints"].append(f"Mind {leak} when testing")
                with self.assertRaises(ValueError):
                    render(changed, "W1")

    def test_refuses_a_hidden_id_at_the_end_of_a_sentence(self):
        b = EXAMPLES["medium-risk-waiver"]
        hidden = b["intent"]["contract"]["hidden"]
        for text in (f"Mind {hidden['checks'][0]}.", f"Mind {hidden['checks'][0]}, then ship", f"({hidden['checks'][0]})"):
            with self.subTest(text=text):
                changed = copy.deepcopy(b)
                changed["intent"]["constraints"].append(text)
                with self.assertRaises(ValueError):
                    render(changed, "W1")

    def test_a_longer_id_is_not_the_hidden_one(self):
        b = copy.deepcopy(EXAMPLES["medium-risk-waiver"])
        b["intent"]["constraints"].append(f"Mind {b['intent']['contract']['hidden']['checks'][0]}.2 too")
        render(b, "W1")

    def test_no_hidden_information(self):
        for name, b in EXAMPLES.items():
            hidden = b["intent"]["contract"]["hidden"]
            secrets = list(hidden["checks"]) + [hidden["suite"], hidden["scope"], hidden["suite"].split(":")[1]]
            for w in b["workUnits"]:
                text = render(b, w["id"])
                with self.subTest(name, unit=w["id"]):
                    for s in secrets:
                        self.assertNotIn(s, text)
                    self.assertIn(b["intent"]["outcome"], text)
                    for g in w["grants"]:
                        self.assertIn(g["scope"], text)


class Mcp(unittest.TestCase):
    TOOLS = json.loads((ROOT / "adapters" / "mcp" / "producer-tools.json").read_text(encoding="utf-8"))["tools"]

    def test_tool_names(self):
        self.assertEqual([t["name"] for t in self.TOOLS], ["afa_get_assignment", "afa_escalate", "afa_submit_outputs"])
        for t in self.TOOLS:
            self.assertRegex(t["name"], r"^[A-Za-z0-9_.-]{1,128}$")
            self.assertEqual(t["inputSchema"]["type"], "object")

    def test_no_tool_reaches_what_producers_must_not(self):
        # M01: nothing that reads hidden checks or writes grants, ledger, log, evidence or gate decisions.
        def names(schema):
            if isinstance(schema, dict):
                for k, v in schema.get("properties", {}).items():
                    yield k
                    yield from names(v)
                yield from names(schema.get("items"))
        fields = {n for t in self.TOOLS for s in (t["inputSchema"], t["outputSchema"]) for n in names(s)}
        forbidden = {"hidden", "suite", "holder", "ledger", "costMicrousd", "budget", "limitMicrousd",
                     "evidence", "verdict", "waiver", "waivers", "decision", "evaluator", "approver"}
        self.assertEqual(fields & forbidden, set())

    @unittest.skipIf(jsonschema is None, "jsonschema not installed")
    def test_schemas_are_valid_and_assignment_matches(self):
        for t in self.TOOLS:
            jsonschema.Draft202012Validator.check_schema(t["inputSchema"])
            jsonschema.Draft202012Validator.check_schema(t["outputSchema"])
        out = jsonschema.Draft202012Validator(self.TOOLS[0]["outputSchema"])
        for name, b in EXAMPLES.items():
            for w in b["workUnits"]:
                with self.subTest(name, unit=w["id"]):
                    self.assertEqual([e.message for e in out.iter_errors(assignment(b, w["id"]))], [])


if __name__ == "__main__":
    unittest.main()
