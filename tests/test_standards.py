"""Checks that tie the reference checkers to the published artifacts of the standard.

- RFC 8785 canonicalization against conformance/canonical/vectors.json (expected values from RFC 8785
  section 3.2.3 and appendix B, not computed by this code).
- The JSON Schemas in spec/schema/ against every accepted bundle and conforming log in the
  conformance vectors. Needs the `jsonschema` package; skipped without it.
- The committed conformance vectors are what scripts/export_vectors.py produces from these tests.
"""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reference"))
from validate import canonical  # noqa: E402

try:
    import jsonschema
    from referencing import Registry, Resource
except ImportError:  # pragma: no cover
    jsonschema = None


class Canonical(unittest.TestCase):
    def test_rfc8785_vectors(self):
        for v in json.loads((ROOT / "conformance" / "canonical" / "vectors.json").read_text(encoding="utf-8")):
            with self.subTest(v["id"]):
                self.assertEqual(canonical(json.loads(v["input"])).decode("utf-8"), v["canonical"])


@unittest.skipIf(jsonschema is None, "jsonschema not installed")
class Schemas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        schemas = {n: json.loads((ROOT / "spec" / "schema" / f"{n}-0.4.schema.json").read_text(encoding="utf-8"))
                   for n in ("bundle", "log-record")}
        for s in schemas.values():
            jsonschema.Draft202012Validator.check_schema(s)
        registry = Registry().with_resource(schemas["bundle"]["$id"], Resource.from_contents(schemas["bundle"]))
        cls.bundle = jsonschema.Draft202012Validator(schemas["bundle"], registry=registry)
        cls.record = jsonschema.Draft202012Validator(schemas["log-record"], registry=registry)

    def vectors(self, profile, decision):
        base = ROOT / "conformance" / profile
        for v in json.loads((base / "manifest.json").read_text(encoding="utf-8")):
            if v["expect"]["decision"] == decision:
                yield v["id"], [base / f for f in v["inputs"]]

    def test_accepted_bundles_match_the_schema(self):
        for vid, (path,) in self.vectors("core", "accept"):
            with self.subTest(vid):
                errors = [e.message for e in self.bundle.iter_errors(json.loads(path.read_text(encoding="utf-8")))]
                self.assertEqual(errors, [])

    def test_conforming_logs_match_the_schema(self):
        for vid, (_, log) in self.vectors("runtime", "conform"):
            for line in log.read_text(encoding="utf-8").splitlines():
                with self.subTest(vid):
                    self.assertEqual([e.message for e in self.record.iter_errors(json.loads(line))], [])

    def test_schema_rejects_an_unknown_field(self):
        bundle = json.loads((ROOT / "spec" / "examples" / "low-risk.json").read_text(encoding="utf-8"))
        bundle["approved"] = True
        self.assertFalse(self.bundle.is_valid(bundle))

    def test_schema_rejects_a_field_an_event_does_not_use(self):
        line = (ROOT / "spec" / "examples" / "runtime-log-medium.jsonl").read_text(encoding="utf-8").splitlines()[1]
        record = dict(json.loads(line), outcome="succeeded")
        self.assertFalse(self.record.is_valid(record))


class Vectors(unittest.TestCase):
    def test_committed_vectors_are_current(self):
        with tempfile.TemporaryDirectory() as tmp:
            copy = pathlib.Path(tmp) / "repo"
            subprocess.run(["cp", "-R", str(ROOT), str(copy)], check=True)
            subprocess.run([sys.executable, "scripts/export_vectors.py"], cwd=copy, check=True, capture_output=True)
            diff = subprocess.run(["diff", "-rq", str(ROOT / "conformance"), str(copy / "conformance")],
                                  capture_output=True, text=True)
            self.assertEqual(diff.stdout, "", "conformance vectors are stale: run scripts/export_vectors.py")


if __name__ == "__main__":
    unittest.main()
