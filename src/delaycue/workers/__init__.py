from ..db import worker,sql
from .. import require_synthetic
def tick():
    require_synthetic("fixture")
    with worker.begin() as c:
        sql(c,"insert into heartbeat values(true,now()) on conflict(singleton) do update set at=now()")
