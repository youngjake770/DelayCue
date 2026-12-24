"""Restore a real encrypted PostgreSQL snapshot in a second, disposable cluster."""
import json
from contextlib import contextmanager
from datetime import timedelta
from secrets import token_urlsafe
from time import perf_counter
from uuid import UUID

import pytest
from fastapi import HTTPException
from sqlalchemy.exc import OperationalError

from delaycue import ROOT, recovery
from delaycue.db import connect, sql
from delaycue.identity import bind
from delaycue.retrieval import current, rank
from delaycue.retrieval.index import prepare, switch, index
from delaycue.workers.queue import dispatch
from search import corpus
from support import admin, scope
from test_C05 import ask, review_item, QUESTION


@contextmanager
def _restored(role):
    db = connect(role, recovery.TARGET)
    try:
        with db.begin() as c:
            assert sql(c, "select current_user").scalar_one() == role
            yield c
    finally:
        db.dispose()


def _as(c, identity):
    token = token_urlsafe(32)
    assert sql(c, "select admit(:i,:t,:n)", i=identity, t=token, n=token_urlsafe(24)).scalar()
    return bind(c, token)


def _locked():
    for role in ("dc_runtime", "dc_worker"):
        with pytest.raises(OperationalError), _restored(role):
            pytest.fail("A quarantined connection succeeded")


@pytest.mark.suite("restore-replay")
def test_authenticated_backup_replays_denials_before_read_or_index():
    _, ben, reviewer, _, case, live = corpus()
    version, case_id = UUID(live["version"]), UUID(case["id"])
    assert ask(ben, case)["version"] == str(version)
    with scope("a-eng") as (c, user):
        prepare(c, 2, 192)
    while dispatch({"index": index}):
        pass
    with scope("a-eng") as (c, _):
        switch(c, 2)
    with admin.begin() as c:
        for table in ("chunk_embedding", "chunk_embedding_192", "suggestion"):
            assert sql(c, f"select count(*) from {table} where version=:v", v=version).scalar()
        assert sql(c, "select count(*) from turns").scalar()
        # Simulate an old job waiting in this backup.
        assert sql(c, """update dc_job set state='ready',attempts=0
                   where kind='index' and ref=:v returning ref""", v=version).scalar_one() == version
    started = perf_counter()
    with recovery.snapshot(user.now) as archive:
        assert archive.path.read_bytes()[:5] != b"PGDMP"
        assert archive.path.stat().st_mode & 0o077 == 0
        assert review_item(reviewer, live, "revoke")["status"] == "revoked"
        with admin.begin() as c:
            sql(c, "update member set active=false where actor='a-amy'")
            sql(c, "update company set enabled=false where tenant='b'")
        with recovery.quarantine(archive, user.now) as target:
            _locked()
            with pytest.raises(RuntimeError, match="ledger"):
                recovery.activate(target, None)
            _locked()
            with admin.begin() as source:
                # Simulate an incomplete external ledger in a rolled-back savepoint.
                temporary = source.begin_nested()
                sql(source, "delete from removal where version=:v", v=version)
                with pytest.raises(RuntimeError, match="Incomplete revocation ledger"):
                    recovery.activate(target, source)
                temporary.rollback()
                _locked()
                recovery.activate(target, source)

            with target.begin() as c:
                for table in ("session_grant", "conversation", "turns"):
                    assert not sql(c, f"select count(*) from {table}").scalar()
                remaining = sum(sql(c, f"select count(*) from {table} where version=:v", v=version).scalar()
                                for table in ("procedure_chunk", "chunk_embedding", "chunk_embedding_192",
                                              "suggestion", "feedback", "inference_trace", "usage_event"))
                assert remaining == 0
                assert not sql(c, """select count(*) from procedure_version where id=:v
                    and (active or length(step)>0 or length(title)>0)""", v=version).scalar()
                assert not sql(c, "select count(*) from dc_job where ref=:v", v=version).scalar()
                assert sql(c, "select completed is not null from removal where version=:v", v=version).scalar_one()
                assert sql(c, "select count(*) from audit where action='restore.replay'").scalar() >= 1

            with _restored("dc_worker") as c:
                assert not sql(c, "select dc_claim(array['index'])").scalar()
            with _restored("dc_runtime") as c:
                with pytest.raises(HTTPException):
                    bind(c, ben.cookies["dc"])
                assert not sql(c, "select admit('a-amy',null,null)").scalar()
                with pytest.raises(HTTPException):
                    _as(c, "b-ben")
                _as(c, "a-eng")
                switch(c, 1)  # Roll back to the older 384-dimensional generation.
            with _restored("dc_runtime") as c:
                _as(c, "a-ben")
                assert not current(c, case_id, version)
                for mode in ("lexical", "vector", "hybrid"):
                    assert version not in rank(c, case_id, QUESTION, mode)
                assert rank(c, case_id, "carrier scan", "vector")
                assert sql(c, "select count(*) from procedure_version").scalar() == 5

        assert not archive.rotate(user.now + timedelta(hours=23, minutes=59))
        assert archive.rotate(user.now + timedelta(hours=24))
        assert not archive.path.exists()
        with pytest.raises(RuntimeError, match="expired"):
            with recovery.quarantine(archive, user.now):
                pytest.fail("An expired backup was allowed to return")
    (ROOT / "build/reports/restore.json").write_text(json.dumps({
        "trigger": "Restore from pre-revocation backup",
        "owner": "Recovery",
        "edition": live["edition"],
        "login_denial": "Before replay, including with missing ledger",
        "backup_created": user.now.isoformat(),
        "backup_due": (user.now + timedelta(hours=24)).isoformat(),
        "backup_removed": (user.now + timedelta(hours=24)).isoformat(),
        "wall_ms_including_snapshot_and_shutdown": round(1000 * (perf_counter() - started)),
        "revoked_derivative_rows": remaining,
        "managed_backup_files": int(archive.path.exists()),
        "result": "passed",
    }, indent=2))


