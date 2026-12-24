"""No direct knowledge writes. Drive the published API through three distinct sessions."""
from uuid import uuid4

import pytest

from conftest import reset_database
from lexical import *
from review import *
from support import browser


QUESTION = "Missing pickup scan for the second parcel"
PARAPHRASE = "The driver took both boxes, but one still looks untouched"
FIX = {
    "fix": "Open the packing manifest and compare each tracking reference with its carrier record.",
    "applies": "Split shipments with one pickup scan missing from the summary.",
    "excludes": "Single parcels or a different carrier.",
    "verified": "Verified the second acceptance scan against its separate tracking reference.",
    "consent": True,
}


@pytest.fixture
def fresh_knowledge():
    # Every demonstration starts before publication, including when run in a different order.
    reset_database()


def _success(response):
    assert response.status_code == 200
    return response.json()


def report_case(client, number):
    payload = dict(number=number, issue="One pickup scan missing",
                   expected="Two scans", tried="Checked summary")
    return _success(client.post("/api/report", json=payload))


def ask(client, case, question=QUESTION, action="ask"):
    return _success(client.post(f"/api/cases/{case['id']}/help",
                                json={"action": action, "question": question}))


def _no_advice(answer):
    assert not answer["step"] and not answer["citation"] and not answer["version"]


def review_item(eng, item, decision="publish"):
    return _success(eng.post(f"/api/submissions/{item['id']}/review",
                             json=_review_body(item, decision)))


def _review_body(item, decision="publish"):
    return dict(rev=item["rev"], decision=decision, reproduced=True, compatible=True,
                counterexample=True, reason="Independent check completed" if decision == "publish"
                else "Pause guidance for policy review",
                evidence="Reproduced with the packing manifest and acceptance scan. Single parcel excluded.")


def _private_submission():
    amy, ben, eng = (browser("a-" + role) for role in ("amy", "ben", "eng"))
    first = report_case(amy, "5301")
    opening = ask(amy, first)
    _no_advice(opening)
    assert "cannot" in opening["message"].lower() and "hand off" in opening["message"].lower()
    assert opening["summary"] and "lost" not in opening["message"].lower()
    path = f"/api/cases/{first['id']}"
    for action, text in [
        ("attempt", "Checked packing manifest and verified second parcel acceptance scan"),
        ("resolve", "Confirmed acceptance using each parcel reference"),
    ]:
        first = _success(amy.post(path + "/action", json=dict(rev=first["rev"], action=action, text=text)))
    assert first["state"] == "resolved"
    assert not _success(eng.get("/api/submissions"))
    item = _success(amy.post(path + "/share", json=FIX))
    assert item["status"] == "pending" and item["assessment"] and not item["version"]
    assert item["case_id"] == first["id"]
    second = report_case(ben, "5302")
    before = ask(ben, second)
    _no_advice(before)
    assert FIX["fix"] not in str(before)
    return amy, ben, eng, first, second, item


def publish():
    """Recreate the complete first incident and independent review on a fresh fixture."""
    amy, ben, eng, first, second, pending = _private_submission()
    queue = _success(eng.get("/api/submissions"))
    item = next(x for x in queue if x["id"] == pending["id"])
    live = review_item(eng, item)
    assert live["edition"] == 1 and live["version"]
    return amy, ben, eng, first, second, live


@pytest.mark.suite("independent-review")
def test_opt_in_private_submission_and_separate_approval(fresh_knowledge):
    amy, ben, eng, first, second, item = _private_submission()
    path = f"/api/cases/{first['id']}/share"
    assert _success(amy.post(path, json=FIX))["id"] == item["id"]
    for change in ({"consent": False}, {"fix": "Contact test@example.invalid"},
                   {"fix": "Tracking 1234567890"}, {"actor": "a-eng"}):
        assert amy.post(path, json=FIX | change).status_code == 422
    assert ben.post(path, json=FIX).status_code in (403, 404)
    assert not _success(ben.get("/api/submissions"))
    assert not _success(browser("b-eng").get("/api/submissions"))
    assert _success(amy.get("/api/submissions"))[0]["id"] == item["id"]
    review_url = f"/api/submissions/{item['id']}/review"
    body = _review_body(item)
    for actor in (amy, ben, browser("b-eng"), browser("a-audit")):
        assert actor.post(review_url, json=body).status_code in (403, 404)
    for name in ("reproduced", "counterexample", "compatible", "evidence"):
        assert eng.post(review_url, json=body | {name: "" if name == "evidence" else False}).status_code in (409, 422)
    _no_advice(ask(ben, second))
    live = review_item(eng, item)
    assert eng.post(review_url, json=body).status_code == 409
    assert live["version"] and live["rev"] > item["rev"]
    assert _success(amy.get("/api/submissions"))[0]["version"] == live["version"]


