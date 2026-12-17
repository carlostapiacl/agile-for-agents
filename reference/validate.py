"""AFA Core 0.4 offline acceptance checker (spec/CORE.md, C01-C12, C15-C18).

Checks that an execution bundle is internally consistent and satisfies the acceptance rules.
It trusts the facts the bundle states; see spec/THREAT-MODEL.md. Standard library only.
"""
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from decimal import Decimal

PROFILE = "afa-core-0.4-offline"
VERSION = "0.4"
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z")
DIGEST = re.compile(r"sha256:[0-9a-f]{64}\Z")
# RFC 3986 URI with a scheme, ASCII only: allowed characters, well-formed percent-escapes and at most
# one fragment.
_URI_CHAR = r"(?:[A-Za-z0-9\-._~!$&'()*+,;=:@/?\[\]]|%[0-9A-Fa-f]{2})"
URI = re.compile(rf"[A-Za-z][A-Za-z0-9+.-]*:{_URI_CHAR}+(?:#{_URI_CHAR}*)?\Z")
GATE = re.compile(r"(G[0-3]|X-[A-Za-z0-9][A-Za-z0-9_.-]{0,63})\Z")
TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z\Z")
MAX_INT = 2 ** 53 - 1  # largest integer every JSON implementation represents exactly
MAX_DEPTH = 64
RISKS = ("low", "medium", "high")
KINDS = ("person", "agent", "system")
OUTCOMES = ("succeeded", "failed", "aborted")
VERDICTS = ("pass", "fail")
MINIMUM_GATES = {"low": {"G0", "G2", "G3"},
                 "medium": {"G0", "G1", "G2", "G3"},
                 "high": {"G0", "G1", "G2", "G3"}}
WAIVABLE_CORE = {"low": {"G1", "G2"}, "medium": {"G1"}, "high": set()}
CUSTOM_WAIVABLE = {"low": True, "medium": True, "high": False}

FIELDS = {
    "bundle": "afa evaluatedAt policy intent capability subject principals authority planner workUnits "
              "ledger verificationCosts gates evidence waivers sampling",
    "intent": "id revision owner capability outcome context scope nonGoals constraints risk budget "
              "contract requiredGates",
    "budget": "limitMicrousd",
    "contract": "visible hidden judgement",
    "hidden": "checks suite holder scope",
    "capability": "id revision objective riskFloor regressionChecks",
    "principal": "id kind",
    "authority": "grants",
    "grant": "action scope",
    "workUnit": "id dependsOn inputs outputs producer evaluator maxAttempts grants",
    "ledger": "workUnit attempt costMicrousd outcome",
    "verificationCost": "gate costMicrousd",
    "gate": "id evaluators waiverApprovers",
    "evidence": "gate intentId revision subject evaluator verdict reference digest checks suite policy producedAt",
    "waiver": "gate intentId revision subject approver reason expires",
    "sampling": "drawnBy drawnAt selected",
    "baseRun": "base failed passed",
    "humanDecision": "id intentId revision by at question answer saw appliesTo",
    "delegation": "id intentId revision by at instruction saw appliesTo",
    "rejection": "gate intentId revision subject evaluator reference digest checks policy producedAt reason",
    "criterion": "id statement checks",
    "attestation": "type signer",
}

# Fields a record MAY carry (AEP 0012). Absent means none: a bundle without them is read as before.
OPTIONAL = {
    "bundle": "rejections decisions delegations",
    "contract": "criteria",
    "humanDecision": "under",
    "evidence": "unstable baseRun findings attestation",
}


class Deny(Exception):
    def __init__(self, requirement, reason):
        super().__init__(reason)
        self.requirement = requirement
        self.reason = reason


def need(ok, requirement, reason):
    if not ok:
        raise Deny(requirement, reason)


# --- C01 shape helpers -------------------------------------------------------

def record(value, kind, where):
    need(isinstance(value, dict), "C01", f"{where}: expected object")
    expected = set(FIELDS[kind].split())
    optional = set(OPTIONAL.get(kind, "").split())
    missing, extra = expected - set(value), set(value) - expected - optional
    need(not missing, "C01", f"{where}: missing field {sorted(missing)[0] if missing else ''}")
    need(not extra, "C01", f"{where}: unknown field {sorted(extra)[0] if extra else ''}")
    return value


def array(value, where):
    need(isinstance(value, list), "C01", f"{where}: expected array")
    return value


def ident(value, requirement, where):
    need(isinstance(value, str) and bool(ID.fullmatch(value)), requirement, f"{where}: invalid identifier")
    return value


def integer(value, minimum, requirement, where):
    need(type(value) is int and minimum <= value <= MAX_INT, requirement,
         f"{where}: expected integer from {minimum} to 2^53-1")
    return value


def text(value, requirement, where):
    need(isinstance(value, str) and bool(value.strip()), requirement, f"{where}: empty text")
    return value


def texts(value, requirement, where, minimum=0):
    items = [text(x, requirement, f"{where}[{n}]") for n, x in enumerate(array(value, where))]
    need(len(items) >= minimum, requirement, f"{where}: at least {minimum} required")
    return items


def digest(value, requirement, where):
    need(isinstance(value, str) and bool(DIGEST.fullmatch(value)), requirement, f"{where}: invalid sha256 digest")
    return value


def uri(value, requirement, where):
    need(isinstance(value, str) and bool(URI.fullmatch(value)), requirement, f"{where}: must be a URI")
    return value


