"""A closed, synthetic-only runtime. No merchant transport or credential provider."""
import os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]

def require_synthetic(path: str, options=None):
    if (path != "fixture" or options is not None or os.getenv("DELAYCUE_PROFILE","synthetic")!="synthetic"
        or any(key in os.environ for key in ("DATABASE_URL","PGSERVICE","PGHOST","PGPASSWORD","SHOPIFY_TOKEN","MERCHANT_TOKEN","DELAYCUE_IMPORT","DELAYCUE_SYNC"))):
        raise PermissionError("Local fixtures only")
