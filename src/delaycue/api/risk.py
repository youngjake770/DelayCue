from typing import Literal
from uuid import UUID
from fastapi import Request,HTTPException,APIRouter
from ..identity import access,bind,Strict,User
from ..domain import project,Risk,Fact,BASE
from ..db import sql

router=APIRouter()
class Clock(Strict):
    action:Literal["reset","advance","stale","restore"]

@router.get('/api/risk')
def risk(request:Request)->Risk:
    with access(request,'lead','employee','engineer') as (c,u):return project(c)

@router.get('/api/facts/{id}')
def fact(request:Request,id:UUID)->Fact:
    with access(request,'lead','employee','engineer') as (c,u):
        for f in project(c).facts:
            if f.id==id:return f
        raise HTTPException(404,"Fact unavailable.")

@router.post('/api/clock')
def clock(request:Request,body:Clock)->User:
    with access(request,'lead') as (c,u):
        match body.action:
            case 'reset': sql(c,"update company set clock=:at,sync_at=:at,epoch=epoch+1",at=BASE)
            case 'restore':sql(c,"update company set sync_at=clock,epoch=epoch+1")
            case 'stale':sql(c,"update company set sync_at=clock-interval '55 min',epoch=epoch+1")
            case 'advance':sql(c,"update company set clock=clock+interval '5 min',epoch=epoch+1")
        from ..cases import sweep
        sweep(c)
        return bind(c,request.cookies['dc'])
