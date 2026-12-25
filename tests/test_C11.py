import json
from pathlib import Path
import pytest
from journey import _ask, _button, _report, _session, test_employee_review_reuse_and_withdrawal
from playwright.sync_api import expect
from browser import live,ORIGIN
from conftest import reset_database

@pytest.mark.suite("accessible-layout")
def test_widths_keyboard_and_errors():
    reset_database()
    observed=[]
    with live() as browser:
        for width,height in [(390,844),(768,1024),(1366,768),(1440,900),(683,384),(320,640)]:
            page=browser.new_page(viewport=dict(width=width,height=height),has_touch=width<800,reduced_motion="reduce")
            errors=[]
            page.on("pageerror",lambda e:errors.append(type(e).__name__))
            page.on('request',lambda r:errors.append("off origin") if not r.url.startswith(ORIGIN+"/") else None)
            page.on('console',lambda m: errors.append('console') if m.type=="error" else None)
            page.goto(ORIGIN)
            expect(page.locator("#decision")).to_have_text("Pickup at risk in 25 minutes")
            page.screenshot(path=f"build/reports/inbox-{width}.png")
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            assert page.get_by_role('img',name='DelayCue').count()==1
            if width in (390,1440):
                page.evaluate(Path("web/node_modules/axe-core/axe.min.js").read_text())
                issues=page.evaluate("""async ()=> (await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})).violations.map(v=>[v.id,v.nodes.map(n=>n.target)])""")
                Path(f'build/reports/access-{width}.json').write_text(json.dumps(issues))
                assert not issues
            if width==1366:
                session=page.context.new_cdp_session(page)
                session.send("Emulation.setPageScaleFactor",{"pageScaleFactor":2})
                assert page.evaluate("window.visualViewport.scale") == 2
                expect(page.locator("#decision")).to_be_visible()
                session.send("Emulation.setPageScaleFactor",{"pageScaleFactor":1})
            preview=page.get_by_role("button",name="Preview +30 min")
            if width<800:
                preview.tap()
            else:
                page.keyboard.press("Tab")
                assert page.evaluate("document.activeElement.matches(':focus-visible')")
                preview.focus()
                page.keyboard.press('Enter')
            expect(page.get_by_text("Slack +10 min")).to_be_visible()
            if width<800:
                page.get_by_role("button",name="Risk inbox",exact=True).tap()
            else:
                page.keyboard.press("Escape")
            report=page.get_by_role("button",name="Report a delivery issue")
            expect(report).to_be_visible()
            report.click()
            page.get_by_role("button",name="Open case").click()
            assert page.locator("textarea:invalid").count()==1
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            assert not errors
            observed.append(dict(viewport=[width,height],errors=errors,overflow=False,touch=width<800))
            page.close()
    Path('build/reports/layout.json').write_text(json.dumps(observed,indent=2))

@pytest.mark.suite("browser-journey")
def test_manual_handoff_preserves_latest_check_and_deadline():
    reset_database()
    errors = []
    with live() as chrome:
        page = _session(chrome, errors, "amy")
        _report(page, "5302")
        expect(page.locator("#decision")).to_be_focused()
        _button(page, "Hand off").click()
        draft = page.get_by_label("Handoff summary")
        expect(draft).to_be_focused()
        deadline = "warehouse lead by 3:40 PM ET"
        assert deadline in draft.input_value()
        _button(page, "Cancel").click()

        earlier = "Checked packing record " + "📦" * 210
        latest = "Second parcel still lacks a confirmed scan."
        for check in (earlier, latest):
            _button(page, "Save attempted step").click()
            page.get_by_label("Attempted check and result").fill(check)
            with page.expect_response("**/action") as saved:
                _button(page, "Save to case").click()
            assert saved.value.ok
            expect(page.get_by_label("Attempted check and result")).to_have_count(0)
            if check == earlier:
                _button(page, "Hand off").click()
                expect(draft).to_be_focused()
                excerpt = draft.input_value()
                assert deadline in excerpt and "Checked packing record" in excerpt
                assert excerpt.endswith("…") and "case timeline" in excerpt
                assert draft.evaluate("el => el.value.length <= 500 && el.value.isWellFormed()")
                _button(page, "Cancel").click()

        _button(page, "Hand off").click()
        expect(draft).to_be_focused()
        summary = draft.input_value()
        assert deadline in summary and latest in summary
        assert "One pickup scan missing" in summary and "Two acceptance scans" in summary
        assert len(summary) <= 500
        with page.expect_response("**/action") as sent:
            _button(page, "Send to internal queue").click()
        assert sent.value.ok
        case = sent.value.json()
        assert case["owner"] == "a-lead" and case["events"][-1]["text"] == summary
        assert case["due"] == saved.value.json()["due"]
        assert [e["text"] for e in case["events"] if e["action"] == "attempt"] == [earlier, latest]
        assert not errors


