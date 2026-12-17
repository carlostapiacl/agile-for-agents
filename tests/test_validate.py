"""Conformance tests for AFA Core 0.4 offline (spec/CORE.md).

Each negative case changes one thing in a valid example and asserts the exact requirement that
must deny it. Run from the repository root: python3 -m unittest discover -s tests -v
"""
import copy
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reference"))
from validate import Deny, judged, load, loads, main, unique_keys, validate  # noqa: E402

EXAMPLES = ROOT / "spec" / "examples"
LOW = load(EXAMPLES / "low-risk.json")
MEDIUM = load(EXAMPLES / "medium-risk-waiver.json")
HIGH = load(EXAMPLES / "high-risk.json")


def evidence(b, gate):
    return next(e for e in b["evidence"] if e["gate"] == gate)


def gate(b, gid):
    return next(g for g in b["gates"] if g["id"] == gid)


def bind(b):
    """Re-bind G0 and G1 evidence and every waiver to what they judge now.

    Models a caller that obtained fresh approvals after the change, so a test reaches the rule it
    names instead of failing on a stale G0 or G1 binding. Tests of staleness pass bind=False.
    """
    for e in b.get("evidence", []):
        if isinstance(e, dict) and e.get("gate") in ("G0", "G1"):
            e["subject"] = judged(e["gate"], b)
    intent = b.get("intent", {})
    for w in b.get("waivers", []):
        if isinstance(w, dict) and isinstance(w.get("gate"), str):
            w.update(intentId=intent.get("id"), revision=intent.get("revision"), subject=judged(w["gate"], b))


class Base(unittest.TestCase):
    def deny(self, base, change, requirement, rebind=True):
        b = copy.deepcopy(base)
        change(b)
        if rebind:
            try:
                bind(b)
            except (KeyError, TypeError, AttributeError):
                pass  # a malformed bundle stays as the test left it
        result = validate(b)
        self.assertEqual(result["decision"], "deny", result)
        self.assertEqual(result["requirement"], requirement, result)

    def accept(self, base, change=lambda b: None):
        b = copy.deepcopy(base)
        change(b)
        bind(b)
        result = validate(b)
        self.assertEqual(result["decision"], "accept", result)
        return result


class Examples(Base):
    def test_all_examples_accept(self):
        for path in sorted(EXAMPLES.glob("*.json")):
            with self.subTest(path.name):
                self.assertEqual(validate(load(path))["decision"], "accept")

    def test_accept_reports_spend_including_failures(self):
        self.assertEqual(self.accept(LOW)["spentMicrousd"], 310000 + 280000 + 190000)

    def test_accept_reports_waivers(self):
        self.assertEqual(self.accept(MEDIUM)["waived"], ["X-accessibility"])


class C01Format(Base):
    def test_unknown_version(self):
        self.deny(LOW, lambda b: b.update(afa="1.0"), "C01")

    def test_unknown_field(self):
        self.deny(LOW, lambda b: b.update(approved=True), "C01")

    def test_missing_field(self):
        self.deny(LOW, lambda b: b.pop("ledger"), "C01")

    def test_unknown_nested_field(self):
        self.deny(LOW, lambda b: b["intent"].update(priority="p1"), "C01")

    def test_bad_time(self):
        self.deny(LOW, lambda b: b.update(evaluatedAt="yesterday"), "C01")

    def test_impossible_time(self):
        self.deny(LOW, lambda b: b.update(evaluatedAt="2026-02-30T00:00:00Z"), "C01")

    def test_malformed_subject(self):
        self.deny(LOW, lambda b: b.update(subject="main"), "C01")

    def test_not_an_object(self):
        result = validate([])
        self.assertEqual((result["decision"], result["requirement"]), ("deny", "C01"))

    def test_duplicate_json_key(self):
        with self.assertRaises(Deny) as ctx:
            json.loads('{"afa":"0.2","afa":"9"}', object_pairs_hook=unique_keys)
        self.assertEqual(ctx.exception.requirement, "C01")


    def test_nan_is_not_json(self):
        with self.assertRaises(Deny) as ctx:
            loads('{"limitMicrousd": NaN}')
        self.assertEqual(ctx.exception.requirement, "C01")

    def test_deep_nesting(self):
        with self.assertRaises(Deny) as ctx:
            loads("[" * 1200 + "0" + "]" * 1200)
        self.assertEqual(ctx.exception.requirement, "C01")

    def test_lone_surrogate(self):
        # No UTF-8 form, so no digest: refused as not I-JSON, by the library and the command line alike.
        self.deny(LOW, lambda b: b["intent"].update(outcome="Fix \ud800 search"), "C01", rebind=False)

    def test_lone_surrogate_in_text_no_digest_covers(self):
        # A waiver reason is in no digest; the library refuses it like the command line does.
        self.deny(MEDIUM, lambda b: b["waivers"][0].update(reason="Third-party \udc00 picker"), "C01")

    def test_leap_second(self):
        # AFA times have seconds 00-59: no leap second, so every implementation compares them the same way.
        self.deny(LOW, lambda b: b.update(evaluatedAt="2016-12-31T23:59:60Z"), "C01")

    def test_non_ascii_digits_in_time(self):
        self.deny(LOW, lambda b: b.update(evaluatedAt="\uff12\uff10\uff12\uff16-12-11T15:00:00Z"), "C01")


class C02Intent(Base):
    def test_empty_outcome(self):
        self.deny(LOW, lambda b: b["intent"].update(outcome="  "), "C02")

    def test_no_scope(self):
        self.deny(LOW, lambda b: b["intent"].update(scope=[]), "C02")

    def test_blank_non_goal(self):
        self.deny(LOW, lambda b: b["intent"]["nonGoals"].append(" "), "C02")

    def test_context_not_uri(self):
        self.deny(LOW, lambda b: b["intent"]["context"].append("the wiki"), "C02")

    def test_duplicate_visible_check(self):
        self.deny(LOW, lambda b: b["intent"]["contract"]["visible"].append("V-suite"), "C02")

    def test_revision_zero(self):
        self.deny(LOW, lambda b: b["intent"].update(revision=0), "C02")

    def test_revision_bool(self):
        self.deny(LOW, lambda b: b["intent"].update(revision=True), "C02")

    def test_unknown_risk(self):
        self.deny(LOW, lambda b: b["intent"].update(risk="critical"), "C02")

    def test_negative_budget(self):
        self.deny(LOW, lambda b: b["intent"]["budget"].update(limitMicrousd=-1), "C02")

    def test_float_budget(self):
        self.deny(LOW, lambda b: b["intent"]["budget"].update(limitMicrousd=2.5), "C02")

    def test_unknown_contract_field(self):
        self.deny(LOW, lambda b: b["intent"]["contract"].update(evidence=[]), "C01")

    def test_release_gate_in_acceptance(self):
        self.deny(LOW, lambda b: b["intent"]["requiredGates"].append("G4"), "C02")

    def test_unknown_gate_name(self):
        self.deny(LOW, lambda b: b["intent"]["requiredGates"].append("G9"), "C02")

    def test_duplicate_required_gate(self):
        self.deny(LOW, lambda b: b["intent"]["requiredGates"].append("G0"), "C02")


    def test_budget_above_json_safe_integer(self):
        self.deny(LOW, lambda b: b["intent"]["budget"].update(limitMicrousd=2 ** 53), "C02")


