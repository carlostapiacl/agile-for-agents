"""AFA decision log as OpenTelemetry log records (spec/bindings/OPENTELEMETRY.md).

Converts a decision log (JSON Lines) to OTLP/JSON logs and back, without loss, so that a control
plane can emit the log through its existing OpenTelemetry pipeline and a checker can still read it.

    python3 reference/otel.py to-otlp LOG.jsonl [INTENT]  # prints OTLP/JSON (one ExportLogsServiceRequest)
    python3 reference/otel.py from-otlp LOGS.json        # prints the decision log as JSON Lines

Standard library only.
"""
import calendar
import json
import sys
import time

from runtime_check import LOG_FIELDS, parse_log

SCOPE = "afa.decision_log"
SCOPE_VERSION = "0.4"
EVENT_PREFIX = "afa.decision_log."
# AFA record field -> OpenTelemetry attribute. `at` becomes timeUnixNano, `event` the event name.
ATTRIBUTES = {
    "seq": "afa.seq",
    "plan": "afa.plan.digest",
    "workUnit": "afa.work_unit.id",
    "attempt": "afa.attempt",
    "action": "afa.action.name",
    "scope": "afa.action.scope",
    "decision": "afa.action.decision",
    "amountMicrousd": "afa.amount.microusd",
    "source": "afa.cost.source",
    "outcome": "afa.attempt.outcome",
    "by": "afa.principal.id",
}
INTEGERS = {"seq", "attempt", "amountMicrousd"}
RECORD_FIELDS = ("seq", "at", "workUnit", "attempt", "event", "plan", "action", "scope", "decision",
                 "amountMicrousd", "source", "outcome", "by")
assert set(RECORD_FIELDS) == LOG_FIELDS  # one inventory of the record's fields: the checker's


def _nanos(at):
    return str(calendar.timegm(time.strptime(at, "%Y-%m-%dT%H:%M:%SZ")) * 1_000_000_000)


def _at(nanos):
    seconds, rest = divmod(int(nanos), 1_000_000_000)
    if rest:
        raise ValueError("decision log times are whole seconds")
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(seconds))


def to_otlp(records, intent_id=None):
    log_records = []
    for r in records:
        attributes = []
        for field, name in ATTRIBUTES.items():
            value = r[field]
            if value is None:
                continue  # null fields are left out, not sent as empty values
            attributes.append({"key": name, "value": {"intValue": str(value)} if field in INTEGERS
                               else {"stringValue": value}})
        log_records.append({"timeUnixNano": _nanos(r["at"]), "eventName": EVENT_PREFIX + r["event"],
                            "attributes": attributes})
    resource = [{"key": "afa.intent.id", "value": {"stringValue": intent_id}}] if intent_id else []
    return {"resourceLogs": [{"resource": {"attributes": resource},
                              "scopeLogs": [{"scope": {"name": SCOPE, "version": SCOPE_VERSION},
                                             "logRecords": log_records}]}]}


def from_otlp(document):
    by_name = {name: field for field, name in ATTRIBUTES.items()}
    records = []
    for resource_logs in document["resourceLogs"]:
        for scope_logs in resource_logs["scopeLogs"]:
            scope = scope_logs.get("scope", {})
            if scope.get("name") != SCOPE:
                continue
            if scope.get("version") != SCOPE_VERSION:
                raise ValueError(f"decision log version {scope.get('version')} is not supported (expected {SCOPE_VERSION})")
            for lr in scope_logs["logRecords"]:
                name = lr["eventName"]
                if not name.startswith(EVENT_PREFIX):
                    raise ValueError(f"unexpected event {name}")
                r = dict.fromkeys(RECORD_FIELDS)
                r.update(at=_at(lr["timeUnixNano"]), event=name[len(EVENT_PREFIX):])
                for a in lr.get("attributes", []):
                    field = by_name.get(a["key"])
                    if field is None:
                        continue  # other attributes (for example GenAI ones) are not part of the log
                    v = a["value"]
                    r[field] = int(v["intValue"]) if field in INTEGERS else v["stringValue"]
                records.append(r)
    return sorted(records, key=lambda r: r["seq"])


def main(argv):
    if not (argv[1:2] == ["to-otlp"] and len(argv) in (3, 4) or argv[1:2] == ["from-otlp"] and len(argv) == 3):
        print("usage: otel.py to-otlp LOG.jsonl [INTENT] | otel.py from-otlp LOGS.json", file=sys.stderr)
        return 2
    with open(argv[2], encoding="utf-8") as f:
        text = f.read()
    if argv[1] == "to-otlp":
        print(json.dumps(to_otlp(parse_log(text), argv[3] if len(argv) == 4 else None), indent=1))
    else:
        for r in from_otlp(json.loads(text)):
            print(json.dumps(r, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
