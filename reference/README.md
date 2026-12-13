# Reference checkers

`validate.py`, the reference core evaluator, implements the offline acceptance profile of
[spec/CORE.md](../spec/CORE.md), requirements C01–C12 and C15–C18. `runtime_check.py`, the reference
decision log checker, checks a control plane's decision log against
the bundle it ran, requirements R00–R07 of [spec/RUNTIME.md](../spec/RUNTIME.md). Python 3 standard
library only. `intoto.py` implements the [in-toto binding](../spec/bindings/IN-TOTO.md) and `otel.py`
the [OpenTelemetry binding](../spec/bindings/OPENTELEMETRY.md); the AAIF pieces are in
[adapters/](../adapters/README.md).

They are one implementation of the [specification](../spec/README.md), not its definition: both pass
every [conformance vector](../conformance/README.md), and where they and the vectors disagree, the
vectors and the text decide. Digests use RFC 8785 canonical JSON (`canonical()` in `validate.py`).

```sh
python3 reference/validate.py spec/examples/low-risk.json
# {"decision": "accept", "profile": "afa-core-0.4-offline", ..., "waived": [], "capability": "CAP-12", ...}

python3 reference/runtime_check.py spec/examples/medium-risk-waiver.json spec/examples/runtime-log-medium.jsonl
# {"decision": "conform", "profile": "afa-runtime-0.4-offline", "intent": "INT-214", ...}
```

| Command | Exit 0 | Exit 1 | Exit 2 |
|---|---|---|---|
| `validate.py BUNDLE` | `accept` | `deny`, with the requirement that failed | usage error |
| `runtime_check.py BUNDLE LOG` | `conform` | `violation`, with the requirement that failed | usage error |

What each answer means is in the profiles ([core](../spec/CORE.md#decision),
[runtime](../spec/RUNTIME.md#order-of-checking)); `reason` is for people and is not part of
conformance.

As a library, with `reference/` on the path: `validate(bundle)` and `run(bundle, log)` return the same
dictionaries for an already-parsed bundle (`run` takes the log parsed or as text). Use `load(path)`
to parse a bundle with duplicate-key rejection.

## Limits

- It checks the facts the bundle states. It does not authenticate principals, fetch evidence, read
  provider costs or trust a clock. See the [threat model](../spec/THREAT-MODEL.md).
- It decides acceptance only. Release (G4) and outcome review are not checked. For C14,
  `runtime_check.py` checks the log a control plane wrote, not the runtime itself.
- Money is integer micro-USD to avoid rounding, up to 2^53−1. Times are RFC 3339 UTC with a `Z`
  suffix, ASCII digits and no fractional seconds. Digests are lowercase hex.
- Use `loads(text)` or `load(path)` to parse: they also refuse `NaN`, `Infinity` and nesting deeper
  than 64 levels. `judged(gate, bundle)` returns the digest a gate's evidence must carry (intent digest
  for G0, plan digest for G1, subject otherwise); accepted bundles report `intentDigest` and `planDigest`.