class C03RiskMinimum(Base):
    def test_low_without_g3(self):
        self.deny(LOW, lambda b: b["intent"]["requiredGates"].remove("G3"), "C03")

    def test_medium_without_g1(self):
        self.deny(MEDIUM, lambda b: b["intent"]["requiredGates"].remove("G1"), "C03")

    def test_raising_risk_requires_g1(self):
        self.deny(LOW, lambda b: b["intent"].update(risk="medium"), "C03")


class C04Principals(Base):
    def test_case_insensitive_duplicate(self):
        self.deny(LOW, lambda b: b["principals"].append({"id": "Builder-Agent", "kind": "agent"}), "C04")

    def test_undeclared_producer(self):
        self.deny(LOW, lambda b: b["workUnits"][0].update(producer="ghost"), "C04")

    def test_owner_is_agent(self):
        self.deny(LOW, lambda b: b["intent"].update(owner="builder-agent"), "C04")

    def test_unknown_kind(self):
        self.deny(LOW, lambda b: b["principals"][0].update(kind="team"), "C04")


class C05Plan(Base):
    def test_no_work_units(self):
        def change(b):
            b["workUnits"] = []
            b["ledger"] = []
        self.deny(LOW, change, "C05")

    def test_duplicate_work_unit(self):
        self.deny(LOW, lambda b: b["workUnits"].append(copy.deepcopy(b["workUnits"][0])), "C05")

    def test_missing_dependency(self):
        self.deny(LOW, lambda b: b["workUnits"][1].update(dependsOn=["W9"]), "C05")

    def test_cycle(self):
        self.deny(LOW, lambda b: b["workUnits"][0].update(dependsOn=["W2"]), "C05")

    def test_self_dependency(self):
        self.deny(LOW, lambda b: b["workUnits"][0].update(dependsOn=["W1"]), "C05")

    def test_system_as_producer(self):
        self.deny(LOW, lambda b: b["workUnits"][0].update(producer="ci"), "C05")


class C06Authority(Base):
    def test_sub_scope_is_allowed(self):
        self.accept(LOW)  # W1 writes repo:notes-app/src/export under repo:notes-app/src

    def test_wider_scope(self):
        self.deny(LOW, lambda b: b["workUnits"][0]["grants"].append({"action": "write", "scope": "repo:notes-app"}), "C06")

    def test_sibling_prefix_is_not_a_sub_scope(self):
        self.deny(LOW, lambda b: b["workUnits"][0]["grants"].append({"action": "write", "scope": "repo:notes-app/srcx"}), "C06")

    def test_new_action(self):
        self.deny(LOW, lambda b: b["workUnits"][1]["grants"].append({"action": "deploy", "scope": "repo:notes-app"}), "C06")

    def test_duplicate_grant_differing_in_case(self):
        self.deny(LOW, lambda b: b["authority"]["grants"].append(
            dict(b["authority"]["grants"][0], scope=b["authority"]["grants"][0]["scope"].upper())), "C06")

    def test_duplicate_grant(self):
        self.deny(LOW, lambda b: b["authority"]["grants"].append({"action": "read", "scope": "repo:notes-app"}), "C06")

    def test_empty_scope_segment(self):
        self.deny(LOW, lambda b: b["workUnits"][0]["grants"].append({"action": "write", "scope": "repo:notes-app/src/"}), "C06")


class C07Cost(Base):
    def test_over_budget(self):
        self.deny(LOW, lambda b: b["intent"]["budget"].update(limitMicrousd=779999), "C07")

    def test_failures_count_toward_budget(self):
        # Work 780000 and verification 150000: without the failed attempt (310000) it fits 700000.
        self.deny(LOW, lambda b: b["intent"]["budget"].update(limitMicrousd=700000), "C07")

    def test_too_many_attempts(self):
        self.deny(LOW, lambda b: b["workUnits"][0].update(maxAttempts=1), "C07")

    def test_verification_cost_counts(self):
        # Running G3 costs money too; work alone (780000) fits the 2000000 limit, work and G3 do not.
        self.deny(LOW, lambda b: b["verificationCosts"][0].update(costMicrousd=1300000), "C07")

    def test_verification_cost_bad_gate(self):
        self.deny(LOW, lambda b: b["verificationCosts"].append({"gate": "review", "costMicrousd": 1}), "C07")

    def test_attempt_gap(self):
        self.deny(LOW, lambda b: b["ledger"][1].update(attempt=3), "C07")

    def test_last_attempt_failed(self):
        self.deny(LOW, lambda b: b["ledger"][2].update(outcome="failed"), "C07")

    def test_work_unit_without_attempts(self):
        self.deny(LOW, lambda b: b["ledger"].pop(), "C07")

    def test_unknown_work_unit(self):
        self.deny(LOW, lambda b: b["ledger"].append({"workUnit": "W9", "attempt": 1, "costMicrousd": 0, "outcome": "succeeded"}), "C07")

    def test_negative_cost(self):
        self.deny(LOW, lambda b: b["ledger"][0].update(costMicrousd=-5), "C07")

    def test_unknown_outcome(self):
        self.deny(LOW, lambda b: b["ledger"][0].update(outcome="partial"), "C07")


class C08Gates(Base):
    def test_required_gate_undefined(self):
        self.deny(LOW, lambda b: b["gates"].pop(), "C08")

    def test_gate_without_evaluator(self):
        self.deny(LOW, lambda b: gate(b, "G2").update(evaluators=[]), "C08")

    def test_duplicate_gate(self):
        self.deny(LOW, lambda b: b["gates"].append(copy.deepcopy(b["gates"][0])), "C08")


