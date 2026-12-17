#!/usr/bin/env python3
"""Build the website from the visual templates.

visual/template.html      -> docs/index.html, docs/es/index.html  (process map; embeds spec/examples/*.json)
visual/play-template.html -> docs/play.html, docs/es/play.html    (step-by-step scenario; real core decisions)

The templates are written in Spanish. The English pages, at the root of the site, apply the exact
replacements in visual/i18n/en.json, longest first; the build fails if a replacement no longer matches
its template or if common Spanish words remain in an English page. docs/ is served by GitHub Pages.
"""
import copy
import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reference"))
from validate import judged, load, validate  # noqa: E402

SITE = ROOT / "docs"
REPO = "https://github.com/carlostapiacl/agile-for-agents/blob/main/"
SITE_URL = "https://carlostapiacl.github.io/agile-for-agents/"
LANGS = {  # code: (folder under docs/, html lang, link to the other language, its code and label)
    "en": ("", "en", "es/", "es", "ES"),
    "es": ("es/", "es", "../", "en", "EN"),
}
SPANISH = re.compile(r"\b(los|las|una|para|que|del|con|está|qué|cómo|también|pero|sobre|desde|según|cuando|sin|hasta)\b"
                     r"|ción\b")
EXAMPLES = {"low": "low-risk.json", "medium": "medium-risk-waiver.json", "high": "high-risk.json"}


def digest(text):
    return "sha256:" + hashlib.sha256(text.encode()).hexdigest()


def scenario_bundles():
    """Bundles the play scenario submits to the core evaluator, built from the medium example."""
    base = load(ROOT / "spec" / "examples" / "medium-risk-waiver.json")
    bundles = {"INT-214": copy.deepcopy(base)}

    # The story says G0 recorded the hidden checks failing on the base and G3 traced six criteria:
    # the bundle carries both, so a reader who downloads it can follow the same trace.
    story = bundles["INT-214"]
    story["intent"]["contract"]["criteria"] = [
        {"id": "AC-1", "statement": "The invoices list can be filtered by status",
         "checks": ["V-filter-tests", "H-1"]},
        {"id": "AC-2", "statement": "The invoices list can be filtered by date range",
         "checks": ["V-filter-tests", "H-2"]},
        {"id": "AC-3", "statement": "Date ranges use the customer's time zone", "checks": ["H-2"]},
        {"id": "AC-4", "statement": "10,000 invoices are filtered in under 2 seconds", "checks": ["H-3"]},
        {"id": "AC-5", "statement": "The invoices API keeps its contract", "checks": ["V-api-contract"]},
        {"id": "AC-6", "statement": "Export and free-text search keep working", "checks": ["V-api-contract"]},
    ]
    for e in story["evidence"]:
        if e["gate"] == "G0":
            e["baseRun"] = {"base": digest("billing tree before INT-214"),
                            "failed": ["H-1", "H-2", "H-3"], "passed": []}
        if e["gate"] == "G2":
            e["checks"] = ["V-filter-tests", "V-api-contract"]

    # INT-220: the repair intent after production incident INC-31.
    fix = copy.deepcopy(base)
    subject = digest("billing-ui tree 5e71")
    fix["evaluatedAt"] = "2027-01-06T14:00:00Z"
    suite = digest("hidden suite INT-220 r2")
    fix["intent"].update(
        id="INT-220", revision=2, risk="medium",
        outcome="The 'this month' filter includes the last day of the month in every customer time zone",
        scope=["Date range of the 'this month' filter on the invoices list"],
        nonGoals=["Other filters", "Changes to how invoices are stored"],
        constraints=["Month boundaries computed in the customer's time zone"],
        budget={"limitMicrousd": 1500000},
        contract={"visible": ["V-filter-tests"],
                  "hidden": {"checks": ["H-1"], "suite": suite, "holder": "review-agent",
                             "scope": "vault:verifier/INT-220"},
                  "judgement": []},
        requiredGates=["G0", "G1", "G2", "G3"])
    # INC-31 changed the capability record: a new revision, a higher floor and a regression check.
    fix["capability"].update(revision=6, riskFloor="medium", regressionChecks=["REG-1"])
    fix["subject"] = subject
    fix["workUnits"] = [{"id": "W1", "dependsOn": [], "inputs": [], "outputs": ["month-range"],
                         "producer": "builder-agent", "evaluator": "ci", "maxAttempts": 3,
                         "grants": [{"action": "read", "scope": "repo:billing"},
                                    {"action": "write", "scope": "repo:billing/web/api-client"}]}]
    fix["ledger"] = [{"workUnit": "W1", "attempt": 1, "costMicrousd": 380000, "outcome": "succeeded"}]
    fix["verificationCosts"] = [{"gate": "G3", "costMicrousd": 160000}]
    fix["gates"] = [g for g in fix["gates"] if not g["id"].startswith("X-")]
    fix["waivers"] = []
    # Gate evidence follows itself in time (C09), and the sample is drawn between G0 and G3 (C18).
    # Revision 2 exists from 4 January (the player's story), so its gates come after that.
    when = {"G0": "2027-01-04T09:00:00Z", "G1": "2027-01-04T11:00:00Z",
            "G2": "2027-01-05T15:00:00Z", "G3": "2027-01-06T12:00:00Z"}
    fix["sampling"] = dict(fix["sampling"], drawnAt="2027-01-05T16:00:00Z")
    evidence = []
    for e in fix["evidence"]:
        if e["gate"].startswith("X-"):
            continue
        e = dict(e, intentId="INT-220", revision=2, subject=subject, producedAt=when[e["gate"]],
                 suite=suite if e["gate"] == "G3" else None)
        e["reference"] = e["reference"].replace("INT-214/r2", "INT-220/r2").replace("7730", "8114")
        e["digest"] = digest(e["reference"])
        e["checks"] = ["H-1", "REG-1"] if e["gate"] == "G3" else []
        evidence.append(e)
    fix["evidence"] = evidence
    bundles["INT-220"] = fix

    as_low = copy.deepcopy(fix)
    as_low["intent"].update(risk="low", revision=1)
    as_low["sampling"] = None
    for e in as_low["evidence"]:
        e["revision"] = 1
    bundles["INT-220-as-low"] = as_low

    no_reg = copy.deepcopy(fix)
    next(e for e in no_reg["evidence"] if e["gate"] == "G3")["checks"] = ["H-1"]
    bundles["INT-220-without-REG-1"] = no_reg
    for bundle in bundles.values():
        bind(bundle)
    return bundles


