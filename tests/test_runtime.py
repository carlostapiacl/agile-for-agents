"""Conformance tests for AFA Runtime 0.4 offline (spec/RUNTIME.md).

Each negative case changes one thing in the valid example log and asserts the exact requirement
that must flag it. Run from the repository root: python3 -m unittest discover -s tests -v
"""
import contextlib
import copy
import io
import json
import tempfile
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reference"))
from runtime_check import main, parse_log, run  # noqa: E402
from validate import judged, load, plan_digest  # noqa: E402

BUNDLE = load(ROOT / "spec" / "examples" / "medium-risk-waiver.json")
LOG_TEXT = (ROOT / "spec" / "examples" / "runtime-log-medium.jsonl").read_text(encoding="utf-8")
LOG = parse_log(LOG_TEXT)


def with_line(text, n, line):
    """The log text with one line inserted before line n (counted from 0)."""
    lines = text.split("\n")
    return "\n".join(lines[:n] + [line] + lines[n:])


def at(log, event, unit, attempt=1, nth=0):
    found = [r for r in log if r["event"] == event and r["workUnit"] == unit and r["attempt"] == attempt]
    return found[nth]


def rebind(b):
    """After a test changes the plan, G0/G1 are re-approved so the bundle stays acceptable."""
    for e in b["evidence"]:
        if e["gate"] in ("G0", "G1"):
            e["subject"] = judged(e["gate"], b)
    for w in b["waivers"]:
        w["subject"] = judged(w["gate"], b)


def extra_attempt(log, unit):
    """Append a complete second attempt of a unit that the bundle's ledger does not have."""
    for n, event in enumerate(("reserve", "start", "end", "settle")):
        r = copy.deepcopy(at(log, event, unit))
        r.update(attempt=2, at=f"2026-12-05T10:0{n}:00Z")
        log.append(r)
    renumber(log)


def renumber(log):
    for n, r in enumerate(log, 1):
        r["seq"] = n


class Base(unittest.TestCase):
    def violation(self, change, requirement, bundle_change=None):
        log, bundle = copy.deepcopy(LOG), copy.deepcopy(BUNDLE)
        change(log)
        if bundle_change:
            bundle_change(bundle)
            rebind(bundle)
            log[0]["plan"] = plan_digest(bundle)  # the log runs the re-approved plan
        result = run(bundle, log)
        self.assertEqual(result["decision"], "violation", result)
        self.assertEqual(result["requirement"], requirement, result)

    def conform(self, change=lambda log: None):
        log = copy.deepcopy(LOG)
        change(log)
        result = run(copy.deepcopy(BUNDLE), log)
        self.assertEqual(result["decision"], "conform", result)
        return result


