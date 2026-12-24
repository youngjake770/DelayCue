"""Fixed, scoped removal commands. Only the worker has EXECUTE grants."""
from uuid import UUID

from sqlalchemy.engine import Connection

from ..db import sql


def purge(c: Connection, ref: UUID) -> None:
    sql(c, "select dc_worker_purge(:ref)", ref=ref)


def maintain(c: Connection) -> None:
    sql(c, "select dc_maintenance()")
