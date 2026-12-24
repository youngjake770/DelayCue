import os
from fastapi import APIRouter,Request
from pydantic import BaseModel
from ..db import sql
from ..identity import access,Strict,OK

router=APIRouter()
class Readiness(BaseModel):
    configured:bool
    enabled:bool
    search:str
    generation:str
    pending:int
    approved:int
    lag_minutes:float
    worker:bool
    queue_age_seconds:int
    retries:int
    dead:int
    abstentions:int
    p95_ms:float|None
    errors:int
    overdue:int

@router.get("/api/operations")
def operations(request:Request)->Readiness:
    with access(request,'engineer') as (c,u):
        ids=sql(c,"select id from procedure_version order by id limit 100").scalars().all()
        vector=False
        pending=len(ids)
        configured=os.getenv("DELAYCUE_RAG")=="1" and os.getenv("DELAYCUE_VECTOR")!="off"
        enabled=sql(c,"select vector_enabled from company").scalar_one()
        if configured and enabled:
            from ..retrieval.index import online,ready
            vector=online(c)
            if vector:pending=sum(not ready(c,i) for i in ids)
        heartbeat=sql(c,"select at>now()-interval '30 sec' from heartbeat").scalar()
        age,retries,dead=sql(c,"select * from queue_stats()").one()
        generation="Verified checklist"
        if vector:
            from ..assistant.model import available
            if available():generation="Local AI ready"
        withheld,latency=sql(c,"select count(*) filter(where result='withheld'),percentile_cont(0.95) within group(order by duration_ms) from inference_trace").one()
        errors=sql(c,"select count(*) from runtime_error").scalar()
        overdue=sql(c,"select count(*) from audit where reason ilike '%overdue%' or action ilike '%overdue%'").scalar()
        return Readiness(abstentions=withheld,p95_ms=latency,errors=errors,overdue=overdue,configured=configured,enabled=enabled,search="Hybrid search" if vector else "Text search only",
           generation=generation,approved=len(ids),pending=pending,worker=bool(heartbeat),lag_minutes=u.age,
           queue_age_seconds=age,retries=retries,dead=dead)

class Availability(Strict):
    enabled:bool

@router.post("/api/operations/vector")
def outage(request:Request,body:Availability)->OK:
    with access(request,'engineer') as (c,u):
        sql(c,"select vector_availability(:enabled)",enabled=body.enabled)
        return OK()