@pytest.mark.suite("browser-journey")
def test_refresh_tracks_shared_warehouse_clock(request):
    reset_database()
    request.addfinalizer(reset_database)
    errors = []
    with live() as chrome:
        lead = _session(chrome, errors, "lead")
        amy = _session(chrome, errors, "amy")
        decision = amy.locator("#decision")
        toolbar = amy.locator(".toolbar")
        refresh = _button(amy, "Refresh")
        expect(decision).to_have_text("Pickup at risk in 25 minutes")

        _button(lead, "Simulate stale feed").click()
        expect(lead.locator("#decision")).to_have_text("Pickup status unknown")
        refresh.click()
        expect(decision).to_have_text("Pickup status unknown")
        expect(toolbar).to_contain_text("sync 55 min ago")
        expect(amy.get_by_role("article")).to_contain_text("Last warehouse sync was 55 minutes ago")
        expect(_button(amy, "Restore feed")).to_have_count(0)

        _button(lead.get_by_role("article"), "Restore feed").click()
        expect(lead.locator("#decision")).to_have_text("Pickup at risk in 25 minutes")
        refresh.click()
        expect(decision).to_have_text("Pickup at risk in 25 minutes")
        expect(toolbar).to_contain_text("sync just now")
        expect(amy.get_by_role("article")).not_to_contain_text("Last warehouse sync")

        _button(lead, "+5 min").click()
        expect(lead.locator("#decision")).to_have_text("Pickup at risk in 20 minutes")
        refresh.click()
        expect(decision).to_have_text("Pickup at risk in 20 minutes")
        expect(toolbar).to_contain_text("3:40 PM ET")
        expect(toolbar).to_contain_text("sync 5 min ago")

        # Reset changes the evidence time without changing this new case's revision.
        _report(amy, "5302")
        answer = _ask(amy, "Which pickup scan is missing?")
        _button(lead, "Reset").click()
        expect(lead.locator("#decision")).to_have_text("Pickup at risk in 25 minutes")
        refresh.click()
        expect(toolbar).to_contain_text("3:35 PM ET")
        expect(toolbar).to_contain_text("sync just now")
        expect(decision).to_have_text("One pickup scan missing")
        expect(amy.get_by_role("article")).to_contain_text("Order #5302")
        expect(answer).to_have_count(0)
        assert not errors


@pytest.mark.suite("browser-journey")
def test_outcome_refresh_reloads_case_evidence(request):
    from memories import _worked
    from test_C05 import ask, publish

    reset_database()
    request.addfinalizer(reset_database)
    _, ben, _, _, case, live_version = publish()
    assert ask(ben, case)["version"] == live_version["version"]
    _worked(ben, case, live_version["version"])
    errors = []
    with live() as chrome:
        eng = _session(chrome, errors, "eng")
        _button(eng, "Verify outcomes").click()
        entry = eng.locator("details").filter(has_text="Order #5302")
        entry.locator("summary").click()
        draft = entry.get_by_label("Verification evidence")
        draft.fill("Still waiting for the second scan")
        refresh = _button(eng, "Refresh report")
        with eng.expect_response("**/api/outcomes") as same:
            refresh.click()
        assert same.value.ok
        expect(refresh).to_be_enabled()
        expect(draft).to_have_value("Still waiting for the second scan")

        # The employee advances the case revision without changing the outcome revision.
        note = "The carrier confirmed both scans against the manifest."
        closed = ben.post(f"/api/cases/{case['id']}/action", json={
            "rev": case["rev"], "action": "resolve", "text": note})
        assert closed.status_code == 200
        expect(entry).not_to_contain_text(note)
        with eng.expect_response("**/api/outcomes") as updated:
            refresh.click()
        assert updated.value.ok and updated.value.json() == same.value.json()
        expect(entry.get_by_text(note, exact=True)).to_be_visible()
        expect(draft).to_have_value("")

        entry.get_by_label("Independent outcome").select_option("resolved")
        draft.fill("Independently checked the second carrier acceptance")
        with eng.expect_response(lambda r: r.url == ORIGIN + "/api/outcomes"
                                 and r.request.method == "POST") as saved:
            _button(entry, "Verify outcome").click()
        assert saved.value.ok
        assert saved.value.request.post_data_json["case_rev"] == closed.json()["rev"]
        expect(entry.locator("summary")).to_contain_text("resolved")
        confirmation = eng.get_by_text("Order #5302 · Verification saved", exact=True)
        expect(confirmation).to_be_visible()

        # The workspace refresh must also update the report that is already open.
        reason = "A second carrier check is needed"
        reopened = ben.post(f"/api/cases/{case['id']}/action", json={
            "rev": closed.json()["rev"], "action": "reopen", "text": reason})
        assert reopened.status_code == 200
        entry.locator("summary").click()
        _button(eng, "Refresh").click()
        expect(entry.get_by_text(reason, exact=True)).to_be_visible()
        expect(entry).to_contain_text(f"Case revision {reopened.json()['rev']} · Outcome revision 1")
        expect(confirmation).to_have_count(0)
        assert not errors


