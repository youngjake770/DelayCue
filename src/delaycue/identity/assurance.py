"""Pure synthetic review exercise. Never grants access or handles credentials."""

_REQUIRED = frozenset("""
    organization store installation permissions resources purpose data_classes
    authority candidate identity mfa recovery tenancy provider privacy revocation
    reviewer approval scope starts expires revoked policy connected
""".split())
_CHECKS = frozenset("identity mfa recovery tenancy provider privacy revocation connected".split())
_LISTS = frozenset(("resources", "permissions", "data_classes"))
_TIMES = frozenset(("starts", "expires"))


def eligibility(proposal, reference, now) -> bool:
    """Compare a snapshot with the independent review fixture at one instant.

    All review evidence must be present and match exactly. The runtime always
    applies require_synthetic independently and has no connected adapter.
    """
    if type(now) is not int or type(proposal) is not dict or type(reference) is not dict:
        return False
    if proposal != reference or set(proposal) != _REQUIRED:
        return False
    if any(proposal[key] is not True for key in _CHECKS) or proposal["revoked"] is not False:
        return False
    if any(type(proposal[key]) is not int for key in _TIMES):
        return False
    if not (proposal["starts"] <= now < proposal["expires"]):
        return False
    for key in _LISTS:
        values = proposal[key]
        if type(values) is not list or not values or any(type(v) is not str or not v.strip() for v in values):
            return False
        if len(set(values)) != len(values):
            return False
    for key in _REQUIRED - _CHECKS - _TIMES - _LISTS - {"revoked"}:
        if type(proposal[key]) is not str or not proposal[key].strip():
            return False
    return (proposal["reviewer"] != proposal["authority"] and
            proposal["purpose"] == "support" and proposal["data_classes"] == ["synthetic"])
