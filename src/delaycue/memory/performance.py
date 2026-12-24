"""Versioned observations. Only the last independent adjudication is counted."""
from collections import defaultdict
from datetime import datetime
from statistics import median
from uuid import UUID
from typing import Literal
from fastapi import HTTPException,Request,APIRouter,Response
from pydantic import BaseModel,Field
from ..db import sql
from ..identity import access,Strict,OK,audit
from ..knowledge.store import _check

router=APIRouter()
RESULT=Literal["resolved","failed","unknown"]
class Outcome(BaseModel):
    case_id:UUID
    number:str
    version:UUID
    edition:int
    rev:int
    result:RESULT
class Check(Strict):
    case_id:UUID
    version:UUID
    rev:int=Field(strict=True,ge=0,le=100000)
    result:RESULT
    evidence:str=Field(min_length=3,max_length=180)
    case_rev:int|None=Field(default=None,strict=True,ge=1)
class Cohort(BaseModel):
    version:UUID
    edition:int
    attempts:int
    displayed:int
    helpful:int
    known:int
    resolved:int
    failed:int
    unknown:int
    escalated:int
    reopened:int
    timed_resolutions:int
    median_minutes:float|None
class Performance(BaseModel):
    cohorts:list[Cohort]
    suppressed:bool
    eligible:int|None
    matched:int|None
    escalations:int|None

def episodes(c):
    return sql(c,"""with events as (
        select tenant,case_id,version,array_agg(kind) as kinds,
        min(at) filter(where kind='attempt') as attempted_at,
        max(revision) filter(where kind in ('resolved','failed','unknown')) as rev
        from usage_event group by tenant,case_id,version)
        select e.case_id,i.rev as case_rev,s.number,e.version,p.edition,e.kinds,coalesce(e.rev,0) as rev,
        coalesce(r.kind,'unknown') as result, resolution.rev as closure_rev,
        case when r.kind='resolved' and r.resolution_rev=resolution.rev
                  and resolution.at between e.attempted_at and r.at
             then extract(epoch from resolution.at-i.opened)/60 end as minutes
        from events e join incident i on (i.tenant,i.id)=(e.tenant,e.case_id)
        join shipment s on (s.tenant,s.id)=(e.tenant,i.shipment)
        join procedure_version p on (p.tenant,p.id)=(e.tenant,e.version)
        left join usage_event r on (r.tenant,r.case_id,r.version,r.revision)=(e.tenant,e.case_id,e.version,e.rev)
          and r.kind in ('resolved','failed','unknown')
        -- A dispute can advance the incident revision without changing its closure.
        left join lateral (
            select rev,at from incident_event
            where tenant=i.tenant and incident=i.id and action='resolve'
            order by rev desc limit 1
        ) resolution on i.state='resolved'
        order by p.edition desc,e.case_id""").mappings().all()

def summarize(c):
    grouped=defaultdict(list)
    for row in episodes(c):grouped[row['version']].append(row)
    cohorts=[]
    hidden=False
    for version,rows in grouped.items():
        attempted=[r for r in rows if 'attempt' in r['kinds']]
        if len(attempted)<5:
            hidden=True
            continue
        def n(event):return sum(event in r['kinds'] for r in rows)
        resolved=[r for r in attempted if r["result"]=='resolved']
        known=sum(r["result"]!="unknown" for r in attempted)
        times=[r["minutes"] for r in resolved if r["minutes"] is not None and r["minutes"]>=0]
        cohorts.append(Cohort(version=version,edition=rows[0]["edition"],attempts=len(attempted),displayed=n('display'),
             helpful=n('helpful'),known=known,resolved=len(resolved),failed=known-len(resolved),unknown=len(attempted)-known,
             escalated=n("escalated"),reopened=n("reopened"),timed_resolutions=len(times),
             median_minutes=median(times) if times else None))
    base,total,matches,esc=sql(c,"select count(distinct case_id),count(*),count(*) filter(where matched),count(*) filter(where escalated) from help_request").one()
    return Performance(cohorts=cohorts,suppressed=hidden or base<5,eligible=total if base>=5 else None,matched=matches if base>=5 else None,escalations=esc if base>=5 else None)

@router.get('/api/performance')
def performance(request:Request)->Performance:
    with access(request,'engineer') as (c,u):return summarize(c)

@router.get('/api/outcomes')
def outcomes(request:Request)->list[Outcome]:
    with access(request,'engineer') as (c,u):
        return [Outcome(**r) for r in episodes(c) if 'attempt' in r['kinds']][:100]

@router.post('/api/outcomes')
def verify(request:Request,body:Check)->OK:
    with access(request,'engineer') as (c,u):
        try:_check(body.evidence)
        except ValueError:raise HTTPException(422,"Remove sensitive text.")
        sql(c,"select pg_advisory_xact_lock(hashtext(:id))",id=str(body.case_id))
        row=next((r for r in episodes(c) if r['version']==body.version and r['case_id']==body.case_id and 'attempt' in r['kinds']),None)
        if not row:raise HTTPException(404,"Attempt unavailable.")
        if row["rev"]!=body.rev:raise HTTPException(409,"Outcome changed.")
        if sql(c,"select count(*) from incident where id=:id and dc_actor() in (reporter,owner)",id=body.case_id).scalar():raise HTTPException(403,"Independent verification required.")
        closure = row["closure_rev"] if body.result == "resolved" else None
        if (closure is not None or body.case_rev is not None) and body.case_rev != row["case_rev"]:
            raise HTTPException(409,"Case changed. Refresh the workspace before verifying.")
        sql(c,"""insert into usage_event(case_id,version,revision,kind,evidence,at,resolution_rev)
                 values(:case_id,:version,:rev+1,:result,:evidence,:at,:closure)""",
            at=u.now,closure=closure,**body.model_dump(exclude={"case_rev"}))
        audit(c,"outcome",body.result,body.rev+1)
        return OK()

class Audit(BaseModel):
    action:str
    reason:str
    at:datetime
    rev:int|None
@router.get('/api/audit')
def history(request:Request)->list[Audit]:
    with access(request,'engineer','auditor') as (c,u):
        return [Audit(**row) for row in sql(c,"select action,reason,at,rev from audit order by at desc,id limit 80").mappings()]

@router.get('/api/export')
def export(request:Request)->Response:
    import csv,io
    with access(request,'engineer') as (c,u):
        stream=io.StringIO()
        writer=csv.writer(stream)
        columns=[k for k in Cohort.model_fields if k!='version']
        writer.writerow(['source','as_of_utc',*columns])
        for row in summarize(c).cohorts:
            # Fixed labels, a server timestamp and numeric fields only.
            writer.writerow(['Synthetic verified outcomes',u.now.isoformat(),*[getattr(row,k) for k in columns]])
        return Response(stream.getvalue(),media_type='text/csv',headers={'Content-Disposition':'attachment; filename="delaycue-outcomes.csv"'})
