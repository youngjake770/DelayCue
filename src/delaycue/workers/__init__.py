from ..db import worker,sql
from .. import require_synthetic
def tick():
    require_synthetic("fixture")
    with worker.begin() as c:
        sql(c,"insert into heartbeat values(true,now()) on conflict(singleton) do update set at=now()")
    from ..cases import timer
    from .queue import dispatch
    from .purge import purge,maintain
    dispatch({"purge":purge})
    with worker.begin() as c:maintain(c)
    dispatch({"timer":timer})
    import os
    if os.getenv("DELAYCUE_RAG")=="1" and os.getenv("DELAYCUE_VECTOR")!="off":
        from ..retrieval.index import index
        dispatch({"index":index})
