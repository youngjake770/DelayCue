"""Session-only troubleshooting memory, using the same role as the application."""

import pytest
from fastapi import HTTPException
from sqlalchemy.exc import DBAPIError

from delaycue.cases import report
from delaycue.db import sql
from delaycue.identity import context
from delaycue.memory import history, remember
from support import admin, browser, scope


def _open_chat(c, user, number):
    case = report(c, user, number, "One scan missing", "Two scans", "Checked summary")
    return case.id


@pytest.mark.suite("chat-reset")
def test_chat_is_bounded_and_case_specific():
    with scope("a-amy") as (c, u):
        case = _open_chat(c, u, "5304")
        other = _open_chat(c, u, "5305")
        turns = remember(c, u, case, "ask", "Missing scan · amy@example.invalid #ZX908771")
        assert "scan" in turns[-1].question.lower()
        assert all(secret not in repr(turns) for secret in ("amy", "example", "ZX908771"))
        assert not history(c, u, other)
        for _ in range(12):
            remember(c, u, case, "ask", "Missing scan on parcel two")
        remember(c, u, case, "checked", "")
        turns = remember(c, u, case, "failed", "")
        assert len(turns) <= 8
        assert [turn.action for turn in turns[-2:]] == ["checked", "failed"]
        assert sql(c, "select count(*) from turns").scalar_one() == len(turns)
        assert all(turn.at == u.now for turn in turns)
        for _ in range(9):
            turns = remember(c, u, case, "ask", "Missing scan")
        assert len(turns) <= 8
        assert {"checked", "failed"} <= {turn.action for turn in turns}
        remember(c, u, other, "ask", "Where is the scan?")
        assert not remember(c, u, case, "reset", "")
        assert not history(c, u, case)
        assert len(history(c, u, other)) == 1
        assert not remember(c, u, other, "forget", "")
        assert not sql(c, "select count(*) from turns").scalar_one()
        with pytest.raises(HTTPException):
            remember(c, u, case, "publish", "Invalid action")


@pytest.mark.suite("chat-reset")
def test_session_rotation_and_logout_purge_private_turns():
    owner = browser("a-amy")
    with context(owner.cookies["dc"]) as (c, u):
        case = _open_chat(c, u, "5304")
        remember(c, u, case, "failed", "")
        ref = sql(c, "select id from conversation").scalar_one()
    for who in ("a-amy", "a-ben", "a-lead", "a-eng", "b-amy"):
        with scope(who) as (c, u):
            assert not sql(c, "select count(*) from conversation where id=:id", id=ref).scalar_one()
            assert not sql(c, "select count(*) from turns where conversation_id=:id", id=ref).scalar_one()
    with pytest.raises(DBAPIError), scope("a-amy") as (c, _):
        sql(c, """insert into turns(tenant,conversation_id,action,question,at)
                  values(dc_tenant(),:ref,'checked','manifest',now())""", ref=ref)
    with scope("b-amy") as (c, u), pytest.raises(HTTPException):
        remember(c, u, case, "ask", "Missing scan?")
    assert owner.post("/api/login", json={"identity": "a-ben"}).is_success
    with admin.begin() as c:
        assert not sql(c, "select count(*) from turns where conversation_id=:id", id=ref).scalar_one()
    owner = browser("a-amy")
    with context(owner.cookies["dc"]) as (c, u):
        assert not history(c, u, case)
        remember(c, u, case, "checked", "")
        ref = sql(c, "select id from conversation").scalar_one()
    assert owner.post("/api/logout").is_success
    with admin.begin() as c:
        assert not sql(c, "select count(*) from conversation where id=:ref", ref=ref).scalar_one()


@pytest.mark.suite("chat-reset")
def test_chat_idle_expiry_and_clock_rewind():
    owner = browser("a-amy")
    token = owner.cookies["dc"]
    with context(token) as (c, u):
        case = _open_chat(c, u, "5304")
        remember(c, u, case, "checked", "")
        ref = sql(c, "select id from conversation").scalar_one()
    lead = browser("a-lead")
    try:
        for _ in range(5):
            assert lead.post("/api/clock", json={"action": "advance"}).is_success
        with context(token) as (c, u):
            assert history(c, u, case)[0].action == "checked"
        assert lead.post("/api/clock", json={"action": "advance"}).is_success
        with context(token) as (c, u):
            assert not history(c, u, case)
        with admin.begin() as c:
            assert not sql(c, "select count(*) from turns where conversation_id=:id", id=ref).scalar_one()
    finally:
        assert lead.post("/api/clock", json={"action": "reset"}).is_success
    with context(token) as (c, u):
        assert not history(c, u, case)
