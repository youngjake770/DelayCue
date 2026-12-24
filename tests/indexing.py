"""Real vectors, fresh and upgraded extension catalogs, restart and generation fencing."""
from uuid import UUID

import pytest
from sqlalchemy import create_engine

from conftest import reset_database
from delaycue import ROOT
from delaycue.db import sql, worker
from delaycue.retrieval.index import index, online, prepare, ready, switch, vector
from delaycue.workers.queue import dispatch
from support import admin, scope
from test_C05 import publish, review_item


@pytest.mark.suite("indexing-recovery")
def test_upgrade_preserves_vectors():
    # The gate's PostgreSQL cluster lasts only for this container. Exercise the
    # old extension catalog under the pinned binary, separately from clean boot.
    with admin.connect().execution_options(isolation_level="AUTOCOMMIT") as c:
        sql(c, "create database dc_test_upgrade template template0")
    isolated = create_engine(admin.url.set(database="dc_test_upgrade"))
    with isolated.begin() as c:
        sql(c, "create extension vector version '0.8.6'")
        sql(c, "create table measurement(v vector(2))")
        sql(c, "insert into measurement values ('[1,0]')")
        migration = (ROOT/"migrations/007.sql").read_text().split("-- Storage")[0]
        c.connection.driver_connection.execute(migration, prepare=False)
        assert sql(c, "select extversion from pg_extension where extname='vector'").scalar() == "0.8.7"
        assert sql(c, "select v <=> '[1,0]' from measurement").scalar() == 0
    isolated.dispose()


@pytest.mark.suite("indexing-recovery")
def test_standby_and_recovery():
    reset_database()
    _, _, eng, _, second, item = publish()
    version, case = UUID(item["version"]), UUID(second["id"])
    with scope("a-ben") as (c, _):
        assert online(c) and not ready(c, version)
    # Worker lost after claim, before the indexing transaction began.
    with worker.begin() as c:
        token = sql(c, "select dc_claim(array['index'])").scalar_one()
        assert token
    assert not dispatch({"index": index})
    with admin.begin() as c:
        sql(c, "update dc_job set lease_until=now() where lease=:token", token=token)
    assert dispatch({"index": index})
    with scope("a-eng") as (c, _):
        assert ready(c, version)
        prepare(c, 2, 192)
        with pytest.raises(ValueError):
            switch(c, 2)
    with scope("a-ben") as (c, _):
        with pytest.raises(PermissionError):
            prepare(c, 3)
        assert [x.id for x in vector(c, case, "missing scan")] == [version]
    assert dispatch({"index": index})
    with scope("a-eng") as (c, _):
        switch(c, 2)
        assert sql(c, "select dimension from embedding_generation where active").scalar() == 192
        assert sql(c, "select count(*) from procedure_chunk").scalar() == 1
    with scope("a-ben") as (c, _):
        assert vector(c, case, "missing pickup scan")[0].id == version
    with scope("b-eng") as (c, _):
        assert not ready(c, version)
        with pytest.raises(ValueError):
            switch(c, 2)
    with scope("a-eng") as (c, _):
        switch(c, 1)
        assert ready(c, version)
    assert review_item(eng, item, "revoke")["status"] == "revoked"
    with scope("a-ben") as (c, _):
        assert not ready(c, version) and not vector(c, case, "missing scan")
    with admin.begin() as c:
        for table in ("procedure_chunk","chunk_embedding","chunk_embedding_192"):
            assert sql(c, f"select count(*) from {table} where version=:v", v=version).scalar() == 0
