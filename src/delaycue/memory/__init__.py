"""Short-lived employee-only context. Nothing from this store is indexed."""

import re
from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.engine import Connection

from ..db import sql
from ..identity import Strict, User


class Turn(Strict):
    action: Literal["ask", "checked", "failed"]
    question: str
    at: datetime


# Closed vocabulary for the private working state, never an employee transcript.
_TERMS = frozenset("""
acceptance accepted both box boxes carrier check checked collected cutoff delay
delivery driver expected handoff incomplete late looks manifest missing no not
one order package packages packing parcel parcels picked picking pickup record
reference references scan scans scanned second shipment shows split still summary
took tracking two untouched warehouse
""".split())
_MAX_TURNS = 8
_MAX_TERMS = 12


def _question(action: str, text: str) -> str:
    if action == "checked":
        return "manifest checked"
    if action == "failed":
        return "check failed"
    terms = (word for word in re.findall(r"\b[a-z]+\b", text.lower()) if word in _TERMS)
    return " ".join(list(terms)[:_MAX_TERMS]) or "delivery question"


def history(c: Connection, u: User, case_id: UUID) -> list[Turn]:
    rows = sql(c, """
        select action,question,at from turns t join conversation chat
          on (t.tenant,t.conversation_id)=(chat.tenant,chat.id)
        where chat.tenant=:tenant and chat.actor=:actor and chat.case_id=:case
        order by ordinal desc limit :n
        """, tenant=u.tenant, actor=u.identity, case=case_id, n=_MAX_TURNS).mappings().all()
    return [Turn(**r) for r in reversed(rows)]


def remember(c: Connection, u: User, case_id: UUID, action: str, question: str) -> list[Turn]:
    if action not in ("ask", "checked", "failed", "reset", "forget") or len(question) > 500:
        raise HTTPException(422, "Check the action and question length.")
    # Serialize with the clock sweep. Use the stored clock, not a browser timestamp.
    now = sql(c, """
        select clock from company where tenant=:tenant and dc_actor()=:actor
          and dc_role() in ('employee','lead') and exists(select 1 from incident where id=:case)
        for share
        """, tenant=u.tenant, actor=u.identity, case=case_id).scalar()
    if now is None:
        raise HTTPException(404, "Case unavailable.")
    if action in ("reset", "forget"):
        sql(c, "delete from conversation where case_id=:case", case=case_id)
        return []
    chat_id = sql(c, """
        insert into conversation(tenant,actor,session_id,case_id,last_use)
        values (dc_tenant(),dc_actor(),sha256(convert_to(current_setting('dc.session',true),'UTF8'))::text,
                :case,:at)
        on conflict(tenant,actor,session_id,case_id) do update set last_use=excluded.last_use
        returning id
        """, case=case_id, at=now).scalar_one()
    sql(c, """
        insert into turns(tenant,conversation_id,action,question,at)
        values(dc_tenant(),:id,:action,:question,:at)
        """, id=chat_id, action=action, question=_question(action, question), at=now)
    # Repeated questions must not push a failed check out of the context window.
    sql(c, """
        delete from turns where conversation_id=:id and ordinal in (
          select ordinal from turns where conversation_id=:id
          order by (action in ('checked','failed') and
                    ordinal=max(ordinal) over (partition by action)) desc,
                   ordinal desc offset :n)
        """, id=chat_id, n=_MAX_TURNS)
    return history(c, u, case_id)
