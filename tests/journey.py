"""Operator exercise through the built browser client. No mocked endpoints."""
from pathlib import Path
import re

import pytest
from playwright.sync_api import expect

from browser import live
from conftest import reset_database
from delaycue.api import ORIGIN
from delaycue.retrieval.index import index
from delaycue.workers.queue import dispatch
from test_C05 import FIX, PARAPHRASE, QUESTION

REPORTS = Path("build/reports")


def _button(page, name):
    return page.get_by_role("button", name=name, exact=True)


def _session(chrome, errors, identity, workspace="a"):
    ctx = chrome.new_context(viewport={"width":1440, "height":900}, locale="en-US",
                             timezone_id="America/New_York", service_workers="block")

    def observe(req):
        if not req.url.startswith(ORIGIN + "/"):
            errors.append("non-local request")

    def failed(req):
        # Chromium cancels speculative favicon loads when focus changes. The
        # icon must separately pass an actual load and decode below. Never
        # exempt HTTP errors, application fetches or any other asset failure.
        if (req.resource_type == "image" and req.failure == "net::ERR_ABORTED"
                and req.url == ORIGIN + "/brand/delaycue-icon.png"):
            return
        errors.append((identity, req.resource_type, req.failure))

    # The runner has no outbound network. Observe the native requests without
    # Playwright request interception, which can itself change timing and cache.
    ctx.on("request", observe)
    ctx.on("requestfailed", failed)
    ctx.on("response", lambda res: errors.append("HTTP " + str(res.status)) if res.status >= 400 else None)
    page = ctx.new_page()
    page.on("pageerror", lambda _: errors.append("page error"))
    page.on("console", lambda msg: errors.append("console error") if msg.type == "error" else None)
    page.set_default_timeout(10000)
    # Wait for the local favicon and document assets before session transitions.
    page.goto(ORIGIN, wait_until="networkidle")
    assert page.evaluate("""async () => {
        const icon = new Image()
        icon.src = document.querySelector('link[rel=icon]').href
        await icon.decode()
        return [icon.naturalWidth, icon.naturalHeight]
    }""") == [1254, 1254]
    expect(page.locator("#decision")).to_have_text("Pickup at risk in 25 minutes")
    if workspace == "b":
        page.get_by_label("Workspace", exact=True).select_option("b")
        expect(page.locator("#decision")).to_have_text("Pickup on track")
    if identity != "lead":
        page.get_by_label("Signed-in identity").select_option(identity)
    expect(page.get_by_label("Signed-in identity")).to_have_value(identity)
    expect(page.get_by_label("Workspace", exact=True)).to_have_value(workspace)
    return page


def _lead(chrome, errors):
    page = _session(chrome, errors, "lead")
    case = page.get_by_role("article")
    expect(case).to_contain_text("Order #4821")
    expect(case).to_contain_text("Assigned pickup 4:00 PM ET")
    expect(case).to_contain_text("Slack −20 min")
    page.get_by_text("Decision evidence", exact=True).click()
    expect(case.get_by_text("Median of 31 comparable jobs", exact=False)).to_be_visible()
    expect(case.get_by_text("25 min left − 45 min prep = −20 min", exact=False)).to_be_visible()
    _button(page, "Preview +30 min").click()
    expect(case).to_contain_text("Slack +10 min")
    expect(case).to_contain_text("assigned pickup remains 4:00 PM ET")
    page.screenshot(path=REPORTS/"pickup-scenario.png", full_page=True)
    _button(page, "Exit scenario").click()
    expect(case).to_contain_text("Slack −20 min")
    page.get_by_text("Source timeline", exact=False).click()
    fact = case.get_by_role("link", name=re.compile("^Warehouse"))
    expect(fact).to_be_visible()
    fact_url = ORIGIN + fact.get_attribute("href")
    assert page.request.get(fact_url).json()["value"] == "unpicked"
    _button(page, "Simulate stale feed").click()
    expect(page.locator("#decision")).to_have_text("Pickup status unknown")
    expect(case).to_contain_text("Last warehouse sync was 55 minutes ago")
    expect(_button(page, "Preview +30 min")).to_have_count(0)
    _button(case, "Restore feed").click()
    expect(page.locator("#decision")).to_have_text("Pickup at risk in 25 minutes")
    page.get_by_label("Workspace", exact=True).select_option("b")
    expect(page.locator("#decision")).to_have_text("Pickup on track")
    expect(case).to_contain_text("Order #4821")
    expect(case).to_contain_text("Assigned pickup 6:00 PM ET")
    expect(case).to_contain_text("Slack +100 min")
    assert page.request.get(fact_url).status == 404
    page.wait_for_load_state("networkidle")
    page.context.close()