def attestation(e, where):
    """AEP 0018: how a verifier that can reach the signer checks the evidence. Only its form is checked here."""
    if "attestation" in e:
        a = record(e["attestation"], "attestation", f"{where} attestation")
        ident(a["type"], "C09", f"{where} attestation type")
        uri(a["signer"], "C09", f"{where} attestation signer")


def timestamp(value, requirement, where):
    need(isinstance(value, str) and bool(TIME.fullmatch(value)), requirement, f"{where}: expected RFC 3339 UTC time")
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        raise Deny(requirement, f"{where}: invalid time") from None


def key(principal_id):
    return principal_id.casefold()


def unique_ids(value, requirement, where):
    values = [ident(x, requirement, f"{where}[{n}]") for n, x in enumerate(array(value, where))]
    need(len(values) == len(set(values)), requirement, f"{where}: duplicate identifier")
    return set(values)


def scope(value, requirement, where):
    need(isinstance(value, str) and value != "" and all(ID.fullmatch(s) for s in value.split("/")),
         requirement, f"{where}: invalid scope")
    return value


def scope_covers(parent, child):
    # Scopes compare case-insensitively, like principal ids: VAULT:x and vault:x are the same place.
    p, c = parent.casefold().split("/"), child.casefold().split("/")
    return c[:len(p)] == p


def grants(value, where):
    seen = set()
    for n, g in enumerate(array(value, where)):
        record(g, "grant", f"{where}[{n}]")
        action = ident(g["action"], "C06", f"{where}[{n}].action")
        s = scope(g["scope"], "C06", f"{where}[{n}].scope")
        need((action, s.casefold()) not in {(a, x.casefold()) for a, x in seen}, "C06",
             f"{where}: duplicate grant {action} on {s}")
        seen.add((action, s))
    return seen


# --- digests of what G0 and G1 judge -----------------------------------------

def _jcs(value):
    """RFC 8785 serialization of the JSON values a bundle may hold (no floating-point numbers)."""
    if value is None or isinstance(value, bool):
        return json.dumps(value)
    if isinstance(value, int):
        return str(value)  # integers within MAX_INT print the same as ECMAScript does
    if isinstance(value, str):
        # Same escaping as ECMAScript JSON.stringify: \b \f \n \r \t, other controls as \u00xx.
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        return "[" + ",".join(_jcs(v) for v in value) + "]"
    if isinstance(value, dict):
        # Keys sort by their UTF-16 code units (RFC 8785 section 3.2.3), not by code points.
        keys = sorted(value, key=lambda k: k.encode("utf-16-be"))
        return "{" + ",".join(json.dumps(k, ensure_ascii=False) + ":" + _jcs(value[k]) for k in keys) + "}"
    if isinstance(value, float):
        return _es_number(value)
    raise Deny("C01", f"cannot canonicalize a {type(value).__name__}")


def _es_number(x):
    """ECMAScript Number::toString, which RFC 8785 uses for numbers; shortest round-trip digits."""
    need(x == x and x not in (float("inf"), float("-inf")), "C01", "NaN and Infinity are not JSON")
    if x == 0:
        return "0"
    sign, digits, exp = Decimal(repr(abs(x))).normalize().as_tuple()
    d = "".join(map(str, digits))
    k, n = len(d), exp + len(d)
    if k <= n <= 21:
        out = d + "0" * (n - k)
    elif 0 < n <= 21:
        out = d[:n] + "." + d[n:]
    elif -6 < n <= 0:
        out = "0." + "0" * -n + d
    else:
        e = n - 1
        out = (d if k == 1 else d[0] + "." + d[1:]) + "e" + ("+" if e >= 0 else "-") + str(abs(e))
    return ("-" if x < 0 else "") + out


def canonical(value):
    """JSON Canonicalization Scheme (RFC 8785), UTF-8 encoded."""
    try:
        return _jcs(value).encode("utf-8")
    except UnicodeEncodeError:
        raise Deny("C01", "text that is not valid Unicode (a lone surrogate)") from None


def intent_digest(bundle):
    """What G0 judges: the whole intent revision, verification contract included."""
    return "sha256:" + hashlib.sha256(canonical(bundle["intent"])).hexdigest()


def plan_digest(bundle):
    """What G1 judges: planner, plan graph and grants, for that intent revision."""
    plan = {"intent": intent_digest(bundle), "authority": bundle["authority"],
            "planner": bundle["planner"], "workUnits": bundle["workUnits"]}
    return "sha256:" + hashlib.sha256(canonical(plan)).hexdigest()


def judged(gate_id, bundle):
    """The digest a gate's evidence or waiver is bound to."""
    return {"G0": intent_digest, "G1": plan_digest}.get(gate_id, lambda b: b["subject"])(bundle)


# --- evaluation --------------------------------------------------------------

