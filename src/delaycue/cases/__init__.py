"""One incident per synthetic shipment and episode. No case action changes an order."""
from datetime import datetime, timedelta
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel

from ..db import sql
from ..identity import User, audit
from ..workers.queue import enqueue


class Event(BaseModel):
    action: str
    text: str
    at: datetime


class Case(BaseModel):
    id: UUID
    number: str
    kind: str
    owner: str
    reporter: str
    state: str
    rev: int
    due: datetime
    issue: str
    expected: str
    tried: str
    events: list[Event]


def seed_cases(c):
    """Bootstrap only. Project R01 through a transaction-private site lead grant."""
    from ..domain import project
    for tenant in ("a", "b"):
        if not sql(c,"select enabled and active from company join member using(tenant) where actor=:who",who=tenant+"-lead").scalar():
            continue
        sql(c,"select set_config('dc.session',gen_random_uuid()::text,true)")
        sql(c,"""insert into session_grant(tenant,actor,rev,id,csrf)
           select tenant,actor,rev,sha256(convert_to(current_setting('dc.session'),'UTF8'))::text,gen_random_uuid()::text
           from member where actor=:who""",who=tenant+'-lead')
        sql(c,"set local role dc_runtime")
        risk=project(c)
        sql(c,"select end_session()")
        sql(c,"reset role")
        if risk.status != "at_risk":
            continue
        sql(c, """with created as (
            insert into incident(tenant,shipment,kind,reporter,owner,opened,due,issue,expected,tried)
            values(:t,:shipment,'risk',:lead,:lead,:at,:due,:issue,'Carrier handoff by cutoff','No confirmed checks')
            on conflict do nothing returning *
        ) insert into incident_event(tenant,incident,rev,actor,action,body,at)
          select tenant,id,rev,'service','warning',issue,opened from created""",
            t=tenant, shipment=risk.id, lead=tenant+"-lead", at=risk.at,
            due=risk.at+timedelta(minutes=5), issue=risk.reason)


def get(c, id: UUID) -> Case:
    row = sql(c, """select i.id,number,kind,owner,reporter,state,rev,due,issue,expected,tried
        from incident i join shipment s on (i.tenant,i.shipment)=(s.tenant,s.id)
        where i.id=:id""", id=id).mappings().first()
    if row is None:
        raise HTTPException(404, "Case unavailable.")
    events = sql(c, """select action,body as text,at from (
        select * from incident_event where incident=:id and rev<=:rev
        order by rev desc limit 100) recent order by rev""", id=id, rev=row["rev"])
    return Case(**row, events=[Event(**e) for e in events.mappings()])


def list_cases(c) -> list[Case]:
    ids = sql(c, """select id from incident
                   order by state in ('dismissed','resolved'),due,opened,id limit 50""")
    return [get(c, item) for item in ids.scalars()]


def _record(c, id, rev, action, text, *, outbox=True):
    event = sql(c, """insert into incident_event(incident,rev,action,body,at)
        select :id,:rev,:action,:body,clock from company returning id""",
        id=id, rev=rev, action=action, body=text).scalar_one()
    if outbox:
        enqueue(c, "timer", event)
    audit(c, "case."+action, version=rev)


def report(c, u: User, number: str, issue: str, expected: str, tried: str) -> Case:
    if u.role not in ("employee", "lead"):
        raise HTTPException(403, "Reporting restricted.")
    if number not in {"5301", "5302", "5303", "5304", "5305"}:
        raise HTTPException(404, "Shipment unavailable.")
    shipment = sql(c, "select id from shipment where number=:n", n=number).scalar_one_or_none()
    if shipment is None:
        raise HTTPException(404, "Shipment unavailable.")
    id = sql(c, """insert into incident(shipment,issue,expected,tried,opened,due)
        select :s,:issue,:expected,:tried,clock,clock+interval '5 minutes' from company
        on conflict do nothing returning id""", s=shipment, issue=issue, expected=expected,
        tried=tried).scalar_one_or_none()
    if id:
        _record(c, id, 1, "report", issue)
    else:
        id = sql(c, "select id from incident where shipment=:s and kind='report'", s=shipment).scalar()
    return get(c, id)


STATES = {"acknowledge":"acknowledged", "dismiss":"dismissed", "resolve":"resolved",
          "snooze":"snoozed", "escalate":"escalated", "reopen":"open", "handoff":"handed_off",
          "assign":"open", "attempt":None, "dispute":None}


def act(c, u: User, id: UUID, rev: int, action: str, text: str) -> Case:
    case = get(c, id)
    if u.role != "lead" and (u.role != "employee" or u.identity != case.owner or action == "assign"):
        raise HTTPException(403, "Only the assignee or lead can update this case.")
    if rev != case.rev:
        raise HTTPException(409, "Case changed. Refresh to see the latest update.")
    if action not in STATES or (action in {"dismiss","attempt","handoff","dispute","assign"}
                                and not text.strip()):
        raise HTTPException(422, "Add a reason or result.")
    closed = case.state in ("resolved", "dismissed")
    if action != "dispute" and closed != (action == "reopen"):
        raise HTTPException(409, "Check case status before continuing.")
    owner, sender, due = case.owner, None, case.due
    if action == "reopen":
        due = u.now + timedelta(minutes=5)
    if action == "assign":
        owner = sql(c, """select actor from member where actor=:actor and active
                       and role in ('employee','lead')""", actor=text).scalar()
        if not owner:
            raise HTTPException(422, "Choose an active member of this team.")
    if action == "handoff":
        owner, sender = u.tenant+"-lead", u.identity
    state = STATES[action] or case.state
    # Record these actions without rearming the same escalation deadline.
    if case.state == "escalated" and action in ("assign", "handoff", "acknowledge", "snooze"):
        state = case.state
    if not sql(c, """update incident set owner=:owner,handed_by=:sender,rev=rev+1,
           state=:state,due=:due where id=:id and rev=:rev returning rev""",
           id=id, owner=owner, sender=sender, state=state, due=due, rev=rev).scalar():
        raise HTTPException(409, "Case changed. Refresh to see the latest update.")
    _record(c, id, rev+1, action, text)
    return get(c, id)


def _escalate(c, target):
    updates = sql(c, """update incident i set state='escalated',rev=rev+1 from company b
        where i.tenant=b.tenant and i.state in ('open','acknowledged','snoozed','handed_off')
        and b.clock>=i.due and (cast(:target as uuid) is null or i.id=:target)
        returning i.id,i.rev""", target=target)
    for id, rev in updates:
        _record(c, id, rev, "escalate", "Deadline reached. Warehouse lead review due.", outbox=False)


def timer(c, ref: UUID):
    target = sql(c, "select incident from incident_event where id=:ref", ref=ref).scalar()
    if target:
        _escalate(c, target)


def sweep(c):
    """A simulated clock advance and all resulting escalations commit together."""
    _escalate(c, None)