@pytest.mark.suite('accessible-layout')
def test_offline_recovery():
    with live() as chrome:
        page=chrome.new_page()
        page.route("**/api/health",lambda r:r.abort())
        page.goto(ORIGIN)
        expect(page.get_by_role('alert')).to_be_visible()
        page.unroute("**/api/health")
        page.get_by_role("button",name="Try again").click()
        expect(page.locator("#decision")).to_have_text("Pickup at risk in 25 minutes")

@pytest.mark.suite("browser-journey")
def test_report_draft_survives_failed_inbox_refresh(request):
    reset_database()
    request.addfinalizer(reset_database)
    with live() as chrome:
        page = chrome.new_page(viewport={"width": 390, "height": 844}, has_touch=True)
        submissions, errors = [], []
        page.on("pageerror", lambda error: errors.append(type(error).__name__))
        page.on("request", lambda req: submissions.append(req.method)
                if req.url == ORIGIN + "/api/report" and req.method == "POST" else None)
        page.goto(ORIGIN)
        _button(page, "Risk inbox").tap()
        _button(page, "Report a delivery issue").tap()
        shipment = page.get_by_role("combobox", name="Shipment", exact=True)
        shipment.select_option("5302")
        issue = page.get_by_label("What went wrong?")
        expected = page.get_by_label("What did you expect?")
        tried = page.get_by_label("What have you tried?")
        issue.fill("One pickup scan missing")
        expected.fill("Two acceptance scans")
        tried.fill("Checked the shipment summary")

        # Drop one read. Retry must recover the inbox without submitting the form.
        page.route("**/api/risk", lambda route: route.abort(), times=1)
        _button(page, "Refresh").tap()
        expect(page.get_by_role("alert")).to_contain_text("Workspace unavailable")
        expect(_button(page, "Open case")).to_be_disabled()
        expect(tried).to_have_value("Checked the shipment summary")
        tried.fill("Checked the summary and manifest")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        with page.expect_response(ORIGIN + "/api/risk") as recovered:
            _button(page, "Try again").tap()
        assert recovered.value.ok
        expect(page.get_by_role("alert")).to_have_count(0)
        expect(_button(page, "Open case")).to_be_enabled()
        expect(shipment).to_have_value("5302")
        expect(issue).to_have_value("One pickup scan missing")
        expect(expected).to_have_value("Two acceptance scans")
        expect(tried).to_have_value("Checked the summary and manifest")
        assert not submissions

        with page.expect_response(ORIGIN + "/api/report") as saved:
            _button(page, "Open case").tap()
        assert saved.value.ok
        expect(page.locator("#decision")).to_have_text("One pickup scan missing")
        expect(page.get_by_role("article")).to_contain_text("Order #5302")
        assert saved.value.json()["tried"] == "Checked the summary and manifest"
        assert submissions == ["POST"] and not errors


@pytest.mark.suite("browser-journey")
def test_auditor_refresh_updates_clock_and_timeline(request):
    reset_database()
    request.addfinalizer(reset_database)
    errors, reads = [], []
    with live() as chrome:
        lead = _session(chrome, errors, "lead")
        auditor = _session(chrome, errors, "audit")
        refresh = _button(auditor, "Refresh")
        toolbar = auditor.locator(".toolbar")
        timeline = auditor.get_by_role("list")
        expect(timeline).to_contain_text("/api/audit")
        expect(timeline).not_to_contain_text("/api/clock")
        expect(toolbar).to_contain_text("sync just now")
        expect(toolbar).to_contain_text("3:35 PM ET")
        auditor.on("request", lambda r: reads.append((r.method, r.url))
                   if r.url.startswith(ORIGIN + "/api/") else None)

        _button(lead, "+5 min").click()
        expect(lead.locator("#decision")).to_have_text("Pickup at risk in 20 minutes")
        refresh.click()
        expect(toolbar).to_contain_text("3:40 PM ET")
        expect(toolbar).to_contain_text("sync 5 min ago")
        expect(auditor.get_by_role("main")).to_contain_text("Newark · Jun 16, 2026, 3:40 PM ET")
        expect(timeline).to_contain_text("/api/clock")

        _button(lead, "Simulate stale feed").click()
        expect(lead.locator("#decision")).to_have_text("Pickup status unknown")
        _button(auditor, "Refresh report").click()
        expect(toolbar).to_contain_text("sync 55 min ago")
        expect(timeline.get_by_text("/api/clock", exact=True)).to_have_count(2)

        # A new event must appear even if the clock and feed age are unchanged.
        _report(lead, "5302")
        expect(timeline).not_to_contain_text("/api/report")
        refresh.click()
        expect(timeline).to_contain_text("/api/report")
        expect(timeline).not_to_contain_text("One pickup scan missing")
        expect(auditor.get_by_role("navigation", name="Evidence reports")).to_have_count(0)
        assert reads == [("GET", ORIGIN + "/api/session"), ("GET", ORIGIN + "/api/audit")] * 3
        assert not errors