def bind(bundle):
    """G0 and G1 were decided on this intent revision and this plan: bind them to it."""
    for e in bundle["evidence"]:
        if e["gate"] in ("G0", "G1"):
            e["subject"] = judged(e["gate"], bundle)
    for w in bundle["waivers"]:
        w.update(intentId=bundle["intent"]["id"], revision=bundle["intent"]["revision"],
                 subject=judged(w["gate"], bundle))


def translate(template, text):
    pairs = json.loads((ROOT / "visual" / "i18n" / "en.json").read_text(encoding="utf-8"))[template]
    for es, en in sorted(pairs, key=lambda p: -len(p[0])):
        assert es in text, f"visual/i18n/en.json: {es!r} no longer appears in {template}"
        text = text.replace(es, en)
    return text


def visible_spanish(text, payload):
    """Lines of an English page that still read as Spanish, outside the embedded data and the CSS."""
    text = text.replace(payload, "")
    text = re.sub(r"<style>.*?</style>", "", text, flags=re.S)
    return [line.strip()[:120] for line in text.splitlines() if SPANISH.search(line)]


def embed(template, marker, data, target):
    source = (ROOT / "visual" / template).read_text(encoding="utf-8")
    assert source.count(marker) == 1, f"{template} must contain {marker} once"
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    for code, (folder, lang, other, other_code, other_label) in LANGS.items():
        text = translate(template, source) if code == "en" else source
        text = text.replace('<html lang="es">', f'<html lang="{lang}">')
        text = re.sub(r'href="\.\./([^"]+)"', lambda m: f'href="{REPO}{m.group(1)}"', text)
        text = text.replace("/*OTHER_LANG*/", other).replace("/*OTHER_CODE*/", other_code)
        text = text.replace("/*OTHER_LABEL*/", other_label)
        page = "" if target == "index.html" else target
        text = text.replace("/*SELF_URL*/", SITE_URL + folder + page)
        text = text.replace("/*OTHER_URL*/", SITE_URL + LANGS[other_code][0] + page)
        text = text.replace("/*OG_IMAGE*/", SITE_URL + f"og-{code}.png")
        text = text.replace("/*SITE*/", SITE_URL)
        text = text.replace(marker, payload)
        if code == "en":
            left = visible_spanish(text, payload)
            assert not left, f"{template}: Spanish left in the English page:\n  " + "\n  ".join(left[:15])
        out = SITE / folder / target
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")


def downloads(examples, bundles):
    """docs/bundles/: the exact bundles the pages show, to run the core evaluator on them.

    Also the medium example without its G3 evidence, the quickstart's first denial.
    """
    files = {f"{k}-risk.json": b for k, b in examples.items()}
    files.update({f"{name}.json": b for name, b in bundles.items()})
    no_g3 = copy.deepcopy(examples["medium"])
    no_g3["evidence"] = [e for e in no_g3["evidence"] if e["gate"] != "G3"]
    files["medium-risk-without-g3.json"] = no_g3
    result = validate(no_g3)
    assert (result["decision"], result.get("requirement")) == ("deny", "C10"), \
        f"medium-risk-without-g3: expected deny C10, core evaluator said {result}"
    folder = SITE / "bundles"
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.json"):
        if old.name not in files:
            old.unlink()
    for name, bundle in files.items():
        (folder / name).write_text(json.dumps(bundle, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    examples = {k: load(ROOT / "spec" / "examples" / f) for k, f in EXAMPLES.items()}
    embed("template.html", "/*EXAMPLES*/null", examples, "index.html")

    bundles = scenario_bundles()
    results = {name: {"bundle": b, "result": validate(b)} for name, b in bundles.items()}
    expected = {"INT-214": "accept", "INT-220": "accept", "INT-220-as-low": "C15", "INT-220-without-REG-1": "C16"}
    for name, want in expected.items():
        r = results[name]["result"]
        got = r["decision"] if r["decision"] == "accept" else r["requirement"]
        assert got == want, f"scenario bundle {name}: expected {want}, core evaluator said {r}"
    embed("play-template.html", "/*VALIDATIONS*/null", results, "play.html")
    downloads(examples, bundles)
    print("docs/ built (en at the root, es under es/); scenario decisions:",
          ", ".join(f"{n}={expected[n]}" for n in expected))


if __name__ == "__main__":
    main()