def evaluate(b, judge=True):
    """judge=False checks only the bundle's structure (AEP 0012, R00): C01 to C08 and C15 without the rules
    that judge how the work went (attempt outcomes and limits, spend, the risk floor), and the shape of every
    evidence record. It returns None when the structure holds."""
    def ruling(ok, requirement, reason):  # a judgement, skipped when only the structure is checked
        if judge:
            need(ok, requirement, reason)

    # C01 format; the parse-level checks again, for a bundle given already parsed
    depth(b)
    record(b, "bundle", "bundle")
    need(b["afa"] == VERSION, "C01", "unsupported afa version")
    now = timestamp(b["evaluatedAt"], "C01", "evaluatedAt")
    policy = ident(b["policy"], "C01", "policy")
    subject = digest(b["subject"], "C01", "subject")

    # C02 intent
    intent = record(b["intent"], "intent", "intent")
    intent_id = ident(intent["id"], "C02", "intent.id")
    revision = integer(intent["revision"], 1, "C02", "intent.revision")
    owner = ident(intent["owner"], "C02", "intent.owner")
    ident(intent["capability"], "C02", "intent.capability")
    text(intent["outcome"], "C02", "intent.outcome")
    for n, link in enumerate(array(intent["context"], "intent.context")):
        uri(link, "C02", f"intent.context[{n}]")
    texts(intent["scope"], "C02", "intent.scope", minimum=1)
    texts(intent["nonGoals"], "C02", "intent.nonGoals")
    texts(intent["constraints"], "C02", "intent.constraints")
    risk = intent["risk"]
    need(risk in RISKS, "C02", "intent.risk: must be low, medium or high")
    budget = record(intent["budget"], "budget", "intent.budget")
    limit = integer(budget["limitMicrousd"], 0, "C02", "intent.budget.limitMicrousd")
    contract = record(intent["contract"], "contract", "intent.contract")
    visible = unique_ids(contract["visible"], "C02", "intent.contract.visible")
    hidden = record(contract["hidden"], "hidden", "intent.contract.hidden")
    texts(contract["judgement"], "C02", "intent.contract.judgement")
    criteria = {}  # AEP 0015: each acceptance criterion and the checks that prove it
    for n, c in enumerate(array(contract.get("criteria", []), "intent.contract.criteria")):
        record(c, "criterion", f"intent.contract.criteria[{n}]")
        cid = ident(c["id"], "C02", f"intent.contract.criteria[{n}].id")
        need(cid not in criteria, "C02", f"intent.contract.criteria: duplicate {cid}")
        text(c["statement"], "C02", f"intent.contract.criteria[{n}].statement")
        proof = unique_ids(c["checks"], "C02", f"intent.contract.criteria[{n}].checks")
        need(proof, "C02", f"criterion {cid} names no check")
        criteria[cid] = proof
    required = []
    for n, g in enumerate(array(intent["requiredGates"], "intent.requiredGates")):
        need(isinstance(g, str), "C02", f"intent.requiredGates[{n}]: expected gate id")
        need(g != "G4", "C02", "G4 is a release decision, not part of acceptance")
        need(bool(GATE.fullmatch(g)), "C02", f"intent.requiredGates[{n}]: unknown gate {g}")
        need(g not in required, "C02", f"intent.requiredGates: duplicate {g}")
        required.append(g)
    required = set(required)

    # C03 risk minimum
    missing = MINIMUM_GATES[risk] - required
    need(not missing, "C03", f"{risk} risk requires gate {sorted(missing)[0] if missing else ''}")

    # C15 capability: the intent's own, and not below its floor
    cap = record(b["capability"], "capability", "capability")
    ident(cap["id"], "C15", "capability.id")
    integer(cap["revision"], 1, "C15", "capability.revision")
    ident(cap["objective"], "C15", "capability.objective")
    floor = cap["riskFloor"]
    need(floor in RISKS, "C15", "capability.riskFloor: must be low, medium or high")
    regressions = unique_ids(cap["regressionChecks"], "C15", "capability.regressionChecks")
    need(intent["capability"] == cap["id"], "C15",
         f"bundle carries capability {cap['id']} but the intent changes {intent['capability']}")
    ruling(RISKS.index(risk) >= RISKS.index(floor), "C15",
         f"intent risk {risk} is below the capability risk floor {floor}")

    # C04 principals
    kinds = {}
    for n, p in enumerate(array(b["principals"], "principals")):
        record(p, "principal", f"principals[{n}]")
        pid = ident(p["id"], "C04", f"principals[{n}].id")
        need(p["kind"] in KINDS, "C04", f"principals[{n}].kind: must be person, agent or system")
        need(key(pid) not in kinds, "C04", f"duplicate principal {pid} (ids compare case-insensitively)")
        kinds[key(pid)] = p["kind"]

    def declared(pid, where):
        ident(pid, "C04", where)
        need(key(pid) in kinds, "C04", f"{where}: undeclared principal {pid}")
        return key(pid)

    need(kinds[declared(owner, "intent.owner")] == "person", "C04", "intent owner must be a person")

    # C05 plan
    authority = record(b["authority"], "authority", "authority")
    planner = declared(b["planner"], "planner")
    need(kinds[planner] in ("agent", "person"), "C05", "planner must be an agent or person")
    units, deps, producers, outputs = {}, {}, set(), {}
    for n, w in enumerate(array(b["workUnits"], "workUnits")):
        record(w, "workUnit", f"workUnits[{n}]")
        wid = ident(w["id"], "C05", f"workUnits[{n}].id")
        need(wid not in units, "C05", f"duplicate work unit {wid}")
        units[wid] = w
        producer = declared(w["producer"], f"workUnits[{n}].producer")
        need(kinds[producer] in ("agent", "person"), "C05", f"work unit {wid}: producer must be an agent or person")
        producers.add(producer)
        evaluator = declared(w["evaluator"], f"workUnits[{n}].evaluator")
        need(evaluator != producer, "C05", f"work unit {wid}: its evaluator is its producer")
        integer(w["maxAttempts"], 1, "C05", f"work unit {wid} maxAttempts")
        deps[wid] = unique_ids(w["dependsOn"], "C05", f"work unit {wid} dependsOn")
        unique_ids(w["inputs"], "C05", f"work unit {wid} inputs")
        for out in unique_ids(w["outputs"], "C05", f"work unit {wid} outputs"):
            need(out not in outputs, "C05", f"output {out} is produced by both {outputs.get(out)} and {wid}")
            outputs[out] = wid
    need(units, "C05", "plan has no work units")
    for wid, d in deps.items():
        unknown = d - units.keys()
        need(not unknown, "C05", f"work unit {wid}: unknown dependency {sorted(unknown)[0] if unknown else ''}")
        for inp in units[wid]["inputs"]:
            source = outputs.get(inp)
            need(source is None or source in d, "C05",
                 f"work unit {wid}: input {inp} is produced by {source}, which it does not depend on")
    remaining = {k: set(v) for k, v in deps.items()}
    ready = [k for k, v in remaining.items() if not v]
    done = 0
    while ready:  # Kahn's algorithm
        k = ready.pop()
        done += 1
        for j, v in remaining.items():
            if k in v:
                v.discard(k)
                if not v:
                    ready.append(j)
    need(done == len(units), "C05", "dependency cycle in plan")
    contributors = producers | {planner}

    # C06 authority
    intent_grants = grants(authority["grants"], "authority.grants")
    for wid, w in units.items():
        for action, s in grants(w["grants"], f"work unit {wid} grants"):
            need(any(a == action and scope_covers(p, s) for a, p in intent_grants),
                 "C06", f"work unit {wid}: grant {action} on {s} is not covered by the intent")

    # C07 cost
    attempts, spent = {wid: [] for wid in units}, 0
    for n, e in enumerate(array(b["ledger"], "ledger")):
        record(e, "ledger", f"ledger[{n}]")
        wid = e["workUnit"]
        need(isinstance(wid, str) and wid in units, "C07", f"ledger[{n}]: unknown work unit")
        number = integer(e["attempt"], 1, "C07", f"ledger[{n}].attempt")
        cost = integer(e["costMicrousd"], 0, "C07", f"ledger[{n}].costMicrousd")
        need(e["outcome"] in OUTCOMES, "C07", f"ledger[{n}].outcome: must be succeeded, failed or aborted")
        attempts[wid].append((number, e["outcome"]))
        spent += cost
    for wid, tries in attempts.items():
        ruling(tries, "C07", f"work unit {wid}: no recorded attempt")
        if not tries:
            continue
        tries.sort()
        need([t[0] for t in tries] == list(range(1, len(tries) + 1)), "C07",
             f"work unit {wid}: attempts must be numbered 1..n without gaps or repeats")
        ruling(len(tries) <= units[wid]["maxAttempts"], "C07",
               f"work unit {wid}: exceeded {units[wid]['maxAttempts']} attempts")
        ruling(tries[-1][1] == "succeeded", "C07", f"work unit {wid}: last attempt did not succeed")
    verification_spent, costed = 0, set()
    for n, v in enumerate(array(b["verificationCosts"], "verificationCosts")):
        record(v, "verificationCost", f"verificationCosts[{n}]")
        need(isinstance(v["gate"], str) and bool(GATE.fullmatch(v["gate"])), "C07",
             f"verificationCosts[{n}]: invalid gate id")
        need(v["gate"] not in costed, "C07", f"verificationCosts: gate {v['gate']} costed twice")
        costed.add(v["gate"])
        verification_spent += integer(v["costMicrousd"], 0, "C07", f"verificationCosts[{n}].costMicrousd")
    need("G3" in costed, "C07", "verificationCosts must state what G3 cost, even if 0")
    ruling(spent + verification_spent <= limit, "C07",
         f"spent {spent + verification_spent} (verification included) exceeds budget {limit} micro-USD")

    # C08 gates
    gates = {}
    for n, g in enumerate(array(b["gates"], "gates")):
        record(g, "gate", f"gates[{n}]")
        gid = g["id"]
        need(isinstance(gid, str) and bool(GATE.fullmatch(gid)), "C08", f"gates[{n}].id: invalid gate id")
        need(gid not in gates, "C08", f"duplicate gate {gid}")
        evaluators = {declared(p, f"gate {gid} evaluator") for p in array(g["evaluators"], f"gate {gid} evaluators")}
        need(evaluators, "C08", f"gate {gid}: no evaluator")
        approvers = {declared(p, f"gate {gid} waiver approver") for p in array(g["waiverApprovers"], f"gate {gid} waiverApprovers")}
        gates[gid] = (evaluators, approvers)
    undefined = required - gates.keys()
    need(not undefined, "C08", f"required gate {sorted(undefined)[0] if undefined else ''} is not defined")
    ghost = costed - gates.keys()
    need(not ghost, "C07", f"verificationCosts names gate {sorted(ghost)[0] if ghost else ''}, which is not defined")

    if not judge:
        scope(hidden["scope"], "C17", "intent.contract.hidden.scope")
        for n, e in enumerate(array(b["evidence"], "evidence")):
            record(e, "evidence", f"evidence[{n}]")
            need(isinstance(e["gate"], str) and e["gate"] in gates, "C09", f"evidence[{n}]: unknown gate")
            timestamp(e["producedAt"], "C09", f"evidence[{n}] producedAt")
            need(e["verdict"] in VERDICTS, "C09", f"evidence[{n}]: verdict must be pass or fail")
            unique_ids(e["checks"], "C09", f"evidence[{n}] checks")
            unique_ids(e.get("unstable", []), "C09", f"evidence[{n}] unstable")
            unique_ids(e.get("findings", []), "C09", f"evidence[{n}] findings")
            attestation(e, f"evidence[{n}]")
            if "baseRun" in e:
                run = record(e["baseRun"], "baseRun", f"evidence[{n}] baseRun")
                digest(run["base"], "C09", f"evidence[{n}] baseRun base")
                unique_ids(run["failed"], "C09", f"evidence[{n}] baseRun failed")
                unique_ids(run["passed"], "C09", f"evidence[{n}] baseRun passed")
        for n, w in enumerate(array(b["waivers"], "waivers")):
            record(w, "waiver", f"waivers[{n}]")
        for n, r in enumerate(array(b.get("rejections", []), "rejections")):
            record(r, "rejection", f"rejections[{n}]")
            need(isinstance(r["gate"], str) and r["gate"] in gates, "C09", f"rejections[{n}]: unknown gate")
            timestamp(r["producedAt"], "C09", f"rejections[{n}] producedAt")
            digest(r["subject"], "C09", f"rejections[{n}] subject")
            uri(r["reference"], "C09", f"rejections[{n}] reference")
            digest(r["digest"], "C09", f"rejections[{n}] digest")
            unique_ids(r["checks"], "C09", f"rejections[{n}] checks")
            ident(r["policy"], "C09", f"rejections[{n}] policy")
            text(r["reason"], "C09", f"rejections[{n}] reason")
        for n, d in enumerate(array(b.get("decisions", []), "decisions")):
            record(d, "humanDecision", f"decisions[{n}]")
            timestamp(d["at"], "C11", f"decisions[{n}] at")
            ident(d["id"], "C11", f"decisions[{n}] id")
            text(d["question"], "C11", f"decisions[{n}] question")
            text(d["answer"], "C11", f"decisions[{n}] answer")
            digest(d["saw"], "C11", f"decisions[{n}] saw")
            need(bool(unique_ids(d["appliesTo"], "C11", f"decisions[{n}] appliesTo")), "C11",
                 f"decisions[{n}] appliesTo: at least one work unit or gate")
            if "under" in d:
                ident(d["under"], "C11", f"decisions[{n}] under")
        for n, g in enumerate(array(b.get("delegations", []), "delegations")):
            record(g, "delegation", f"delegations[{n}]")
            timestamp(g["at"], "C11", f"delegations[{n}] at")
            ident(g["id"], "C11", f"delegations[{n}] id")
            text(g["instruction"], "C11", f"delegations[{n}] instruction")
            digest(g["saw"], "C11", f"delegations[{n}] saw")
            need(bool(unique_ids(g["appliesTo"], "C11", f"delegations[{n}] appliesTo")), "C11",
                 f"delegations[{n}] appliesTo: at least one work unit or gate")
        return None

    # C09 evidence binding
    evidence, produced, unstable_at = {}, {}, {}
    base_run, findings = None, set()
    for n, e in enumerate(array(b["evidence"], "evidence")):
        record(e, "evidence", f"evidence[{n}]")
        gid = e["gate"]
        need(isinstance(gid, str) and gid in gates, "C09", f"evidence[{n}]: unknown gate")
        need(gid not in evidence, "C09", f"duplicate evidence for gate {gid}")
        need(e["intentId"] == intent_id and type(e["revision"]) is int and e["revision"] == revision,
             "C09", f"evidence for {gid} is bound to another intent revision (stale)")
        need(e["subject"] == judged(gid, b), "C09",
             f"evidence for {gid} is bound to another {'intent' if gid == 'G0' else 'plan' if gid == 'G1' else 'subject'} (stale)")
        need(e["policy"] == policy, "C09", f"evidence for {gid} was produced under another policy (stale)")
        need(timestamp(e["producedAt"], "C09", f"evidence for {gid} producedAt") <= now, "C09",
             f"evidence for {gid} is dated after the evaluation")
        evaluator = declared(e["evaluator"], f"evidence for {gid} evaluator")
        need(evaluator in gates[gid][0], "C09", f"evidence for {gid}: evaluator not authorised for this gate")
        need(e["verdict"] in VERDICTS, "C09", f"evidence for {gid}: verdict must be pass or fail")
        uri(e["reference"], "C09", f"evidence for {gid} reference")
        digest(e["digest"], "C09", f"evidence for {gid} digest")
        checks = unique_ids(e["checks"], "C09", f"evidence for {gid} checks")
        if gid == "G3":
            digest(e["suite"], "C09", "evidence for G3 suite")
        else:
            need(e["suite"] is None, "C09", f"evidence for {gid}: suite is only for G3")
        attestation(e, f"evidence for {gid}")
        unstable = unique_ids(e.get("unstable", []), "C09", f"evidence for {gid} unstable")
        need(unstable <= checks, "C09", f"evidence for {gid}: an unstable check is not among the checks it ran")
        if "baseRun" in e:
            need(gid == "G0", "C09", f"evidence for {gid}: baseRun is only for G0")
            run = record(e["baseRun"], "baseRun", "evidence for G0 baseRun")
            digest(run["base"], "C09", "evidence for G0 baseRun base")
            failed = unique_ids(run["failed"], "C09", "evidence for G0 baseRun failed")
            passed = unique_ids(run["passed"], "C09", "evidence for G0 baseRun passed")
            need(not failed & passed, "C09", "evidence for G0 baseRun: a check both failed and passed on the base")
            base_run = (failed, passed)
        if "findings" in e:
            need(gid == "G3", "C09", f"evidence for {gid}: findings are only for G3")
            findings = unique_ids(e["findings"], "C09", "evidence for G3 findings")
            listed = hidden["checks"] if isinstance(hidden["checks"], list) else []
            contract = visible | {c for c in listed if isinstance(c, str)}
            need(not findings & contract, "C09", "a G3 finding is a check of the committed contract, not an exploratory one")
        evidence[gid] = (evaluator, e["verdict"], checks, e["suite"])
        unstable_at[gid] = unstable
        produced[gid] = timestamp(e["producedAt"], "C09", f"evidence for {gid} producedAt")
    order = [produced[g] for g in ("G0", "G1", "G2", "G3") if g in produced]
    need(order == sorted(order), "C09", "core gate evidence is out of order (G0, G1, G2, G3 must follow each other in time)")

    # C09 rejection history (AEP 0013): earlier verdicts that failed, kept so a re-run cannot hide them
    rejected = set()
    for n, r in enumerate(array(b.get("rejections", []), "rejections")):
        record(r, "rejection", f"rejections[{n}]")
        gid = r["gate"]
        need(isinstance(gid, str) and gid in gates, "C09", f"rejections[{n}]: unknown gate")
        need(r["intentId"] == intent_id and type(r["revision"]) is int and 1 <= r["revision"] <= revision,
             "C09", f"rejections[{n}] for {gid} is bound to another intent or to a later revision")
        digest(r["subject"], "C09", f"rejections[{n}] subject")
        evaluator = declared(r["evaluator"], f"rejections[{n}] evaluator")
        need(evaluator in gates[gid][0], "C09", f"rejections[{n}]: evaluator not authorised for gate {gid}")
        uri(r["reference"], "C09", f"rejections[{n}] reference")
        digest(r["digest"], "C09", f"rejections[{n}] digest")
        unique_ids(r["checks"], "C09", f"rejections[{n}] checks")
        ident(r["policy"], "C09", f"rejections[{n}] policy")
        text(r["reason"], "C09", f"rejections[{n}] reason")
        at = timestamp(r["producedAt"], "C09", f"rejections[{n}] producedAt")
        need(at <= now, "C09", f"rejections[{n}] is dated after the evaluation")
        need(gid not in produced or at <= produced[gid], "C09",
             f"rejections[{n}] for {gid} is later than the evidence that decides the gate")
        if r["revision"] == revision and r["policy"] == policy and r["subject"] == judged(gid, b):
            rejected.add(gid)

    # C12 waivers are validated before C10 uses them; reported as C12.
    waived = {}
    for n, w in enumerate(array(b["waivers"], "waivers")):
        record(w, "waiver", f"waivers[{n}]")
        gid = w["gate"]
        need(isinstance(gid, str) and gid in gates, "C12", f"waivers[{n}]: unknown gate")
        need(gid not in waived, "C12", f"duplicate waiver for gate {gid}")
        need(w["intentId"] == intent_id and type(w["revision"]) is int and w["revision"] == revision
             and w["subject"] == judged(gid, b), "C12",
             f"waiver for {gid} is bound to another intent revision or subject (not reusable)")
        custom = gid.startswith("X-")
        need(CUSTOM_WAIVABLE[risk] if custom else gid in WAIVABLE_CORE[risk], "C12",
             f"gate {gid} cannot be waived at {risk} risk")
        approver = declared(w["approver"], f"waiver for {gid} approver")
        need(kinds[approver] == "person", "C12", f"waiver for {gid}: approver must be a person")
        need(approver in gates[gid][1], "C12", f"waiver for {gid}: approver not authorised to waive this gate")
        need(approver not in contributors, "C12", f"waiver for {gid}: approver planned or produced the work")
        text(w["reason"], "C12", f"waiver for {gid} reason")
        need(timestamp(w["expires"], "C12", f"waiver for {gid} expires") > now, "C12", f"waiver for {gid} has expired")
        waived[gid] = approver

    # C10 fail closed
    for gid in sorted(required):
        need(gid in waived or gid in evidence, "C10", f"required gate {gid} has no evidence")
    for gid, (_, verdict, _, _) in sorted(evidence.items()):
        need(verdict == "pass" or gid in waived, "C10", f"gate {gid} failed")
    for gid, (_, verdict, _, _) in sorted(evidence.items()):
        need(verdict != "pass" or not unstable_at[gid], "C10",
             f"gate {gid} passed on an unstable check ({sorted(unstable_at[gid])[0] if unstable_at[gid] else ''})")
    for gid in sorted(rejected):
        need(gid in evidence or gid in waived, "C10",
             f"gate {gid} rejected the subject and no later evidence or waiver decides it")
        need(gid not in evidence or evidence[gid][1] != "pass" or gid in waived, "C10",
             f"gate {gid} passed a subject it had rejected (same revision and policy)")

    # C17 verification contract: hidden checks committed at G0, out of producers' reach, run at G3
    hidden_checks = unique_ids(hidden["checks"], "C17", "intent.contract.hidden.checks")
    need(hidden_checks, "C17", "the verification contract has no hidden check")
    need(not hidden_checks & visible, "C17", "a check cannot be both visible and hidden")
    digest(hidden["suite"], "C17", "intent.contract.hidden.suite")
    holder = declared(hidden["holder"], "intent.contract.hidden.holder")
    need(holder not in contributors, "C17", "the hidden checks are held by a principal that planned or produced the work")
    hidden_scope = scope(hidden["scope"], "C17", "intent.contract.hidden.scope")
    reach = [("the intent", g) for g in authority["grants"]] + \
            [(f"work unit {wid}", g) for wid, w in units.items() for g in w["grants"]]
    for where, g in reach:
        need(not (scope_covers(g["scope"], hidden_scope) or scope_covers(hidden_scope, g["scope"])), "C17",
             f"{where}: grant {g['action']} on {g['scope']} reaches the hidden checks at {hidden_scope}")
    _, _, g3_checks, g3_suite = evidence["G3"]  # G3 is never waivable, so its evidence exists here
    need(g3_suite == hidden["suite"], "C17", "G3 ran a hidden suite other than the one committed at G0")
    not_run = hidden_checks - g3_checks
    need(not not_run, "C17", f"G3 did not run hidden check {sorted(not_run)[0] if not_run else ''}")
    if base_run is not None:
        failed, passed = base_run
        uncovered = hidden_checks - failed - passed
        need(not uncovered, "C17", f"the G0 base run does not cover hidden check {sorted(uncovered)[0] if uncovered else ''}")
        foreign = (failed | passed) - hidden_checks
        need(not foreign, "C17", f"the G0 base run names {sorted(foreign)[0] if foreign else ''}, which is not a hidden check")
    need(not findings or evidence["G3"][1] != "pass", "C17",
         f"G3 passed with a failing exploratory finding ({sorted(findings)[0] if findings else ''})")

    # C17 criteria trace (AEP 0015): every check a criterion names is in the contract and was run
    committed = visible | hidden_checks
    g2_proves = "G2" in evidence and evidence["G2"][1] == "pass" and "G2" not in waived
    ran = g3_checks | (evidence["G2"][2] if g2_proves else set())
    for cid, proof in sorted(criteria.items()):
        stray = proof - committed
        need(not stray, "C17", f"criterion {cid} names {sorted(stray)[0] if stray else ''}, which is not a check of the contract")
        missed = proof - ran
        need(not missed, "C17", f"criterion {cid}: check {sorted(missed)[0] if missed else ''} was not run by G3 or by a G2 that passed without a waiver")

    # C16 regression coverage
    uncovered = regressions - g3_checks
    need(not uncovered, "C16", f"G3 did not run regression check {sorted(uncovered)[0] if uncovered else ''}")

    # C11 separation
    for gid in ("G2", "G3"):
        listed = gates[gid][0] & contributors if gid in gates else set()
        need(not listed, "C11", f"gate {gid} lists {sorted(listed)[0] if listed else ''}, who planned or produced the work, as an evaluator")
    need(evidence["G0"][0] not in contributors, "C11", "G0 evaluator planned or produced the work (own intent)")
    if "G1" in evidence:
        need(evidence["G1"][0] != planner, "C11", "G1 evaluator is the planner (authorises its own plan)")
    if "G2" in evidence:
        need(evidence["G2"][0] not in contributors, "C11", "G2 evaluator planned or produced the work (own report)")
    g3 = evidence["G3"][0]
    need(g3 not in contributors, "C11", "G3 evaluator planned or produced the work (self-acceptance)")
    need(kinds[g3] in ("person", "agent"), "C11", "G3 evaluator must be a person or an agent, not a system")
    if risk == "high":
        need(kinds[g3] == "person", "C11", "high risk: G3 evaluator must be a person")
    if risk in ("medium", "high") and "G1" in evidence:
        g1 = evidence["G1"][0]
        need(kinds[g1] == "person", "C11", f"{risk} risk: G1 evaluator must be a person")
        need(g1 not in contributors, "C11", "G1 evaluator planned or produced the work (self-authorisation)")
    if risk in ("medium", "high"):
        need(evidence["G0"][0] == key(owner), "C11", f"{risk} risk: G0 must be decided by the intent owner")
    # C11 delegations (AEP 0019): a person hands a scope of questions to someone else, with what they saw
    seen_ids, delegated = set(), {}
    for n, g in enumerate(array(b.get("delegations", []), "delegations")):
        record(g, "delegation", f"delegations[{n}]")
        gid_ = ident(g["id"], "C11", f"delegations[{n}].id")
        need(gid_ not in seen_ids, "C11", f"duplicate delegation {gid_}")
        seen_ids.add(gid_)
        need(g["intentId"] == intent_id and type(g["revision"]) is int and 1 <= g["revision"] <= revision,
             "C11", f"delegation {gid_} is bound to another intent or to a later revision")
        who = declared(g["by"], f"delegation {gid_} by")
        need(kinds[who] == "person", "C11", f"delegation {gid_} was not given by a person")
        need(who not in contributors, "C11", f"delegation {gid_} was given by a principal that planned or produced the work")
        at = timestamp(g["at"], "C11", f"delegation {gid_} at")
        need(at <= now, "C11", f"delegation {gid_} is dated after the evaluation")
        text(g["instruction"], "C11", f"delegation {gid_} instruction")
        digest(g["saw"], "C11", f"delegation {gid_} saw")
        dscope = unique_ids(g["appliesTo"], "C11", f"delegation {gid_} appliesTo")
        need(dscope, "C11", f"delegation {gid_} applies to nothing")
        unknown = dscope - units.keys() - gates.keys()
        need(not unknown, "C11", f"delegation {gid_} applies to {sorted(unknown)[0] if unknown else ''}, which is neither a work unit nor a gate")
        delegated[gid_] = (who, at, dscope, g["revision"])
    # C11 human decisions during the work (AEP 0014): who, when, what they saw, what it covers
    for n, d in enumerate(array(b.get("decisions", []), "decisions")):
        record(d, "humanDecision", f"decisions[{n}]")
        did = ident(d["id"], "C11", f"decisions[{n}].id")
        need(did not in seen_ids, "C11", f"duplicate decision {did}")
        seen_ids.add(did)
        need(d["intentId"] == intent_id and type(d["revision"]) is int and 1 <= d["revision"] <= revision,
             "C11", f"decision {did} is bound to another intent or to a later revision")
        who = declared(d["by"], f"decision {did} by")
        under = d.get("under")
        if under is None:
            need(kinds[who] == "person", "C11", f"decision {did} was not taken by a person and names no delegation")
        else:
            need(under in delegated, "C11", f"decision {did} names an unknown delegation")
            need(kinds[who] in ("person", "agent"), "C11", f"decision {did}: a delegated answer is given by a person or an agent")
            need(who != delegated[under][0], "C11", f"decision {did} names a delegation by the same principal")
        need(who not in contributors, "C11", f"decision {did} was taken by a principal that planned or produced the work")
        at = timestamp(d["at"], "C11", f"decision {did} at")
        need(at <= now, "C11", f"decision {did} is dated after the evaluation")
        if under is not None:
            need(delegated[under][1] <= at, "C11", f"decision {did} is dated before its delegation")
            need(delegated[under][3] <= d["revision"], "C11", f"decision {did} is on a revision before its delegation")
        text(d["question"], "C11", f"decision {did} question")
        text(d["answer"], "C11", f"decision {did} answer")
        digest(d["saw"], "C11", f"decision {did} saw")
        covers = unique_ids(d["appliesTo"], "C11", f"decision {did} appliesTo")
        need(covers, "C11", f"decision {did} applies to nothing")
        unknown = covers - units.keys() - gates.keys()
        need(not unknown, "C11", f"decision {did} applies to {sorted(unknown)[0] if unknown else ''}, which is neither a work unit nor a gate")
        if under is not None:
            outside = covers - delegated[under][2]
            need(not outside, "C11", f"decision {did} applies to {sorted(outside)[0] if outside else ''}, outside its delegation")

    # C18 sampling: medium risk draws the human sample before G3, and a sampled G3 is a person's
    sampling = b["sampling"]
    if risk == "medium":
        need(sampling is not None, "C18", "medium risk: the bundle must record how the human sample was drawn")
        record(sampling, "sampling", "sampling")
        drawer = declared(sampling["drawnBy"], "sampling.drawnBy")
        drawn = timestamp(sampling["drawnAt"], "C18", "sampling.drawnAt")
        need(produced["G0"] <= drawn <= produced["G3"], "C18",
             "the sample must be drawn after G0 and before G3 decides")
        need(type(sampling["selected"]) is bool, "C18", "sampling.selected must be true or false")
        need(kinds[drawer] in ("person", "system"), "C18", "the sample is drawn by a person or a system, not an agent")
        need(drawer not in contributors and drawer != g3, "C18",
             "the sample is drawn by a principal that worked on, or decides, this subject")
        if sampling["selected"]:
            need(kinds[g3] == "person", "C18", "medium risk, sampled: G3 evaluator must be a person")
    else:
        need(sampling is None, "C18", f"{risk} risk: sampling must be null (only medium risk samples)")

    return {"decision": "accept", "profile": PROFILE, "intent": intent_id, "revision": revision,
            "subject": subject, "spentMicrousd": spent, "verificationMicrousd": verification_spent,
            "waived": sorted(waived), "capability": cap["id"], "capabilityRevision": cap["revision"],
            "regressionChecks": sorted(regressions), "sampled": bool(sampling and sampling["selected"]),
            "intentDigest": intent_digest(b), "planDigest": plan_digest(b)}


