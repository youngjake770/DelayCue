"""Closed event adapter. The only permitted fixture is the validated local seed."""
from datetime import datetime,timedelta
from random import Random
from uuid import UUID
from zoneinfo import ZoneInfo
from pydantic import BaseModel,TypeAdapter
from typing import Literal
import json
from .. import ROOT,require_synthetic
from ..identity import Strict
from ..db import sql
from .rule import Policy,Decision,evaluate

BASE=datetime.fromisoformat('2026-06-16T19:35:00+00:00')
ET=ZoneInfo("America/New_York")
class Site(Strict):
    tenant:Literal['a','b']
    site:Literal['Newark','Allentown']
    hour:Literal[16,18]

class Fact(BaseModel):
    id:UUID
    source:str
    value:str
    event:datetime
    received:datetime

class Risk(Decision):
    id:UUID
    number:str
    at:datetime
    pickup:datetime
    owner:str
    sync:datetime
    rule:str
    facts:list[Fact]

def seed(c):
    require_synthetic("fixture")
    rows=TypeAdapter(list[Site]).validate_json((ROOT/'fixtures/sites.json').read_bytes())
    if [(s.tenant,s.site,s.hour) for s in rows] != [('a','Newark',16),('b','Allentown',18)]:
        raise ValueError("Unexpected synthetic fixture scope")
    for s in rows:
        policy=Policy(cutoff_local=f'{s.hour}:00',scope=s.site)
        def append(number,source,event,**data):
            sql(c,"""insert into fact(tenant,entity,source,revision,event,received,watermark,payload)
            select tenant,id,:src,1,:event,:received,:event,cast(:data as jsonb) from shipment where tenant=:tenant and number=:number
            on conflict(tenant,entity,source,revision) do nothing""",src=source,event=event,received=min(BASE,event+timedelta(seconds=15)),data=json.dumps(data),tenant=s.tenant,number=number)
        append('4821','Order',BASE-timedelta(minutes=32),state='open')
        append('4821','Carrier calendar',BASE-timedelta(hours=2),pickup=BASE.astimezone(ET).replace(hour=s.hour,minute=0).isoformat(),policy=policy.model_dump(mode='json'))
        append('4821','Shipment',BASE-timedelta(minutes=15),missed=False,handoff=None)
        append('4821','Warehouse',BASE,picking='unpicked',service='ground')
        durations=list(range(30,61))
        # Reproducible order of fictional preparation times only. No security decisions.
        Random(41).shuffle(durations)  # nosec B311
        for i,duration in enumerate(durations):
            number=f"H{i:03}"
            sql(c,"insert into shipment (tenant,number) values(:t,:n) on conflict do nothing",t=s.tenant,n=number)
            append(number,'Completed',BASE-timedelta(days=i+1),minutes=duration,stage='unpicked',service='ground',site=s.site)

        for number in ['5301','5302','5303','5304','5305']:
            sql(c,"""insert into shipment(tenant,number,carrier,parcels,scans,second_scan)
            values(:t,:n,:carrier,:parcels,1,:accepted) on conflict(tenant,number) do nothing""",t=s.tenant,n=number,
            carrier='Peak' if number=='5304' else 'Arrow',parcels=1 if number=='5303' else 2,accepted=number in ('5301','5302','5304'))
    from ..cases import seed_cases
    seed_cases(c)

def project(c,at=None)->Risk:
    site,now,sync=sql(c,"select site,clock,sync_at from company").one()
    at=at or now
    id=sql(c,"select id from shipment where number='4821'").scalar_one()
    rows = sql(c, """
        select distinct on (source) source,id,event,received,payload
        from fact
        where entity=:id and received<=:at and event<=:at
          and source in ('Order','Carrier calendar','Warehouse','Shipment')
        order by source,revision desc
    """, at=at, id=id).mappings().all()
    by={r["source"]:r['payload'] for r in rows}
    order=by.get("Order",{})
    calendar=by['Carrier calendar']
    policy=Policy.model_validate_json(json.dumps(calendar["policy"]))
    pickup=datetime.fromisoformat(calendar['pickup'])
    warehouse=by.get('Warehouse',{})
    shipment=by.get('Shipment',{})
    # A correction can move a completion out of the window. Filter only after
    # selecting the latest revision known before the decision.
    durations = sql(c, """
        select cast(payload->>'minutes' as int)
        from (
            select distinct on (entity) entity, event, payload
            from fact
            where source='Completed' and entity <> :id and received < :at
            order by entity, revision desc
        ) history
        where event >= :lo and payload->>'stage'=:p
          and payload->>'service'=:s and payload->>'site'=:site
    """, id=id, at=at, lo=at - timedelta(days=policy.history_days), site=site,
         p=warehouse.get("picking"), s=warehouse.get("service")).scalars().all()
    handoff = datetime.fromisoformat(shipment["handoff"]) if shipment.get("handoff") else None
    missed = shipment.get("missed", False)
    decision=evaluate(policy=policy,at=at,pickup=pickup,sync=sync,state=order.get("state"),picking=warehouse.get("picking"),
        handoff=handoff, missed=missed, durations=durations)
    # Preserve both observations even when they conflict. R01 decides the outcome.
    observations = []
    if handoff is not None:
        seconds = "%S.%f" if handoff.microsecond else "%S"
        observations.append(handoff.astimezone(ET).strftime(f"Handoff %b %-d, %Y at %-I:%M:{seconds} %p ET"))
    if missed:
        observations.append("Missed pickup reported")
    labels = {
        "Order": order.get("state"),
        "Carrier calendar": pickup.astimezone(ET).strftime("%-I:%M %p ET · weekday pickup"),
        "Warehouse": warehouse.get("picking"),
        "Shipment": " · ".join(observations) or "Handoff unconfirmed",
    }
    facts=[]
    for row in sorted(rows,key=lambda r:r['event']):
        label = labels[row["source"]]
        if row["source"]=="Warehouse" and sync<row["event"]:label="Coverage incomplete"
        facts.append(Fact(**row,value=label or "Unknown"))
    return Risk(**decision.model_dump(),number="4821",id=id,at=at,pickup=pickup,sync=sync,owner="Maya Chen",rule="R01 · v3",facts=facts)
