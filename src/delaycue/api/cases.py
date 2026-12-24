import re
from typing import Literal
from uuid import UUID
from fastapi import HTTPException,Request,APIRouter
from pydantic import Field
from ..identity import Strict,access,context
from .. import assistant as tools,cases,memory

router=APIRouter()
class Report(Strict):
    number:str=Field(pattern=r"^530[1-5]$")
    issue:str=Field(min_length=3,max_length=150)
    expected:str=Field(min_length=2,max_length=120)
    tried:str=Field(min_length=2,max_length=120)

class Command(Strict):
    rev:int=Field(ge=1,le=1000000,strict=True)
    action:Literal["acknowledge","snooze","dismiss","resolve","reopen","attempt","handoff","assign","dispute","escalate"]
    text:str=""

class Question(Strict):
    action:Literal['ask','checked','failed','reset','forget']
    question:str=Field(default="",max_length=180)

def check(*fields):
    if any(re.search(r"@|https?:|\d{5,}|\b(?:secret|password|token|api.key)\b|address\s*[:=]|\b\d+\s+[\w .\'-]+\s(?:street|st|road|rd|ave|avenue|drive|dr|lane|ln|way|blvd|court|ct)\b|[<>]",x,re.I) for x in fields):
        raise HTTPException(422,"Leave out personal details, addresses, credentials and tracking IDs.")

@router.get("/api/cases")
def inbox(request:Request)->list[tools.Delivery]:
    with access(request,"lead","employee","engineer") as (c,u):
        return [tools.details(c,item) for item in cases.list_cases(c)]

@router.post("/api/report")
def report(request:Request,body:Report)->tools.Delivery:
    check(body.issue,body.tried,body.expected)
    with access(request,"lead","employee") as (c,u):
        return tools.details(c,cases.report(c,u,**body.model_dump()))

@router.post("/api/cases/{id}/action")
def act(request:Request,id:UUID,body:Command)->tools.Delivery:
    check(body.text)
    with access(request,"lead","employee") as (c,u):
        return tools.details(c,cases.act(c,u,id,body.rev,body.action,body.text))

@router.post("/api/cases/{id}/help")
def ask(request:Request,id:UUID,body:Question)->tools.Answer:
    from ..assistant import grounding
    from ..retrieval import current
    from ..db import sql
    from time import perf_counter
    started=perf_counter()
    check(body.question)
    with access(request,"lead","employee") as (c,u):
        case=tools.details(c,cases.get(c,id))
        turns=memory.remember(c,u,id,body.action,body.question)
        answer=tools.answer(c,u,case,turns,body.action,body.question)
        chosen=current(c,id,UUID(answer.version)) if answer.version else None
    # Never keep a write lock or the user's transaction across model decoding.
    status="checklist" if chosen else "withheld"
    model_id=encoder_id=None
    import os
    if chosen and answer.mode.startswith("Hybrid") and os.getenv("DELAYCUE_GENERATION")!="off":
        from ..retrieval import encoder
        from ..assistant import model
        encoder_id=encoder.revision()
        model_id=model.revision()
        packet=grounding.evidence(chosen,body.question,case)
        text,status=grounding.infer(packet)
        if text:
            answer.message=text
            answer.mode="Hybrid search · Local AI"
    with context(request.cookies.get("dc")) as (c,fresh):
        sql(c,"select tenant from company for share")
        checked=tools.details(c,cases.get(c,id))
        if fresh!=u or case!=checked or turns!=memory.history(c,fresh,id) or (chosen and current(c,id,chosen.id)!=chosen):
            return tools.Answer(message="Evidence or access changed. Please recheck or hand off.",facts=[],summary=tools.summarize_troubleshooting(checked))
        if chosen:
            sql(c,"""insert into suggestion(case_id,version,at) values(:case,:v,:at)
                     on conflict do nothing""",case=id,v=chosen.id,at=fresh.now)
        if body.action=="ask":
            sql(c,"insert into help_request(case_id,at,matched,escalated) values(:i,:at,:m,:e)",i=id,at=fresh.now,m=bool(answer.step),e="hand off" in answer.message.lower())
            sql(c,"""insert into inference_trace(version,mode,encoder,generator,duration_ms,result,at)
                 values(:v,:m,:enc,:gen,:ms,:result,:at)""",v=chosen.id if chosen else None,m=answer.mode,
                 enc=encoder_id,gen=model_id,ms=round((perf_counter()-started)*1000),result=status,at=fresh.now)
        return answer

class Result(Strict):
    result:str

@router.get("/api/tools/{name}")
def explain(request:Request,name:Literal["list_due_cases","get_source_health","explain_case"])->Result:
    with access(request,"lead","employee") as (c,u):
        return Result(result=getattr(tools,name)(c,u))
