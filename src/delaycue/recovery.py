"""Synthetic recovery drill. The source and restore sockets are fixed and separate."""
from contextlib import contextmanager
from datetime import datetime, timedelta
import os
from pathlib import Path
import secrets
import stat
# The private recovery drill executes only the fixed PostgreSQL tools in _run.
import subprocess  # nosec B404
from tempfile import TemporaryDirectory

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sqlalchemy.engine import Connection, Engine

from . import ROOT, require_synthetic
from .db import RECOVERY_SOCKET, RUNNER_ROOT, SOCKET, TEST_SOCKET, connect, sql

SOURCE = TEST_SOCKET
TARGET = RECOVERY_SOCKET
_BIN = ROOT / "build/pg/bin"
_TTL = timedelta(hours=24)


def _local_only():
    require_synthetic("fixture")
    root = Path(RUNNER_ROOT)
    if (SOCKET != SOURCE or root.resolve() != root or not root.is_dir()
            or Path(SOURCE).parent != root or Path(TARGET).parent != root):
        raise RuntimeError("Recovery requires the disposable synthetic test runner")
    details = root.lstat()
    if details.st_uid != os.getuid() or stat.S_IMODE(details.st_mode) != 0o700:
        raise RuntimeError("Recovery requires an owner-only runner directory")


def _run(operation: str, payload: bytes | None = None) -> bytes:
    # No command accepts paths, options, connection strings or user input.
    script = ROOT / "tools/postgres.sh"
    commands = {
        "start": (script, "start", TARGET),
        "stop": (script, "stop", TARGET),
        "dump": (_BIN / "pg_dump", "-h", SOURCE, "-U", "postgres", "-d", "postgres",
                 "--no-password", "--format=custom", "--no-owner",
                 "--exclude-table-data=public.session_grant", "--exclude-table-data=public.conversation",
                 "--exclude-table-data=public.turns", "--exclude-table-data=public.quota"),
        "restore": (_BIN / "pg_restore", "-h", TARGET, "-U", "postgres", "-d", "postgres",
                    "--no-password", "--no-owner", "--single-transaction", "--exit-on-error"),
    }
    if type(operation) is not str or operation not in commands:
        raise ValueError("Unknown recovery operation")
    if operation == "restore":
        if type(payload) is not bytes or not payload.startswith(b"PGDMP"):
            raise ValueError("Expected an authenticated PostgreSQL archive")
    elif payload is not None:
        raise ValueError("Only restore accepts a payload")
    _local_only()
    env = {"PATH": os.defpath, "HOME": RUNNER_ROOT, "TMPDIR": RUNNER_ROOT, "LANG": "C.UTF-8"}
    # Only fixed argv on the read-only runner can execute. Authenticated
    # snapshot bytes travel over stdin to pg_restore alone, never in argv.
    result = subprocess.run(  # nosec B603
        commands[operation], shell=False, env=env, cwd=RUNNER_ROOT, timeout=60,
        stdin=subprocess.DEVNULL if payload is None else None, input=payload,
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    )
    if result.returncode:
        raise RuntimeError(f"Local {operation} failed in isolation")
    return result.stdout


class Archive:
    """One-use local key, never serialized beside the temporary ciphertext."""

    def __init__(self, path: Path, created: datetime, data: bytes):
        self.created = created
        self.path = path
        self._cipher = AESGCM(AESGCM.generate_key(bit_length=256))
        nonce = secrets.token_bytes(12)
        with path.open("xb") as stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write(nonce + self._cipher.encrypt(nonce, data, self._aad()))

    def _aad(self):
        return b"delaycue-synthetic-1/" + self.created.isoformat().encode("ascii")

    def rotate(self, now: datetime) -> bool:
        if self._cipher is None or now >= self.created + _TTL:
            self._cipher = None
            self.path.unlink(missing_ok=True)
            return True
        return False

    def open(self, now: datetime) -> bytes:
        if self.rotate(now) or now < self.created:
            raise RuntimeError("Backup expired or clock outside validity window")
        data = self.path.read_bytes()
        try:
            return self._cipher.decrypt(data[:12], data[12:], self._aad())
        except (InvalidTag, ValueError):
            raise RuntimeError("Backup authentication failed") from None


@contextmanager
def snapshot(now: datetime):
    _local_only()
    # Never carry active credentials, pending private dialogue or throttle state forward.
    with TemporaryDirectory(dir=RUNNER_ROOT, prefix="dc-archive-") as private:
        archive = Archive(Path(private) / "snapshot.aes", now, _run("dump"))
        try:
            yield archive
        finally:
            archive.rotate(now + _TTL)


@contextmanager
def quarantine(archive: Archive, now: datetime):
    _local_only()
    data = archive.open(now)
    if Path(TARGET).exists():
        raise RuntimeError("A fresh, unused restore directory is required")
    _run("start")
    target = connect("postgres", TARGET)
    try:
        with target.begin() as db:
            sql(db, "create role dc_runtime nologin noinherit nosuperuser nobypassrls")
            sql(db, "create role dc_worker nologin noinherit nosuperuser nobypassrls")
            sql(db, "revoke all on database postgres from public")
        _run("restore", data)
        del data
        yield target
    finally:
        target.dispose()
        _run("stop")


