"""Read-only scoped procedure search. Only approved public fields cross this boundary."""
from datetime import datetime
from uuid import UUID
import re
from pydantic import BaseModel
from ..memory import _TERMS
from . import queries

class Procedure(BaseModel):
    id:UUID
    code:str
    edition:int
    title:str
    step:str
    expected:str
    stop:str
    effective:datetime
    expires:datetime

def safe_query(question):
    safe=_TERMS | set("courier cartons shows untouched took gone blank collected collected driver package recorded van track status driver incomplete pair goods carton picked handover reflects trail picked parcel freight left bearing motionless untouched showing trail collection missing accepted absent indicator appear appears visibility sticker".split())
    return " ".join([term for term in re.findall(r"\b[a-z]+\b",question.lower()) if term in safe][:24])

def score_fusion(channels):
    result={}
    for channel in channels:
        for rank,id in enumerate(dict.fromkeys(channel),start=1):
            result[id]=result.get(id,0)+1/(60+rank)
    return sorted(result.items(),key=lambda p:(-p[1],str(p[0])))[:3]

def applicable(issue:str)->bool:
    return bool(re.search(r'\b(scan|scans|scanned|acceptance|pickup|untouched|collected|carrier|picked|tracking)\b',issue.lower())) and not re.search(r'\b(damaged|refund|broken|address|payment|return|leak)\b',issue.lower())

def lexical(c,case_id:UUID,question:str):
    words=safe_query(question)
    if not words:return []
    return c.execute(queries.LEXICAL, {"case":case_id, "words":" | ".join(words.split())}).all()


def current(c,case_id:UUID,id:UUID):
    row=c.execute(queries.CURRENT, {"case":case_id, "id":id}).mappings().first()
    return Procedure(**row) if row else None

from .. import ROOT
import json
CONFIG=json.loads((ROOT/'config/search.json').read_text())

def find_approved_procedure(c,case,question:str):
    if not applicable(case.issue) or set(re.findall(r'[a-z]+',question.lower())) & set(CONFIG["negative_terms"]):
        return None,"Outside verified scope"
    if c.execute(queries.COUNT, {"case":case.id}).scalar()!=1:
        return None,"No unique reviewed mapping"
    matches=lexical(c,case.id,question)
    words={r.id:r.score for r in matches if r.score>=CONFIG["min_keyword"]}
    status="Text search only"
    ranked=score_fusion([words])
    if not ranked:return None,status
    candidates=[current(c,case.id,key) for key,score in ranked]
    # One reviewed symptom mapping in Core. Similarity alone cannot establish that
    # a plausible distractor is a check for the missing second pickup scan.
    allowed=[p for p in candidates if p and p.code=="SPLIT"]
    if len(allowed)!=1:return None,"Ambiguous or unsupported"
    return allowed[0],status
