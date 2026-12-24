"""Prove the four memories stay separate through the authenticated product API."""
from uuid import uuid4

import pytest

from conftest import reset_database
from support import browser
from test_C05 import FIX, QUESTION, ask, publish, report_case, review_item


@pytest.fixture
def fresh_memory():
    reset_database()
    return publish()


def _read(client, route):
    response = client.get(f"/api/{route}")
    assert response.status_code == 200
    return response.json()


def _worked(client, case, version):
    response = client.post(f"/api/cases/{case['id']}/feedback",
                           json={"version": version, "rating": "worked"})
    assert response.status_code == 200 and response.json()["ok"]


def _outcome(engineer, case, live):
    rows = [row for row in _read(engineer, "outcomes")
            if row["case_id"] == case["id"] and row["version"] == live["version"]]
    assert len(rows) == 1 and rows[0]["edition"] == live["edition"]
    assert rows[0]["number"] == case["number"]
    return rows[0]


@pytest.mark.suite("memory-isolation")
def test_private_failure_and_confirmed_attempt_have_different_visibility(fresh_memory):
    _, ben, _, _, case, live = fresh_memory
    separate_session, lead = browser("a-ben"), browser("a-lead")
    assert ask(ben, case)["version"] == live["version"]
    assert not ask(ben, case, action="failed")["step"]
    assert not ask(ben, case)["step"]
    assert ask(separate_session, case)["version"] == live["version"]
    assert ask(lead, case)["version"] == live["version"]
    assert not ask(ben, case, action="reset")["step"]
    assert ask(ben, case)["version"] == live["version"]

    attempted = "Manifest check failed"
    route = f"/api/cases/{case['id']}/action"
    result = ben.post(route, json={"rev": case["rev"], "action": "attempt", "text": attempted})
    assert result.status_code == 200
    saved = result.json()
    assert saved["events"][-1]["text"] == attempted
    ask(ben, case, action="forget")
    for client in (ben, separate_session, lead):
        response = ask(client, case)
        assert not response["step"] and attempted in response["summary"]
        assert "hand off" in response["message"].lower()
    transfer = ben.post(route, json={"rev": saved["rev"], "action": "handoff",
                                    "text": "Review missing scan against carrier evidence."})
    assert transfer.status_code == 200 and transfer.json()["due"] == case["due"]
    authorized = next(x for x in _read(lead, "cases") if x["id"] == case["id"])
    assert attempted in str(authorized["events"])
    assert QUESTION not in str(authorized["events"])


@pytest.mark.suite("memory-isolation")
def test_versioned_outcome_neither_publishes_nor_grants_access(fresh_memory):
    amy, ben, eng, first, case, live = fresh_memory
    positive = ask(ben, case)
    assert positive["version"] == live["version"]
    _worked(ben, case, live["version"])
    row = _outcome(eng, case, live)
    assert row["result"] == "unknown"  # Employee report only.
    outcome = dict(case_id=case["id"], version=live["version"], rev=row["rev"],
                   result="resolved", evidence="Verified both acceptance scans independently.")
    assert ben.post("/api/outcomes", json=outcome).status_code == 403
    foreign = browser("b-eng")
    assert not _read(foreign, "outcomes")
    assert foreign.post("/api/outcomes", json=outcome).status_code in (403, 404)
    for changed in ({"case_id": first["id"]}, {"version": str(uuid4())}):
        assert eng.post("/api/outcomes", json=outcome | changed).status_code in (404, 409)
    assert eng.post("/api/outcomes", json=outcome).status_code == 200
    resolved = _outcome(eng, case, live)
    assert resolved["result"] == "resolved" and resolved["rev"] > row["rev"]
    correction = dict(outcome, result="failed", evidence="Later carrier evidence contradicted this result.")
    assert eng.post("/api/outcomes", json=correction).status_code == 409
    assert eng.post("/api/outcomes", json=correction | {"rev": resolved["rev"]}).status_code == 200
    assert _outcome(eng, case, live)["result"] == "failed"

    assert amy.post(f"/api/cases/{case['id']}/help", json={"action": "ask"}).status_code == 404
    assert not ask(ben, report_case(ben, "5304"))["step"]
    assert not _read(ben, "submissions")
    assert ask(ben, case)["step"] == positive["step"]
    review_item(eng, live, "revoke")
    after = ask(ben, case)
    assert not after["step"] and not after["version"]
    assert ben.get(f"/api/citations/{live['version']}").status_code == 404


@pytest.mark.suite("privacy-suppression")
def test_repeats_do_not_unlock_sparse_counts_or_exports(fresh_memory):
    amy, ben, eng, first, case, live = fresh_memory
    for _ in range(6):
        assert ask(ben, case)["version"] == live["version"]
        _worked(ben, case, live["version"])
    assert _outcome(eng, case, live)["result"] == "unknown"
    sparse = _read(eng, "performance")
    assert sparse["suppressed"] and sparse["cohorts"] == []
    assert all(sparse[key] is None for key in ("eligible", "matched", "escalations"))
    auditor = browser("a-audit")
    for actor in (amy, ben, browser("a-lead"), auditor):
        for route in ("performance", "outcomes", "export"):
            assert actor.get(f"/api/{route}").status_code == 403
    assert ben.get("/api/audit").status_code == 403
    audits = [_read(actor, "audit") for actor in (auditor, eng)]
    assert all(audits)
    export = eng.get("/api/export")
    assert export.status_code == 200 and "text/csv" in export.headers["content-type"]
    for value in (first["id"], case["id"], live["version"], "a-ben", "a-amy", "Ben Reed"):
        assert value not in export.text and value not in str(sparse)
    for value in (FIX["verified"], FIX["fix"], QUESTION, first["tried"]):
        assert value not in str(audits) and value not in export.text
    assert eng.get("/api/export?fields=actor").status_code == 400