@pytest.mark.suite("browser-journey")
def test_auditor_refresh_recovers_only_in_same_workspace(request):
    reset_database()
    request.addfinalizer(reset_database)
    with live() as chrome:
        context = chrome.new_context()
        page = context.new_page()
        errors, audit_reads = [], []
        page.on("pageerror", lambda error: errors.append(type(error).__name__))
        page.on("request", lambda r: audit_reads.append(r.method)
                if r.url == ORIGIN + "/api/audit" else None)
        page.goto(ORIGIN)
        expect(page.locator("#decision")).to_be_visible()
        page.get_by_label("Signed-in identity").select_option("audit")
        timeline = page.get_by_role("list")
        expect(timeline).to_contain_text("/api/audit")

        page.route("**/api/session", lambda route: route.abort(), times=1)
        _button(page, "Refresh").click()
        expect(page.get_by_role("alert")).to_contain_text("may be outdated")
        expect(timeline).to_have_count(0)
        assert audit_reads == ["GET"]
        _button(page, "Try again").click()
        expect(timeline).to_contain_text("/api/audit")
        expect(page.get_by_role("alert")).to_have_count(0)
        assert audit_reads == ["GET", "GET"]

        # The two tabs share a session. Never load Pine's log under Harbor's heading.
        other = context.new_page()
        other.goto(ORIGIN)
        expect(other.get_by_role("list")).to_contain_text("/api/audit")
        other.get_by_label("Workspace", exact=True).select_option("b")
        expect(other.get_by_role("main")).to_contain_text("Pine Supply")
        expect(other.get_by_role("list")).to_contain_text("/api/audit")
        _button(page, "Refresh report").click()
        expect(_button(page, "Sign in")).to_be_visible()
        expect(timeline).to_have_count(0)
        assert audit_reads == ["GET", "GET"] and not errors


@pytest.mark.suite("browser-journey")
def test_owner_filter_survives_last_case_handoff(request):
    reset_database()
    request.addfinalizer(reset_database)
    errors = []
    with live() as chrome:
        amy = _session(chrome, errors, "amy")
        _report(amy, "5302")
        lead = _session(chrome, errors, "lead")
        owner = lead.get_by_role("combobox", name="Filter by owner")
        case = lead.get_by_role("button", name="Order #5302")
        pickup = lead.get_by_role("button", name="Order #4821")
        owner.select_option(label="Amy Kim")
        expect(case).to_contain_text("Amy Kim")
        expect(pickup).to_have_count(0)

        _button(amy, "Hand off").click()
        with amy.expect_response("**/action") as sent:
            _button(amy, "Send to internal queue").click()
        assert sent.value.ok and sent.value.json()["owner"] == "a-lead"
        _button(lead, "Refresh").click()
        expect(lead.get_by_text("No matching cases.", exact=True)).to_be_visible()
        expect(owner).to_have_value("Amy Kim")
        expect(case).to_have_count(0)
        expect(pickup).to_have_count(0)

        owner.select_option(label="All owners")
        expect(case).to_contain_text("Maya Chen")
        expect(pickup).to_be_visible()
        expect(owner.get_by_role("option", name="Amy Kim")).to_have_count(0)
        owner.select_option(label="Unassigned")
        expect(owner.get_by_role("option", name="Unassigned")).to_have_count(1)
        _button(lead, "Clear filters").click()
        expect(owner).to_have_value("")
        expect(case).to_be_visible()
        assert not errors


@pytest.mark.suite("browser-journey")
def test_handoff_draft_requires_current_case(request):
    from support import browser

    reset_database()
    request.addfinalizer(reset_database)
    lead = browser("a-lead")
    errors = []
    with live() as chrome:
        amy = _session(chrome, errors, "amy")
        case_id = _report(amy, "5302")
        path = f"/api/cases/{case_id}/action"
        writes = []
        amy.on("request", lambda req: writes.append(req.method) if req.url == ORIGIN + path else None)
        _button(amy, "Hand off").click()
        draft = amy.get_by_label("Handoff summary")
        edited = draft.input_value() + "\nPlease check with the carrier."
        draft.fill(edited)
        send = _button(amy, "Send to internal queue")
        refresh = _button(amy, "Refresh")
        with amy.expect_response("**/api/cases") as same:
            refresh.click()
        assert same.value.ok
        expect(refresh).to_be_enabled()
        expect(draft).to_have_value(edited)
        expect(send).to_be_enabled()

        note = "Lead checked the manifest and found one scan missing."
        result = lead.post(path, json={"rev": 1, "action": "attempt", "text": note})
        assert result.status_code == 200
        amy.locator("summary").filter(has_text="Case timeline").click()
        refresh.click()
        expect(amy.get_by_text(note, exact=True)).to_be_visible()
        expect(send).to_be_disabled()
        expect(amy.get_by_role("alert")).to_contain_text("Case changed")
        expect(draft).to_have_value(edited)
        draft.evaluate("el => el.form.requestSubmit()")
        _button(amy, "Hand off").click()
        expect(draft).to_be_focused()
        rebuilt = draft.input_value()
        assert note in rebuilt and "3:40 PM ET" in rebuilt
        assert not writes
        with amy.expect_response(ORIGIN + path) as saved:
            send.click()
        assert saved.value.ok and writes == ["POST"]
        assert saved.value.request.post_data_json["rev"] == result.json()["rev"]
        assert saved.value.json()["events"][-1]["text"] == rebuilt
        assert not errors