class C09Evidence(Base):
    def test_stale_revision(self):
        self.deny(LOW, lambda b: b["intent"].update(revision=2), "C09")

    def test_other_subject(self):
        self.deny(LOW, lambda b: b.update(subject="sha256:" + "b" * 64), "C09")

    def test_other_intent(self):
        self.deny(LOW, lambda b: evidence(b, "G3").update(intentId="INT-999"), "C09")

    def test_unauthorised_evaluator(self):
        self.deny(LOW, lambda b: evidence(b, "G3").update(evaluator="ana"), "C09")

    def test_unknown_verdict(self):
        self.deny(LOW, lambda b: evidence(b, "G3").update(verdict="looks good"), "C09")

    def test_reference_not_uri(self):
        self.deny(LOW, lambda b: evidence(b, "G3").update(reference="trust me"), "C09")

    def test_reference_bad_percent_escape(self):
        self.deny(LOW, lambda b: evidence(b, "G3").update(reference="https://ci.example.org/%ZZ"), "C09")

    def test_reference_control_character(self):
        self.deny(LOW, lambda b: evidence(b, "G3").update(reference="urn:x\u0000"), "C09")

    def test_plan_changed_after_g1(self):
        # Same intent revision, a different plan: the G1 approval no longer applies.
        self.deny(MEDIUM, lambda b: b["workUnits"][-1].update(maxAttempts=2), "C09", rebind=False)

    def test_planner_changed_after_g1(self):
        def change(b):
            b["principals"].append({"id": "other-planner", "kind": "agent"})
            b["planner"] = "other-planner"
        self.deny(MEDIUM, change, "C09", rebind=False)

    def test_scope_edited_without_new_revision(self):
        # Scope, non-goals, constraints and contract are part of what G0 judged.
        self.deny(MEDIUM, lambda b: b["intent"]["nonGoals"].pop(), "C09", rebind=False)

    def test_hidden_suite_swapped_without_new_revision(self):
        def change(b):
            b["intent"]["contract"]["hidden"]["suite"] = "sha256:" + "2" * 64
            evidence(b, "G3")["suite"] = "sha256:" + "2" * 64
        self.deny(MEDIUM, change, "C09", rebind=False)

    def test_evidence_under_other_policy(self):
        self.deny(LOW, lambda b: evidence(b, "G2").update(policy="policy-2026-11"), "C09")

    def test_evidence_dated_after_evaluation(self):
        self.deny(LOW, lambda b: evidence(b, "G2").update(producedAt="2026-12-12T00:00:00Z"), "C09")

    def test_suite_on_non_g3_evidence(self):
        self.deny(LOW, lambda b: evidence(b, "G2").update(suite="sha256:" + "3" * 64), "C09")

    def test_g3_without_suite(self):
        self.deny(LOW, lambda b: evidence(b, "G3").update(suite=None), "C09")

    def test_grants_changed_after_g1(self):
        self.deny(MEDIUM, lambda b: b["authority"]["grants"].append({"action": "deploy", "scope": "prod"}),
                  "C09", rebind=False)

    def test_intent_changed_without_new_revision(self):
        # G0 judged the intent as written; editing it in place makes that evidence stale.
        self.deny(MEDIUM, lambda b: b["intent"].update(outcome="Something else"), "C09", rebind=False)

    def test_g1_bound_to_subject_instead_of_plan(self):
        self.deny(MEDIUM, lambda b: evidence(b, "G1").update(subject=b["subject"]), "C09", rebind=False)

    def test_bad_digest(self):
        self.deny(LOW, lambda b: evidence(b, "G3").update(digest="md5:abc"), "C09")

    def test_duplicate_evidence(self):
        self.deny(LOW, lambda b: b["evidence"].append(copy.deepcopy(b["evidence"][0])), "C09")

    def test_evidence_for_undefined_gate(self):
        self.deny(LOW, lambda b: evidence(b, "G3").update(gate="X-ghost"), "C09")


class C10FailClosed(Base):
    def test_missing_required_evidence(self):
        self.deny(LOW, lambda b: b["evidence"].remove(evidence(b, "G3")), "C10")

    def test_failing_required_gate(self):
        self.deny(LOW, lambda b: evidence(b, "G2").update(verdict="fail"), "C10")

    def test_failing_optional_gate_still_denies(self):
        self.deny(MEDIUM, lambda b: b.update(waivers=[]), "C10")


class C11Separation(Base):
    def test_self_acceptance(self):
        def change(b):
            gate(b, "G3")["evaluators"].append("builder-agent")
            evidence(b, "G3")["evaluator"] = "builder-agent"
        self.deny(LOW, change, "C11")

    def test_self_acceptance_case_variant(self):
        def change(b):
            gate(b, "G3")["evaluators"].append("BUILDER-AGENT")
            evidence(b, "G3")["evaluator"] = "BUILDER-AGENT"
        self.deny(LOW, change, "C11")

    def test_medium_g1_by_agent(self):
        # An agent that neither planned nor produced: denied only because medium G1 needs a person.
        def change(b):
            gate(b, "G1")["evaluators"].append("review-agent")
            evidence(b, "G1")["evaluator"] = "review-agent"
        self.deny(MEDIUM, change, "C11")

    def test_g1_by_producing_person(self):
        self.deny(HIGH, lambda b: b["workUnits"][0].update(producer="luis"), "C11")

    def test_high_g3_by_agent(self):
        def change(b):
            b["principals"].append({"id": "review-agent", "kind": "agent"})
            gate(b, "G3")["evaluators"].append("review-agent")
            evidence(b, "G3")["evaluator"] = "review-agent"
        self.deny(HIGH, change, "C11")

    def test_high_g0_not_owner(self):
        def change(b):
            gate(b, "G0")["evaluators"].append("luis")
            evidence(b, "G0")["evaluator"] = "luis"
        self.deny(HIGH, change, "C11")

    def test_medium_g0_not_owner(self):
        def change(b):
            gate(b, "G0")["evaluators"].append("luis")
            evidence(b, "G0")["evaluator"] = "luis"
        self.deny(MEDIUM, change, "C11")

    def test_low_g0_automatic_is_fine(self):
        self.accept(LOW)  # G0 decided by intake-check, a system

    def test_low_g3_by_independent_agent_is_fine(self):
        self.accept(LOW)

    def test_g2_by_producer(self):
        # A producer's own report that "tests pass" is not G2 evidence (method, chapter 4).
        def change(b):
            gate(b, "G2")["evaluators"].append("builder-agent")
            evidence(b, "G2")["evaluator"] = "builder-agent"
        self.deny(HIGH, change, "C11")

    def test_g3_by_system(self):
        # G3 is a person or an independent reviewer agent; a script is G2, not acceptance.
        def change(b):
            gate(b, "G3")["evaluators"].append("ci")
            evidence(b, "G3")["evaluator"] = "ci"
        self.deny(LOW, change, "C11")


