"""Export the reference tests as language-neutral conformance vectors.

Runs every test in tests/test_validate.py and tests/test_runtime.py with the checker calls recorded:
each bundle (and log) a test submits becomes an input file under conformance/, and the decision the
test asserted becomes the expected result in conformance/<profile>/manifest.json. A few cases that
exercise the JSON parser itself (duplicate keys, NaN, deep nesting) are written as raw text; a log a
test gives as text is kept as that text. Run from the repository root:

    python3 scripts/export_vectors.py

The vectors are generated, so edit the tests, not the vectors. scripts/check.sh fails if the
committed vectors differ from a fresh export.
"""
import copy
import json
import pathlib
import shutil
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reference"))
sys.path.insert(0, str(ROOT / "tests"))
OUT = ROOT / "conformance"

import test_runtime  # noqa: E402
import test_validate  # noqa: E402

RAW_CORE = {
    "C01Format.test_duplicate_json_key": ('{"afa":"0.4","afa":"9"}', "deny", "C01"),
    "C01Format.test_nan_is_not_json": ('{"limitMicrousd": NaN}', "deny", "C01"),
    "C01Format.test_deep_nesting": ("[" * 1200 + "0" + "]" * 1200, "deny", "C01"),
}
RAW_RUNTIME = {}


def dump(value):
    return json.dumps(value, indent=1, ensure_ascii=True) + "\n"


def tests_of(module):
    suite = unittest.defaultTestLoader.loadTestsFromModule(module)
    stack = [suite]
    while stack:
        item = stack.pop(0)
        if isinstance(item, unittest.TestSuite):
            stack[:0] = list(item)
        else:
            yield item


def record(module, name, checker):
    calls = []
    original = getattr(module, name)

    def recorder(*args):
        result = original(*args)
        calls.append((copy.deepcopy(args), result))
        return result
    setattr(module, name, recorder)
    return calls, lambda: setattr(module, name, original)


def export(module, name, profile, raw):
    target = OUT / profile
    if target.exists():
        shutil.rmtree(target)
    (target / "inputs").mkdir(parents=True)
    manifest = []
    calls, restore = record(module, name, None)
    try:
        for test in tests_of(module):
            vid = f"{type(test).__name__}.{test._testMethodName}"
            if vid in raw:
                continue
            del calls[:]
            outcome = unittest.TestResult()
            test.run(outcome)
            if outcome.failures or outcome.errors:
                raise SystemExit(f"{vid} does not pass; fix the tests before exporting vectors")
            for n, (args, result) in enumerate(calls, 1):
                key = vid if len(calls) == 1 else f"{vid}.{n}"
                files = []
                for part, value in zip(("bundle", "log"), args):
                    path = f"inputs/{key}.{part}.{'jsonl' if part == 'log' else 'json'}"
                    if part == "bundle":
                        text = dump(value)
                    elif isinstance(value, str):  # a log given as text, kept byte for byte
                        text = value
                    else:
                        text = "".join(json.dumps(r, ensure_ascii=True) + "\n" for r in value)
                    (target / path).write_text(text, encoding="utf-8")
                    files.append(path)
                expect = {"decision": result["decision"]}
                if "requirement" in result:
                    expect["requirement"] = result["requirement"]
                # runtime: the core decision reported next to the log's (AEP 0012), named in the vector only when
                # the core denied the bundle, which is when it tells the audit of a rejected run apart
                if result.get("core", {}).get("decision", "accept") != "accept":
                    expect["core"] = {k: result["core"][k] for k in ("decision", "requirement") if k in result["core"]}
                manifest.append({"id": key, "inputs": files, "expect": expect})
    finally:
        restore()
    for vid, (text, decision, requirement) in raw.items():
        path = f"inputs/{vid}.{'log.jsonl' if profile == 'runtime' else 'bundle.json'}"
        (target / path).write_text(text, encoding="utf-8")
        files = [path] if profile == "core" else ["inputs/Example.test_example_conforms.bundle.json", path]
        manifest.append({"id": vid, "inputs": files, "expect": {"decision": decision, "requirement": requirement}})
    manifest.sort(key=lambda v: v["id"])
    (target / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    return len(manifest)


def export_bindings():
    """Expected outputs of the bindings for the examples: in-toto Statements and OTLP log records."""
    import intoto
    import otel
    from runtime_check import parse_log
    from validate import load
    target = OUT / "bindings"
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    manifest = []
    for path in sorted((ROOT / "spec" / "examples").glob("*.json")):
        out = f"{path.stem}.intoto.json"
        (target / out).write_text(json.dumps(intoto.statements(load(path)), indent=1, ensure_ascii=True) + "\n",
                                  encoding="utf-8")
        manifest.append({"id": f"intoto.{path.stem}", "binding": "in-toto", "input": f"spec/examples/{path.name}",
                         "expected": out})
    log = ROOT / "spec" / "examples" / "runtime-log-medium.jsonl"
    doc = otel.to_otlp(parse_log(log.read_text(encoding="utf-8")), "INT-214")
    (target / "runtime-log-medium.otlp.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    manifest.append({"id": "otel.runtime-log-medium", "binding": "opentelemetry",
                     "input": "spec/examples/runtime-log-medium.jsonl", "parameters": {"intentId": "INT-214"},
                     "expected": "runtime-log-medium.otlp.json"})
    (target / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    return len(manifest)


def main():
    core = export(test_validate, "validate", "core", RAW_CORE)
    runtime = export(test_runtime, "run", "runtime", RAW_RUNTIME)
    bindings = export_bindings()
    print(f"conformance/core: {core} vectors; conformance/runtime: {runtime} vectors; conformance/bindings: {bindings}")


if __name__ == "__main__":
    main()
