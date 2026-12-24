"""Synthetic provenance only. No CI key or release permission exists in the test environment."""
from copy import deepcopy
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from ci import verify as verifier


def _static(paths):
    exceptions = {"src/delaycue/domain/__init__.py":1, "src/delaycue/recovery.py":2}
    counts = {f"{criterion}.{rank}":0 for criterion in ("SEVERITY","CONFIDENCE")
              for rank in ("HIGH","MEDIUM","LOW","UNDEFINED")}
    metrics = {name:dict(counts,loc=loc,nosec=0,skipped_tests=exceptions.get(name,0))
               for name,loc in paths.items()}
    metrics["_totals"] = dict(counts,loc=sum(paths.values()),nosec=0,skipped_tests=3)
    return dict(errors=[], results=[], metrics=metrics, generated_at="2026-01-01T00:00:00Z")


def _control():
    inventory = {"tests/a.py::test_one": "alpha", "tests/b.py::test_two": "beta"}
    candidate = {k: verifier.digest(k.encode()) for k in verifier.SUBJECTS}
    candidate.update(commit="a"*40, generation=1, inventory=verifier.digest(verifier.pack(inventory)))
    report = dict(milestone="C12", revision=candidate["source"], run_id="b"*32,
                  suites={name: dict(passed=1,failed=0,skipped=0) for name in inventory.values()},
                  tests={node: dict(suite=suite,status="passed") for node,suite in inventory.items()})
    scans = {name: b'{"fixture":"synthetic"}' for name in verifier.SCANS}
    paths = {"src/delaycue/domain/__init__.py":21, "src/delaycue/recovery.py":28,
             "src/delaycue/db.py":9}
    candidate["static_coverage"] = verifier.digest(verifier.pack(paths))
    scans["static"] = verifier.pack(_static(paths))
    return candidate, inventory, report, scans


def _verify(change=None, signature_error=False, change_scans=None):
    candidate, inventory, report, scans = _control()
    key = Ed25519PrivateKey.generate()
    root = key.public_key().public_bytes_raw()
    evidence = deepcopy(candidate)
    if change:
        change(report, evidence)
    if change_scans:
        change_scans(scans)
    raw = verifier.pack(report)
    statement = verifier.statement(evidence, raw, scans, run="23-1", observed=100)
    data = verifier.pack(statement)
    signature = key.sign(data)
    if signature_error:
        data += b" "
    return verifier.verify(candidate, inventory, raw, scans, data, signature, root, run="23-1", now=105)


@pytest.mark.suite("promotion-denial")
def test_signed_static_findings_errors_and_partial_coverage():
    # All mutations are signed with the fixture key, including matching report digests.
    with pytest.raises(verifier.Refused):
        _verify(change_scans=lambda scans: scans.pop("static"))
    for replacement in (b"", b"{}", b"null", b'{"results":[],"results":[]}'):
        with pytest.raises(verifier.Refused):
            _verify(change_scans=lambda scans: scans.update(static=replacement))
    partial = {"src/delaycue/domain/__init__.py":21, "src/delaycue/recovery.py":28}
    for mutate in (lambda s:s.update(results=[{"test_id":"B311","issue_severity":"LOW"}]),
                   lambda s:s.update(errors=[{"reason":"parse error"}]),
                   lambda s:s.pop("results"), lambda s:s.pop("errors"),
                   lambda s:s.update(metrics={}), lambda s:s.update(_static({})),
                   lambda s:s.update(_static(partial)),
                   lambda s:s.update(_static(partial | {"src/delaycue/other.py":9})),
                   lambda s:s.update(_static(partial | {"src/delaycue/db.py":8})),
                   lambda s:s["metrics"]["_totals"].update(nosec=1),
                   lambda s:s["metrics"]["src/delaycue/db.py"].update(loc=True),
                   lambda s:s["metrics"]["src/delaycue/recovery.py"].update(skipped_tests=3),
                   lambda s:s["metrics"]["src/delaycue/db.py"].update({"SEVERITY.LOW":1})):
        def replace(scans):
            raw = verifier.decode(scans["static"])
            mutate(raw)
            scans["static"] = verifier.pack(raw)
        with pytest.raises(verifier.Refused):
            _verify(change_scans=replace)


@pytest.mark.suite("promotion-denial")
def test_signed_rehearsal_and_candidate_drift():
    assert _verify() == "evidence consistent"
    reasons = {}
    for name in (*verifier.SUBJECTS, "commit", "generation"):
        def tamper(report, evidence):
            evidence[name] = 2 if name == "generation" else "0" * len(evidence[name])
        with pytest.raises(verifier.Refused) as rejection:
            _verify(tamper)
        reasons[name] = str(rejection.value)
        assert reasons[name] == "candidate differs"
    with pytest.raises(verifier.Refused, match="signature"):
        _verify(signature_error=True)
    Path("build/reports/promotion-denial.json").write_bytes(verifier.pack(
        {"scope":"Synthetic metadata only", "promotion":False, "refusals":reasons}))


@pytest.mark.suite("promotion-denial")
def test_mandatory_inventory_exact_even_with_same_total():
    def mask(report, evidence):
        report["suites"]["other"] = report["suites"].pop("alpha")
        report["tests"]["tests/a.py::test_one"]["suite"] = "other"
    def rename(report, evidence):
        report["tests"]["invented"] = report["tests"].pop("tests/a.py::test_one")
    for mutation in (mask, rename, lambda r,e:r["tests"].clear(), lambda r,e:r["suites"].clear(),
                     lambda r,e:r["suites"]["alpha"].update(passed=0),
                     lambda r,e:r["suites"]["alpha"].update(passed=True),
                     lambda r,e:r["tests"]["tests/a.py::test_one"].update(status="failed"),
                     lambda r,e:r["tests"]["tests/a.py::test_one"].update(status="skipped"),
                     lambda r,e:r.update(revision="0"*64)):
        with pytest.raises(verifier.Refused):
            _verify(mutation)
    with pytest.raises(verifier.Refused):
        verifier.decode(b'{"tests":{"same":1,"same":2}}')


@pytest.mark.suite("promotion-denial")
def test_stale_replayed_or_untrusted_evidence():
    candidate, inventory, report, scans = _control()
    raw = verifier.pack(report)
    key = Ed25519PrivateKey.generate()
    data = verifier.pack(verifier.statement(candidate, raw, scans, run="23-1", observed=100))
    settings = dict(candidate=candidate,inventory=inventory,report=raw,scans=scans,
                    data=data,signature=key.sign(data),root=key.public_key().public_bytes_raw(),run="23-1",now=102)
    for override in (dict(now=99),dict(now=86501),dict(run="23-2"),dict(report=raw+b" "),
                     dict(root=b""),dict(signature=b""),dict(scans={}),dict(inventory={}),
                     dict(scans=scans | {"image":b"changed"}),dict(data=b""),
                     dict(root=Ed25519PrivateKey.generate().public_key().public_bytes_raw())):
        with pytest.raises(verifier.Refused):
            verifier.verify(**(settings | override))
