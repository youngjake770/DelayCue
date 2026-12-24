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
    from ..db import sql
    check(body.question)
    with access(request,"lead","employee") as (c,u):
        case=tools.details(c,cases.get(c,id))
        turns=memory.remember(c,u,id,body.action,body.question)
        answer=tools.answer(c,u,case,turns,body.action,body.question)
    with context(request.cookies.get("dc")) as (c,fresh):
        sql(c,"select tenant from company for share")
        checked=tools.details(c,cases.get(c,id))
        if fresh!=u or case!=checked or turns!=memory.history(c,fresh,id):
            return tools.Answer(message="Evidence or access changed. Please recheck or hand off.",facts=[],summary=tools.summarize_troubleshooting(checked))
        return answer

class Result(Strict):
    result:str

@router.get("/api/tools/{name}")
def explain(request:Request,name:Literal["list_due_cases","get_source_health","explain_case"])->Result:
    with access(request,"lead","employee") as (c,u):
        return Result(result=getattr(tools,name)(c,u))
