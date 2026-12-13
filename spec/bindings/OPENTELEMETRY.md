# Binding: the decision log as OpenTelemetry log records

Working draft, normative for implementations that claim it ("AFA OpenTelemetry binding 0.4"). Key
words as in the [specification overview](../README.md#conventions).

A control plane already emits telemetry. This binding lets it emit the [decision log](../RUNTIME.md)
through the same OpenTelemetry pipeline, as log records, and lets a checker rebuild the exact JSON
Lines log from them. It also says how the log correlates with the
[GenAI semantic conventions](https://github.com/open-telemetry/semantic-conventions-genai), which
the runtime may emit for the same work.

Both OpenTelemetry's GenAI conventions and this binding are in development: the GenAI conventions are
marked "Development" by OpenTelemetry, and their names can change.

## Log records

Each decision log record becomes one OpenTelemetry log record, in an instrumentation scope named
`afa.decision_log`, version `0.4`:

| Decision log field | OpenTelemetry |
|---|---|
| `at` | `timeUnixNano` (whole seconds) |
| `event` | event name `afa.decision_log.<event>`, e.g. `afa.decision_log.reserve` |
| `seq` | attribute `afa.seq` (int) |
| `plan` | attribute `afa.plan.digest` (string) |
| `workUnit` | attribute `afa.work_unit.id` (string) |
| `attempt` | attribute `afa.attempt` (int) |
| `action` | attribute `afa.action.name` (string) |
| `scope` | attribute `afa.action.scope` (string) |
| `decision` | attribute `afa.action.decision` (string: `allow` or `deny`) |
| `amountMicrousd` | attribute `afa.amount.microusd` (int) |
| `source` | attribute `afa.cost.source` (string, URI) |
| `outcome` | attribute `afa.attempt.outcome` (string) |
| `by` | attribute `afa.principal.id` (string) |

The resource MAY carry `afa.intent.id`.

Requirements:

- **O01** A field that is null in the decision log MUST be left out, not sent as an empty value. A
  receiver MUST treat a missing `afa.*` attribute as null.
- **O02** Converting the log records of one run back MUST give the decision log exactly, ordered by
  `afa.seq`; the runtime profile then applies to it unchanged. Attributes outside the `afa.`
  namespace MUST be ignored by the conversion.
- **O03** Integers are OTLP `intValue`, every other value `stringValue`.
- **O04** Transport, batching and sampling MUST NOT drop or reorder decision log records: a sampled
  pipeline is not a complete log, and the runtime profile fails a log with a gap in `seq`.

The `afa.` prefix is not an OpenTelemetry namespace. OpenTelemetry recommends a reverse-domain prefix
for application-specific attributes; AFA will move to one when it has a stable domain, in a new
version of this binding.

## Correlation with GenAI telemetry (informative)

- An attempt of a work unit runs as the runtime's agent invocation (operation `invoke_agent`, span
  `invoke_agent {gen_ai.agent.name}`). That span SHOULD carry `afa.work_unit.id` and `afa.attempt`, and
  `gen_ai.agent.id` SHOULD identify the producer principal.
- A tool call (`execute_tool`, attribute `gen_ai.tool.name`) that the boundary allowed SHOULD carry the
  same two attributes, so that each `afa.decision_log.action` with `allow` can be matched to the call it
  allowed. A denied action has no tool span: the tool never ran.
- `gen_ai.usage.input_tokens` and `gen_ai.usage.output_tokens` are usage, not cost. The GenAI
  conventions define no cost attribute; AFA cost comes from the provider's usage record
  (`afa.cost.source`), as the runtime profile requires.

## Reference

[reference/otel.py](../../reference/otel.py) converts a decision log to OTLP/JSON logs and back.
Tests check that the example log survives the round trip and that the result still conforms.

```sh
python3 reference/otel.py to-otlp spec/examples/runtime-log-medium.jsonl > /tmp/logs.json
python3 reference/otel.py from-otlp /tmp/logs.json
```