@pytest.mark.suite("browser-journey")
def test_case_editor_closes_after_reassignment(request):
    from support import browser

    reset_database()
    request.addfinalizer(reset_database)
    errors = []
    with live() as chrome:
        amy = _session(chrome, errors, "amy")
        case_id = _report(amy, "5302")
        _button(amy, "Resolve").click()
        draft = amy.get_by_label("How did you resolve it?")
        draft.fill("Found the second scan on the manifest.")
        assigned = browser("a-lead").post(f"/api/cases/{case_id}/action", json={
            "rev": 1, "action": "assign", "text": "a-ben"})
        assert assigned.status_code == 200
        _button(amy, "Refresh").click()
        expect(amy.get_by_role("article")).to_contain_text("Ben Reed")
        expect(_button(amy, "Resolve")).to_have_count(0)
        expect(draft).to_have_count(0)
        expect(_button(amy, "Confirm resolve")).to_have_count(0)
        assert not errors


@pytest.mark.suite('handoff-evidence')
def test_independent_exercise_remains_unverified():
    handoff=Path("docs/operator-exercise.md").read_text().lower()
    assert 'withdraw' in handoff and 'dispute' in handoff
    assert 'pending' in handoff or 'unverified' in handoff
    assert 'minutes saved' not in handoff
    for size in (390,768,1366,1440):
        assert Path(f'build/reports/inbox-{size}.png').stat().st_size>15000


@pytest.mark.suite("browser-journey")
def test_late_help_cannot_replace_current_handoff(request):
    from support import browser

    reset_database()
    request.addfinalizer(reset_database)
    errors = []
    with live() as chrome:
        amy = _session(chrome, errors, "amy")
        case_id = _report(amy, "5302")
        # Hold only the delivery of the real, already decoded help response.
        amy.evaluate("""() => {
            const read = Response.prototype.json
            Response.prototype.json = async function () {
                const data = await read.call(this)
                if (this.url.endsWith("/help")) {
                    Response.prototype.json = read
                    await new Promise(resolve => { window.releaseHelp = resolve })
                }
                return data
            }
        }""")
        with amy.expect_response("**/help") as help_response:
            _button(amy, "Ask for help").click()
        assert help_response.value.ok
        amy.wait_for_function("typeof window.releaseHelp === 'function'")
        note = "Lead confirmed the second parcel is still at the dock."
        assert note not in help_response.value.json()["summary"]
        updated = browser("a-lead").post(f"/api/cases/{case_id}/action", json={
            "rev": 1, "action": "attempt", "text": note})
        assert updated.status_code == 200
        amy.locator("summary").filter(has_text="Case timeline").click()
        _button(amy, "Refresh").click()
        expect(amy.get_by_text(note, exact=True)).to_be_visible()
        amy.evaluate("window.releaseHelp()")
        _button(amy, "Hand off").click()
        draft = amy.get_by_label("Handoff summary")
        expect(draft).to_be_focused()
        assert note in draft.input_value()
        expect(amy.get_by_role("region", name="Support answer")).to_have_count(0)
        assert not errors


@pytest.mark.suite("accessible-layout")
def test_mobile_inbox_keeps_returned_focus_in_view(request):
    reset_database()
    request.addfinalizer(reset_database)
    with live() as chrome:
        page = chrome.new_page(viewport={"width": 683, "height": 384}, has_touch=True)
        errors = []
        page.on("pageerror", lambda error: errors.append(type(error).__name__))
        page.goto(ORIGIN)
        back = _button(page, "Risk inbox")
        back.tap()
        _report(page, "5302")
        heading = page.locator("#decision")
        expect(heading).to_be_focused()
        page.keyboard.press("Escape")
        entry = page.get_by_role("button").filter(has_text="Order #5302")
        expect(entry).to_be_focused()
        expect(entry).to_have_attribute("aria-expanded", "false")
        expect(entry).to_be_in_viewport(ratio=1)

        page.keyboard.press("Enter")
        expect(heading).to_be_focused()
        back.tap()
        expect(entry).to_be_focused()
        expect(entry).to_be_in_viewport(ratio=1)

        page.keyboard.press("Tab")
        report = _button(page, "Report a delivery issue")
        expect(report).to_be_focused()
        page.keyboard.press("Enter")
        expect(heading).to_have_text("Report a delivery issue")
        expect(heading).to_be_focused()
        page.keyboard.press("Escape")
        expect(report).to_be_focused()
        expect(report).to_be_in_viewport(ratio=1)
        assert not errors