class C12Waivers(Base):
    WAIVER = {"gate": "G2", "approver": "ana", "reason": "Known flaky check, fixed in INT-102",
              "expires": "2027-01-01T00:00:00Z"}

    def with_waiver(self, b, **kw):
        b["waivers"].append(dict(self.WAIVER, **kw))

    def test_low_may_waive_failing_g2(self):
        def change(b):
            evidence(b, "G2")["verdict"] = "fail"
            self.with_waiver(b)
        self.assertEqual(self.accept(LOW, change)["waived"], ["G2"])

    def test_g3_never_waivable(self):
        def change(b):
            gate(b, "G3")["waiverApprovers"].append("ana")
            self.with_waiver(b, gate="G3")
        self.deny(LOW, change, "C12")

    def test_g0_never_waivable(self):
        def change(b):
            gate(b, "G0")["waiverApprovers"].append("ana")
            self.with_waiver(b, gate="G0")
        self.deny(LOW, change, "C12")

    def test_medium_cannot_waive_g2(self):
        def change(b):
            gate(b, "G2")["waiverApprovers"].append("luis")
            self.with_waiver(b, approver="luis")
        self.deny(MEDIUM, change, "C12")

    def test_high_cannot_waive_custom_gate(self):
        def change(b):
            gate(b, "X-security-review")["waiverApprovers"].append("luis")
            self.with_waiver(b, gate="X-security-review", approver="luis")
        self.deny(HIGH, change, "C12")

    def test_expired(self):
        self.deny(LOW, lambda b: self.with_waiver(b, expires="2026-12-01T00:00:00Z"), "C12")

    def test_unauthorised_approver(self):
        def change(b):
            b["principals"].append({"id": "pedro", "kind": "person"})
            self.with_waiver(b, approver="pedro")
        self.deny(LOW, change, "C12")

    def test_agent_approver(self):
        def change(b):
            gate(b, "G2")["waiverApprovers"].append("review-agent")
            self.with_waiver(b, approver="review-agent")
        self.deny(LOW, change, "C12")

    def test_producer_approver(self):
        def change(b):
            b["workUnits"][0]["producer"] = "ana"
            self.with_waiver(b)
        self.deny(LOW, change, "C12")

    def test_empty_reason(self):
        self.deny(LOW, lambda b: self.with_waiver(b, reason=""), "C12")

    def test_blank_reason(self):
        self.deny(LOW, lambda b: self.with_waiver(b, reason="   "), "C12")

    def test_waiver_reused_on_another_subject(self):
        # An authentic, unexpired waiver signed for one subject does not carry to the next one.
        def change(b):
            b["subject"] = "sha256:" + "1" * 64
            for e in b["evidence"]:
                if e["gate"] not in ("G0", "G1"):
                    e["subject"] = b["subject"]
        self.deny(MEDIUM, change, "C12", rebind=False)

    def test_waiver_from_another_revision(self):
        def change(b):
            b["waivers"][0]["revision"] = 1
        self.deny(MEDIUM, change, "C12", rebind=False)

    def test_medium_g1_waived_without_evidence(self):
        # Permitted: whoever signs the waiver approves the plan (method, chapter 3).
        def change(b):
            b["evidence"].remove(evidence(b, "G1"))
            gate(b, "G1")["waiverApprovers"].append("luis")
            b["waivers"].append({"gate": "G1", "approver": "luis", "reason": "Approver on leave; plan reviewed by luis",
                                 "expires": "2027-01-01T00:00:00Z"})
        self.accept(MEDIUM, change)

    def test_duplicate_waiver(self):
        def change(b):
            self.with_waiver(b)
            self.with_waiver(b)
        self.deny(LOW, change, "C12")


class C15CapabilityFloor(Base):
    def test_risk_below_floor(self):
        self.deny(LOW, lambda b: b["capability"].update(riskFloor="medium"), "C15")

    def test_risk_equal_to_floor(self):
        self.accept(HIGH)  # high intent on a capability whose floor is high

    def test_risk_above_floor(self):
        self.accept(MEDIUM)  # medium intent, floor low

    def test_unknown_floor(self):
        self.deny(LOW, lambda b: b["capability"].update(riskFloor="none"), "C15")

    def test_duplicate_regression_check(self):
        self.deny(HIGH, lambda b: b["capability"]["regressionChecks"].append("REG-4"), "C15")

    def test_missing_capability_field(self):
        self.deny(LOW, lambda b: b["capability"].pop("objective"), "C01")

    def test_floor_checked_before_principals(self):
        def change(b):
            b["capability"]["riskFloor"] = "high"
            b["principals"].append({"id": "ANA", "kind": "person"})
        self.deny(LOW, change, "C15")


class C16RegressionCoverage(Base):
    def test_g3_skipped_regression_check(self):
        self.deny(HIGH, lambda b: evidence(b, "G3")["checks"].remove("REG-4"), "C16")

    def test_new_regression_check_not_run(self):
        self.deny(MEDIUM, lambda b: b["capability"]["regressionChecks"].append("REG-1"), "C16")

    def test_regression_check_run_by_g3(self):
        def change(b):
            b["capability"]["regressionChecks"].append("REG-1")
            evidence(b, "G3")["checks"].append("REG-1")
        self.accept(MEDIUM, change)

    def test_regression_check_run_by_other_gate_does_not_count(self):
        def change(b):
            b["capability"]["regressionChecks"].append("REG-1")
            evidence(b, "G2")["checks"].append("REG-1")
        self.deny(MEDIUM, change, "C16")

    def test_duplicate_check_in_evidence(self):
        self.deny(HIGH, lambda b: evidence(b, "G3")["checks"].append("H-1"), "C09")


class C05WorkUnitContracts(Base):
    def test_unit_evaluated_by_its_producer(self):
        self.deny(LOW, lambda b: b["workUnits"][0].update(evaluator="builder-agent"), "C05")

    def test_zero_max_attempts(self):
        self.deny(LOW, lambda b: b["workUnits"][0].update(maxAttempts=0), "C05")

    def test_output_produced_twice(self):
        # W2 also claims W1's output; W3, which depends on both, cannot tell which one it gets.
        self.deny(MEDIUM, lambda b: b["workUnits"][1]["outputs"].append("api-client-filters"), "C05")

    def test_input_from_unit_it_does_not_depend_on(self):
        # W3 needs what W1 produces, so it must depend on W1: inputs make the edges honest.
        self.deny(MEDIUM, lambda b: b["workUnits"][2]["dependsOn"].remove("W1"), "C05")

    def test_external_input_is_fine(self):
        self.accept(LOW, lambda b: b["workUnits"][0]["inputs"].append("notes-schema-v4"))

    def test_planner_must_be_agent_or_person(self):
        self.deny(LOW, lambda b: b.update(planner="ci"), "C05")

    def test_undeclared_planner(self):
        self.deny(LOW, lambda b: b.update(planner="ghost"), "C04")


class C11Planner(Base):
    def test_g3_by_the_planner(self):
        # The planner is not a producer of any unit, but it shaped the work: not independent.
        def change(b):
            gate(b, "G3")["evaluators"].append("planner-agent")
            evidence(b, "G3")["evaluator"] = "planner-agent"
        self.deny(MEDIUM, change, "C11")

    def test_g1_by_the_planner_person(self):
        # Nobody approves their own plan.
        self.deny(HIGH, lambda b: b.update(planner="luis"), "C11")


class C12Planner(Base):
    def test_waiver_by_the_planner(self):
        def change(b):
            b["planner"] = "ana"
            evidence(b, "G2")["verdict"] = "fail"
            b["waivers"].append({"gate": "G2", "approver": "ana", "reason": "Known flaky check",
                                 "expires": "2027-01-01T00:00:00Z"})
        self.deny(LOW, change, "C12")


class C15CapabilityLink(Base):
    def test_bundle_carries_another_capability(self):
        # The intent names the capability it changes; a bundle cannot swap in a laxer record.
        self.deny(MEDIUM, lambda b: b["capability"].update(id="CAP-8"), "C15")

    def test_capability_revision_zero(self):
        self.deny(LOW, lambda b: b["capability"].update(revision=0), "C15")


