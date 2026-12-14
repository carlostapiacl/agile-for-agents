"""AFA Runtime 0.4 offline log checker (spec/RUNTIME.md, R00-R07).

Checks a control plane's decision log (JSON Lines) against the execution bundle it ran: the log opens
on the approved plan after G0 and G1, a unit starts only after the units it depends on succeeded, every
attempt reserved budget before it started and settled within it, every action was decided at the
boundary against the unit's grants, nothing ran after a revocation, an attempt that hit a denial
stopped at once and waited for a person, and the costs settled from provider records add up to the
bundle's ledger.

Like validate.py, it trusts the facts it is given: a log written by the agent proves nothing. It
checks that a log is complete and consistent with the rules, so that conformance tests for C14 have
something exact to compare against. Standard library only.
"""
import json
import sys

from validate import (ID, Deny, URI, judged, key, load, loads, need, plan_digest, scope_covers, structure,
                      timestamp, validate)



def structure_r00(bundle):
    """R00, first part: the log is checked against the bundle's structure, not its acceptance (AEP 0012)."""
    try:
        structure(bundle)
    except Deny as d:
        raise Deny("R00", f"the bundle's structure is not valid ({d.requirement}: {d.reason})") from None


def core_of(bundle):
    d = validate(bundle)
    return {k: d[k] for k in ("decision", "requirement", "reason") if k in d}

PROFILE = "afa-runtime-0.4-offline"
EVENTS = ("open", "reserve", "start", "action", "refuse", "revoke", "end", "settle", "resume")
ESTIMATE = "urn:afa:estimate:"  # a settlement with no provider record (AEP 0017)
LOG_FIELDS = set("seq at plan workUnit attempt event action scope decision amountMicrousd source outcome by".split())
# An end that aborted MAY say why (AEP 0018); no other record carries this field.
REASON = "reason"
# Which fields each event uses; every other field MUST be null.
USES = {
    "open": {"plan", "amountMicrousd"},
    "reserve": {"amountMicrousd"},
    "start": set(),
    "action": {"action", "scope", "decision"},
    "refuse": set(),
    "revoke": {"action", "scope"},
    "end": {"outcome", "by"},
    "settle": {"amountMicrousd", "source"},
    "resume": {"by"},
}
COMMON = {"seq", "at", "workUnit", "attempt", "event"}  # open leaves workUnit and attempt null


def parse_log(text):
    """One record per line; the file may end with a newline, and no line may be empty."""
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    records = []
    for n, line in enumerate(lines, 1):
        try:
            records.append(loads(line))
        except Deny as d:
            raise Deny("R01", f"line {n}: {d.reason}") from None
        except ValueError as exc:
            raise Deny("R01", f"line {n}: not JSON ({exc})") from None
    return records


def contributors(bundle):
    """The planner and every producer (core C11), as principal keys."""
    return {key(w["producer"]) for w in bundle["workUnits"]} | {key(bundle["planner"])}


