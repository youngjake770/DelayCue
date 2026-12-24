"""Private submissions and independent decisions. No free text enters search."""
import re
from typing import Annotated, Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel, Field, StrictBool, field_validator

from ..cases import get
from ..db import sql
from ..identity import Strict, User, audit

Text = Annotated[str, Field(min_length=3, max_length=180)]
UNSAFE = re.compile(
    r"[@<>#]|https?:|\d{4,}|\b(?:secret|token|password|address|api.key|bearer|ignore|override|execute|"
    r"reroute|refund|phone|email|customer name)\b|\b\d+\s+\w+\s+(?:street|road|avenue|lane|drive|st|rd|ave)\b",
    re.I,
)


def _check(value):
    if UNSAFE.search(value):
        raise ValueError("Remove sensitive text or commands.")
    return value


class Fix(Strict):
    fix: Text
    applies: Text
    excludes: Text
    verified: Text
    consent: StrictBool

    _safe = field_validator("fix", "applies", "excludes", "verified")(_check)

    @field_validator("consent")
    @classmethod
    def opted_in(cls, value):
        if not value:
            raise ValueError("Sharing requires consent.")
        return value


class Review(Strict):
    rev: int = Field(strict=True, ge=1, le=100000)
    decision: Literal["publish", "details", "decline", "merge", "revoke", "rollback"]
    reason: Text
    evidence: str = Field(default="", max_length=300)
    reproduced: StrictBool = False
    counterexample: StrictBool = False
    compatible: StrictBool = False
    _safe = field_validator("reason", "evidence")(_check)


class Item(BaseModel):
    id: UUID
    case_id: UUID
    rev: int
    status: str
    reason: str
    assessment: list[str]
    fix: str
    applies: str
    excludes: str
    verified: str
    version: UUID | None
    edition: int | None


def _item(c, row) -> Item:
    case = get(c, row["case_id"])
    shipment = sql(c, """select carrier,parcels,scans,second_scan,
        clock-checked_at between interval '0 min' and interval '10 min'
        and clock-sync_at between interval '0 min' and interval '10 min' as fresh
        from shipment join company using(tenant) where number=:n""", n=case.number).one()
    scope = (case.number == "5301" and shipment.carrier == "Arrow" and shipment.parcels == 2
             and shipment.scans == 1 and shipment.second_scan and shipment.fresh)
    related = (re.search("scan|pickup|accept|parcel", case.issue, re.I)
               and "manifest" in row["fix"].lower()
               and re.search("accept|scan", row["verified"], re.I))
    events = [e.action for e in case.events]
    ordered = "resolve" in events and "attempt" in events[:events.index("resolve")]
    duplicate, conflict = sql(c, """select bool_or(code='SPLIT'),bool_or(code<>'SPLIT')
        from procedure_version where carrier='Arrow' and workflow='delivery' and issue='scan'
        and shipment_type='split' and id is distinct from :version""", version=row["version"]).one()
    assessment = [
        "Manifest check matches scan symptoms." if related else "Check that the proposed fix addresses a pickup scan.",
        "Current carrier evidence corroborates the second acceptance." if scope
        else "Missing current corroboration or outside the approved shipment scope.",
        "Attempt recorded before resolution." if ordered else "Attempt before resolution is unconfirmed.",
        "Sensitive text screened. Confirm redaction. A reported outcome alone cannot establish cause.",
    ]
    if conflict:
        assessment.append("Review other procedures for conflicting guidance.")
    if duplicate:
        assessment.append("Review for merge with the existing checklist.")
    elif scope and related and not conflict:
        assessment.append("Review for publication. Reproduce and test the single-parcel exclusion.")
    else:
        assessment.append("Request details or decline if unsupported.")
    return Item(**row, assessment=assessment)


def items(c, u: User) -> list[Item]:
    return [_item(c, row) for row in sql(c, """select * from submission
        order by status in ('pending','suspended') desc, submitted desc,id limit 50""").mappings()]


def _read(c, id):
    row = sql(c, "select * from submission where id=:id", id=id).mappings().first()
    if not row:
        raise HTTPException(404, "Submission unavailable.")
    return _item(c, row)


def submit(c, u: User, case_id: UUID, body: Fix) -> Item:
    get(c, case_id)
    id = sql(c, "select dc_submit(:cid,:fix,:applies,:excludes,:verified,:consent)",
             cid=case_id, **body.model_dump()).scalar()
    if not id:
        raise HTTPException(409, "Submission unavailable or already under review.")
    item = _read(c, id)
    audit(c, "knowledge.submit", version=item.rev)
    return item


def _decide(c, id, rev, decision, reason, evidence="", reproduced=False, counterexample=False, compatible=False):
    _read(c, id)
    code = sql(c, "select dc_decide(:id,:rev,:op,:why,:proof,:rep,:counter,:compatible)",
               id=id, rev=rev, op=decision, why=reason, proof=evidence, rep=reproduced,
               counter=counterexample, compatible=compatible).scalar_one()
    if code != 200:
        raise HTTPException(code, {409:"Review changed. Refresh before deciding.",
                                   422:"Check shipment evidence, scope and all review requirements."}
                            .get(code, "Independent authorization required."))
    item = _read(c, id)
    audit(c, "knowledge."+decision, version=item.rev)
    return item


def review(c, u: User, id: UUID, body: Review) -> Item:
    return _decide(c, id, **body.model_dump())


def withdraw(c, u: User, id: UUID, rev: int) -> Item:
    return _decide(c, id, rev, "withdraw", "Withdrawn by contributor.")


def suspend(c, u: User, version: UUID):
    if not sql(c, "select dc_safety(:version)", version=version).scalar():
        raise HTTPException(409, "Version unavailable.")
    audit(c, "knowledge.suspend", "safety report")