class C17HiddenChecks(Base):
    def hidden(self, b):
        return b["intent"]["contract"]["hidden"]

    def test_no_hidden_check(self):
        self.deny(LOW, lambda b: self.hidden(b).update(checks=[]), "C17")

    def test_check_both_visible_and_hidden(self):
        self.deny(LOW, lambda b: b["intent"]["contract"]["visible"].append("H-1"), "C17")

    def test_held_by_the_producer(self):
        self.deny(LOW, lambda b: self.hidden(b).update(holder="builder-agent"), "C17")

    def test_held_by_the_planner(self):
        self.deny(MEDIUM, lambda b: self.hidden(b).update(holder="planner-agent"), "C17")

    def test_grant_on_an_ancestor_of_the_hidden_scope(self):
        def change(b):
            b["authority"]["grants"].append({"action": "read", "scope": "vault:verifier"})
            b["workUnits"][0]["grants"].append({"action": "read", "scope": "vault:verifier"})
        self.deny(LOW, change, "C17")

    def test_grant_inside_the_hidden_scope(self):
        def change(b):
            b["authority"]["grants"].append({"action": "read", "scope": "vault:verifier/INT-101/H-1"})
            b["workUnits"][0]["grants"].append({"action": "read", "scope": "vault:verifier/INT-101/H-1"})
        self.deny(LOW, change, "C17")

    def test_g3_ran_another_suite(self):
        self.deny(LOW, lambda b: evidence(b, "G3").update(suite="sha256:" + "4" * 64), "C17")

    def test_g3_skipped_a_hidden_check(self):
        self.deny(LOW, lambda b: evidence(b, "G3")["checks"].remove("H-2"), "C17")


class AEP0012Evidence(Base):
    """Optional evidence fields: unstable checks, the G0 base run of the hidden checks, G3 findings."""

    def base_run(self, b, failed=("H-1", "H-2"), passed=()):
        evidence(b, "G0")["baseRun"] = {"base": "sha256:" + "b" * 64, "failed": list(failed), "passed": list(passed)}

    def test_absent_fields_change_nothing(self):
        self.accept(LOW)

    def test_base_run_accepts(self):
        self.accept(LOW, lambda b: self.base_run(b, failed=["H-1"], passed=["H-2"]))

    def test_base_run_has_unknown_field(self):
        def change(b):
            self.base_run(b)
            evidence(b, "G0")["baseRun"]["note"] = "x"
        self.deny(LOW, change, "C01")

    def test_base_run_outside_g0(self):
        self.deny(LOW, lambda b: evidence(b, "G2").update(baseRun={"base": "sha256:" + "b" * 64, "failed": ["H-1"], "passed": []}), "C09")

    def test_base_run_check_both_failed_and_passed(self):
        self.deny(LOW, lambda b: self.base_run(b, failed=["H-1", "H-2"], passed=["H-2"]), "C09")

    def test_base_run_does_not_cover_a_hidden_check(self):
        self.deny(LOW, lambda b: self.base_run(b, failed=["H-1"]), "C17")

    def test_base_run_names_a_check_that_is_not_hidden(self):
        self.deny(LOW, lambda b: self.base_run(b, failed=["H-1", "H-2", "H-9"]), "C17")

    def test_every_hidden_check_passes_on_the_base(self):
        # A refactor: every hidden check guards behaviour that must not change, so all pass on the base.
        # The base run records that; it does not deny it (only a check of new behaviour must fail there).
        self.accept(LOW, lambda b: self.base_run(b, failed=[], passed=["H-1", "H-2"]))

    def test_unstable_check_not_run(self):
        self.deny(LOW, lambda b: evidence(b, "G3").update(unstable=["H-9"]), "C09")

    def test_gate_passes_on_an_unstable_check(self):
        self.deny(LOW, lambda b: evidence(b, "G3").update(unstable=["H-1"]), "C10")

    def test_empty_unstable_accepts(self):
        self.accept(LOW, lambda b: evidence(b, "G3").update(unstable=[]))

    def test_findings_outside_g3(self):
        self.deny(LOW, lambda b: evidence(b, "G2").update(findings=["E-1"]), "C09")

    def test_g3_passes_with_a_failing_finding(self):
        self.deny(LOW, lambda b: evidence(b, "G3").update(findings=["E-1"]), "C17")

    def test_finding_is_a_contract_check(self):
        self.deny(LOW, lambda b: evidence(b, "G3").update(findings=["H-1"]), "C09")

    def test_failing_g3_with_finding_denies_as_failed_gate(self):
        self.deny(LOW, lambda b: evidence(b, "G3").update(verdict="fail", findings=["E-1"]), "C10")


class AEP0018Attestation(Base):
    """Optional attestation on evidence: how a verifier that can reach the signer checks it. Form only."""

    SIGNER = "https://github.com/example/billing/.github/workflows/g2.yml"

    def test_attestation_accepts(self):
        self.accept(LOW, lambda b: evidence(b, "G2").update(attestation={"type": "sigstore-provenance", "signer": self.SIGNER}))

    def test_attestation_has_unknown_field(self):
        self.deny(LOW, lambda b: evidence(b, "G2").update(
            attestation={"type": "sigstore-provenance", "signer": self.SIGNER, "bundle": "x"}), "C01")

    def test_attestation_misses_its_signer(self):
        self.deny(LOW, lambda b: evidence(b, "G2").update(attestation={"type": "sigstore-provenance"}), "C01")

    def test_attestation_is_not_an_object(self):
        self.deny(LOW, lambda b: evidence(b, "G2").update(attestation="sigstore-provenance"), "C01")

    def test_attestation_signer_is_not_a_uri(self):
        self.deny(LOW, lambda b: evidence(b, "G2").update(attestation={"type": "sigstore-provenance", "signer": "g2.yml"}), "C09")

    def test_attestation_type_is_not_an_identifier(self):
        self.deny(LOW, lambda b: evidence(b, "G2").update(attestation={"type": "", "signer": self.SIGNER}), "C09")


