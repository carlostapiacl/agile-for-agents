"""Render one work unit's assignment as an AGENTS.md section (spec/bindings/AAIF.md).

AGENTS.md has no required structure, so this fixes one: a section a coding agent reads before it
works on the unit. It carries what the producer may see (outcome, scope, non-goals, constraints,
visible checks, inputs, outputs, grants, attempt limit) and nothing of the hidden checks.

    python3 adapters/agents_md.py BUNDLE.json WORK_UNIT [ATTEMPT]

Standard library only.
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "reference"))
from validate import load  # noqa: E402


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from _strings(v)


def assignment(bundle, unit_id, attempt=1):
    """What a producer may see of its work unit: the output of the MCP tool afa_get_assignment.

    Raises ValueError if a visible field repeats a hidden check id, the hidden suite or the hidden
    scope (or a place inside it): the projection would reveal what A01 keeps hidden."""
    intent = bundle["intent"]
    unit = next(w for w in bundle["workUnits"] if w["id"] == unit_id)
    a = {"intentId": intent["id"], "revision": intent["revision"], "outcome": intent["outcome"],
            "scope": intent["scope"], "nonGoals": intent["nonGoals"], "constraints": intent["constraints"],
            "visibleChecks": intent["contract"]["visible"], "workUnit": unit_id, "inputs": unit["inputs"],
            "outputs": unit["outputs"], "grants": unit["grants"], "attempt": attempt,
            "maxAttempts": unit["maxAttempts"]}
    hidden = intent["contract"]["hidden"]
    for secret in hidden["checks"] + [hidden["suite"], hidden["scope"]]:
        found = re.compile(r"(?<![A-Za-z0-9_.:-])" + re.escape(secret) + r"(?![A-Za-z0-9_:-]|\.[A-Za-z0-9_])", re.IGNORECASE)
        if any(found.search(s) for s in _strings(a)):
            raise ValueError("a visible field repeats hidden information; fix the intent before assigning work")
    return a


def render(bundle, unit_id, attempt=1):
    a = assignment(bundle, unit_id, attempt)

    def items(values, empty="(none)"):
        return "\n".join(f"- {v}" for v in values) if values else f"- {empty}"

    grants = [f"`{g['action']}` on `{g['scope']}`" for g in a["grants"]]
    return f"""## AFA assignment: {a['intentId']} revision {a['revision']}, work unit {unit_id}

You are the producer of this work unit (skill: afa-producer). Attempt {attempt} of {a['maxAttempts']}.

**Outcome.** {a['outcome']}

**In scope**
{items(a['scope'])}

**Not in scope**
{items(a['nonGoals'])}

**Constraints**
{items(a['constraints'])}

**Visible checks you can run**
{items(a['visibleChecks'])}

**Inputs**
{items(a['inputs'])}

**Outputs you must produce**
{items(a['outputs'])}

**Your grants** (everything else is denied)
{items(grants)}

**Rules**
- A denied action stops the attempt: do not retry it or work around it; escalate.
- Do not look for the hidden acceptance checks. Do not change grants, budgets or the ledger.
- Submit the outputs with a report; acceptance is decided by independent evaluators.
"""


def main(argv):
    if len(argv) not in (3, 4):
        print("usage: agents_md.py BUNDLE.json WORK_UNIT [ATTEMPT]", file=sys.stderr)
        return 2
    print(render(load(argv[1]), argv[2], int(argv[3]) if len(argv) == 4 else 1), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