@pytest.mark.suite("browser-journey")
def test_review_queue_refresh_loads_supporting_case(request):
    from test_C05 import _private_submission

    reset_database()
    request.addfinalizer(reset_database)
    errors = []
    with live() as chrome:
        eng = _session(chrome, errors, "eng")
        refresh = _button(eng, "Refresh queue")
        expect(_button(eng, "Refresh")).to_be_enabled()
        expect(eng.get_by_text("No submissions to review.")).to_be_visible()

        # The reviewer already has the queue open when the employee submits a fix.
        amy, _, _, case, _, item = _private_submission()
        refresh.click()
        entry = eng.get_by_role("article")
        expect(entry).to_contain_text("Awaiting independent review.")
        expect(refresh).to_be_enabled()
        expect(entry).to_contain_text("Order #5301")
        entry.get_by_text("Supporting case", exact=True).click()
        expect(entry.get_by_text(case["events"][-1]["text"], exact=True)).to_be_visible()
        expect(_button(entry, "Publish")).to_be_enabled()

        # Preserve work on an unchanged case. A new event requires a fresh check.
        draft = entry.get_by_label("Supporting evidence")
        checked = entry.get_by_role("checkbox", name="I verified the manifest and acceptance scan.")
        draft.fill("Verified both carrier records")
        checked.check()
        with eng.expect_response("**/api/submissions"):
            refresh.click()
        expect(refresh).to_be_enabled()
        expect(draft).to_have_value("Verified both carrier records")
        expect(checked).to_be_checked()

        note = "The second acceptance needs another check"
        result = amy.post(f"/api/cases/{case['id']}/action", json={
            "rev": case["rev"], "action": "reopen", "text": note})
        assert result.status_code == 200
        with eng.expect_response("**/api/submissions") as updated:
            refresh.click()
        assert updated.value.json()[0]["rev"] == item["rev"]
        expect(refresh).to_be_enabled()
        expect(entry.get_by_text(note, exact=True)).to_be_visible()
        expect(draft).to_have_value("")
        expect(checked).not_to_be_checked()

        # A withdrawal changes only the submission. The toolbar must pick it up too.
        withdrawn = amy.post(f"/api/submissions/{item['id']}/withdraw", json={"rev": item["rev"]})
        assert withdrawn.status_code == 200
        _button(eng, "Refresh").click()
        expect(entry).to_contain_text("withdrawn")
        expect(_button(entry, "Publish")).to_have_count(0)
        assert not errors


@pytest.mark.suite("browser-journey")
def test_review_queue_preserves_draft_when_case_read_fails(request):
    from test_C05 import _private_submission

    reset_database()
    request.addfinalizer(reset_database)
    _private_submission()
    with live() as chrome:
        eng = chrome.new_page()
        errors = []
        eng.on("pageerror", lambda error: errors.append(type(error).__name__))
        eng.goto(ORIGIN)
        expect(eng.locator("#decision")).to_be_visible()
        eng.get_by_label("Signed-in identity").select_option("eng")
        entry = eng.get_by_role("article")
        refresh = _button(eng, "Refresh queue")
        expect(_button(entry, "Publish")).to_be_enabled()
        draft = entry.get_by_label("Supporting evidence")
        checked = entry.get_by_role("checkbox", name="I verified the manifest and acceptance scan.")
        draft.fill("Confirmed both reference numbers")
        checked.check()

        # A missing case blocks approval, but does not prove the case changed.
        eng.route("**/api/cases", lambda route: route.abort(), times=1)
        refresh.click()
        expect(entry.get_by_role("alert")).to_contain_text("supporting case")
        expect(_button(entry, "Publish")).to_have_count(0)
        expect(refresh).to_be_enabled()
        refresh.click()
        expect(entry).to_contain_text("Order #5301")
        expect(_button(entry, "Publish")).to_be_enabled()
        expect(draft).to_have_value("Confirmed both reference numbers")
        expect(checked).to_be_checked()
        assert not errors


@pytest.mark.suite("browser-journey")
def test_withdrawal_confirmation_tracks_submission_revision(request):
    from test_C05 import _private_submission, review_item

    reset_database()
    request.addfinalizer(reset_database)
    _, _, engineer, _, _, pending = _private_submission()
    errors = []
    with live() as chrome:
        amy = _session(chrome, errors, "amy")
        amy.get_by_role("button").filter(has_text="Order #5301").click()
        amy.locator("summary").filter(has_text="Share what worked").click()
        check = _button(amy, "Check status")
        confirm = _button(amy, "Confirm withdrawal")
        withdraw = _button(amy, "Withdraw")
        withdraw.click()
        expect(confirm).to_be_visible()

        # A status check on the same pending revision keeps the choice intact.
        with amy.expect_response("**/api/submissions") as unchanged:
            check.click()
        assert unchanged.value.json()[0]["rev"] == pending["rev"]
        expect(confirm).to_be_enabled()

        published = review_item(engineer, pending)
        assert published["id"] == pending["id"] and published["rev"] > pending["rev"]
        check.click()
        expect(amy.get_by_text("Version 1", exact=True)).to_be_visible()
        expect(confirm).to_have_count(0)

        withdraw.click()
        with amy.expect_response("**/withdraw") as result:
            confirm.click()
        assert result.value.request.post_data_json == {"rev": published["rev"]}
        assert result.value.json()["status"] == "withdrawn"
        expect(withdraw).to_have_count(0)
        expect(confirm).to_have_count(0)
        assert not errors


