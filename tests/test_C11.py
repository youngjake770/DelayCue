import json
from pathlib import Path
import pytest
from journey import _button, _report, _session, test_employee_review_reuse_and_withdrawal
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

@pytest.mark.suite('handoff-evidence')
def test_independent_exercise_remains_unverified():
    handoff=Path("docs/operator-exercise.md").read_text().lower()
    assert 'withdraw' in handoff and 'dispute' in handoff
    assert 'pending' in handoff or 'unverified' in handoff
    assert 'minutes saved' not in handoff
    for size in (390,768,1366,1440):
        assert Path(f'build/reports/inbox-{size}.png').stat().st_size>15000