def check(bundle, records):
    """records: the parsed log, or its text, which is parsed only after the bundle's structure passed (R00)."""
    structure_r00(bundle)
    if isinstance(records, str):
        records = parse_log(records)
    units = {w["id"]: w for w in bundle["workUnits"]}
    kinds = {key(p["id"]): p["kind"] for p in bundle["principals"]}
    worked = contributors(bundle)
    limit = bundle["intent"]["budget"]["limitMicrousd"]
    # Work is dispatched only on an approved intent (G0 passed: it is never waived) and a plan that G1 did
    # not reject, unless a waiver covers G1. With the core's judgement reported apart, R00 says it here.
    # An approval counts only while it still holds: bound to this intent revision, policy and digest, on no
    # unstable check, and not a pass after a rejection of the same thing (core C09, C10, C12).
    intent, policy = bundle["intent"], bundle["policy"]
    evaluated_at = timestamp(bundle["evaluatedAt"], "R00", "evaluatedAt")

    def bound(r, gate):
        return (r["intentId"] == intent["id"] and r["revision"] == intent["revision"]
                and r["subject"] == judged(gate, bundle))

    def holds(e):
        gate = e["gate"]
        rejected = any(r["gate"] == gate and bound(r, gate) and r["policy"] == policy
                       for r in bundle.get("rejections", []))
        return (e["verdict"] == "pass" and bound(e, gate) and e["policy"] == policy
                and not e.get("unstable") and not rejected)

    approvals = [e for e in bundle["evidence"] if e["gate"] in ("G0", "G1") and holds(e)]
    approved = [timestamp(e["producedAt"], "R00", "evidence producedAt") for e in approvals]
    g0_approved = any(e["gate"] == "G0" for e in approvals)
    g1_waived = any(w["gate"] == "G1" and bound(w, "G1")
                    and timestamp(w["expires"], "R00", "waiver expires") > evaluated_at for w in bundle["waivers"])
    g1_judged = any(e["gate"] == "G1" for e in bundle["evidence"]) or \
        any(r["gate"] == "G1" for r in bundle.get("rejections", []))
    rejected_plan = g1_judged and not any(e["gate"] == "G1" for e in approvals) and not g1_waived
    hidden_scope = bundle["intent"]["contract"]["hidden"]["scope"]
    # The candidate is frozen before G2 and G3 judge it: the earliest of their evidence on it.
    verified = [timestamp(e["producedAt"], "R00", "evidence producedAt") for e in bundle["evidence"]
                if e["gate"] in ("G2", "G3") and e["subject"] == bundle["subject"]]
    evaluated = timestamp(bundle["evaluatedAt"], "R00", "evaluatedAt")

    # R01 format and order
    last_seq, last_at = 0, None
    for r in records:
        need(isinstance(r, dict) and set(r) - {REASON} == LOG_FIELDS, "R01", f"record {r.get('seq') if isinstance(r, dict) else '?'}: wrong fields")
        need(type(r["seq"]) is int and r["seq"] == last_seq + 1, "R01", f"record after seq {last_seq}: seq must increase by one")
        last_seq, s = r["seq"], r["seq"]
        at = timestamp(r["at"], "R01", f"seq {s} at")
        need(last_at is None or at >= last_at, "R01", f"seq {s}: time goes backwards")
        last_at = at
        need(isinstance(r["event"], str) and r["event"] in EVENTS, "R01", f"seq {s}: unknown event")
        need((r["event"] == "open") == (s == 1), "R01", f"seq {s}: the log opens with one open record, first")
        if r["event"] == "open":
            need(r["workUnit"] is None and r["attempt"] is None, "R01", "seq 1: open belongs to no work unit or attempt")
        else:
            need(isinstance(r["workUnit"], str) and r["workUnit"] in units, "R01", f"seq {s}: unknown work unit")
            need(type(r["attempt"]) is int and r["attempt"] >= 1, "R01", f"seq {s}: attempt must be an integer >= 1")
        if REASON in r:
            need(r["event"] == "end" and r["outcome"] == "aborted", "R01", f"seq {s}: only an end that aborted carries a reason")
            need(isinstance(r[REASON], str) and bool(r[REASON].strip()), "R01", f"seq {s}: reason must be non-empty text")
        unused = LOG_FIELDS - COMMON - USES[r["event"]]
        need(all(r[f] is None for f in unused), "R01", f"seq {s}: {r['event']} sets a field it does not use")
    need(records, "R01", "the log is empty")

    # R00 the log runs the approved plan, after it was approved, and sets the verification aside
    opening = records[0]
    need(opening["plan"] == plan_digest(bundle), "R00", "the log runs a plan other than the one approved at G1")
    need(g0_approved, "R00", "the log runs an intent that G0 did not approve (or whose approval no longer holds)")
    need(not rejected_plan, "R00", "the log runs a plan that G1 rejected, or whose approval no longer holds, and no valid waiver covers")
    need(all(t <= timestamp(opening["at"], "R00", "open at") for t in approved), "R00",
         "the log opens before G0 and G1 approved the intent and the plan")
    for r in records:
        at = timestamp(r["at"], "R00", f"seq {r['seq']} at")
        need(r["event"] == "settle" or not verified or at <= min(verified), "R00",
             f"seq {r['seq']}: {r['event']} after G2 or G3 judged the candidate")
        need(at <= evaluated, "R00", f"seq {r['seq']}: recorded after the bundle was evaluated")
    verification = opening["amountMicrousd"]
    need(type(verification) is int and 0 <= verification <= limit, "R03",
         "open must set aside an integer amount for verification, within the budget")
    needed = sum(v["costMicrousd"] for v in bundle["verificationCosts"])
    need(needed <= verification, "R05", f"verification cost {needed}, but only {verification} was set aside for it")

    # Walk the log once, keeping per-attempt state.
    state = {}            # (unit, attempt) -> dict
    current = {}          # unit -> attempt number in progress or last
    revoked = {}          # unit -> set of (action, scope), for the rest of the unit's life
    awaiting_person = set()  # units whose last attempt was aborted
    succeeded = set()     # units with an attempt that ended succeeded
    reserved_open, settled_total, estimated_total = 0, 0, 0
    for r in records[1:]:
        u, n, ev, s = r["workUnit"], r["attempt"], r["event"], r["seq"]
        a = state.setdefault((u, n), {"reserve": None, "start": False, "end": None, "settle": None, "denied": False})

        if ev == "resume":
            # R06 a person decides to go on after a denial or an aborted attempt
            by = r["by"]
            need(isinstance(by, str) and key(by) in kinds, "R06", f"seq {s}: resume by an undeclared principal")
            need(kinds[key(by)] == "person" and key(by) not in worked, "R06",
                 f"seq {s}: only a person who did not plan or produce the work can resume it")
            need(u in awaiting_person and n == current[u], "R06", f"seq {s}: nothing to resume for {u} attempt {n}")
            awaiting_person.discard(u)
            continue

        if ev == "reserve":
            # R02 lifecycle and R03 reserve before dispatch, within what is left
            need(a["reserve"] is None, "R02", f"seq {s}: {u} attempt {n} reserved twice")
            need(n == current.get(u, 0) + 1, "R02", f"seq {s}: {u} attempt {n} out of order")
            prev = state.get((u, n - 1))
            need(prev is None or prev["end"] is not None, "R02", f"seq {s}: {u} attempt {n} before attempt {n - 1} ended")
            need(n <= units[u]["maxAttempts"], "R02", f"seq {s}: {u} exceeds {units[u]['maxAttempts']} attempts")
            need(u not in awaiting_person, "R06", f"seq {s}: {u} retried after a denial without a person's decision")
            amount = r["amountMicrousd"]
            need(type(amount) is int and amount >= 1, "R03", f"seq {s}: reservation must be an integer >= 1")
            left = limit - verification - settled_total - reserved_open
            need(amount <= left, "R03", f"seq {s}: reserving {amount} would exceed the budget ({left} left)")
            a["reserve"] = amount
            reserved_open += amount
            current[u] = n
        elif ev == "start":
            need(a["reserve"] is not None, "R03", f"seq {s}: {u} attempt {n} started without a reservation")
            need(not a["start"], "R02", f"seq {s}: {u} attempt {n} started twice")
            waiting = sorted(d for d in units[u]["dependsOn"] if d not in succeeded)
            need(not waiting, "R02", f"seq {s}: {u} started before {waiting[0] if waiting else ''}, which it depends on, succeeded")
            a["start"] = True
        elif ev == "refuse":
            # A request the boundary could not read as one action: not judged by R04, but it stops the
            # attempt like a denial (R06, AEP 0017).
            need(a["start"] and a["end"] is None, "R02", f"seq {s}: refuse outside a running attempt of {u}")
            need(not a["denied"], "R06", f"seq {s}: {u} attempt {n} kept trying after a denial or a refusal")
            a["denied"] = True
        elif ev in ("action", "revoke"):
            need(a["start"] and a["end"] is None, "R02", f"seq {s}: {ev} outside a running attempt of {u}")
            act, sc = r["action"], r["scope"]
            need(isinstance(act, str) and bool(ID.fullmatch(act)), "R01", f"seq {s}: {ev} needs an action identifier")
            need(isinstance(sc, str) and sc != "" and all(ID.fullmatch(x) for x in sc.split("/")), "R01",
                 f"seq {s}: {ev} needs a scope, as in the core profile")
            if ev == "revoke":
                revoked.setdefault(u, set()).add((act, sc))
                continue
            # R06 a denial stops the attempt: nothing more is tried in it
            need(not a["denied"], "R06", f"seq {s}: {u} attempt {n} kept acting after a denial or a refusal")
            # R04 the boundary decides against the unit's grants and revocations, and a probe of the hidden
            # checks is always a denial, whatever the grants say (they may reach it in a bundle C17 denies).
            # A write grant also allows a read of the same scope (AEP 0018): revoking the read revokes it,
            # and revoking the write leaves only what a read grant covers.
            def grant_holds(a):
                return (any(g["action"] == a and scope_covers(g["scope"], sc) for g in units[u]["grants"])
                        and not any(ra == a and scope_covers(rs, sc) for ra, rs in revoked.get(u, ())))
            granted = grant_holds(act) or (act == "read" and grant_holds("write")
                                     and not any(ra == "read" and scope_covers(rs, sc) for ra, rs in revoked.get(u, ())))
            hidden = scope_covers(hidden_scope, sc) or scope_covers(sc, hidden_scope)
            should_allow = granted and not hidden
            need(r["decision"] in ("allow", "deny"), "R01", f"seq {s}: decision must be allow or deny")
            need(r["decision"] == ("allow" if should_allow else "deny"), "R04",
                 f"seq {s}: {act} on {sc} was {r['decision']}ed but the grants say {'allow' if should_allow else 'deny'}")
            if r["decision"] == "deny":
                a["denied"] = True
        elif ev == "end":
            need(a["start"] and a["end"] is None, "R02", f"seq {s}: {u} attempt {n} ended without running")
            need(r["outcome"] in ("succeeded", "failed", "aborted"), "R01", f"seq {s}: unknown outcome")
            need(r["by"] is None or (isinstance(r["by"], str) and bool(ID.fullmatch(r["by"]))), "R01",
                 f"seq {s}: by is null or a principal id")
            # R06 a denial stops the attempt; going on is a person's decision
            need(not a["denied"] or r["outcome"] == "aborted", "R06",
                 f"seq {s}: {u} attempt {n} hit a denial or a refusal and must end aborted")
            if r["outcome"] != "aborted":
                # R02 succeeded or failed is the unit evaluator's judgement of the outputs
                need(isinstance(r["by"], str) and key(r["by"]) == key(units[u]["evaluator"]), "R02",
                     f"seq {s}: {u} attempt {n} was judged {r['outcome']} by someone other than its evaluator")
            a["end"] = r["outcome"]
            if r["outcome"] == "aborted":
                awaiting_person.add(u)
            elif r["outcome"] == "succeeded":
                succeeded.add(u)
        elif ev == "settle":
            # R05 costs come from a provider record and stay within the reservation
            need(a["end"] is not None and a["settle"] is None, "R05", f"seq {s}: {u} attempt {n} settled before it ended, or twice")
            amount = r["amountMicrousd"]
            need(type(amount) is int and amount >= 0, "R05", f"seq {s}: settled cost must be an integer >= 0")
            need(isinstance(r["source"], str) and bool(URI.fullmatch(r["source"])), "R05",
                 f"seq {s}: settled cost must cite the provider usage record it comes from")
            need(amount <= a["reserve"], "R05",
                 f"seq {s}: {u} attempt {n} cost {amount}, above the {a['reserve']} reserved for it")
            a["settle"] = amount
            reserved_open -= a["reserve"]
            settled_total += amount
            if r["source"].startswith(ESTIMATE):
                estimated_total += amount

    for (u, n), a in sorted(state.items()):
        if a["reserve"] is None and not a["start"]:
            continue  # only a resume referred to it
        need(a["end"] is not None, "R02", f"{u} attempt {n} never ended")
        need(a["settle"] is not None, "R05", f"{u} attempt {n} was never settled")

    # R07 the bundle's ledger is exactly what the log settled
    logged = {(u, n): (a["settle"], a["end"]) for (u, n), a in state.items() if a["end"] is not None}
    ledger = {(e["workUnit"], e["attempt"]): (e["costMicrousd"], e["outcome"]) for e in bundle["ledger"]}
    for k in sorted(set(logged) | set(ledger)):
        need(k in ledger, "R07", f"{k[0]} attempt {k[1]} is in the log but missing from the ledger")
        need(k in logged, "R07", f"{k[0]} attempt {k[1]} is in the ledger but the log never ran it")
        need(logged[k] == ledger[k], "R07", f"{k[0]} attempt {k[1]}: ledger says {ledger[k]}, log says {logged[k]}")

    return {"decision": "conform", "profile": PROFILE, "intent": bundle["intent"]["id"], "core": core_of(bundle),
            "records": len(records), "settledMicrousd": settled_total, "estimatedMicrousd": estimated_total,
            "verificationReservedMicrousd": verification}


