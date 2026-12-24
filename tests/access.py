"""Withdrawal on live sessions, durable jobs and a reused non-owner connection."""
from uuid import UUID

import pytest

from conftest import reset_database
from delaycue.db import engine, sql
from delaycue.identity import bind
from delaycue.retrieval import current, rank
from delaycue.retrieval.index import index
from delaycue.workers.queue import dispatch
from search import MODES, corpus
from support import admin, browser, scope
from test_C05 import QUESTION, PARAPHRASE, ask, publish


def _change(statement):
    with admin.begin() as c:
        assert sql(c, statement).rowcount == 1


def _denied(response, *private_ids):
    assert response.status_code == 401
    assert "no-store" in response.headers["cache-control"]
    assert all(str(v) not in response.text for v in private_ids)


def _check_employee_denied(client, case, version, fact_id):
    _denied(client.post("/api/recheck", json={"case_id": case["id"], "version": version}), version)
    for path in ("me", "risk", "cases", "tools/list_due_cases", "facts/" + fact_id,
                 "citations/" + version, "submissions"):
        _denied(client.get("/api/" + path), case["id"], version, fact_id)
    for action, payload in (
        ("help", {"question": QUESTION, "action": "ask"}),
        ("feedback", {"version": version, "rating": "unsafe"}),
        ("action", {"rev": case["rev"], "action": "resolve", "text": "Verified scan"}),
    ):
        _denied(client.post(f"/api/cases/{case['id']}/{action}", json=payload), case["id"], version)


@pytest.mark.suite("access-withdrawal")
def test_member_removed_during_open_transaction_preserves_others_guidance():
    # corpus() resets the database, completes publication and builds the real index.
    amy, ben, eng, _, case, item = corpus()
    lead = browser("a-lead")
    other = browser("b-ben")
    version = item["version"]
    incident, doc = UUID(case["id"]), UUID(version)
    assert ask(ben, case)["version"] == version
    fact_id = ben.get("/api/risk").json()["facts"][0]["id"]
    assert ben.get("/api/facts/" + fact_id).is_success
    assert ben.get("/api/citations/" + version).is_success
    with engine.connect() as c:
        pid = sql(c, "select pg_backend_pid()").scalar_one()
        assert bind(c, ben.cookies["dc"]).identity == "a-ben"
        assert current(c, incident, doc)
        assert doc in rank(c, incident, QUESTION, "lexical")
        assert sql(c, "select count(*) from chunk_embedding where version=:v", v=doc).scalar() > 0
        _change("update member set active=false where actor='a-ben'")
        try:
            assert sql(c, "select dc_actor()").scalar() is None
            assert current(c, incident, doc) is None
            for mode in MODES:
                assert rank(c, incident, QUESTION, mode) == []
            for table in ("incident", "conversation", "turns", "suggestion", "chunk_embedding"):
                assert sql(c, f"select count(*) from {table}").scalar_one() == 0
            _check_employee_denied(ben, case, version, fact_id)
            assert other.get("/api/me").is_success
            assert other.get("/api/citations/" + version).status_code == 404
            assert amy.get("/api/citations/" + version).is_success
            assert eng.get("/api/submissions").json()[0]["status"] == "published"
            # The original case, approval and indexed version survive a single-user loss.
            assert ask(lead, case)["version"] == version
            with scope("a-lead") as (authorized, _):
                assert current(authorized, incident, doc)
                assert doc in rank(authorized, incident, PARAPHRASE, "vector")
            c.rollback()
            with c.begin():
                assert sql(c, "select pg_backend_pid()").scalar_one() == pid
                assert sql(c, "select dc_tenant()").scalar() is None
                assert bind(c, other.cookies["dc"]).identity == "b-ben"
                assert current(c, incident, doc) is None
                assert not rank(c, incident, QUESTION, "hybrid")
        finally:
            _change("update member set active=true where actor='a-ben'")
    _denied(ben.get("/api/me"), version)
    assert ask(browser("a-ben"), case)["version"] == version


@pytest.mark.suite("access-withdrawal")
def test_engineering_demotion_invalidates_exports_and_pending_service_grants():
    reset_database()
    _, ben, eng, _, case, item = publish()
    routes = ("export", "performance", "outcomes", "operations", "evaluation", "audit")
    for name in routes:
        assert eng.get("/api/" + name).is_success
    _change("update member set role='auditor' where actor='a-eng'")
    try:
        for name in routes:
            _denied(eng.get("/api/" + name), item["id"], item["version"])
        restricted = browser("a-eng")
        assert restricted.get("/api/me").json()["role"] == "auditor"
        assert restricted.get("/api/audit").is_success
        for name in (*routes[:-1], "submissions", "cases", "citations/" + item["version"]):
            assert restricted.get("/api/" + name).status_code == 403
        assert restricted.post("/api/submissions/" + item["id"] + "/review",
                               json={"rev": item["rev"], "decision": "revoke",
                                     "reason": "Check permissions"}).status_code == 403
        # The publication remains authorized but an old actor's service grant cannot index it.
        assert dispatch({"index": index})
        with admin.begin() as c:
            assert sql(c, "select state from dc_job where kind='index' and ref=:v",
                       v=item["version"]).scalar_one() == "cancelled"
            assert not sql(c, "select count(*) from chunk_embedding where version=:v",
                           v=item["version"]).scalar()
        assert ask(ben, case)["version"] == item["version"]
    finally:
        _change("update member set role='engineer' where actor='a-eng'")
    _denied(eng.get("/api/export"), item["version"])
    assert browser("a-eng").get("/api/export").is_success


@pytest.mark.suite("access-withdrawal")
def test_company_suspension_invalidates_all_existing_sessions_only_in_that_company():
    reset_database()
    amy, ben, eng, _, case, item = publish()
    other = browser("b-eng")
    version = item["version"]
    fact_id = ben.get("/api/risk").json()["facts"][0]["id"]
    assert ask(ben, case)["version"] == version
    assert eng.get("/api/export").is_success
    _change("update company set enabled=false where tenant='a'")
    try:
        _check_employee_denied(ben, case, version, fact_id)
        _denied(amy.get("/api/submissions"), item["id"])
        _denied(eng.get("/api/export"), version)
        _denied(eng.get("/api/operations"), version)
        assert other.get("/api/export").is_success
        assert other.get("/api/submissions").json() == []
        assert other.get("/api/facts/" + fact_id).status_code == 404
        assert other.get("/api/citations/" + version).status_code == 404
        assert not ben.post("/api/login", json={"identity":"a-ben"}).is_success
    finally:
        _change("update company set enabled=true where tenant='a'")
    for old in (amy, ben, eng):
        _denied(old.get("/api/me"), version)
    assert ask(browser("a-ben"), case)["version"] == version
    assert browser("a-eng").get("/api/export").is_success
    assert other.get("/api/export").is_success