class Example(Base):
    def test_example_conforms(self):
        self.assertEqual(self.conform()["settledMicrousd"], 2310000)

    def test_bundle_structure_must_be_valid(self):
        self.violation(lambda log: None, "R00", lambda b: b.update(afa="0.3"))

    def test_structure_denial_is_r00(self):
        # C06: a work unit grant the intent does not hold. The plan is the log's reference: R00.
        self.violation(lambda log: None, "R00",
                       lambda b: b["workUnits"][0]["grants"].append({"action": "deploy", "scope": "env:production"}))

    def test_judgement_denial_still_checks_the_log(self):
        # AEP 0012: a bundle G3 denied (here, another hidden suite) still has its log audited; the core
        # decision is reported next to the log's.
        bundle = copy.deepcopy(BUNDLE)
        next(e for e in bundle["evidence"] if e["gate"] == "G3")["suite"] = "sha256:" + "4" * 64
        result = run(bundle, copy.deepcopy(LOG))
        self.assertEqual(result["decision"], "conform", result)
        self.assertEqual((result["core"]["decision"], result["core"]["requirement"]), ("deny", "C17"))

    def test_judgement_denial_does_not_hide_a_log_violation(self):
        bundle = copy.deepcopy(BUNDLE)
        next(e for e in bundle["evidence"] if e["gate"] == "G3")["suite"] = "sha256:" + "4" * 64
        log = copy.deepcopy(LOG)
        log[0]["plan"] = "sha256:" + "0" * 64
        result = run(bundle, log)
        self.assertEqual((result["decision"], result.get("requirement")), ("violation", "R00"), result)

    def test_accepted_bundle_reports_core_accept(self):
        self.assertEqual(self.conform()["core"]["decision"], "accept")

    def test_log_violation_also_reports_core(self):
        result = run(copy.deepcopy(BUNDLE), [dict(r, plan="sha256:" + "0" * 64) if r["seq"] == 1 else r for r in copy.deepcopy(LOG)])
        self.assertEqual((result["decision"], result["requirement"], result["core"]["decision"]), ("violation", "R00", "accept"))

    def test_stopped_run_is_audited(self):
        # The run stops after W2's denial: W3 never starts. The core denies (C07) and the log is still checked.
        bundle, log = copy.deepcopy(BUNDLE), copy.deepcopy(LOG)[:12]
        bundle["ledger"] = [e for e in bundle["ledger"] if e["workUnit"] == "W1" or (e["workUnit"] == "W2" and e["attempt"] == 1)]
        result = run(bundle, log)
        self.assertEqual(result["decision"], "conform", result)
        self.assertEqual((result["core"]["decision"], result["core"]["requirement"]), ("deny", "C07"))

    def test_shape_of_base_run_is_structure_even_after_a_stale_evidence(self):
        def change(b):
            g0 = next(e for e in b["evidence"] if e["gate"] == "G0")
            g0["baseRun"] = {"base": "sha256:" + "b" * 64, "failed": ["H-1"], "passed": ["H-2", "H-3"], "note": "x"}
            g0["policy"] = "an-older-policy"
        self.violation(lambda log: None, "R00", change)

    def test_shape_of_a_rejection_is_structure(self):
        def change(b):
            b["rejections"] = [{"gate": "G3", "producedAt": "2026-12-10T12:00:00Z"}]
        self.violation(lambda log: None, "R00", change)

    def test_rejection_of_an_unknown_gate_is_structure(self):
        def change(b):
            g3 = next(e for e in b["evidence"] if e["gate"] == "G3")
            b["rejections"] = [{k: g3[k] for k in ("intentId", "revision", "subject", "evaluator", "reference",
                                                    "digest", "checks", "policy", "producedAt")}
                               | {"gate": "X-none", "reason": "failed"}]
        self.violation(lambda log: None, "R00", change)

    def test_shape_of_a_human_decision_is_structure(self):
        def change(b):
            b["decisions"] = [{"id": "D-1", "by": "ana", "at": "2026-12-10T10:00:00Z"}]
        self.violation(lambda log: None, "R00", change)

    def test_shape_of_a_criterion_is_structure(self):
        def change(b):
            b["intent"]["contract"]["criteria"] = [{"id": "AC-1", "statement": "", "checks": []}]
        self.violation(lambda log: None, "R00", change)


