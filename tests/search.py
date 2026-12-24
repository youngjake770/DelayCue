"""Retrieval-only smoke fixture. The ranking assertions never call generation.

Only fixture setup can create the six synthetic comparison documents. The
target follows the actual submission, independent review and publication
workflow. Every search, eligibility check and indexing task runs under the
non-owner runtime roles.
"""
from uuid import UUID

import pytest

from conftest import reset_database
from delaycue.db import sql
from delaycue.retrieval import current, lexical, rank, safe_query
from delaycue.retrieval.index import index
from delaycue.workers.queue import dispatch, enqueue
from support import admin, browser, scope
from test_C05 import PARAPHRASE, QUESTION, publish, report_case, review_item

# Scoped, synthetic reference checklists for neighboring symptoms. None uses a
# code as an alias. All share the same hard eligibility criteria as the target.
DISTRACTORS = (
    ("PRINT", "Inspect label print quality", "Scanner rejects a faded barcode",
     "Readability smudging", "Compare label contrast against the print standard.",
     "The printed bars have separate edges."),
    ("CLOCK", "Verify scanner timestamps", "An event appears before packing",
     "Device offset timezone", "Compare the device clock with warehouse time.",
     "The timestamps use the same time zone."),
    ("DUPLICATE", "Identify duplicate acceptance events", "Repeated carrier scan",
     "Duplicate event replay", "Compare event timestamps and the event sequence.",
     "Repeated entries have the same event sequence."),
    ("DEVICE", "Check terminal connectivity", "Scan queue synchronization delayed",
     "Offline handheld terminal", "Read the synchronization indicator on the scanner.",
     "The terminal reports an active connection."),
    ("WEIGHT", "Review weight discrepancy", "Recorded parcel mass exceeds tolerance",
     "Scale calibration", "Compare the scale reading with the packing record.",
     "The recorded measurements agree within tolerance."),
)
# A deliberately close match owned by the other tenant. Confirm it is searchable
# on that tenant's own eligible case instead of just checking that A lacks it.
FOREIGN = (
    "OTHER", "Driver took both boxes", PARAPHRASE,
    "Courier collected both cartons status looks untouched",
    "Read the local dispatch record.", "The dispatch log lists both boxes.",
)
NO_OVERLAP = "The courier collected both cartons, but status looks untouched"
MODES = ("lexical", "vector", "hybrid")


def _references(tenant, rows):
    with admin.begin() as c:
        versions = [
            sql(c, """
                insert into procedure_version(
                  tenant,edition,code,title,symptom,aliases,step,expected,stop,
                  workflow,carrier,issue,shipment_type,active,effective,expires)
                select tenant,1,:code,:title,:symptom,:aliases,:step,:expected,
                  'If uncertain, stop and consult the warehouse lead.',
                  'delivery','Arrow','scan','split',true,clock,clock+interval '30 days'
                from company where tenant=:tenant returning id
                """, tenant=tenant, code=code, title=title, symptom=symptom,
                aliases=aliases, step=step, expected=expected).scalar_one()
            for code, title, symptom, aliases, step, expected in rows
        ]
    with scope(tenant + "-eng") as (c, _):
        for version in versions:
            enqueue(c, "index", version)


def corpus():
    """Reset to the published fixture and build its tenant-scoped vectors."""
    reset_database()
    result = publish()
    _references("a", DISTRACTORS)
    _references("b", [FOREIGN])
    while dispatch({"index": index}):
        pass
    with admin.begin() as c:
        # dispatch handles errors internally. Check durable completion explicitly.
        assert sql(c, """select count(*) from dc_job
                         where kind='index' and state='done'""").scalar_one() == 7
    return result


@pytest.mark.suite("scoped-retrieval")
def test_semantic_smoke_and_scope_across_users_and_companies():
    _, ben, eng, _, second, item = corpus()
    identity = UUID(second["id"])
    target = UUID(item["version"])
    foreign_case = UUID(report_case(browser("b-ben"), second["number"])["id"])
    with scope("b-ben") as (c, _):
        other = sql(c, "select id from procedure_version where code='OTHER'").scalar_one()
        for mode in MODES:
            assert rank(c, foreign_case, PARAPHRASE, mode) == [other]
            assert not rank(c, identity, PARAPHRASE, mode)
    with scope("a-ben") as (c, _):
        ids = set(sql(c, "select id from procedure_version").scalars())
        assert len(ids) == 6 and target in ids and other not in ids
        assert all(current(c, identity, vid) for vid in ids)
        assert safe_query(NO_OVERLAP)
        assert not lexical(c, identity, NO_OVERLAP)
        assert not rank(c, identity, NO_OVERLAP, "lexical")
        assert target in rank(c, identity, QUESTION, "lexical")
        for question in (PARAPHRASE, NO_OVERLAP):
            for mode in ("vector", "hybrid"):
                results = rank(c, identity, question, mode)
                assert target in results
                assert len(set(results)) == len(results) <= 3
                assert set(results) <= ids
                assert results == rank(c, identity, question, mode)
    # A colleague who authored the guidance cannot inspect the second case.
    for who in ("a-amy", "a-audit", "a-eng"):
        with scope(who) as (c, _):
            for mode in MODES:
                assert not rank(c, identity, QUESTION, mode)
    for number in ("5303", "5304"):  # single parcel, wrong carrier
        mismatch = UUID(report_case(ben, number)["id"])
        with scope("a-ben") as (c, _):
            for mode in MODES:
                assert not rank(c, mismatch, QUESTION, mode)

    # Keep the same employee connection open. No purge worker has run yet.
    with scope("a-ben") as (c, _):
        assert target in rank(c, identity, PARAPHRASE, "vector")
        assert review_item(eng, item, "revoke")["status"] == "revoked"
        assert current(c, identity, target) is None
        for mode in MODES:
            assert target not in rank(c, identity, QUESTION, mode)
            assert target not in rank(c, identity, PARAPHRASE, mode)


@pytest.mark.suite("scoped-retrieval")
def test_pending_is_private_and_approved_text_precedes_indexing():
    from test_C05 import _private_submission

    reset_database()
    _, _, eng, _, second, draft = _private_submission()
    case_id = UUID(second["id"])
    with scope("a-ben") as (c, _):
        for mode in MODES:
            assert not rank(c, case_id, QUESTION, mode)
    approved = review_item(eng, draft)
    target = UUID(approved["version"])
    with scope("a-ben") as (c, _):
        assert rank(c, case_id, QUESTION, "lexical") == [target]
        assert rank(c, case_id, QUESTION, "hybrid") == [target]
        assert not rank(c, case_id, NO_OVERLAP, "vector")
    while dispatch({"index": index}):
        pass
    lead = browser("a-lead")
    with scope("a-ben") as (c, _):
        assert rank(c, case_id, NO_OVERLAP, "vector") == [target]
        assert lead.post("/api/clock", json={"action": "stale"}).is_success
        for mode in MODES:
            assert not rank(c, case_id, QUESTION, mode)
        assert lead.post("/api/clock", json={"action": "restore"}).is_success
        assert rank(c, case_id, NO_OVERLAP, "vector") == [target]