def _scorecard(eng):
    with eng.expect_response(ORIGIN + "/api/evaluation") as receipt:
        _button(eng, "Evaluation").click()
    assert receipt.value.ok
    card = receipt.value.json()
    assert card["n"] >= 60 and set(card["methods"]) == set("ABCV")
    assert card["methods"]["C"]["generated"] > 0
    report = eng.get_by_role("article")
    expect(report).to_contain_text("Correct next action")
    for method in card["methods"].values():
        expect(report).to_contain_text(f"{method['correct']} / {method['n']}")
    expect(report).to_contain_text(card["decision"])
    expect(report).to_contain_text(card["mistake"])
    expect(report).to_contain_text("cluster bootstrap")
    eng.screenshot(path=REPORTS/"evaluation-card.png", full_page=True)


def _report(page, number):
    _button(page, "Report a delivery issue").click()
    page.get_by_role("combobox", name="Shipment", exact=True).select_option(number)
    page.get_by_label("What went wrong?").fill("One pickup scan missing")
    page.get_by_label("What did you expect?").fill("Two acceptance scans")
    page.get_by_label("What have you tried?").fill("Checked the shipment summary")
    with page.expect_response(ORIGIN+"/api/report") as submission:
        _button(page, "Open case").click()
    assert submission.value.ok
    expect(page.locator("#decision")).to_have_text("One pickup scan missing")
    expect(page.locator("article")).to_contain_text("Order #"+number)
    return submission.value.json()["id"]


def _ask(page, question):
    page.get_by_label("Question for delivery support").fill(question)
    with page.expect_response("**/help", timeout=30000) as answer:
        _button(page, "Ask for help").click()
    assert answer.value.ok
    panel = page.get_by_role("region", name="Support answer")
    expect(panel).to_be_visible()
    return panel


def _no_advice(panel):
    expect(panel).to_contain_text("cannot establish")
    expect(panel).to_contain_text("Hand off")
    expect(panel).not_to_contain_text(re.compile(r"lost|late delivery|compare each parcel", re.I))
    expect(panel.get_by_role("link")).to_have_count(0)


def _employee(amy, profile):
    first = _report(amy, "5301")
    # Reopening through the same report form reuses the existing incident.
    assert first == _report(amy, "5301")
    entry = amy.get_by_role("button", name=re.compile("Order #5301"))
    expect(entry).to_have_count(1)
    expect(amy.locator("#decision")).to_be_focused()
    amy.keyboard.press("Escape")
    expect(entry).to_have_attribute("aria-expanded", "false")
    expect(entry).to_be_focused()
    amy.keyboard.press("Enter")
    expect(entry).to_have_attribute("aria-expanded", "true")
    expect(amy.locator("#decision")).to_be_focused()
    expect(amy.get_by_role("article")).to_contain_text("Order #5301")
    expect(_button(amy, "Evidence")).to_have_count(0)
    assert amy.request.get(ORIGIN+"/api/export").status == 403
    panel = _ask(amy, QUESTION)
    _no_advice(panel)
    _button(amy, "Skip to human help").click()
    summary = amy.get_by_label("Handoff summary")
    expect(summary).to_have_value(re.compile("Warehouse lead by"))
    summary.fill("Please confirm pickup status with the warehouse lead.")
    _button(amy, "Cancel").click()
    amy.get_by_text("Check packing manifest", exact=True).click()
    expect(amy.get_by_text("Separate references · second acceptance recorded")).to_be_visible()
    _button(amy, "Save attempted step").click()
    amy.get_by_label("Attempted check and result").fill("Checked manifest and found second acceptance scan")
    _button(amy, "Save to case").click()
    expect(amy.get_by_text("Case timeline updated.")).to_be_visible()
    _button(amy, "Resolve").click()
    amy.get_by_label("How did you resolve it?").fill("Verified a separate carrier acceptance scan for each parcel")
    _button(amy, "Confirm resolve").click()
    expect(amy.get_by_text("Employee-reported resolution saved.")).to_be_visible()
    amy.get_by_text("Share what worked", exact=True).click()
    for field, label in zip(("fix", "applies", "excludes", "verified"),
                            ("What worked?", "When does it apply?", "When should it be avoided?",
                             "How did you verify the result?"), strict=True):
        amy.get_by_label(label, exact=True).fill(FIX[field])
    _button(amy, "Preview fix").click()
    consent = amy.get_by_role("checkbox", name="Share this fix with Engineering for review")
    expect(consent).not_to_be_checked()
    _button(amy, "Submit for review").click()
    assert not consent.evaluate("element => element.validity.valid")
    consent.check()
    _button(amy, "Submit for review").click()
    expect(amy.get_by_text("Awaiting independent review.")).to_be_visible()
    expect(_button(amy, "Publish")).to_have_count(0)
    amy.screenshot(path=REPORTS/f"{profile}-employee.png", full_page=True)


