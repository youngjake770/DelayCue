from fastapi import HTTPException
import pytest
from pydantic import ValidationError
from sqlalchemy.exc import DBAPIError

from delaycue.cases import report
from delaycue.db import sql
from delaycue.knowledge import store
from support import admin, scope


@pytest.mark.suite("independent-review")
def test_private_submission_correction_and_concurrent_review():
    fields = dict(fix="Compare manifest references", applies="Split shipments",
                  excludes="Single package", verified="Confirmed acceptance scan")
    with pytest.raises(ValidationError):
        store.Fix(**fields, consent=False)
    with pytest.raises(ValidationError):
        store.Fix(**(fields | {"verified":"Contact me@invalid.test"}), consent=True)
    fix = store.Fix(**fields, consent=True)
    with scope("b-amy") as (c, u):
        case = report(c, u, "5301", "One scan missing", "Two scans", "Checked summary")
        item = store.submit(c, u, case.id, fix)
        assert item.status == "pending" and item.assessment
        assert store.submit(c, u, case.id, fix).id == item.id
    with scope("b-ben") as (c, u):
        assert not any(r.id == item.id for r in store.items(c, u))
        assert not sql(c, "select count(*) from procedure_version where code='SPLIT'").scalar()
        with pytest.raises(HTTPException):
            store.withdraw(c, u, item.id, item.rev)
    with pytest.raises(DBAPIError), scope("b-eng") as (c, u):
        sql(c, "update procedure_version set active=true")
    with scope("b-eng") as (c, u):
        changes = store.review(c, u, item.id, store.Review(rev=1, decision="details", reason="Describe each check"))
        assert changes.status == "details"
    with scope("b-amy") as (c, u):
        revised = store.submit(c, u, case.id, fix.model_copy(update={"fix":"Open manifest and compare references"}))
        assert revised.rev > changes.rev and revised.status == "pending"
    body = store.Review(rev=revised.rev, decision="publish", reason="Scope verified",
                        evidence="Acceptance confirmed. Single shipment excluded.",
                        reproduced=True, counterexample=True, compatible=True)
    with admin.begin() as c:
        sql(c, "update member set role='engineer' where actor='b-amy'")
    try:
        with pytest.raises(HTTPException), scope("b-amy") as (c, u):
            store.review(c, u, item.id, body)
    finally:
        with admin.begin() as c:
            sql(c, "update member set role='employee' where actor='b-amy'")
    with pytest.raises(HTTPException), scope("b-eng") as (c, u):
        store.review(c, u, item.id, body.model_copy(update={"counterexample":False}))
    with scope("b-eng") as (other, second):
        assert any(r.rev == revised.rev for r in store.items(other, second) if r.id == item.id)
        with scope("b-eng") as (c, first):
            live = store.review(c, first, item.id, body)
            assert live.edition == 1 and live.version
            assert sql(c, "select step from procedure_version where id=:v", v=live.version).scalar() != revised.fix
        with pytest.raises(HTTPException) as stale:
            store.review(other, second, item.id, body)
        assert stale.value.status_code == 409
    with scope("b-amy") as (c, u):
        withdrawn = store.withdraw(c, u, item.id, live.rev)
        assert withdrawn.status == "withdrawn"
        assert not sql(c, "select count(*) from procedure_version where id=:v", v=live.version).scalar()
    with admin.begin() as c:
        assert sql(c, "select state from dc_job where kind='index' and ref=:v", v=live.version).scalar() == "cancelled"
        assert sql(c, "select count(*) from dc_job where kind='purge' and ref=:v", v=live.version).scalar() == 1
