from uuid import UUID
from typing import Literal
from fastapi import Request,HTTPException,APIRouter
from pydantic import Field
from ..identity import Strict,OK,access
from ..knowledge import store
from ..retrieval import current,Procedure
from ..db import sql

router=APIRouter()
class Revision(Strict):
    rev:int=Field(strict=True,ge=1,le=100000)
class Rating(Strict):
    version:UUID
    rating:Literal["worked","helpful","ineffective","unsafe"]

@router.get("/api/submissions")
def submissions(request:Request)->list[store.Item]:
    with access(request,'employee','lead','engineer') as (c,u):
        return store.items(c,u)

@router.post("/api/cases/{id}/share")
def share(id:UUID,request:Request,body:store.Fix)->store.Item:
    with access(request,"employee","lead") as (c,u):
        return store.submit(c,u,id,body)

@router.post("/api/submissions/{id}/review")
def review(id:UUID,request:Request,body:store.Review)->store.Item:
    with access(request,"engineer") as (c,u):
        return store.review(c,u,id,body)

@router.post("/api/submissions/{id}/withdraw")
def withdraw(id:UUID,request:Request,body:Revision)->store.Item:
    with access(request,"employee","lead") as (c,u):
        return store.withdraw(c,u,id,body.rev)

@router.get("/api/citations/{version}")
def cite(request:Request,version:UUID)->Procedure:
    with access(request,"employee","lead","engineer") as (c,u):
        # The contributing employee and independent reviewer can inspect their
        # approved edition without making an unrelated help request.
        owned=sql(c,"""select p.* from procedure_version p join submission s on
                     (p.tenant,p.id)=(s.tenant,s.version) where p.id=:v and s.status='published'""",v=version).mappings().first()
        if owned:return Procedure(**owned)
        for case_id in sql(c,"select case_id from suggestion where version=:v order by at desc limit 50",v=version).scalars():
            item=current(c,case_id,version)
            if item:return item
        raise HTTPException(404,"Citation unavailable.")

@router.post("/api/cases/{id}/feedback")
def feedback(request:Request,id:UUID,body:Rating)->OK:
    with access(request,"employee","lead") as (c,u):
        if not sql(c,"select 1 from suggestion where version=:v and case_id=:id",v=body.version,id=id).scalar() or not current(c,id,body.version):
            raise HTTPException(404,"Recommendation unavailable.")
        sql(c,"""insert into feedback(case_id,version,rating,at) values(:id,:v,:r,:at)
              on conflict do nothing""",id=id,v=body.version,r=body.rating,at=u.now)
        if body.rating=="unsafe":store.suspend(c,u,body.version)
        return OK()

class Reference(Strict):
    case_id:UUID
    version:UUID
class Validity(Strict):
    valid:bool

@router.post("/api/recheck")
def recheck(request:Request,body:Reference)->Validity:
    from ..assistant.grounding import safe_source
    with access(request,'lead','employee') as (c,u):
        record=sql(c,"select 1 from suggestion where version=:v and case_id=:id",v=body.version,id=body.case_id).scalar()
        source=current(c,body.case_id,body.version) if record else None
        return Validity(valid=bool(source and safe_source(source)))