class AEP0013Rejections(Base):
    """Optional rejection history: earlier failing verdicts of a gate, which a later re-run cannot hide."""

    def rejection(self, b, gid="G3", **over):
        e = evidence(b, gid)
        r = {"gate": gid, "intentId": e["intentId"], "revision": e["revision"],
             "subject": "sha256:" + "c" * 64, "evaluator": e["evaluator"],
             "reference": e["reference"] + "-rejected", "digest": "sha256:" + "d" * 64,
             "checks": ["H-1"], "policy": e["policy"], "producedAt": "2026-12-10T12:00:00Z",
             "reason": "H-1 failed twice on the subject"}
        r.update(over)
        b.setdefault("rejections", []).append(r)
        return r

    def test_absent_history_changes_nothing(self):
        self.accept(LOW, lambda b: b.update(rejections=[]))

    def test_rejection_of_an_earlier_subject_accepts(self):
        self.accept(LOW, lambda b: self.rejection(b))

    def test_rejection_has_unknown_field(self):
        self.deny(LOW, lambda b: self.rejection(b, verdict="fail"), "C01")

    def test_rejection_missing_reason(self):
        self.deny(LOW, lambda b: self.rejection(b).pop("reason"), "C01")

    def test_rejections_not_an_array(self):
        self.deny(LOW, lambda b: b.update(rejections={}), "C01")

    def test_rejection_of_an_unknown_gate(self):
        self.deny(LOW, lambda b: self.rejection(b, gate="X-none"), "C09")

    def test_rejection_of_another_intent(self):
        self.deny(LOW, lambda b: self.rejection(b, intentId="INT-999"), "C09")

    def test_rejection_of_a_later_revision(self):
        self.deny(LOW, lambda b: self.rejection(b, revision=2), "C09")

    def test_rejection_by_an_unauthorised_evaluator(self):
        self.deny(LOW, lambda b: self.rejection(b, evaluator="ci"), "C09")

    def test_rejection_with_empty_reason(self):
        self.deny(LOW, lambda b: self.rejection(b, reason="  "), "C09")

    def test_rejection_with_bad_subject(self):
        self.deny(LOW, lambda b: self.rejection(b, subject="sha256:XYZ"), "C09")

    def test_rejection_dated_after_the_deciding_evidence(self):
        self.deny(LOW, lambda b: self.rejection(b, producedAt="2026-12-10T17:00:00Z"), "C09")

    def test_rejection_dated_after_the_evaluation(self):
        # No G3 evidence yet, so only the evaluation time bounds the rejection (C09 comes before C10).
        def change(b):
            self.rejection(b, producedAt="2026-12-12T00:00:00Z")
            b["evidence"] = [e for e in b["evidence"] if e["gate"] != "G3"]
        self.deny(LOW, change, "C09")

    def test_gate_passes_the_subject_it_rejected(self):
        # The roulette: the same subject, revision and policy, rejected and then passed by a re-run.
        self.deny(LOW, lambda b: self.rejection(b, subject=b["subject"]), "C10")

    def test_rejection_under_another_policy_does_not_bind(self):
        self.accept(LOW, lambda b: self.rejection(b, subject=b["subject"], policy="policy-2026-11"))

    def test_failing_gate_with_history_denies_as_failed_gate(self):
        def change(b):
            self.rejection(b, subject=b["subject"])
            evidence(b, "G3")["verdict"] = "fail"
        self.deny(LOW, change, "C10")

    def test_waived_gate_may_pass_a_subject_it_rejected(self):
        def change(b):
            e = evidence(b, "X-accessibility")
            self.rejection(b, gid="X-accessibility", subject=e["subject"], producedAt="2026-12-05T15:00:00Z")
            e["verdict"] = "pass"
        self.accept(MEDIUM, change)

    def test_rejected_intent_revision_passed_again(self):
        def change(b):
            self.rejection(b, gid="G0", subject=judged("G0", b), producedAt="2026-12-03T08:00:00Z")
        self.deny(MEDIUM, change, "C10")


class AEP0013RejectionWithoutLaterVerdict(Base):
    """A rejection that nothing decided after it still denies the gate, required or not (review of 2026-12-12)."""

    def moved(self, b, keep_waiver):
        b["intent"]["requiredGates"].remove("X-accessibility")
        if not keep_waiver:
            b["waivers"] = [w for w in b["waivers"] if w["gate"] != "X-accessibility"]
        e = evidence(b, "X-accessibility")
        b["evidence"].remove(e)
        r = {k: v for k, v in e.items() if k not in ("verdict", "suite")}
        r["reason"] = "Contrast below the minimum on the filter panel"
        b["rejections"] = [r]

    def test_optional_gate_rejected_with_no_later_verdict(self):
        self.deny(MEDIUM, lambda b: self.moved(b, keep_waiver=False), "C10")

    def test_optional_gate_rejected_and_waived_accepts(self):
        self.accept(MEDIUM, lambda b: self.moved(b, keep_waiver=True))


class AEP0014HumanDecisions(Base):
    """Optional record of the decisions people took during the work: who, when, what they saw, what it covers."""

    def decision(self, b, **over):
        d = {"id": "D-1", "intentId": b["intent"]["id"], "revision": b["intent"]["revision"], "by": "ana",
             "at": "2026-12-10T10:00:00Z", "question": "Keep the old export format for one release?",
             "answer": "Yes, until the next release; W2 keeps both", "saw": "sha256:" + "e" * 64,
             "appliesTo": ["W2"]}
        d.update(over)
        b.setdefault("decisions", []).append(d)
        return d

    def test_absent_record_changes_nothing(self):
        self.accept(LOW, lambda b: b.update(decisions=[]))

    def test_decision_accepts(self):
        self.accept(LOW, lambda b: self.decision(b))

    def test_decision_on_a_gate_accepts(self):
        self.accept(LOW, lambda b: self.decision(b, appliesTo=["G3", "W1"]))

    def test_decision_has_unknown_field(self):
        self.deny(LOW, lambda b: self.decision(b, channel="cli"), "C01")

    def test_decision_without_what_was_seen(self):
        self.deny(LOW, lambda b: self.decision(b).pop("saw"), "C01")

    def test_decisions_not_an_array(self):
        self.deny(LOW, lambda b: b.update(decisions={}), "C01")

    def test_duplicate_decision_id(self):
        def change(b):
            self.decision(b)
            self.decision(b)
        self.deny(LOW, change, "C11")

    def test_decision_with_invalid_id(self):
        self.deny(LOW, lambda b: self.decision(b, id="no spaces"), "C11")

    def test_decision_of_another_intent(self):
        self.deny(LOW, lambda b: self.decision(b, intentId="INT-999"), "C11")

    def test_decision_of_a_later_revision(self):
        self.deny(LOW, lambda b: self.decision(b, revision=2), "C11")

    def test_decision_by_an_undeclared_principal(self):
        self.deny(LOW, lambda b: self.decision(b, by="nobody"), "C04")

    def test_decision_by_an_agent(self):
        self.deny(LOW, lambda b: self.decision(b, by="review-agent"), "C11")

    def test_decision_by_a_contributor(self):
        def change(b):
            b["principals"].append({"id": "bea", "kind": "person"})
            b["workUnits"][1]["producer"] = "bea"
            self.decision(b, by="bea")
        self.deny(LOW, change, "C11")

    def test_decision_dated_after_the_evaluation(self):
        self.deny(LOW, lambda b: self.decision(b, at="2026-12-12T00:00:00Z"), "C11")

    def test_decision_with_empty_answer(self):
        self.deny(LOW, lambda b: self.decision(b, answer=" "), "C11")

    def test_decision_with_empty_question(self):
        self.deny(LOW, lambda b: self.decision(b, question=""), "C11")

    def test_decision_saw_is_not_a_digest(self):
        self.deny(LOW, lambda b: self.decision(b, saw="the diff"), "C11")

    def test_decision_applies_to_nothing(self):
        self.deny(LOW, lambda b: self.decision(b, appliesTo=[]), "C11")

    def test_decision_applies_to_an_unknown_unit(self):
        self.deny(LOW, lambda b: self.decision(b, appliesTo=["W9"]), "C11")