@pytest.mark.suite("restore-replay")
def test_corrupt_or_expired_archive_never_reaches_restore():
    from conftest import reset_database
    reset_database()
    with scope("a-lead") as (_, user):
        now = user.now
    with recovery.snapshot(now) as archive:
        encrypted = archive.path.read_bytes()
        archive.path.write_bytes(encrypted[:-1] + bytes([encrypted[-1] ^ 1]))
        with pytest.raises(RuntimeError, match="authentication"):
            with recovery.quarantine(archive, now):
                pytest.fail("Altered backup admitted")
        with pytest.raises(RuntimeError, match="expired"):
            with recovery.quarantine(archive, now + timedelta(hours=24)):
                pytest.fail("Expired backup admitted")
        assert not archive.path.exists()


@pytest.mark.suite("restore-replay")
def test_recovery_command_selector_is_closed(monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail("Rejected input reached a child process")

    monkeypatch.setattr(recovery.subprocess, "run", unexpected)
    for selector, payload in ((["start"], None), ("setup", None), ("dump --help", None),
                              ("dump", b"payload"), ("start", b""), ("stop", b"payload"),
                              ("restore", None), ("restore", b"unrecognized archive")):
        with pytest.raises(ValueError):
            recovery._run(selector, payload)


@pytest.mark.suite("restore-replay")
def test_recovery_process_uses_private_runner(monkeypatch):
    from pathlib import Path
    from types import SimpleNamespace
    import os

    root = Path(recovery.RUNNER_ROOT)
    assert root.is_absolute() and root.is_dir() and not root.is_symlink()
    assert root.stat().st_uid == os.getuid() and root.stat().st_mode & 0o777 == 0o700
    assert Path(recovery.TARGET).parent == Path(recovery.SOURCE).parent == root
    calls = []

    def capture(args, **kwargs):
        calls.append((args, kwargs))
        return SimpleNamespace(returncode=0, stdout=b"")

    monkeypatch.setenv("UNRELATED_TEST_MARKER", "not-for-children")
    monkeypatch.setattr(recovery.subprocess, "run", capture)
    for op in ("start", "stop", "dump", "restore"):
        recovery._run(op, b"PGDMPsynthetic" if op == "restore" else None)
    assert [Path(args[0]).name for args, _ in calls] == ["postgres.sh", "postgres.sh", "pg_dump", "pg_restore"]
    for args, opts in calls:
        assert Path(args[0]).is_absolute() and opts["shell"] is False
        assert opts["env"] == {"PATH": os.defpath, "HOME": str(root), "TMPDIR": str(root), "LANG": "C.UTF-8"}
        assert Path(opts["cwd"]) == root and opts["timeout"] == 60
        if Path(args[0]).name == "pg_restore":
            assert opts["input"] == b"PGDMPsynthetic" and recovery.TARGET in args
        else:
            assert opts.get("input") is None and opts["stdin"] == recovery.subprocess.DEVNULL
    monkeypatch.setattr(recovery, "RUNNER_ROOT", str(ROOT / "src" / "nonexistent"))
    with pytest.raises(RuntimeError):
        recovery._run("dump")
    assert len(calls) == 4
