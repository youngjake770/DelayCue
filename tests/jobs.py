"""Exercise the deployed roles, including restart between lease and execution."""
from uuid import uuid4

import pytest
from sqlalchemy.exc import DBAPIError

from delaycue.db import worker, sql
from delaycue.workers.queue import dispatch, enqueue
from support import admin, scope


@pytest.mark.suite("pooled-connections")
def test_outbox_scope_and_authority():
    ref = uuid4()
    for actor in ("a-lead", "b-lead"):
        with scope(actor) as (c, _):
            enqueue(c, "timer", ref)
            enqueue(c, "timer", ref)
    seen = []
    def handle(c, item):
        seen.append((sql(c, "select dc_tenant()").scalar_one(), item))

    for _ in range(2):
        assert dispatch({"timer": handle})
    assert sorted(seen) == [("a", ref), ("b", ref)]
    assert not dispatch({"timer": handle})
    with worker.begin() as c:
        assert not sql(c, "select dc_tenant()").scalar()
    with pytest.raises(PermissionError):
        with scope("a-lead") as (c, _):
            enqueue(c, "shadow", uuid4())
    for query in ("select dc_enqueue('index',gen_random_uuid())",
                  "select dc_claim(array['timer'])", "select * from dc_job"):
        with pytest.raises(DBAPIError):
            with scope("a-amy") as (c, _):
                sql(c, query)


@pytest.mark.suite("pooled-connections")
def test_lease_restart_and_revoked_job():
    ref = uuid4()
    with scope("a-lead") as (c, _):
        enqueue(c, "timer", ref)
    with worker.begin() as c:
        stolen = sql(c, "select dc_claim(array['timer'])").scalar_one()
        assert stolen
    # The process died after claiming a lease. Until it expires others must wait.
    assert not dispatch({"timer": lambda *_: pytest.fail("concurrent claim")})
    with admin.begin() as c:
        sql(c, "update dc_job set lease_until=now(), grant_rev=grant_rev-1 where ref=:ref", ref=ref)
    assert dispatch({"timer": lambda *_: pytest.fail("stale grant accepted")})
    with worker.begin() as c:
        assert not sql(c, "select * from dc_begin_job(:token)", token=stolen).first()
    with admin.begin() as c:
        assert sql(c, "select state from dc_job where ref=:ref", ref=ref).scalar_one() == "cancelled"


@pytest.mark.suite("pooled-connections")
def test_retry_limit_and_atomicity():
    ref = uuid4()
    with pytest.raises(RuntimeError):
        with scope("a-lead") as (c, _):
            enqueue(c, "timer", ref)
            raise RuntimeError
    assert not dispatch({"timer": lambda *_: pytest.fail("rollback leaked")})
    with scope("a-lead") as (c, _):
        enqueue(c, "timer", ref)

    calls = []
    def fail(c, item):
        calls.append(item)
        sql(c, "insert into heartbeat values(true, '-infinity') on conflict(singleton) do update set at='-infinity'")
        raise RuntimeError

    for count in range(3):
        assert dispatch({"timer": fail})
        with admin.begin() as c:
            assert not sql(c, "select count(*) from heartbeat where at='-infinity'").scalar()
            state, attempts = sql(c, "select state,attempts from dc_job where ref=:ref", ref=ref).one()
            assert attempts == count + 1
            assert state == ("dead" if count == 2 else "ready")
            sql(c, "update dc_job set available=now() where ref=:ref", ref=ref)
    assert not dispatch({"timer": fail})
    assert calls == [ref] * 3
