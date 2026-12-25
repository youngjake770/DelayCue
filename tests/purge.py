"""Measure access denial and removal separately, including deliberate delay."""
from datetime import timedelta
import json
from pathlib import Path
from time import perf_counter
from uuid import UUID

import pytest
from sqlalchemy.exc import DBAPIError

from conftest import reset_database
from delaycue.db import sql, worker
from delaycue.retrieval.index import index, prepare
from delaycue.workers.purge import maintain, purge
from delaycue.workers.queue import dispatch
from support import admin, browser, scope
from test_C05 import FIX, ask, publish, report_case, review_item


def _copies(c, version):
    target = {"vid": version}
    counts = {
        table: sql(c, f"select count(*) from {table} where version=:vid", **target).scalar_one()
        for table in ("suggestion","feedback","usage_event","inference_trace","procedure_chunk",
                      "chunk_embedding","chunk_embedding_192")
    }
    counts["approved"] = sql(c, """select count(*) from procedure_version where id=:vid and (
        active or terms<>''::tsvector or concat(title,symptom,aliases,step,expected,stop,prerequisite,
        escalation,owner,workflow,issue,carrier,shipment_type)<>'')""", **target).scalar_one()
    counts["contributions"] = sql(c, """select count(*) from submission s left join review_decision r
        on (s.tenant,s.id)=(r.tenant,r.submission_id) where s.version=:vid
        and concat(s.fix,s.applies,s.excludes,s.verified,r.evidence)<>''""", **target).scalar_one()
    counts["jobs"] = sql(c, "select count(*) from dc_job where ref=:vid", **target).scalar_one()
    return counts


@pytest.mark.suite("timed-purge")
def test_observed_removal_with_stale_lease_and_overdue_alert(monkeypatch):
    proof = []
    for reason, delay in (("withdraw", 2), ("revoke", 6), ("expired", 5)):
        reset_database()
        amy, ben, eng, _, case, item = publish()
        version = UUID(item["version"])
        assert dispatch({"index": index})
        with scope("a-eng") as (c, _):
            prepare(c, 2, 192)
        assert dispatch({"index": index})
        assert ask(ben, case)["version"] == item["version"]
        feedback = f"/api/cases/{case['id']}/feedback"
        assert ben.post(feedback, json={"version":item["version"],"rating":"helpful"}).is_success
        with admin.begin() as c:
            before = _copies(c, version)
            assert all(before.values())
        with scope("a-eng") as (c, _):
            prepare(c, 3)
            sql(c, "select vector_availability(false)")
        with worker.begin() as c:
            stale = sql(c, "select dc_claim(array['index'])").scalar_one()
            assert stale
        with pytest.raises(DBAPIError), scope("a-eng") as (c, _):
            sql(c, "select dc_remove('a',:v)", v=version)
        start = perf_counter()
        if reason == "withdraw":
            assert amy.post(f"/api/submissions/{item['id']}/withdraw", json={"rev":item["rev"]}).is_success
        elif reason == "revoke":
            assert review_item(eng, item, "revoke")["status"] == "revoked"
        else:
            with admin.begin() as c:
                sql(c, """update company set clock=(select expires from procedure_version where id=:v)
                     where tenant='a'""", v=version)
        assert ben.get(f"/api/citations/{version}").status_code == 404
        with scope("a-ben") as (c, _):
            assert not sql(c, "select count(*) from procedure_version where id=:v", v=version).scalar()
            assert not sql(c, "select count(*) from conversation where case_id=:cid", cid=case["id"]).scalar()
        denial_ms = (perf_counter()-start)*1000
        assert not ask(ben,case)["step"]
        with worker.begin() as c:
            assert not sql(c, "select * from dc_begin_job(:lease)", lease=stale).first()
        with admin.begin() as c:
            rec = sql(c, "select * from removal where version=:v", v=version).one()
            assert rec.completed is None and rec.cause == reason
            assert rec.due-rec.triggered == timedelta(minutes=5)
            # Prove a real delay. The text is denied before active storage is cleaned.
            assert _copies(c, version)["approved"] == 1
            denied_at = sql(c, "select clock from company where tenant='a'").scalar_one()
            assert denied_at == rec.triggered
            sql(c, "update company set clock=:later where tenant='a'",
                later=rec.triggered+timedelta(minutes=delay))
        if reason != "expired":
            assert dispatch({"purge":purge})
        with worker.begin() as c:
            maintain(c)
            maintain(c)
        with admin.begin() as c:
            gone = sql(c, "select * from removal where version=:v", v=version).one()
            counts = _copies(c,version)
            assert sum(counts.values()) == 0
            assert gone.completed == rec.triggered + timedelta(minutes=delay)
            alerts = sql(c, "select count(*) from audit where action='purge.overdue'").scalar_one()
            assert gone.overdue == (delay>5) and alerts == int(delay>5)
            assert not sql(c, "select count(*) from help_request where matched and case_id=:id",
                           id=case["id"]).scalar()
            proof.append(dict(trigger=reason, edition=gone.edition, owner="Operations",
                triggered=gone.triggered.isoformat(), denied=denied_at.isoformat(),
                due=gone.due.isoformat(), completed=gone.completed.isoformat(),
                overdue=gone.overdue, overdue_alerts=alerts, remaining_copies=counts,
                denial_wall_ms=round(denial_ms,2), observation_wall_ms=round((perf_counter()-start)*1000,2),
                result="Controlled overdue purge alerted" if alerts else "Removed within deadline"))
    Path("build/reports/purge.json").write_text(json.dumps(proof, indent=2))