@pytest.mark.suite("browser-journey")
def test_handoff_after_help_preserves_confirmed_result(request):
    reset_database()
    request.addfinalizer(reset_database)
    errors = []
    with live() as chrome:
        amy = _session(chrome, errors, "amy")
        _report(amy, "5302")
        note = ("Checked both tracking references in the packing record and found "
                "the second scan was absent.")
        _button(amy, "Save attempted step").click()
        amy.get_by_label("Attempted check and result").fill(note)
        with amy.expect_response("**/action") as saved:
            _button(amy, "Save to case").click()
        assert saved.value.json()["events"][-1]["text"] == note

        _ask(amy, "Where is the second acceptance scan?")
        _button(amy, "Skip to human help").click()
        draft = amy.get_by_label("Handoff summary")
        expect(draft).to_be_focused()
        summary = draft.input_value()
        assert note in summary
        assert "3:40 PM ET" in summary and len(summary) <= 500
        with amy.expect_response("**/action") as sent:
            _button(amy, "Send to internal queue").click()
        case = sent.value.json()
        assert case["owner"] == "a-lead" and case["due"] == saved.value.json()["due"]
        assert case["events"][-1]["action"] == "handoff"
        assert case["events"][-1]["text"] == summary
        assert not errors


@pytest.mark.suite("accessible-layout")
def test_assign_moves_keyboard_focus_to_owner(request):
    reset_database()
    request.addfinalizer(reset_database)
    errors = []
    with live() as chrome:
        lead = _session(chrome, errors, "lead")
        expect(lead.get_by_role("article")).to_contain_text("Order #4821")
        lead.locator("summary").filter(has_text="Case actions").focus()
        lead.keyboard.press("Enter")
        lead.keyboard.press("Tab")
        expect(_button(lead, "Assign")).to_be_focused()
        lead.keyboard.press("Enter")

        owner = lead.get_by_role("combobox", name="Assign to")
        expect(owner).to_be_visible()
        expect(owner).to_be_focused()
        lead.keyboard.press("ArrowDown")
        expect(owner).to_have_value("a-amy")
        lead.keyboard.press("Tab")
        expect(_button(lead, "Confirm assign")).to_be_focused()
        with lead.expect_response("**/action") as saved:
            lead.keyboard.press("Enter")
        assert saved.value.json()["owner"] == "a-amy"
        expect(lead.get_by_role("article")).to_contain_text("Amy Kim")
        assert not errors


@pytest.mark.suite("browser-journey")
def test_operations_refresh_tracks_warehouse_sync(request):
    reset_database()
    request.addfinalizer(reset_database)
    errors = []
    with live() as chrome:
        lead = _session(chrome, errors, "lead")
        eng = _session(chrome, errors, "eng")
        toolbar = eng.locator(".toolbar")
        coverage = eng.locator(".report-section")
        _button(eng, "Operations").click()
        expect(toolbar).to_contain_text("sync just now")
        expect(coverage).to_contain_text("Warehouse sync 0 min ago")

        _button(lead, "Simulate stale feed").click()
        expect(lead.locator("#decision")).to_have_text("Pickup status unknown")
        _button(eng, "Refresh").click()
        expect(toolbar).to_contain_text("sync 55 min ago")
        expect(coverage).to_contain_text("Warehouse sync 55 min ago")

        _button(lead.get_by_role("article"), "Restore feed").click()
        expect(lead.locator("#decision")).to_have_text("Pickup at risk in 25 minutes")
        report = _button(eng, "Refresh report")
        report.click()
        expect(coverage).to_contain_text("Warehouse sync 0 min ago")
        expect(toolbar).to_contain_text("sync just now")

        # Worker health can change even when the simulation clock stands still.
        with eng.expect_response("**/api/operations") as same_clock:
            report.click()
        assert same_clock.value.ok
        expect(report).to_be_enabled()

        # The feed can also change while the engineer is on a different tab.
        _button(eng, "Audit").click()
        expect(eng.get_by_role("list")).to_contain_text("/api/audit")
        _button(lead, "Simulate stale feed").click()
        expect(lead.locator("#decision")).to_have_text("Pickup status unknown")
        _button(eng, "Operations").click()
        expect(coverage).to_contain_text("Sync age changed. Refresh the report.")
        expect(coverage).not_to_contain_text("55 min ago")
        report.click()
        expect(toolbar).to_contain_text("sync 55 min ago")
        expect(coverage).to_contain_text("Warehouse sync 55 min ago")
        assert not errors