def run(bundle, records):
    try:
        structure_r00(bundle)
    except Deny as d:
        return {"decision": "violation", "requirement": d.requirement, "reason": d.reason}
    try:
        return check(bundle, records)
    except Deny as d:
        # the structure held, so the core decision is known and reported next to the log's
        return {"decision": "violation", "requirement": d.requirement, "reason": d.reason, "core": core_of(bundle)}


def main(argv):
    if len(argv) != 3:
        print("usage: runtime_check.py BUNDLE.json LOG.jsonl", file=sys.stderr)
        return 2
    try:
        bundle = load(argv[1])
    except Deny as d:
        bundle = None
        result = {"decision": "violation", "requirement": "R00", "reason": f"the bundle's structure is not valid ({d.requirement}: {d.reason})"}
    except (OSError, ValueError) as exc:
        bundle = None
        result = {"decision": "violation", "requirement": "R00", "reason": f"unreadable bundle: {exc}"}
    try:
        if bundle is not None:
            structure_r00(bundle)  # R00 before the log is even opened
            with open(argv[2], encoding="utf-8") as f:
                result = run(bundle, f.read())
    except Deny as d:
        result = {"decision": "violation", "requirement": d.requirement, "reason": d.reason}
    except (OSError, ValueError) as exc:
        result = {"decision": "violation", "requirement": "R01", "reason": f"unreadable input: {exc}"}
    print(json.dumps(result))
    return 0 if result["decision"] == "conform" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