class AEP0019Delegations(Base):
    """A person hands a scope of questions to someone else; answers given under it are recorded as delegated."""

    decision = AEP0014HumanDecisions.decision

    def delegation(self, b, **over):
        g = {"id": "DL-1", "intentId": b["intent"]["id"], "revision": b["intent"]["revision"], "by": "ana",
             "at": "2026-12-10T09:00:00Z", "instruction": "Answer the export questions on W2; I review them on Friday",
             "saw": "sha256:" + "f" * 64, "appliesTo": ["W2"]}
        g.update(over)
        b.setdefault("delegations", []).append(g)
        return g

    def delegated(self, b, gover=None, **over):
        self.delegation(b, **(gover or {}))
        return self.decision(b, by="review-agent", under="DL-1", **over)

    def test_absent_delegations_change_nothing(self):
        self.accept(LOW, lambda b: b.update(delegations=[]))

    def test_delegation_alone_accepts(self):
        self.accept(LOW, lambda b: self.delegation(b))

    def test_delegated_answer_by_an_agent_accepts(self):
        self.accept(LOW, lambda b: self.delegated(b))

    def test_agent_answer_without_delegation(self):
        self.deny(LOW, lambda b: self.decision(b, by="review-agent"), "C11")

    def test_answer_under_an_unknown_delegation(self):
        self.deny(LOW, lambda b: self.decision(b, by="review-agent", under="DL-9"), "C11")

    def test_answer_outside_the_delegated_scope(self):
        self.deny(LOW, lambda b: self.delegated(b, appliesTo=["W2", "W1"]), "C11")

    def test_answer_before_the_delegation(self):
        self.deny(LOW, lambda b: self.delegated(b, at="2026-12-10T08:00:00Z"), "C11")

    def test_answer_by_the_delegating_person(self):
        def change(b):
            self.delegation(b)
            self.decision(b, under="DL-1")
        self.deny(LOW, change, "C11")

    def test_delegated_answer_by_a_contributor(self):
        def change(b):
            b["principals"].append({"id": "helper", "kind": "agent"})
            b["workUnits"][1]["producer"] = "helper"
            self.delegation(b)
            self.decision(b, by="helper", under="DL-1")
        self.deny(LOW, change, "C11")

    def test_delegation_by_an_agent(self):
        self.deny(LOW, lambda b: self.delegated(b, gover={"by": "review-agent"}), "C11")

    def test_delegation_by_a_contributor(self):
        def change(b):
            b["principals"].append({"id": "bea", "kind": "person"})
            b["workUnits"][1]["producer"] = "bea"
            self.delegation(b, by="bea")
        self.deny(LOW, change, "C11")

    def test_delegation_without_what_was_seen(self):
        self.deny(LOW, lambda b: self.delegation(b).pop("saw"), "C01")

    def test_delegation_with_empty_instruction(self):
        self.deny(LOW, lambda b: self.delegation(b, instruction=" "), "C11")

    def test_delegation_applies_to_nothing(self):
        self.deny(LOW, lambda b: self.delegation(b, appliesTo=[]), "C11")

    def test_delegation_applies_to_an_unknown_unit(self):
        self.deny(LOW, lambda b: self.delegation(b, appliesTo=["W9"]), "C11")

    def test_delegation_of_another_intent(self):
        self.deny(LOW, lambda b: self.delegation(b, intentId="INT-999"), "C11")

    def test_delegation_dated_after_the_evaluation(self):
        self.deny(LOW, lambda b: self.delegation(b, at="2026-12-12T00:00:00Z"), "C11")

    def test_delegation_and_decision_share_an_id(self):
        def change(b):
            self.delegation(b, id="D-1")
            self.decision(b)
        self.deny(LOW, change, "C11")

    def test_delegation_has_unknown_field(self):
        self.deny(LOW, lambda b: self.delegation(b, channel="chat"), "C01")

class AEP0015CriteriaTrace(Base):
    """Each acceptance criterion names the checks that prove it; the intent commits its wording."""

    def criterion(self, b, **over):
        c = {"id": "AC-1", "statement": "Escaped values render as text, never as markup", "checks": ["H-1"]}
        c.update(over)
        b["intent"]["contract"].setdefault("criteria", []).append(c)
        return c

    def test_absent_trace_changes_nothing(self):
        self.accept(LOW, lambda b: b["intent"]["contract"].update(criteria=[]))

    def test_criterion_on_a_hidden_check_accepts(self):
        self.accept(LOW, lambda b: self.criterion(b))

    def test_criterion_on_a_visible_check_run_at_g2_accepts(self):
        def change(b):
            self.criterion(b, checks=["V-escaping-tests"])
            evidence(b, "G2")["checks"] = ["V-escaping-tests"]
        self.accept(LOW, change)

    def test_criterion_on_a_visible_check_run_at_g3_accepts(self):
        def change(b):
            self.criterion(b, checks=["H-2", "V-suite"])
            evidence(b, "G3")["checks"].append("V-suite")
        self.accept(LOW, change)

    def test_criterion_has_unknown_field(self):
        self.deny(LOW, lambda b: self.criterion(b, owner="ana"), "C01")

    def test_criterion_without_statement(self):
        self.deny(LOW, lambda b: self.criterion(b).pop("statement"), "C01")

    def test_criteria_not_an_array(self):
        self.deny(LOW, lambda b: b["intent"]["contract"].update(criteria={}), "C01")

    def test_duplicate_criterion_id(self):
        def change(b):
            self.criterion(b)
            self.criterion(b, checks=["H-2"])
        self.deny(LOW, change, "C02")

    def test_criterion_with_invalid_id(self):
        self.deny(LOW, lambda b: self.criterion(b, id="no spaces"), "C02")

    def test_criterion_with_empty_statement(self):
        self.deny(LOW, lambda b: self.criterion(b, statement="  "), "C02")

    def test_criterion_without_checks(self):
        self.deny(LOW, lambda b: self.criterion(b, checks=[]), "C02")

    def test_criterion_with_duplicate_check(self):
        self.deny(LOW, lambda b: self.criterion(b, checks=["H-1", "H-1"]), "C02")

    def test_criterion_on_a_check_outside_the_contract(self):
        def change(b):
            self.criterion(b, checks=["H-9"])
            evidence(b, "G3")["checks"].append("H-9")
        self.deny(LOW, change, "C17")

    def test_criterion_on_a_visible_check_nobody_ran(self):
        self.deny(LOW, lambda b: self.criterion(b, checks=["V-escaping-tests"]), "C17")

    def test_criterion_on_a_regression_check_only(self):
        def change(b):
            b["capability"]["regressionChecks"] = ["REG-1"]
            evidence(b, "G3")["checks"].append("REG-1")
            self.criterion(b, checks=["REG-1"])
        self.deny(LOW, change, "C17")

    def test_a_failing_g2_does_not_prove_a_criterion(self):
        def change(b):
            self.criterion(b, checks=["V-escaping-tests"])
            g2 = evidence(b, "G2")
            g2.update(checks=["V-escaping-tests"], verdict="fail")
            b["waivers"] = [{"gate": "G2", "intentId": "x", "revision": 1, "subject": "x", "approver": "ana",
                             "reason": "CI outage, checked by hand", "expires": "2099-01-01T00:00:00Z"}]
        self.deny(LOW, change, "C17")

    def test_the_same_waived_g2_without_a_criterion_accepts(self):
        def change(b):
            evidence(b, "G2").update(checks=["V-escaping-tests"], verdict="fail")
            b["waivers"] = [{"gate": "G2", "intentId": "x", "revision": 1, "subject": "x", "approver": "ana",
                             "reason": "CI outage, checked by hand", "expires": "2099-01-01T00:00:00Z"}]
        self.accept(LOW, change)

    def test_a_waived_g2_that_passed_does_not_prove_a_criterion(self):
        def change(b):
            self.criterion(b, checks=["V-escaping-tests"])
            evidence(b, "G2")["checks"] = ["V-escaping-tests"]
            b["waivers"] = [{"gate": "G2", "intentId": "x", "revision": 1, "subject": "x", "approver": "ana",
                             "reason": "CI outage, checked by hand", "expires": "2099-01-01T00:00:00Z"}]
        self.deny(LOW, change, "C17")

    def test_rewording_a_criterion_makes_g0_stale(self):
        def change(b):
            self.criterion(b)
            bind(b)
            b["intent"]["contract"]["criteria"][0]["statement"] = "Escaped values render as text"
        self.deny(LOW, change, "C09", rebind=False)

    def test_reworded_criterion_on_a_new_revision_needs_new_evidence(self):
        def change(b):
            self.criterion(b)
            bind(b)
            b["intent"]["contract"]["criteria"][0]["statement"] = "Escaped values render as text"
            b["intent"]["revision"] += 1
            evidence(b, "G0")["revision"] += 1
            evidence(b, "G0")["subject"] = judged("G0", b)
        self.deny(LOW, change, "C09", rebind=False)


