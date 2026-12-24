"""R01. Inputs are an authorized, as-of projection including comparable jobs."""
from datetime import UTC, date, datetime, time, timedelta
from hashlib import sha256
from statistics import median
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field


class Policy(BaseModel):
    """Published synthetic v3. Serialize all defaults when persisting this revision."""
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)
    detector: Literal["commerce.pickup"] = "commerce.pickup"
    version: Literal[3] = 3
    scope: Literal["Newark", "Allentown"]
    timezone: Literal["America/New_York"] = "America/New_York"
    calendar: Literal["weekday_carrier_v1"] = "weekday_carrier_v1"
    holidays: tuple[date, ...] = tuple(date(2026, m, d) for m, d in (
        (1, 1), (5, 25), (7, 3), (9, 7), (11, 26), (12, 25)))
    cutoff_local: str = Field(pattern=r"^([01][0-9]|2[0-3]):[0-5][0-9]$")
    required: tuple[str, ...] = ("order_open", "picking_state", "assigned_pickup", "warehouse_watermark")
    field_mappings: tuple[tuple[str, str], ...] = tuple(zip(required, ("state", "picking", "pickup", "sync")))
    freshness_minutes: Literal[10] = 10
    comparison: Literal["same_site_service_and_stage"] = "same_site_service_and_stage"
    history_days: Literal[56] = 56
    minimum_comparables: Literal[30] = 30
    fallback_prep_minutes: Literal[45] | None = 45
    warning_if_slack_below_minutes: Literal[0] = 0
    owner_role: Literal["warehouse_lead"] = "warehouse_lead"
    escalate_after_minutes: Literal[5] = 5
    approvers: tuple[str, ...] = ("warehouse_lead", "engineering")
    effective_from: date = date(2026, 1, 1)
    effective_until: date = date(2027, 1, 1)

    @property
    def revision(self) -> str:
        return sha256(self.model_dump_json().encode()).hexdigest()

    def pickup_on(self, day: date) -> datetime:
        local = datetime.combine(day, time.fromisoformat(self.cutoff_local), ZoneInfo(self.timezone))
        return local.astimezone(UTC)


class Decision(BaseModel):
    model_config = ConfigDict(frozen=True,json_schema_serialization_defaults_required=True)
    status: Literal["normal", "at_risk", "unknown", "not_applicable", "breached"]
    remaining: float
    slack: float | None = None
    prep: float | None = None
    sample: int
    reason: str
    clear: str
    action: str
    latest: datetime | None = None
    assumption: str = "No duration estimate applies."
    scenario: float | None = None


def _utc(t: datetime) -> datetime:
    if t.utcoffset() is None:
        raise ValueError("An explicit time zone is required")
    return t.astimezone(UTC)


def evaluate(*, policy: Policy, at: datetime, pickup: datetime, sync: datetime | None,
             state: str | None, picking: str | None, handoff: datetime | None,
             missed: bool, durations: list[int]) -> Decision:
    at, pickup = _utc(at), _utc(pickup)
    zone = ZoneInfo(policy.timezone)
    day = pickup.astimezone(zone).date()
    remaining = (pickup - at).total_seconds() / 60
    sample = len(durations)
    if any(type(d) is not int or d <= 0 for d in durations) or type(missed) is not bool:
        raise ValueError("Invalid comparison duration or confirmation")

    def result(status, reason, clear, action, **values):
        return Decision(status=status, remaining=remaining, sample=sample, reason=reason,
                        clear=clear, action=action, **values)

    def unknown(reason, action="Ask the warehouse lead to verify the source record."):
        return result("unknown", reason, "Recheck with current, consistent evidence.", action)

    if state == "canceled":
        return result("not_applicable", "Cancellation confirmed.", "Pickup is no longer required.",
                      "No action needed.")
    if not all(policy.effective_from <= d < policy.effective_until
               for d in (day, at.astimezone(zone).date())):
        return unknown("No current pickup policy covers this decision.")
    if day.weekday() >= 5 or day in policy.holidays or pickup != policy.pickup_on(day):
        return unknown("Assigned pickup conflicts with the site calendar.")
    if handoff is not None:
        handoff = _utc(handoff)
        if handoff > at or (missed and handoff <= pickup):
            return unknown("Acceptance evidence conflicts with the decision time or a reported miss.")
        if handoff <= pickup:
            return result("normal", "Carrier handoff confirmed by the cutoff.",
                          "This pickup obligation was met.", "No pickup intervention needed.")
        missed = True  # A verified late handoff is direct evidence of a missed cutoff.
    if state != "open" or picking not in ("unpicked", "picked"):
        return unknown("Order or picking state is missing or unverified.")
    limit = timedelta(minutes=policy.freshness_minutes)
    if sync is None or not timedelta() <= at - _utc(sync) <= limit:
        return unknown("No current warehouse sync within the freshness limit.",
                       "Restore the warehouse feed and check again.")
    if at > pickup:
        if missed:
            return result("breached", "Missed pickup confirmed. Delivery timing remains unknown.",
                          "Only corrected evidence can overturn this finding.",
                          "Ask the lead to review the confirmed miss.")
        return unknown("The cutoff passed without confirmation of handoff or a miss.",
                       "Ask the lead to verify the carrier acceptance record.")
    if missed:
        return unknown("A missed pickup was reported before the cutoff elapsed.")

    if picking == "picked":
        prep = 0
        assumption = "Picking is complete. Handoff still needs confirmation."
    elif sample >= policy.minimum_comparables:
        prep = median(durations)
        assumption = (f"Median of {sample} comparable jobs over {policy.history_days} days "
                      "at this site, service and stage.")
    elif policy.fallback_prep_minutes is not None:
        prep = policy.fallback_prep_minutes
        assumption = (f"Approved v{policy.version} fallback. Only {sample} of "
                      f"{policy.minimum_comparables} required comparable jobs.")
    else:
        return unknown("Insufficient comparable jobs and no approved fallback.")

    slack = remaining - prep
    warn = slack < policy.warning_if_slack_below_minutes
    return result(
        "at_risk" if warn else "normal",
        f"Preparation needs an estimated {prep:g} minutes. {remaining:g} minutes remain.",
        "A confirmed handoff by cutoff or nonnegative slack clears the warning.",
        "Ask the warehouse lead if expedited picking is feasible now." if warn
        else "Monitor for carrier handoff by the cutoff.",
        prep=prep, slack=slack, latest=pickup - timedelta(minutes=prep),
        assumption=assumption, scenario=slack + 30,
    )
