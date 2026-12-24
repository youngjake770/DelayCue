"""Bounded read tools over an authorized incident. No generic query or command execution."""
from datetime import timedelta
from typing import Literal
from ..db import sql
from ..domain import project,ET
from ..identity import Strict,User
from ..cases import Case,list_cases

class Answer(Strict):
    message:str
    mode:str="Case evidence"
    summary:str
    facts:list[str]
    citation:str|None=None
    step:str|None=None
    expected:str|None=None
    stop:str|None=None
    version:str|None=None

class Delivery(Case):
    carrier:str
    parcels:int
    scans:int
    manifest:str
    evidence_complete:bool
    issue_class:str

def details(c,case:Case)->Delivery:
    s=sql(c,"select * from shipment where number=:n",n=case.number).mappings().one()
    manifest="One parcel" if s['parcels']==1 else "Separate references · second acceptance "+("recorded" if s["second_scan"] else "unconfirmed")
    return Delivery(**(case.model_dump()|dict(carrier=s['carrier'],parcels=s['parcels'],scans=s['scans'],manifest=manifest,evidence_complete=s["checked_at"] is not None,issue_class=s["service_issue"])))

def summarize_troubleshooting(case:Delivery):
    attempts=[e.text for e in case.events if e.action=='attempt']
    return (f"{case.issue[:80]} • Expected {case.expected[:50]}. {case.parcels} parcel(s), {case.scans} summary scan(s). "
            f"Tried {case.tried[:45]}. Latest check: {attempts[-1][:80] if attempts else 'none confirmed'}. "
            f"Acceptance needs verification. Warehouse lead by {case.due.astimezone(ET):%I:%M %p} ET.")

def explain_case(c,u):
    r=project(c)
    return f"{r.reason} {r.clear}"

def get_source_health(c,u):
    return f"{u.site} warehouse sync {u.age:g} min ago. Limit 10 min."

def list_due_cases(c,u):
    return ", ".join("#"+x.number for x in list_cases(c) if x.due<=u.now+timedelta(hours=1) and x.state not in ("dismissed","resolved")) or "No active deadlines within an hour."

def answer(c,u:User,case:Delivery,turns,action:str,question:str="")->Answer:
    facts=[f"{case.parcels} parcel(s) · {case.scans} summary scan(s) · {case.carrier}",get_source_health(c,u)]
    attempts=[e.text for e in case.events if e.action=="attempt"]
    facts.extend(attempts[-2:])
    out=Answer(message="The summary cannot establish what happened. No verified procedure matches yet. Hand off to the warehouse lead.",facts=facts,summary=summarize_troubleshooting(case))
    if action in ("reset","forget"): out.message="Private conversation cleared. Confirmed case history remains."
    elif case.number=='4821':out.message=explain_case(c,u)
    elif u.age>10:out.message="Warehouse evidence is stale. Hand off for a fresh check."
    elif case.due<=u.now or any("failed" in a.lower() for a in attempts) or any(t.action=="failed" for t in turns):
        out.message="A check failed or the deadline has arrived. Hand off now."
    elif not case.evidence_complete:out.message="Which parcel has a current acceptance record? Ask the warehouse lead if the record is unavailable."
    elif case.issue_class!="scan":out.message="This issue needs a different check. Hand off to the warehouse lead."
    elif case.parcels!=2 or case.carrier!='Arrow':out.message="The shipment is outside verified coverage. Please hand off."
    elif any(t.action=='checked' for t in turns) or any("manifest" in t.lower() for t in attempts):
        out.message="Does the second reference show an acceptance scan? If absent or uncertain, hand off now."
        if 'unconfirmed' in case.manifest:
            out.message="The second acceptance scan is absent. Hand off now to the warehouse lead."
    elif turns and action=="ask":
        from ..retrieval import find_approved_procedure,current
        q=question or turns[-1].question
        result,route=find_approved_procedure(c,case,q if q!="delivery question" else case.issue)
        from .grounding import safe_source
        if result and safe_source(result) and current(c,case.id,result.id)==result:
            out.message="Two parcels share one summary scan. This approved check applies to split shipments with this carrier."
            out.mode=route+" · Verified checklist"
            out.citation=f"{result.title} · v{result.edition} · Step 1 · Approved by Engineering"
            out.version=str(result.id)
            out.step=result.step
            out.expected=result.expected
            out.stop=result.stop
    return out
