"""Only exact reviewed procedure text may be shown to an employee."""
from ..retrieval import Procedure

# Only these sanitized, independently reviewed words may be rendered as actions.
REVIEWED=(
    "Check each parcel's tracking reference",
    "Open the packing manifest and compare each parcel’s tracking reference with its own carrier record.",
    "Check for an acceptance scan on the second reference.",
    "If the scan is absent, stale or unclear, stop and hand off to the warehouse lead.",
)
def safe_source(p:Procedure)->bool:
    return p.code=="SPLIT" and (p.title,p.step,p.expected,p.stop)==REVIEWED
