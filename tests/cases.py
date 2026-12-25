from datetime import timedelta

import pytest
from fastapi import HTTPException

from delaycue.cases import act, get, list_cases, report, sweep, timer
from delaycue.db import sql
from delaycue.workers.queue import dispatch
from support import scope


@pytest.mark.suite("case-lifecycle")
def test_manual_case_revision_and_scope():
    with scope("b-amy") as (c, u):
        args = ("5304", "Scan unclear", "Acceptance", "Checked summary")
        first = report(c, u, *args)
        assert first.kind == "report" and first.owner == u.identity
        assert report(c, u, *args).id == first.id
        with pytest.raises(HTTPException):
            report(c, u, "H001", *args[1:])
        with pytest.raises(HTTPException):
            act(c, u, first.id, first.rev, "assign", "b-ben")
        case = act(c, u, first.id, first.rev, "acknowledge", "")
        with pytest.raises(HTTPException) as stale:
            act(c, u, first.id, first.rev, "dismiss", "Already checked")
        assert stale.value.status_code == 409
        with pytest.raises(HTTPException):
            act(c, u, first.id, case.rev, "dismiss", "  ")
        for action, text, state in [
            ("snooze", "", "snoozed"), ("dismiss", "Duplicate scan", "dismissed"),
            ("dispute", "Check again", "dismissed"), ("reopen", "", "open"),
            ("resolve", "Acceptance confirmed", "resolved")]:
            case = act(c, u, case.id, case.rev, action, text)
            assert case.state == state
        assert len(case.events) == case.rev
    for who in ("b-ben", "a-lead", "a-amy", "b-audit"):
        with scope(who) as (c, _):
            assert first.id not in {x.id for x in list_cases(c)}
            with pytest.raises(HTTPException) as denied:
                get(c, first.id)
            assert denied.value.status_code == 404
    with scope("b-eng") as (c, u):
        assert get(c, first.id).state == "resolved"
        with pytest.raises(HTTPException):
            act(c, u, case.id, case.rev, "reopen", "")


@pytest.mark.suite("handoff")
def test_transfer_preserves_deadline_and_confirmed_attempt():
    with scope("b-amy") as (c, u):
        case = report(c, u, "5305", "Missing scan", "Carrier acceptance", "Summary only")
        due = case.due
        assert due == u.now + timedelta(minutes=5)
        case = act(c, u, case.id, case.rev, "attempt", "Checked manifest")
        case = act(c, u, case.id, case.rev, "handoff", "Please confirm acceptance")
        assert case.owner == "b-lead" and case.due == due
        with pytest.raises(HTTPException):
            act(c, u, case.id, case.rev, "resolve", "Unverified")
    with scope("b-lead") as (c, lead):
        assert get(c, case.id).events[-2].text == "Checked manifest"
        with pytest.raises(HTTPException):
            act(c, lead, case.id, case.rev, "assign", "a-amy")
        assigned = act(c, lead, case.id, case.rev, "assign", "b-ben")
        assert assigned.owner == "b-ben" and assigned.due == due
        sql(c, "update company set clock=:d", d=due)
        sweep(c)
        sweep(c)
    for _ in range(20):
        if not dispatch({"timer": timer}):
            break
    with scope("b-amy") as (c, _):
        current = get(c, case.id)
        assert current.state == "escalated" and current.due == due
        assert [event.action for event in current.events].count("escalate") == 1
    with scope("b-lead") as (c, _):
        sql(c, "update company set clock=:start", start=due - timedelta(minutes=5))


@pytest.mark.suite("handoff")
def test_transfers_keep_escalation_until_reopen():
    with scope("b-lead") as (c, lead):
        start = lead.now
        case = report(c, lead, "5301", "Missing scan", "Two scans", "Checked summary")
        sql(c, "update company set clock=:due", due=case.due)
        sweep(c)
        overdue = get(c, case.id)
        assert overdue.state == "escalated"
        assigned = act(c, lead, case.id, overdue.rev, "assign", "b-ben")
        assert assigned.owner == "b-ben" and assigned.due == case.due
        sweep(c)
        assert get(c, case.id).rev == assigned.rev
        assert assigned.state == "escalated"

    with scope("b-ben") as (c, employee):
        sent = act(c, employee, case.id, assigned.rev, "handoff", "Check manifest")
        assert sent.owner == "b-lead" and sent.due == case.due
        assert sent.state == "escalated"

    with scope("b-lead") as (c, lead):
        sweep(c)
        current = get(c, case.id)
        assert [e.action for e in current.events] == ["report", "escalate", "assign", "handoff"]
        closed = act(c, lead, case.id, current.rev, "resolve", "Found second scan")
        reopened = act(c, lead, case.id, closed.rev, "reopen", "")
        assert reopened.state == "open" and reopened.due == case.due + timedelta(minutes=5)
        sql(c, "update company set clock=:due", due=reopened.due)
        sweep(c)
        events = get(c, case.id).events
        assert [e.at for e in events if e.action == "escalate"] == [case.due, reopened.due]
        sql(c, "update company set clock=:start", start=start)


@pytest.mark.suite("case-lifecycle")
@pytest.mark.parametrize("action,number", [
    pytest.param("acknowledge", "5302", id="acknowledge"),
    pytest.param("snooze", "5303", id="snooze"),
])
def test_overdue_action_keeps_single_escalation(action, number):
    with scope("b-lead") as (c, lead):
        case = report(c, lead, number, "Missing scan", "Carrier acceptance", "Checked summary")
        sql(c, "update company set clock=:due", due=case.due)
        sweep(c)
        overdue = get(c, case.id)
        assert overdue.state == "escalated"

        updated = act(c, lead, case.id, overdue.rev, action, "")
        sweep(c)
        current = get(c, case.id)
        actions = [event.action for event in current.events]
        assert actions == ["report", "escalate", action], actions
        assert current.rev == updated.rev == overdue.rev + 1
        assert current.state == updated.state == "escalated"
        assert current.due == case.due
        sql(c, "update company set clock=:start", start=lead.now)
