"""Independent evidence consistency check. No release or deployment capability."""
from collections import Counter
from hashlib import sha256
import json
import re

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

SUBJECTS = ("source", "image", "database_image", "encoder", "generator", "encoder_tokenizer",
            "generator_tokenizer", "python_lock", "ai_lock", "web_lock", "migrations", "configuration",
            "plan", "inventory", "index", "static_lock", "static_coverage")
STATIC_SKIPS = {"src/delaycue/domain/__init__.py":1, "src/delaycue/recovery.py":2}
SCANS = ("image", "database", "dependencies", "static", "secrets", "sbom", "database_sbom")
MAX_AGE = 86400


class Refused(ValueError):
    """Sanitized refusal suitable for a public build log."""


def pack(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(data):
    return sha256(data).hexdigest()


def decode(data):
    def invalid_number(_):
        raise Refused("nonfinite number")

    def unique(fields):
        result = {}
        for k,v in fields:
            if k in result:
                raise Refused("duplicate field")
            result[k] = v
        return result
    try:
        return json.loads(data, object_pairs_hook=unique, parse_constant=invalid_number)
    except (ValueError, TypeError, RecursionError):
        raise Refused("invalid evidence encoding") from None


def _require(valid, reason):
    if not valid:
        raise Refused(reason)


def statement(candidate, report, scans, *, run, observed):
    return dict(schema="delaycue-independent-v1", run=run, observed=observed, candidate=candidate,
                report="sha256:"+digest(report),
                scans={name:"sha256:"+digest(data) for name,data in scans.items()})


def check_static(raw, coverage):
    """Check Bandit 1.8.3 output against the independent source census before signing and on receipt."""
    result = decode(raw)
    _require(type(result) is dict and result.get("errors") == [] and result.get("results") == [],
             "static findings or scanner errors")
    metrics = result.get("metrics")
    _require(type(metrics) is dict and "_totals" in metrics and STATIC_SKIPS.keys() <= metrics.keys(),
             "missing static coverage")
    zero = {f"{kind}.{level}":0 for kind in ("SEVERITY","CONFIDENCE")
            for level in ("HIGH","MEDIUM","LOW","UNDEFINED")}
    paths = {}
    for name, row in metrics.items():
        if name == "_totals":
            continue
        _require(type(row) is dict and type(row.get("loc")) is int and row["loc"] > 0,
                 "invalid static file coverage")
        paths[name] = row["loc"]
        expected = dict(zero, loc=row["loc"], nosec=0, skipped_tests=STATIC_SKIPS.get(name,0))
        _require(pack(row) == pack(expected), "unexpected static file metrics")
    total = dict(zero, loc=sum(paths.values()), nosec=0, skipped_tests=sum(STATIC_SKIPS.values()))
    _require(pack(metrics["_totals"]) == pack(total) and digest(pack(paths)) == coverage,
             "static coverage differs from source")


def verify(candidate, inventory, report, scans, data, signature, root, *, run, now):
    """Run from trusted code. Supply independently measured inputs and protected policy."""
    try:
        Ed25519PublicKey.from_public_bytes(root).verify(signature, data)
    except (ValueError,TypeError,InvalidSignature):
        raise Refused("missing or invalid signature") from None
    claim = decode(data)
    _require(type(claim) is dict and type(claim.get("observed")) is int, "missing observation")
    observed = claim["observed"]
    _require(type(now) is int and 0 <= now-observed <= MAX_AGE, "expired or future observation")
    _require(type(run) is str and bool(run) and claim.get("run") == run, "stale invocation")
    _require(type(candidate) is dict and set(candidate) == {*SUBJECTS,"commit","generation"}
             and all(type(candidate[k]) is str and re.fullmatch("[a-f0-9]{64}",candidate[k]) for k in SUBJECTS)
             and type(candidate["commit"]) is str and re.fullmatch("[a-f0-9]{40}",candidate["commit"])
             and type(candidate["generation"]) is int and candidate["generation"] >= 1, "incomplete candidate")
    _require(pack(candidate) == pack(claim.get("candidate")), "candidate differs")
    _require(type(scans) is dict and set(scans)==set(SCANS)
             and all(type(s) is bytes and s for s in scans.values()), "mandatory analysis absent")
    _require(type(report) is bytes and len(report) in range(1, 2_000_001), "empty or excessive report")
    expected = statement(candidate, report, scans, run=run, observed=observed)
    _require(pack(expected)==pack(claim), "artifact digest mismatch")
    check_static(scans["static"], candidate["static_coverage"])
    _require(type(inventory) is dict and inventory and digest(pack(inventory))==candidate["inventory"]
             and all(type(k) is str and k.strip() and type(v) is str and v.strip()
                     for k,v in inventory.items()), "invalid protected inventory")
    results = decode(report)
    _require(type(results) is dict and type(results.get("run_id")) is str
             and re.fullmatch("[a-f0-9]{32}", results["run_id"]), "missing gate invocation")
    expected_tests = {k:{"suite":v,"status":"passed"} for k,v in inventory.items()}
    counts = {s:dict(passed=n,failed=0,skipped=0) for s,n in Counter(inventory.values()).items()}
    _require(pack(results) == pack(dict(milestone="C12", revision=candidate["source"],
             run_id=results["run_id"], suites=counts, tests=expected_tests)), "mandatory results differ")
    return "evidence consistent"
