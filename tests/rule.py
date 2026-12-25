from datetime import UTC, date, datetime, timedelta

import pytest
from pydantic import ValidationError

from delaycue.domain.rule import Policy, evaluate

NEWARK = Policy(cutoff_local="16:00", scope="Newark")
ALLENTOWN = Policy(cutoff_local="18:00", scope="Allentown")
NOW = datetime(2026, 6, 16, 19, 35, tzinfo=UTC)
DUE = datetime(2026, 6, 16, 20, tzinfo=UTC)


def decide(policy=NEWARK, **overrides):
    data = dict(policy=policy, at=NOW, pickup=policy.pickup_on(NOW.date()), sync=NOW,
                state="open", picking="unpicked", handoff=None, missed=False,
                durations=[12, 40, 50, 120] * 8)
    return evaluate(**(data | overrides))


@pytest.mark.suite("pickup-math")
def test_scope_and_preview():
    a, b = decide(), decide(ALLENTOWN)
    assert (a.sample, a.prep, a.remaining, a.slack, a.status) == (32, 45, 25, -20, "at_risk")
    assert a.latest == DUE - timedelta(minutes=45)
    assert a.scenario == 10 and a.slack == -20
    assert (b.remaining, b.slack, b.status) == (145, 100, "normal")
    assert decide(pickup=DUE + timedelta(hours=2)).status == "unknown"
    assert decide(state="canceled", sync=None).status == "not_applicable"


@pytest.mark.suite("pickup-math")
def test_thresholds_and_confirmation():
    assert decide(durations=[25] * 30).status == "normal"
    half_minute_late = decide(durations=[25, 26] * 15)
    assert (half_minute_late.prep, half_minute_late.slack, half_minute_late.status) == (25.5, -0.5, "at_risk")
    assert half_minute_late.latest == NOW - timedelta(seconds=30)
    assert decide(at=DUE, sync=DUE).status == "at_risk"
    assert decide(at=DUE, sync=DUE, handoff=DUE).status == "normal"
    later = DUE + timedelta(minutes=2)
    unverified = decide(at=later, sync=later)
    assert unverified.remaining == -2 and unverified.status == "unknown"
    assert decide(at=later, sync=later, missed=True).status == "breached"
    assert decide(at=later, sync=later, handoff=DUE, missed=True).status == "unknown"
    assert decide(handoff=DUE).status == "unknown"


@pytest.mark.suite("pickup-math")
def test_approved_fallback():
    result = decide(durations=[80] * 29)
    assert result.prep == 45 and "fallback" in result.assumption
    assert decide(durations=[80] * 30).prep == 80
    unapproved = Policy(scope="Newark", cutoff_local="16:00", fallback_prep_minutes=None)
    assert decide(unapproved, durations=[]).status == "unknown"
    for missing in ("sync", "state", "picking"):
        assert decide(durations=[], **{missing: None}).status == "unknown"
    with pytest.raises(ValueError):
        decide(durations=[-1])


@pytest.mark.suite("stale-feed")
@pytest.mark.parametrize("policy", [NEWARK, ALLENTOWN])
def test_freshness_is_inclusive(policy):
    limit = NOW - timedelta(minutes=10)
    assert decide(policy, sync=limit).status == decide(policy).status
    for stale in [limit - timedelta(microseconds=1), NOW - timedelta(minutes=55),
                  NOW + timedelta(seconds=1), None]:
        result = decide(policy, sync=stale)
        assert result.status == "unknown"
        assert result.prep is None and result.slack is None and result.scenario is None


@pytest.mark.suite("time-integrity")
def test_site_calendar_and_revision():
    for month, day, utc_hour in [(3, 6, 21), (3, 9, 20), (10, 30, 20), (11, 2, 21)]:
        due = NEWARK.pickup_on(date(2026, month, day))
        assert due == datetime(2026, month, day, utc_hour, tzinfo=UTC)
        check = due - timedelta(minutes=25)
        assert decide(at=check, sync=check, pickup=due).slack == -20
    for closed in [date(2026, 6, 20), date(2026, 7, 3), date(2026, 12, 25)]:
        due = NEWARK.pickup_on(closed)
        assert decide(at=due, sync=due, pickup=due).status == "unknown"
    with pytest.raises(ValidationError):
        NEWARK.cutoff_local = "18:00"
    with pytest.raises(ValidationError):
        Policy(scope="Newark", cutoff_local="16:99")
    with pytest.raises(ValueError):
        decide(sync=NOW.replace(tzinfo=None))
    assert Policy.model_validate_json(NEWARK.model_dump_json()).revision == NEWARK.revision
    assert NEWARK.revision != ALLENTOWN.revision