def _grants(c: Connection, source: Connection):
    # Overlay current access without adding staff who did not exist in the snapshot.
    firms = {r.tenant: r for r in sql(source, "select * from company")}
    for before in sql(c, "select tenant, epoch from company"):
        firm = firms.get(before.tenant)
        if not firm or firm.epoch < before.epoch:
            raise RuntimeError("Stale or incomplete grant ledger")
        sql(c, """update company set enabled=:enabled,clock=:clock,sync_at=least(sync_at,:sync),
                  epoch=:epoch,vector_enabled=:vectors where tenant=:t""",
            t=firm.tenant, enabled=firm.enabled, clock=firm.clock, sync=firm.sync_at,
            epoch=firm.epoch + 1, vectors=firm.vector_enabled)
    people = {(r.tenant, r.actor): r for r in sql(source, "select * from member")}
    for before in sql(c, "select tenant,actor,rev from member"):
        person = people.get((before.tenant, before.actor))
        if person is None:
            sql(c, "update member set active=false where tenant=:t and actor=:a",
                t=before.tenant, a=before.actor)
            continue
        if person.rev < before.rev:
            raise RuntimeError("Stale member ledger")
        sql(c, "update member set role=:role,active=:active where tenant=:t and actor=:a",
            t=person.tenant, a=person.actor, role=person.role, active=person.active)
        sql(c, "update member set rev=greatest(rev,:rev) where tenant=:t and actor=:a",
            t=person.tenant, a=person.actor, rev=person.rev)


def _revocations(c: Connection, source: Connection):
    ledger = {(r.tenant, r.version): r for r in sql(source, "select * from removal")}
    allowed = set(sql(source, """select p.tenant,id from procedure_version p join company using(tenant)
                   where active and effective<=clock and expires>clock"""))
    for row in sql(c, "select tenant,id from procedure_version"):
        key = (row.tenant, row.id)
        if key in allowed and key not in ledger:
            continue
        event = ledger.get(key)
        if event is None:
            raise RuntimeError("Incomplete revocation ledger")
        sql(c, """insert into removal(tenant,version,triggered,due,cause,edition)
                  values(:t,:id,:at,:due,:reason,:edition) on conflict(tenant,version) do nothing""",
            t=row.tenant, id=row.id, at=event.triggered, due=event.due,
            reason=event.cause, edition=event.edition)
        sql(c, "select dc_remove(:t,:id)", t=row.tenant, id=row.id)
        sql(c, "delete from dc_job where tenant=:t and ref=:id", t=row.tenant, id=row.id)
        if sql(c, """select 1 from procedure_version where tenant=:t and id=:id
                     and (active or title<>'' or step<>'')""", t=row.tenant, id=row.id).first():
            raise RuntimeError("Unreconciled removal")
    # Old drafts, deleted incidents and records whose assignment changed must not
    # restore a former viewer's access. Preserve only exact current revisions.
    valid_incidents = set(sql(source, "select tenant,id,rev from incident"))
    for row in sql(c, "select tenant,id,rev from incident"):
        if row not in valid_incidents:
            sql(c, "delete from incident where tenant=:t and id=:id", t=row.tenant, id=row.id)
    valid_submissions = set(sql(source, "select tenant,id,rev from submission"))
    for row in sql(c, "select tenant,id,rev from submission"):
        if row not in valid_submissions:
            sql(c, "delete from submission where tenant=:t and id=:id", t=row.tenant, id=row.id)
    sql(c, """delete from dc_job j where not dc_grant_valid(j)
              or (kind='timer' and not exists(select 1 from incident_event e
                  where e.tenant=j.tenant and e.id=j.ref))""")
    sql(c, """update dc_job set state='cancelled',lease=null,lease_until=null
              where state='leased'""")


def activate(target: Engine, source: Connection | None):
    """Source is the authoritative live synthetic database outside the archived cluster."""
    _local_only()
    if (source is None or source.engine.url.query.get("host") != SOURCE
            or target.url.query.get("host") != TARGET):
        raise RuntimeError("A separate authoritative ledger is required")
    # Block concurrent revocation through commit. No snapshot-supplied permission
    # flag or archived journal can stand in for this read of the independent source.
    sql(source, """lock table company,member,removal,procedure_version,incident,submission
                   in share mode""")
    with target.begin() as c:
        if sql(c, """select count(*) from pg_roles where rolname in ('dc_runtime','dc_worker')
                     and not rolcanlogin and not rolsuper and not rolbypassrls""").scalar_one() != 2:
            raise RuntimeError("Restore is not quarantined")
        _grants(c, source)
        _revocations(c, source)
        sql(c, """insert into audit(tenant,actor,action,reason,rev)
                  select tenant,'service','restore.replay','ledger applied',epoch from company""")
        sql(c, "grant connect on database postgres to dc_runtime,dc_worker")
        sql(c, "alter role dc_worker login")
        sql(c, "alter role dc_runtime login")