def _review(eng, profile):
    expect(eng.get_by_role("heading", name="Engineering review")).to_be_visible()
    expect(eng.get_by_role("article")).to_have_count(1)
    eng.get_by_text("Supporting case", exact=True).click()
    expect(eng.get_by_text("Separate references · second acceptance recorded")).to_be_visible()
    expect(eng.get_by_text("Attempt recorded before resolution.")).to_be_visible()
    eng.get_by_label("Review decision").select_option("publish")
    for label in ("I verified the manifest and acceptance scan.",
                  "I tested a single-parcel counterexample.",
                  "I confirmed compatibility with the current policy."):
        checkbox = eng.get_by_role("checkbox", name=label)
        expect(checkbox).not_to_be_checked()
        checkbox.check()
    eng.get_by_label("Supporting evidence").fill("Manifest and second acceptance corroborated. Single parcel excluded.")
    eng.get_by_label("Reason for decision").fill("Verified for split shipments with this carrier.")
    eng.screenshot(path=REPORTS/f"{profile}-review.png", full_page=True)
    _button(eng, "Publish").click()
    expect(eng.get_by_role("article")).to_contain_text("Version 1")
    expect(eng.get_by_role("article")).to_contain_text("published")


def journey(generated=False):
    reset_database()
    profile = "generated" if generated else "lexical"
    errors = []
    with live() as chrome:
        if generated:
            _lead(chrome, errors)
        amy = _session(chrome, errors, "amy")
        _employee(amy, profile)
        ben = _session(chrome, errors, "ben")
        _report(ben, "5302")
        _no_advice(_ask(ben, QUESTION))
        expect(ben.locator("body")).not_to_contain_text(FIX["fix"])
        eng = _session(chrome, errors, "eng")
        _review(eng, profile)
        if generated:
            assert dispatch({"index":index})
            while dispatch({"index":index}):
                pass
        question = PARAPHRASE if generated else "Where is the other carrier scan?"
        answer = _ask(ben, question)
        expect(answer).to_contain_text("Hybrid search · Local AI" if generated else "Text search only · Verified checklist")
        expect(answer).to_contain_text("compare each parcel")
        expect(answer).to_contain_text("acceptance scan on the second reference")
        citation = answer.get_by_role("link", name=re.compile("tracking reference.*v1.*Approved by Engineering"))
        expect(citation).to_be_visible()
        url = citation.get_attribute("href")
        assert url.startswith("/api/citations/")
        assert ben.request.get(ORIGIN+url).json()["edition"] == 1
        answer.get_by_text("What informed this answer?", exact=True).click()
        expect(answer).to_contain_text("2 parcel(s)")
        expect(answer).not_to_contain_text("5301")
        answer.screenshot(path=REPORTS/f"{profile}-citation.png")

        foreign = _session(chrome, errors, "ben", "b")
        _report(foreign, "5302")
        _no_advice(_ask(foreign, question))
        assert foreign.request.get(ORIGIN+url).status == 404

        if generated:
            _button(eng, "Operations").click()
            _button(eng, "Simulate vector outage").click()
            expect(_button(eng, "Restore vector search")).to_be_visible()
            fallback = _ask(ben, QUESTION)
            expect(fallback).to_contain_text("Text search only · Verified checklist")
            expect(fallback).not_to_contain_text("Local AI")
            expect(fallback).to_contain_text("compare each parcel")
            expect(citation).to_have_attribute("href", url)
            fallback.screenshot(path=REPORTS/"outage-checklist.png")
            _button(eng, "Review queue").click()
        eng.get_by_label("Review decision").select_option("revoke")
        eng.get_by_label("Reason for decision").fill("Pause guidance for evidence review.")
        _button(eng, "Revoke").click()
        expect(eng.get_by_role("article")).to_contain_text("revoked")
        expect(citation).to_have_count(0, timeout=10000)
        assert ben.request.get(ORIGIN+url).status == 404
        withdrawn = _ask(ben, QUESTION)
        _no_advice(withdrawn)
        if generated:
            withdrawn.screenshot(path=REPORTS/"withdrawn-answer.png")
            _button(eng, "Operations").click()
            _button(eng, "Restore vector search").click()
            expect(_button(eng, "Simulate vector outage")).to_be_visible()
            _no_advice(_ask(ben, PARAPHRASE))
            assert ben.request.get(ORIGIN+url).status == 404
            _scorecard(eng)
        for page in (amy, ben, eng, foreign):
            page.context.close()
        assert not errors, errors


@pytest.mark.suite("browser-journey")
def test_employee_review_reuse_and_withdrawal(monkeypatch):
    monkeypatch.setenv("DELAYCUE_RAG", "0")
    journey()
