# Conformance vectors

Language-neutral test cases for the [specification](../spec/README.md). A core or runtime vector is one
or two input files and the decision any conforming implementation MUST return for them; a
canonicalization vector is JSON text and its exact canonical form; a binding vector is an example and
the in-toto Statements or OpenTelemetry log records a conforming binding produces from it. An implementation in any
language passes or fails the same vectors; the reference checkers in [reference/](../reference/) are
one implementation among others and pass all of them.

| Folder | Class | Inputs | Expected |
|---|---|---|---|
| [core/](core/manifest.json) | Core evaluator | an execution bundle (`*.bundle.json`) | `accept`, or `deny` with the requirement id (C01–C12, C15–C18; C13 and C14 are not offline rules) |
| [runtime/](runtime/manifest.json) | Decision log checker | a bundle and a decision log (`*.log.jsonl`) | `conform`, or `violation` with the requirement id (R00–R07) |
| [canonical/](canonical/vectors.json) | Every implementation | JSON text | its RFC 8785 canonical form |
| [bindings/](bindings/manifest.json) | Binding | an example bundle or log, and any `parameters` the case gives (the OpenTelemetry case sets the resource's `afa.intent.id`) | the in-toto Statements, or the OTLP/JSON log records, a conforming binding produces ([in-toto](../spec/bindings/IN-TOTO.md), [OpenTelemetry](../spec/bindings/OPENTELEMETRY.md)) |

A vector's id names the reference test it comes from (`C17HiddenChecks.test_g3_ran_another_suite`), so
the reason for a case is readable in [tests/](../tests/). Most cases change one thing in a valid bundle
and expect the requirement that change breaks.

## Running them

The runner calls your implementation once per vector, with the input files as arguments, and expects
one JSON object on standard output with `decision` and, unless it accepts or conforms, `requirement`:

```sh
python3 conformance/run.py core    -- <your command>      # called as: <your command> BUNDLE.json
python3 conformance/run.py runtime -- <your command>      # called as: <your command> BUNDLE.json LOG.jsonl

python3 conformance/run.py core    -- python3 reference/validate.py
python3 conformance/run.py runtime -- python3 reference/runtime_check.py
```

The canonicalization and binding vectors have no command-line contract: check them in your own unit
tests (for the OpenTelemetry binding, compare the log records, since JSON key order is not significant). Each
gives the input text and the exact canonical output; the key-order and number cases are those of
RFC 8785 (section 3.2.3 and appendix B).

## Where they come from

The core and runtime vectors are generated from the reference tests by
[scripts/export_vectors.py](../scripts/export_vectors.py), and a test fails if the committed vectors
differ from a fresh export. To add or change a case, change the tests and export again; do not edit a
vector by hand. Cases that test the JSON parser (duplicate keys, `NaN`, deep nesting, a line that is
not JSON) are written as raw text by the exporter.

## Licence

The vectors, the runner and the schemas are under [Apache-2.0](../LICENSE), so implementations may copy
them into their own test suites.