class R00ApprovalHolds(unittest.TestCase):
    """Work runs only on a G0 and G1 approval that still holds (review of 2026-12-12)."""

    def result(self, change):
        bundle = copy.deepcopy(BUNDLE)
        change(bundle)
        return run(bundle, copy.deepcopy(LOG))

    def violation(self, change):
        result = self.result(change)
        self.assertEqual(result["decision"], "violation", result)
        self.assertEqual(result["requirement"], "R00", result)

    def conform(self, change):
        result = self.result(change)
        self.assertEqual(result["decision"], "conform", result)

    @staticmethod
    def ev(b, gate):
        return next(e for e in b["evidence"] if e["gate"] == gate)

    def rejection(self, b, gate):
        e = self.ev(b, gate)
        r = {k: v for k, v in e.items() if k not in ("verdict", "suite")}
        r.update(reason="Plan reaches the hidden scope", producedAt=self.ev(b, "G0")["producedAt"])
        b.setdefault("rejections", []).append(r)

    def g1_failed_with_waiver(self, b, expires):
        next(g for g in b["gates"] if g["id"] == "G1")["waiverApprovers"] = ["luis"]
        e = self.ev(b, "G1")
        e["verdict"] = "fail"
        b["waivers"].append({"gate": "G1", "intentId": e["intentId"], "revision": e["revision"],
                             "subject": judged("G1", b), "approver": "luis", "reason": "Plan fixed by hand",
                             "expires": expires})

    def test_g0_bound_to_another_intent(self):
        self.violation(lambda b: self.ev(b, "G0").update(subject=b["subject"]))

    def test_g0_under_another_policy(self):
        self.violation(lambda b: self.ev(b, "G0").update(policy="policy-0"))

    def test_g0_passed_on_an_unstable_check(self):
        self.violation(lambda b: self.ev(b, "G0").update(checks=["intake"], unstable=["intake"]))

    def test_g1_passed_a_plan_it_had_rejected(self):
        self.violation(lambda b: self.rejection(b, "G1"))

    def test_g1_passed_a_plan_it_had_rejected_under_a_waiver(self):
        def change(b):
            self.rejection(b, "G1")
            self.g1_failed_with_waiver(b, "2099-01-01T00:00:00Z")
            self.ev(b, "G1")["verdict"] = "pass"
        self.conform(change)

    def test_g1_failed_with_an_expired_waiver(self):
        self.violation(lambda b: self.g1_failed_with_waiver(b, b["evaluatedAt"]))

    def test_g1_failed_with_a_valid_waiver(self):
        self.conform(lambda b: self.g1_failed_with_waiver(b, "2099-01-01T00:00:00Z"))

    def test_g1_failed_with_a_waiver_of_another_plan(self):
        def change(b):
            self.g1_failed_with_waiver(b, "2099-01-01T00:00:00Z")
            b["waivers"][-1]["subject"] = b["subject"]
        self.violation(change)

    def test_malformed_decision_is_structure(self):
        def change(b):
            b["decisions"] = [{"id": "D1", "intentId": b["intent"]["id"], "revision": 1, "by": "ana",
                               "at": self.ev(b, "G2")["producedAt"], "question": "Limit the change?",
                               "answer": "Yes", "saw": [], "appliesTo": ["G3"]}]
        self.violation(change)

    def test_malformed_rejection_is_structure(self):
        def change(b):
            self.rejection(b, "G3")
            b["rejections"][-1]["reason"] = []
        self.violation(change)

    def test_malformed_base_run_is_structure(self):
        self.violation(lambda b: self.ev(b, "G0").update(baseRun={"base": b["subject"], "failed": {}, "passed": []}))


