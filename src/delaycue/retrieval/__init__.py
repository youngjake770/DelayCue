"""Read-only scoped procedure search. Only approved public fields cross this boundary."""
from datetime import datetime
from uuid import UUID
from typing import Literal
import re
from pydantic import BaseModel
from ..db import sql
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
import json,os
CONFIG=json.loads((ROOT/'config/search.json').read_text())

def rank(c,case_id,question,mode):
    if mode not in ("lexical","hybrid","vector"):raise ValueError("Unsupported search mode")
    channels=[]
    if mode in ("lexical","hybrid"):
        channels.append([r.id for r in lexical(c,case_id,question)])
    if mode in ("hybrid","vector"):
        from .index import vector
        channels.append([r.id for r in vector(c,case_id,question)])
    return [id for id,_ in score_fusion(channels)]

def choose(c,case,question:str,mode:str):
    if mode not in ('lexical','vector','hybrid'):raise ValueError("Unsupported search mode")
    if not applicable(case.issue) or set(re.findall(r'[a-z]+',question.lower())) & set(CONFIG["negative_terms"]):
        return None,"Outside verified scope"
    if c.execute(queries.COUNT, {"case":case.id}).scalar()!=1:
        return None,"No unique reviewed mapping"
    matches=lexical(c,case.id,question) if mode!='vector' else []
    words={r.id:r.score for r in matches if r.score>=CONFIG["min_keyword"]}
    semantic={}
    status="Text search only"
    if mode!='lexical' and os.getenv('DELAYCUE_VECTOR')!='off' and sql(c,"select vector_enabled from company").scalar():
        try:
            from .index import online,vector
            with c.begin_nested():
                if online(c):
                    semantic={r.id:r.score for r in vector(c,case.id,question) if r.score>=CONFIG['min_cosine']}
                    status="Hybrid search" if mode=='hybrid' else 'Semantic search'
        except (RuntimeError,ImportError,ValueError,OSError):
            semantic={}
    ranked=score_fusion([words,semantic])
    if not ranked:return None,status
    candidates=[current(c,case.id,key) for key,score in ranked]
    # One reviewed symptom mapping in Core. Similarity alone cannot establish that
    # a plausible distractor is a check for the missing second pickup scan.
    allowed=[p for p in candidates if p and p.code=="SPLIT"]
    if len(allowed)!=1:return None,"Ambiguous or unsupported"
    choice=allowed[0]
    if mode!='lexical' and status=='Hybrid search':
        from .index import ready
        if not ready(c,choice.id):
            status="Semantic indexing pending · Text search only"
            if choice.id not in words:return None,status
    return choice,status

def find_approved_procedure(c,case,question:str):
    return choose(c,case,question,os.getenv("DELAYCUE_SEARCH","hybrid") if os.getenv("DELAYCUE_RAG")=="1" else "lexical")