@pytest.mark.suite("lexical-reuse")
def test_immediate_approved_text_and_protected_evidence(fresh_knowledge):
    amy, ben, eng, first, second, live = publish()
    answer = ask(ben, second)
    assert answer["version"] == live["version"]
    assert "manifest" in answer["step"].lower() and "reference" in answer["step"].lower()
    assert "tracking" in answer["citation"].lower() and "v1" in answer["citation"].lower()
    assert answer["expected"] and answer["stop"]
    assert ask(ben, second, "Where is the other carrier scan?")["version"] == live["version"]
    citation = f"/api/citations/{live['version']}"
    source = _success(ben.get(citation))
    for private in (first["id"], "5301", "a-amy", "Amy Kim", FIX["verified"]):
        assert private not in str(answer) and private not in str(source)
    foreign = browser("b-ben")
    _no_advice(ask(foreign, report_case(foreign, "5302")))
    assert foreign.get(citation).status_code == 404
    assert foreign.post(f"/api/cases/{second['id']}/help", json={"action": "ask"}).status_code == 404
    for number in ("5303", "5304"):
        _no_advice(ask(ben, report_case(ben, number)))
    absent = report_case(ben, "5305")
    ask(ben, absent)
    checked = ask(ben, absent, action="checked")
    assert "hand off" in checked["message"].lower() or "escalat" in checked["message"].lower()
    assert "confirmed acceptance" not in checked["message"].lower()
    lead = browser("a-lead")
    try:
        _success(lead.post("/api/clock", json={"action": "stale"}))
        _no_advice(ask(ben, second))
        assert ben.get(citation).status_code == 404
    finally:
        _success(lead.post("/api/clock", json={"action": "restore"}))
    assert ask(ben, second)["version"] == live["version"]
    _no_advice(ask(ben, second, action="failed"))


@pytest.mark.suite("withdrawal")
def test_revoke_in_open_session(fresh_knowledge):
    amy, ben, eng, first, second, live = publish()
    served = ask(ben, second)
    assert served["version"] == live["version"]
    citation = f"/api/citations/{live['version']}"
    assert ben.get(citation).is_success
    withdraw = f"/api/submissions/{live['id']}/withdraw"
    assert ben.post(withdraw, json={"rev": live["rev"]}).status_code in (403, 404)
    assert amy.post(withdraw, json={"rev": live["rev"] - 1}).status_code == 409
    assert review_item(eng, live, "revoke")["status"] == "revoked"
    for action in ("ask", "checked"):
        current = ask(ben, second, action=action)
        _no_advice(current)
        assert served["step"] not in str(current)
    assert ben.get(citation).status_code == 404
    assert amy.get(citation).status_code == 404


@pytest.mark.suite("withdrawal")
def test_feedback_bound_to_display_and_safety_suspension(fresh_knowledge):
    amy, ben, eng, first, second, live = publish()
    body = {"rating": "unsafe", "version": live["version"]}
    path = f"/api/cases/{second['id']}/feedback"
    assert ben.post(path, json=body).status_code in (403, 404, 409)
    assert ask(ben, second)["version"] == live["version"]
    assert ben.post(path, json=body | {"version": str(uuid4())}).status_code in (403, 404, 409)
    assert amy.post(path, json=body).status_code in (403, 404, 409)
    assert _success(ben.post(path, json=body))["ok"]
    _no_advice(ask(ben, second))
    assert ben.get(f"/api/citations/{live['version']}").status_code == 404