@pytest.mark.suite("timed-purge")
def test_pending_and_expired_records_are_minimized():
    reset_database()
    client = browser("a-amy")
    first, second = [report_case(client, number) for number in ("5301","5302")]
    for case in (first, second):
        result = client.post(f"/api/cases/{case['id']}/share", json=FIX)
        assert result.is_success and result.json()["status"] == "pending"
    item = result.json()
    assert client.post(f"/api/submissions/{item['id']}/withdraw", json={"rev":1}).is_success
    assert client.post(f"/api/cases/{second['id']}/action",
                       json=dict(action="resolve",rev=1,text="Resolved")).is_success
    ask(client, first)
    with admin.begin() as c:
        assert sql(c,"select fix from submission where id=:id",id=item["id"]).scalar_one() == ""
        sql(c, "update session_grant set expires=now()-interval '1 minute' where actor='a-amy'")
        sql(c, "update company set clock=clock+interval '30 days' where tenant='a'")
        sql(c, """insert into audit(tenant,actor,action,reason,at)
            select tenant,'service','old.test','synthetic',clock-interval '90 days' from company""")
    with worker.begin() as c:
        maintain(c)
    with admin.begin() as c:
        assert not sql(c,"select count(*) from session_grant where actor='a-amy'").scalar()
        assert not sql(c,"select count(*) from turns").scalar()
        assert not sql(c,"select count(*) from incident where id=:i", i=second["id"]).scalar()
        assert not sql(c,"select count(*) from submission where fix<>''").scalar()
        assert not sql(c,"select count(*) from audit where action='old.test'").scalar()


@pytest.mark.suite("timed-purge")
def test_operations_separates_queue_and_removal_alerts():
    reset_database()
    _, _, eng, _, _, item = publish()

    def operations(client):
        response = client.get("/api/operations")
        assert response.is_success
        return response.json()

    # Age the failed timer for Ben's report past the dead-letter review deadline.
    with admin.begin() as c:
        sql(c, """update dc_job set state='dead', attempts=3, created=now()-interval '25 hours'
                  where tenant='a' and kind='timer' and actor='a-ben' returning ref""").one()
    assert operations(eng)["dead"] == 1
    with worker.begin() as c:
        maintain(c)
    events = [row["action"] for row in eng.get("/api/audit").json()]
    assert events.count("queue.overdue") == 1 and "purge.overdue" not in events
    report = operations(eng)
    assert report["dead"] == 0
    assert report["overdue"] == 0

    # A real five-minute removal deadline is then missed by one minute.
    assert review_item(eng, item, "revoke")["status"] == "revoked"
    with admin.begin() as c:
        sql(c, "update company set clock=clock+interval '6 minutes' where tenant='a'")
    with worker.begin() as c:
        maintain(c)
        maintain(c)
    events = [row["action"] for row in eng.get("/api/audit").json()]
    assert events.count("queue.overdue") == events.count("purge.overdue") == 1
    assert operations(eng)["overdue"] == 1
    assert operations(browser("b-eng"))["overdue"] == 0