class C18Sampling(Base):
    def test_medium_without_sampling_record(self):
        self.deny(MEDIUM, lambda b: b.update(sampling=None), "C18")

    def test_low_with_sampling(self):
        self.deny(LOW, lambda b: b.update(sampling={"drawnBy": "ci", "selected": False}), "C18")

    def test_drawn_by_an_agent(self):
        def change(b):
            b["principals"].append({"id": "sampling-agent", "kind": "agent"})
            b["sampling"]["drawnBy"] = "sampling-agent"
        self.deny(MEDIUM, change, "C18")

    def test_drawn_by_the_g3_evaluator(self):
        def change(b):
            evidence(b, "G3")["evaluator"] = "luis"
            b["sampling"]["drawnBy"] = "luis"
        self.deny(MEDIUM, change, "C18")

    def test_selected_not_boolean(self):
        self.deny(MEDIUM, lambda b: b["sampling"].update(selected="yes"), "C18")

    def test_sampled_but_decided_by_agent(self):
        self.deny(MEDIUM, lambda b: b["sampling"].update(selected=True), "C18")

    def test_sampled_and_decided_by_person(self):
        def change(b):
            b["sampling"]["selected"] = True
            evidence(b, "G3")["evaluator"] = "luis"
        self.assertTrue(self.accept(MEDIUM, change)["sampled"])



class C07VerificationCosts(Base):
    def test_no_verification_cost_recorded(self):
        self.deny(MEDIUM, lambda b: b.update(verificationCosts=[]), "C07")

    def test_cost_for_undefined_gate(self):
        self.deny(MEDIUM, lambda b: b["verificationCosts"].append({"gate": "X-ghost", "costMicrousd": 1}), "C07")

    def test_gate_costed_twice(self):
        self.deny(MEDIUM, lambda b: b["verificationCosts"].append({"gate": "G3", "costMicrousd": 1}), "C07")


class C09GateOrder(Base):
    def test_g0_after_g3(self):
        self.deny(MEDIUM, lambda b: evidence(b, "G0").update(producedAt="2026-12-09T00:00:00Z"), "C09")

    def test_g1_before_g0(self):
        self.deny(MEDIUM, lambda b: evidence(b, "G1").update(producedAt="2026-12-02T00:00:00Z"), "C09")

    def test_same_time_is_in_order(self):
        def change(b):
            for e in b["evidence"]:
                e["producedAt"] = "2026-12-08T11:00:00Z"
            b["sampling"]["drawnAt"] = "2026-12-08T11:00:00Z"
        self.accept(MEDIUM, change)

    def test_uri_with_two_fragments(self):
        self.deny(MEDIUM, lambda b: evidence(b, "G3").update(reference="https://example.org/report#a#b"), "C09")

    def test_uri_with_one_fragment(self):
        self.accept(MEDIUM, lambda b: evidence(b, "G3").update(reference="https://example.org/report#a"))


class C11Roles(Base):
    def test_planner_authorises_own_plan_at_low_risk(self):
        def change(b):
            b["gates"].append({"id": "G1", "evaluators": ["builder-agent"], "waiverApprovers": []})
            g1 = dict(evidence(b, "G0"), gate="G1", evaluator="builder-agent", producedAt="2026-12-09T10:00:00Z")
            b["evidence"].append(g1)
        self.deny(LOW, change, "C11")

    def test_low_risk_g1_by_someone_else(self):
        def change(b):
            b["gates"].append({"id": "G1", "evaluators": ["ana"], "waiverApprovers": []})
            b["evidence"].append(dict(evidence(b, "G0"), gate="G1", evaluator="ana", producedAt="2026-12-09T10:00:00Z"))
        self.accept(LOW, change)

    def test_producer_decides_g0_at_low_risk(self):
        def change(b):
            gate(b, "G0")["evaluators"].append("builder-agent")
            evidence(b, "G0")["evaluator"] = "builder-agent"
        self.deny(LOW, change, "C11")

    def test_contributor_on_g3_roster(self):
        self.deny(MEDIUM, lambda b: gate(b, "G3")["evaluators"].append("builder-agent"), "C11")

    def test_contributor_on_g2_roster(self):
        self.deny(MEDIUM, lambda b: gate(b, "G2")["evaluators"].append("planner-agent"), "C11")


class C17Reach(Base):
    def test_intent_grant_reaches_hidden_checks(self):
        self.deny(MEDIUM, lambda b: b["authority"]["grants"].append({"action": "read", "scope": "vault:verifier"}), "C17")

    def test_case_does_not_hide_a_grant(self):
        self.deny(MEDIUM, lambda b: b["authority"]["grants"].append({"action": "read", "scope": "VAULT:verifier"}), "C17")

    def test_scopes_compare_case_insensitively(self):
        def change(b):
            b["workUnits"][0]["grants"].append({"action": "write", "scope": "REPO:billing/web/x"})
        self.accept(MEDIUM, change)


class C18DrawTime(Base):
    def test_drawn_after_g3(self):
        self.deny(MEDIUM, lambda b: b["sampling"].update(drawnAt="2026-12-09T00:00:00Z"), "C18")

    def test_drawn_before_g0(self):
        self.deny(MEDIUM, lambda b: b["sampling"].update(drawnAt="2026-12-01T00:00:00Z"), "C18")

    def test_draw_time_not_a_time(self):
        self.deny(MEDIUM, lambda b: b["sampling"].update(drawnAt="yesterday"), "C18")


if __name__ == "__main__":
    unittest.main()