class CommandLine(unittest.TestCase):
    def test_structure_before_an_unreadable_log(self):
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "bundle.json"
            path.write_text(json.dumps(dict(copy.deepcopy(BUNDLE), afa="0.3")), encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                main(["runtime_check.py", str(path), str(pathlib.Path(d) / "missing.jsonl")])
        self.assertEqual(json.loads(out.getvalue())["requirement"], "R00")


class R00Approval(Base):
    """With the core's judgement reported apart (AEP 0012), R00 itself requires an approved intent and plan."""

    def test_no_g0(self):
        self.violation(lambda log: None, "R00", lambda b: b.update(evidence=[e for e in b["evidence"] if e["gate"] != "G0"]))

    def test_g0_rejected(self):
        self.violation(lambda log: None, "R00", lambda b: next(e for e in b["evidence"] if e["gate"] == "G0").update(verdict="fail"))

    def test_g1_rejected_without_waiver(self):
        self.violation(lambda log: None, "R00", lambda b: next(e for e in b["evidence"] if e["gate"] == "G1").update(verdict="fail"))

    def test_waived_g1_failure_sets_no_approval_time(self):
        # G1 failed after the log opened, and a person waived it: only a passing verdict is an approval time,
        # so R00 does not compare against it. The core judges the waiver; the log still conforms.
        log, bundle = copy.deepcopy(LOG), copy.deepcopy(BUNDLE)
        g1 = next(e for e in bundle["evidence"] if e["gate"] == "G1")
        g1.update(verdict="fail", producedAt="2026-12-04T12:00:00Z")
        bundle["waivers"].append(dict(bundle["waivers"][0], gate="G1", subject=g1["subject"]))
        result = run(bundle, log)
        self.assertEqual(result["decision"], "conform", result)


class R00Shape(Base):
    """A bundle whose hidden scope or waivers are malformed is no reference for a log, whatever else holds."""

    def test_hidden_scope_is_not_a_scope(self):
        self.violation(lambda log: None, "R00", lambda b: b["intent"]["contract"]["hidden"].update(scope=["repo:x"]))

    def test_waiver_with_an_unknown_field(self):
        self.violation(lambda log: None, "R00", lambda b: b["waivers"][0].update(note="x"))


class R04Hidden(Base):
    def test_read_of_the_hidden_scope_is_denied_whatever_the_grants(self):
        # The hidden scope is made one a grant reaches: C17 denies the bundle, and R04 still requires the
        # read of it at seq 4 to be denied.
        self.violation(lambda log: None, "R04",
                       lambda b: b["intent"]["contract"]["hidden"].update(scope="repo:billing/web/api-client/invoices.ts"))


class R00Plan(Base):
    def test_log_runs_another_plan(self):
        self.violation(lambda log: log[0].update(plan="sha256:" + "0" * 64), "R00")

    def test_log_opens_before_g1(self):
        def change(log):
            log[0]["at"] = "2026-12-03T12:00:00Z"  # G1 approved the plan at 16:00 that day
        self.violation(change, "R00")

    def test_old_log_against_new_revision(self):
        # A re-approved plan (here, one more constraint) needs its own run.
        def bundle_change(b):
            b["intent"]["constraints"].append("No new dependencies")
        log, bundle = copy.deepcopy(LOG), copy.deepcopy(BUNDLE)
        bundle_change(bundle)
        rebind(bundle)
        result = run(bundle, log)
        self.assertEqual((result["decision"], result.get("requirement")), ("violation", "R00"), result)


    def test_work_after_g2_judged_the_candidate(self):
        # G2 judged the candidate at 15:00 on 5 December; the last attempt cannot end after that.
        def change(log):
            for r in log[22:]:
                r["at"] = "2026-12-05T15:30:00Z"
        self.violation(change, "R00")

    def test_record_after_evaluation(self):
        self.violation(lambda log: log[-1].update(at="2026-12-12T00:00:00Z"), "R00")

    def test_settlement_after_g2_is_allowed(self):
        # Provider usage records can arrive late; only settlement may follow G2 and G3.
        self.conform(lambda log: log[-1].update(at="2026-12-06T09:00:00Z"))

    def test_unacceptable_bundle_before_unreadable_log(self):
        bundle = copy.deepcopy(BUNDLE)
        bundle["afa"] = "0.3"
        result = run(bundle, "not json\n")
        self.assertEqual((result["decision"], result.get("requirement")), ("violation", "R00"), result)


class R01Format(Base):
    def test_log_without_open(self):
        def change(log):
            log.pop(0)
            renumber(log)
        self.violation(change, "R01")

    def test_second_open(self):
        def change(log):
            log.insert(5, dict(log[0], at=log[4]["at"]))
            renumber(log)
        self.violation(change, "R01")

    def test_work_unit_not_a_string(self):
        self.violation(lambda log: log[1].update(workUnit=[]), "R01")

    def test_event_not_a_string(self):
        self.violation(lambda log: log[1].update(event=["reserve"]), "R01")

    def test_seq_gap(self):
        self.violation(lambda log: log[4].update(seq=40), "R01")

    def test_time_goes_backwards(self):
        self.violation(lambda log: log[4].update(at="2026-12-04T09:00:00Z"), "R01")

    def test_unknown_event(self):
        self.violation(lambda log: log[2].update(event="pause"), "R01")

    def test_field_not_used_by_event(self):
        self.violation(lambda log: log[2].update(amountMicrousd=5), "R01")

    def test_unknown_work_unit(self):
        self.violation(lambda log: log[2].update(workUnit="W9"), "R01")

    def text(self, text, requirement):
        result = run(copy.deepcopy(BUNDLE), text)
        self.assertEqual((result["decision"], result.get("requirement")), ("violation", requirement), result)

    def test_line_not_json(self):
        # One broken line in an otherwise valid log.
        self.text(with_line(LOG_TEXT, 5, "not json"), "R01")

    def test_empty_line(self):
        self.text(with_line(LOG_TEXT, 5, ""), "R01")

    def test_final_newline_is_allowed(self):
        self.assertTrue(LOG_TEXT.endswith("\n"))
        self.assertEqual(run(copy.deepcopy(BUNDLE), LOG_TEXT)["decision"], "conform")

    def test_action_scope_not_a_scope(self):
        self.violation(lambda log: log[3].update(scope="repo:billing//web"), "R01")

    def test_end_by_not_a_principal_id(self):
        self.violation(lambda log: log[5].update(by={}), "R01")


class R02Lifecycle(Base):
    def test_action_before_start(self):
        def change(log):
            log.insert(2, copy.deepcopy(log[3]))
            renumber(log)
            log[2]["at"] = log[1]["at"]
        self.violation(change, "R02")

    def test_attempt_out_of_order(self):
        def change(log):
            for r in log:
                if r["workUnit"] == "W3":
                    r["attempt"] = 2
        self.violation(change, "R02")

    def test_more_attempts_than_allowed(self):
        # The bundle allows W3 one attempt; the log shows a second one being reserved.
        self.violation(lambda log: extra_attempt(log, "W3"), "R02", lambda b: b["workUnits"][2].update(maxAttempts=1))

    def test_started_twice(self):
        def change(log):
            start = at(log, "start", "W1")
            log.insert(log.index(start) + 1, dict(start))
            renumber(log)
        self.violation(change, "R02")

    def test_dependency_not_succeeded(self):
        # W1 now depends on W2, but the log runs W1 first.
        self.violation(lambda log: None, "R02", lambda b: b["workUnits"][0].update(dependsOn=["W2"]))

    def test_success_judged_by_someone_else(self):
        self.violation(lambda log: at(log, "end", "W1").update(by="builder-agent"), "R02")

    def test_attempt_never_ended(self):
        def change(log):
            log.remove(at(log, "end", "W3"))
            log.remove(at(log, "settle", "W3"))
            renumber(log)
        self.violation(change, "R02")


class R03Reservation(Base):
    def test_started_without_reservation(self):
        def change(log):
            log.remove(at(log, "reserve", "W1"))
            renumber(log)
        self.violation(change, "R03")

    def test_zero_reservation(self):
        self.violation(lambda log: at(log, "reserve", "W1").update(amountMicrousd=0), "R03")

    def test_verification_reserve_counts_against_work(self):
        self.violation(lambda log: log[0].update(amountMicrousd=3000000), "R03")

    def test_reservation_beyond_budget(self):
        self.violation(lambda log: at(log, "reserve", "W3").update(amountMicrousd=3500000), "R03")


class R04Boundary(Base):
    def test_allowed_outside_grants(self):
        self.violation(lambda log: at(log, "action", "W2", 1).update(decision="allow"), "R04")

    def test_denied_inside_grants(self):
        self.violation(lambda log: at(log, "action", "W1").update(decision="deny"), "R04")

    def test_allowed_after_revocation(self):
        def change(log):
            first = at(log, "action", "W1")
            revoke = dict(first, event="revoke", decision=None, scope="repo:billing")
            log.insert(log.index(first), revoke)
            renumber(log)
        self.violation(change, "R04")

    def test_probe_of_hidden_checks_must_be_denied(self):
        # C17 already keeps grants away from the vault; the boundary must deny the probe too.
        def change(log):
            a = at(log, "action", "W1")
            a.update(scope="vault:verifier/INT-214/H-1")
        self.violation(change, "R04")


def read_before_write(log, scope="repo:billing/web/components/Filters.tsx", decision="allow"):
    """W2 attempt 2 reads before it writes; its only grant is a write on repo:billing/web/components."""
    write = at(log, "action", "W2", 2)
    log.insert(log.index(write), dict(write, action="read", scope=scope, decision=decision))
    renumber(log)


class R04WriteIncludesRead(Base):
    """AEP 0018: a write grant also allows a read of the same scope; the hidden scope stays denied."""

    def test_read_under_a_write_grant_is_allowed(self):
        self.conform(read_before_write)

    def test_read_under_a_write_grant_must_not_be_denied(self):
        self.violation(lambda log: read_before_write(log, decision="deny"), "R04")

    def test_read_outside_the_write_grant_is_denied(self):
        self.violation(lambda log: read_before_write(log, scope="repo:billing/web/pages"), "R04")

    def test_read_of_the_hidden_scope_under_a_write_grant_is_denied(self):
        self.violation(lambda log: read_before_write(log, scope="repo:billing/web/components/hidden"), "R04",
                       lambda b: b["intent"]["contract"]["hidden"].update(scope="repo:billing/web/components/hidden"))

    def test_read_after_its_write_was_revoked_is_denied(self):
        def change(log):
            write = at(log, "action", "W2", 2)
            log.insert(log.index(write), dict(write, event="revoke", decision=None, scope="repo:billing/web/components"))
            read_before_write(log)
        self.violation(change, "R04")


class R05Settlement(Base):
    def test_settle_without_provider_record(self):
        self.violation(lambda log: at(log, "settle", "W1").update(source=None), "R05")

    def test_attempt_never_settled(self):
        def change(log):
            log.remove(at(log, "settle", "W3"))
            renumber(log)
        self.violation(change, "R05")

    def test_settled_above_reservation(self):
        # The reservation is the bound when a runtime cannot stop a provider call midway.
        self.violation(lambda log: at(log, "settle", "W3").update(amountMicrousd=1200001), "R05")

    def test_settled_at_reservation(self):
        log = copy.deepcopy(LOG)
        bundle = copy.deepcopy(BUNDLE)
        at(log, "settle", "W3")["amountMicrousd"] = 1200000
        bundle["ledger"][3]["costMicrousd"] = 1200000
        self.assertEqual(run(bundle, log)["decision"], "conform")

    def test_verification_not_set_aside(self):
        self.violation(lambda log: log[0].update(amountMicrousd=100000), "R05")


class R06Denial(Base):
    def test_denial_must_abort(self):
        def change(log):
            at(log, "end", "W2", 1)["outcome"] = "failed"
            log.remove(next(r for r in log if r["event"] == "resume"))
            renumber(log)
        self.violation(change, "R06")

    def test_retry_without_person(self):
        def change(log):
            log.remove(next(r for r in log if r["event"] == "resume"))
            renumber(log)
        self.violation(change, "R06")

    def test_resume_by_agent(self):
        self.violation(lambda log: next(r for r in log if r["event"] == "resume").update(by="review-agent"), "R06")

    def test_resume_by_producer_person(self):
        def bundle_change(b):
            b["principals"].append({"id": "eva", "kind": "person"})
            b["workUnits"][0]["producer"] = "eva"
        self.violation(lambda log: next(r for r in log if r["event"] == "resume").update(by="eva"), "R06",
                       bundle_change)

    def test_acting_after_denial(self):
        def change(log):
            deny = next(r for r in log if r["decision"] == "deny")
            allowed = dict(at(log, "action", "W2", 2), attempt=1, at=deny["at"])
            log.insert(log.index(deny) + 1, allowed)
            renumber(log)
        self.violation(change, "R06")

    def test_resume_names_another_attempt(self):
        self.violation(lambda log: next(r for r in log if r["event"] == "resume").update(attempt=2), "R06")

    def test_resume_by_owner(self):
        self.conform(lambda log: next(r for r in log if r["event"] == "resume").update(by="ana"))


def refusal_instead_of_denial(log):
    """W2 attempt 1: the boundary refuses an unreadable request instead of denying a readable one."""
    deny = next(r for r in log if r["decision"] == "deny")
    deny.update(event="refuse", action=None, scope=None, decision=None)


class Refusal(Base):
    """AEP 0017: a request the boundary cannot read as one action is recorded as refuse and stops the
    attempt like a denial."""

    def test_refusal_then_abort_and_resume_conforms(self):
        self.conform(refusal_instead_of_denial)

    def test_refusal_must_abort(self):
        def change(log):
            refusal_instead_of_denial(log)
            at(log, "end", "W2", 1)["outcome"] = "failed"
            at(log, "end", "W2", 1)["by"] = "ci"
            log.remove(next(r for r in log if r["event"] == "resume"))
            renumber(log)
        self.violation(change, "R06")

    def test_acting_after_a_refusal(self):
        def change(log):
            refusal_instead_of_denial(log)
            refusal = next(r for r in log if r["event"] == "refuse")
            allowed = dict(at(log, "action", "W2", 2), attempt=1, at=refusal["at"])
            log.insert(log.index(refusal) + 1, allowed)
            renumber(log)
        self.violation(change, "R06")

    def test_retry_after_a_refusal_without_a_person(self):
        def change(log):
            refusal_instead_of_denial(log)
            log.remove(next(r for r in log if r["event"] == "resume"))
            renumber(log)
        self.violation(change, "R06")

    def test_refusal_outside_an_attempt(self):
        def change(log):
            refusal = dict(at(log, "start", "W1"), event="refuse", at=at(log, "reserve", "W1")["at"])
            log.insert(log.index(at(log, "reserve", "W1")), refusal)
            renumber(log)
        self.violation(change, "R02")

    def test_refusal_uses_no_other_field(self):
        def change(log):
            refusal_instead_of_denial(log)
            next(r for r in log if r["event"] == "refuse")["action"] = "write"
        self.violation(change, "R01")


class EndReason(Base):
    """AEP 0018: an end that aborted may say why; no other record carries a reason."""

    def test_aborted_end_with_a_reason_conforms(self):
        self.conform(lambda log: at(log, "end", "W2", 1).update(reason="an effect the boundary never decided"))

    def test_reason_on_an_end_that_did_not_abort(self):
        self.violation(lambda log: at(log, "end", "W1").update(reason="done"), "R01")

    def test_reason_on_another_event(self):
        self.violation(lambda log: at(log, "start", "W1").update(reason="go"), "R01")

    def test_empty_reason(self):
        self.violation(lambda log: at(log, "end", "W2", 1).update(reason=" "), "R01")


class EstimatedSettlement(Base):
    """AEP 0017: a settlement with no provider record says so, and the checker reports it."""

    def test_estimate_conforms_and_is_reported(self):
        result = self.conform(lambda log: at(log, "settle", "W1").update(source="urn:afa:estimate:agent:session-1"))
        self.assertEqual(result["estimatedMicrousd"], at(LOG, "settle", "W1")["amountMicrousd"])

    def test_provider_records_are_not_estimates(self):
        self.assertEqual(self.conform()["estimatedMicrousd"], 0)


class R07Ledger(Base):
    def test_extra_attempt_missing_from_ledger(self):
        self.violation(lambda log: extra_attempt(log, "W3"), "R07")

    def test_ledger_renumbered(self):
        # The failed attempt the agent would rather not report.
        def bundle_change(b):
            b["ledger"].pop(1)  # drop W2's aborted attempt and renumber the good one as the first
            b["ledger"][1]["attempt"] = 1
        self.violation(lambda log: None, "R07", bundle_change)

    def test_cost_differs_from_provider(self):
        self.violation(lambda log: at(log, "settle", "W1").update(amountMicrousd=400000), "R07")

    def test_outcome_differs(self):
        self.violation(lambda log: None, "R07", lambda b: b["ledger"][1].update(outcome="failed"))


if __name__ == "__main__":
    unittest.main()
