from contextlib import contextmanager
from datetime import datetime
from secrets import token_urlsafe,compare_digest
from typing import Literal
from pydantic import BaseModel,Field,ConfigDict
from fastapi import HTTPException,Request,Response,APIRouter
from ..db import engine,sql
from .. import require_synthetic

router=APIRouter()
class Strict(BaseModel):
    model_config=ConfigDict(json_schema_serialization_defaults_required=True,extra="forbid",str_strip_whitespace=True,str_max_length=500)
class Identity(Strict):
    identity:str=Field(pattern=r"^[ab]-(lead|amy|ben|eng|audit)$")
class User(Identity):
    name:str
    role:Literal["lead","employee","engineer","auditor"]
    company:str
    site:str
    now:datetime
    age:float
    csrf:str
    tenant:str=Field(exclude=True)
    rev:int=Field(exclude=True)
    epoch:int=Field(exclude=True)
class OK(Strict):
    ok:bool=True

def audit(c,action,reason="allowed",version=None):
    sql(c,"insert into audit(tenant,actor,action,reason,rev) values(dc_tenant(),dc_actor(),:a,:r,:v)",a=action,r=reason,v=version)

def bind(c,token):
    sql(c,"select set_config('dc.session',:t,true)",t=(token or "")[:128])
    row=sql(c,"select tenant,actor as identity,name,role,company,site,clock as now,extract(epoch from clock-sync_at)/60 as age,csrf,rev,epoch from principal()").mappings().first()
    if not row: raise HTTPException(401,"Session expired. Sign in again.")
    return User(**row)

@contextmanager
def context(token):
    with engine.begin() as c:
        yield c,bind(c,token)

def login(who,old):
    require_synthetic("fixture")
    token=token_urlsafe(32)
    with engine.begin() as c:
        if old:
            sql(c,"select set_config('dc.session',:t,true)",t=old[:128])
            sql(c,"select end_session()")
        if not sql(c,"select admit(:w,:t,:n)",w=who,t=token,n=token_urlsafe(24)).scalar():raise HTTPException(429,"Sign-in unavailable.")
        user=bind(c,token)
        audit(c,"login",version=user.rev)
        return token,user

@contextmanager
def access(req:Request,*roles):
    token=req.cookies.get("dc")
    route=req.scope["route"].path
    try:
        with context(token) as (c,u):
            if not sql(c,"select admit(:w,null,null)",w=u.identity).scalar():
                raise HTTPException(429,"Please pause briefly.")
            if (roles and u.role not in roles) or (req.method!="GET" and not compare_digest(u.csrf,req.headers.get("x-csrf",""))):
                raise HTTPException(403,"Access denied.")
            audit(c,route,version=u.rev)
            yield c,u
    except HTTPException as exc:
        # Roll back any row locks before recording the denial separately.
        if exc.status_code!=401:
            with context(token) as (log,actor):audit(log,route,str(exc.status_code),actor.rev)
        raise

@router.post("/api/login")
def enter(body:Identity,request:Request,response:Response)->User:
    token,user=login(body.identity,request.cookies.get("dc"))
    response.set_cookie("dc",token,httponly=True,samesite="strict",max_age=7200)
    return user
@router.post("/api/logout")
def leave(request:Request,response:Response)->OK:
    with access(request) as (c,u): sql(c,"select end_session()")
    response.delete_cookie("dc")
    return OK()
@router.get("/api/me")
def me(request:Request)->User:
    with access(request) as (c,u):return u

@router.get("/api/session")
def session(request:Request)->User|None:
    try:return me(request)
    except HTTPException as error:
        if error.status_code!=401:raise
        return None