def validate(bundle):
    try:
        return evaluate(bundle)
    except Deny as d:
        return {"decision": "deny", "requirement": d.requirement, "reason": d.reason}


def structure(bundle):
    """Raise Deny if the bundle's structure does not hold (what R00 needs to check a log against it)."""
    evaluate(bundle, judge=False)


def unique_keys(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise Deny("C01", f"duplicate JSON key {k}")
        result[k] = v
    return result


def no_constant(name):
    raise Deny("C01", f"{name} is not JSON")


def depth(value, level=0):
    need(level <= MAX_DEPTH, "C01", f"nesting deeper than {MAX_DEPTH}")
    for s in (value,) if isinstance(value, str) else value.keys() if isinstance(value, dict) else ():
        need(not any("\ud800" <= ch <= "\udfff" for ch in s), "C01", "a string with a lone surrogate (not I-JSON)")
    for v in value.values() if isinstance(value, dict) else value if isinstance(value, list) else ():
        depth(v, level + 1)


def loads(text):
    try:
        value = json.loads(text, object_pairs_hook=unique_keys, parse_constant=no_constant)
    except RecursionError:
        raise Deny("C01", f"nesting deeper than {MAX_DEPTH}") from None
    depth(value)
    return value


def load(path):
    with open(path, encoding="utf-8") as f:
        return loads(f.read())


def main(argv):
    if len(argv) != 2:
        print("usage: validate.py BUNDLE.json", file=sys.stderr)
        return 2
    try:
        result = validate(load(argv[1]))
    except Deny as d:
        result = {"decision": "deny", "requirement": d.requirement, "reason": d.reason}
    except (OSError, ValueError) as exc:
        result = {"decision": "deny", "requirement": "C01", "reason": f"unreadable bundle: {exc}"}
    print(json.dumps(result))
    return 0 if result["decision"] == "accept" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
