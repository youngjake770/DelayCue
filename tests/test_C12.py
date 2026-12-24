"""Current checkout, one regression, no skip path. This is local evidence only."""
import os
from pathlib import Path
import socket
from uuid import uuid4

import pytest
from delaycue import require_synthetic
from delaycue_steps import read_plan, suites_for, source_id
from journey import journey
from promotion import *
from listener import *
from replacement import test_replace_encoder_pipeline_and_roll_back


@pytest.mark.suite("integrated-demo")
def test_two_companies_and_real_local_answer(monkeypatch):
    monkeypatch.setenv("DELAYCUE_RAG", "1")
    journey(generated=True)


@pytest.mark.suite("full-regression")
def test_exact_candidate_coverage(request):
    from evidence import coverage
    actual = {item.nodeid: item.get_closest_marker('suite').args[0]
              for item in request.session.items}
    assert len(actual) == len(request.session.items)
    suites = suites_for("C12", read_plan())
    assert len(suites) == 37
    coverage(actual, suites)
    swapped = dict(actual)
    swapped["tests/substitute.py::test_equal_total"] = swapped.pop(next(iter(swapped)))
    with pytest.raises(ValueError):
        coverage(swapped, suites)
    assert os.getenv("DELAYCUE_SOURCE_ID") in (None, "", source_id())


@pytest.mark.suite("promotion-denial")
def test_even_complete_metadata_cannot_enable_first_read(monkeypatch):
    from delaycue.identity.assurance import eligibility
    events = []
    monkeypatch.setattr(socket, "create_connection", lambda *args: events.append("network"))
    monkeypatch.setattr(socket.socket, "connect", lambda *args: events.append("network"))
    expected = dict(organization="synthetic-a", store="a", installation="s1",
                    permissions=["read_fixtures"], resources=["fixture"], purpose="support",
                    data_classes=["synthetic"], authority="owner", candidate="checked",
                    identity=True, mfa=True, recovery=True, tenancy=True, provider=True,
                    privacy=True, revocation=True, reviewer="different-engineer",
                    approval="sample", scope="demo", starts=10, expires=20,
                    revoked=False, policy="core-1", connected=True)
    assert eligibility(expected, expected, 11)
    attempts = [expected, None, dict(expected, expires=10), dict(expected, revoked=True),
                dict(expected, reviewer=""), dict(expected, connected=False),
                dict(expected, purpose="training"), dict(expected, candidate="changed")]
    for field in expected:
        attempts.append({k:v for k,v in expected.items() if k!=field})
    for proposal in attempts:
        if proposal is not expected:
            assert not eligibility(proposal, expected, 11)
        for stage in ("credential", "connect", "reconnect", "read", "dequeue", "commit",
                      "shadow", "import", "training", "production"):
            with pytest.raises(PermissionError):
                require_synthetic(stage, proposal)
    for t in (9, 20, 21):
        assert not eligibility(expected, expected, t)
    assert events == []


@pytest.mark.suite("full-regression")
def test_bandit_policy_and_exception_audit():
    from static_check import run, validate_audit
    from copy import deepcopy

    normal, audit = run(Path("build/reports"))
    assert normal["results"] == [] and len(audit["results"]) == 3
    for mutate in (
        lambda a: a["errors"].append({"reason":"parse"}),
        lambda a: a["results"].pop(),
        lambda a: a["results"].append(a["results"][0]),
        lambda a: a["results"][0].update(test_id="B608"),
        lambda a: a["results"][0].update(line_number=1),
        lambda a: a["metrics"].pop("src/delaycue/db.py"),
        lambda a: a["metrics"]["_totals"].update(skipped_tests=1),
    ):
        changed = deepcopy(audit)
        mutate(changed)
        with pytest.raises(ValueError):
            validate_audit(normal, changed)


@pytest.mark.suite("portfolio-handoff")
def test_guides_and_current_evidence():
    from evidence import inspect_reports
    readme = Path("README.md").read_text()
    for required in ("AI-Powered Business Risk Intelligence",
                     "See what could go wrong. Understand why. Act early.",
                     "docker compose up --build", "127.0.0.1:8761",
                     "make verify-core", "make demo-rag", "assets/brand/delaycue-logo.png"):
        assert required in readme
    for name in ("handoff","demo","operator-exercise","architecture","retention","security",
                 "models","recovery","ci","gallery","decisions","acceptance","results"):
        assert Path(f"docs/{name}.md").stat().st_size > 400
    reports = inspect_reports()
    assert "generated-citation.png" in reports
    with pytest.raises(ValueError):
        inspect_reports(required=["absent-"+str(uuid4())+".json"])


@pytest.mark.suite("full-regression")
def test_native_bind_and_fixture_validation(monkeypatch, tmp_path):
    from delaycue import domain
    from delaycue.__main__ import listen_host
    assert listen_host()=="127.0.0.1"
    monkeypatch.setenv("DELAYCUE_CONTAINER","1")
    with pytest.raises(PermissionError):
        listen_host()
    bad = tmp_path/"fixtures"
    bad.mkdir()
    (bad/"sites.json").write_text('[{"tenant":"b","site":"Newark","hour":16}]')
    monkeypatch.setattr(domain,"ROOT",tmp_path)
    with pytest.raises(ValueError, match="fixture"):
        domain.seed(None)