@pytest.mark.suite("browser-journey")
def test_performance_export_requires_reportable_outcomes(request):
    import csv
    from memories import _read, _worked
    from support import admin, sql
    from test_C05 import ask, publish

    reset_database()
    request.addfinalizer(reset_database)
    _, ben, _, _, _, checklist = publish()
    # Give Ben four more cases like #5302.
    with admin.begin() as c:
        sql(c, """with shipments as (
            insert into shipment(tenant,number,parcels,scans,second_scan)
            select 'a','T'||n,2,1,true from generate_series(1,4) n returning id,tenant)
            insert into incident(tenant,shipment,reporter,owner,opened,due,issue,expected,tried)
            select tenant,id,'a-ben','a-ben',clock,clock+interval '5 minutes',
                   'Missing scan','Two scans','Checked summary'
            from shipments join company using(tenant)""")
    cases = [row for row in _read(ben, "cases") if row["owner"] == "a-ben"]
    assert len(cases) == 5
    for row in cases:
        assert ask(ben, row)["version"] == checklist["version"]
    for row in cases[:-1]:
        _worked(ben, row, checklist["version"])

    errors = []
    with live() as chrome:
        eng = _session(chrome, errors, "eng")
        _button(eng, "Performance").click()
        # Two requests before publication and five matches, but only four attempts.
        expect(eng.get_by_text("5 / 7", exact=True)).to_be_visible()
        expect(eng.get_by_text("No versions meet the reporting threshold.")).to_be_visible()
        sparse = eng.request.get(ORIGIN + "/api/export")
        assert sparse.ok and len(sparse.text().splitlines()) == 1
        expect(eng.locator('a[href="/api/export"]')).to_have_count(0)

        _worked(ben, cases[-1], checklist["version"])
        _button(eng, "Refresh report").click()
        link = eng.get_by_role("link", name="Export checklist outcomes CSV")
        expect(link).to_be_visible()
        expect(link).to_have_attribute("href", "/api/export")
        expect(link).to_have_attribute("download", "delaycue-performance.csv")
        expect(eng.locator(".report-section").filter(has_text="Eligible requests").get_by_role("link")).to_have_count(0)
        exported = eng.request.get(ORIGIN + link.get_attribute("href"))
        assert exported.ok
        rows = list(csv.DictReader(exported.text().splitlines()))
        assert len(rows) == 1 and rows[0]["attempts"] == rows[0]["displayed"] == "5"
        assert "eligible" not in rows[0]
        assert not errors


@pytest.mark.suite("accessible-layout")
@pytest.mark.parametrize("view", ["pickup", "report"])
def test_escape_preserves_composing_draft(request, view):
    reset_database()
    request.addfinalizer(reset_database)
    errors = []
    with live() as chrome:
        page = _session(chrome, errors, "lead")
        if view == "pickup":
            entry = page.get_by_role("button").filter(has_text="Order #4821")
            field = page.get_by_label("Question for delivery support")
        else:
            entry = _button(page, "Report a delivery issue")
            entry.click()
            field = page.get_by_label("What went wrong?")

        draft = "Waiting for a second scan"
        field.fill(draft)
        # Escape belongs to the input method while it is composing text.
        field.dispatch_event("keydown", {"key": "Escape", "isComposing": True})
        expect(field).to_be_focused()
        expect(field).to_have_value(draft)

        # A field that already handled Escape must also keep its draft.
        field.evaluate("el => el.addEventListener('keydown', e => e.preventDefault(), {once:true})")
        page.keyboard.press("Escape")
        expect(field).to_be_focused()
        expect(field).to_have_value(draft)

        page.keyboard.press("Escape")
        expect(field).to_have_count(0)
        expect(entry).to_be_focused()
        assert not errors


@pytest.mark.suite("browser-journey")
def test_performance_tracks_workspace_refresh(request):
    from test_C05 import ask, publish, report_case

    reset_database()
    request.addfinalizer(reset_database)
    _, ben, reviewer, _, second, checklist = publish()
    # The first two requests preceded publication. Neither of these two matches.
    for number in ("5303", "5304"):
        assert not ask(ben, report_case(ben, number))["step"]

    errors = []
    with live() as chrome:
        eng = _session(chrome, errors, "eng")
        _button(eng, "Performance").click()
        matches = eng.locator("dl.metrics div").filter(has_text="Approved matches / eligible").locator("dd")
        expect(matches).to_have_text("Suppressed")

        # The fifth case makes request totals visible without advancing the clock.
        assert ask(ben, report_case(ben, "5305"))["version"] == checklist["version"]
        totals = reviewer.get("/api/performance").json()
        assert (totals["matched"], totals["eligible"]) == (1, 5)
        _button(eng, "Refresh").click()
        expect(matches).to_have_text("1 / 5")

        assert ask(ben, second)["version"] == checklist["version"]
        _button(eng, "Refresh report").click()
        expect(matches).to_have_text("2 / 6")
        expect(eng.locator('a[href="/api/export"]')).to_have_count(0)
        assert not errors
