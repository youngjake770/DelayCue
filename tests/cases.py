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
