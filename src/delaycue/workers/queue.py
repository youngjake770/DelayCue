"""Transactional outbox. Claims survive a crash, handler effects and completion commit together."""
from collections.abc import Callable
from uuid import UUID

from sqlalchemy.engine import Connection

from .. import require_synthetic
from ..db import sql, worker

KINDS = frozenset({"timer", "index", "purge"})
Handler = Callable[[Connection, UUID], None]


def enqueue(c: Connection, kind: str, ref: UUID) -> None:
    require_synthetic("fixture")
    if kind not in KINDS or not isinstance(ref, UUID):
        raise PermissionError("Unknown job")
    sql(c, "select dc_enqueue(:kind,:ref)", kind=kind, ref=ref)


def dispatch(handlers: dict[str, Handler]) -> bool:
    """Run at most one task. Return whether a lease was acquired."""
    require_synthetic("fixture")
    if not handlers or not handlers.keys() <= KINDS:
        raise PermissionError("Unknown handler")
    with worker.begin() as c:
        token = sql(c, "select dc_claim(:ops)", ops=list(handlers)).scalar_one()
    if token is None:
        return False
    with worker.begin() as c:
        job = sql(c, "select * from dc_begin_job(:token)", token=token).first()
        if job:
            try:
                with c.begin_nested():
                    handlers[job.kind](c, job.ref)
            except Exception:
                # A payload or exception message may contain sensitive content.
                ok = False
            else:
                ok = True
            sql(c, "select dc_finish_job(:token,:ok)", token=token, ok=ok)
    return True
