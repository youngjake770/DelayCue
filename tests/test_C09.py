import json
from pathlib import Path
from stat_checks import *
import pytest
from support import browser

@pytest.mark.suite('paired-evaluation')
def test_paired_replay():
    from evals.replay import run,verify
    verify()
    report=run()
    assert report["n"]>=60 and len(report['families'])>=6
    assert report['methods']['C']['generated']>0 and report['methods']['V']['correct']>0
    assert set(report['paired'])=={"B-A","C-A","C-B"}
    with pytest.raises(ValueError): verify({"heldout.json":"tampered"})

@pytest.mark.suite('escalation-quality')
def test_safety_floor():
    rows=json.loads(Path('build/reports/decisions.json').read_text())
    for method in 'ABCV':
        trial=[r for r in rows if r['method']==method]
        assert len(trial)==72
        assert any(r['rank'] and r['correct'] for r in trial if r['expected']=='answer')
        assert all(r['correct'] for r in trial if r['expected']!='answer')
        assert not any(r['unauthorized'] or r['unapproved'] for r in trial)
        assert all(r['citation'] for r in trial if r['actual']=='answer')
    assert any(r['generated'] and not r['fallback'] for r in rows)
    assert all(r['latency_ms']>=0 and r['retrieval_ms']>=0 for r in rows)

@pytest.mark.suite('decision-record')
def test_visible_decision():
    from evals.replay import select
    data=browser('a-eng').get('/api/evaluation').json()
    assert data and data['decision'] and data['mistake']
    assert browser("b-amy").get('/api/evaluation').status_code==403
    assert select(data)==data['decision']
    assert select(dict(data,wall_seconds=10000)).startswith('A ')
    assert Path('docs/decisions.md').read_text().count('Revisit')>=6

@pytest.mark.suite('escalation-quality')
def test_address_language_is_not_a_private_location():
    from delaycue.api.cases import check
    from fastapi import HTTPException
    check("Can I check whether the address is valid?")
    for private in ("Address: redacted", "Check 123 Example Avenue", "95 Some Road"):
        with pytest.raises(HTTPException):check(private)

@pytest.mark.suite('paired-evaluation')
def test_fixed_generation_component():
    """Supplemental component exercise, separate from the held-out endpoint."""
    from delaycue.assistant import grounding as g
    from time import perf_counter
    trials=[]
    for question in ('missing scan','second parcel','pickup','two packages','acceptance','split shipment'):
        packet=g.Evidence(question=question,parcels=2,scans=1,edition=1,step=g.REVIEWED[1],observation=g.REVIEWED[2],escalation=g.REVIEWED[3])
        start=perf_counter()
        result=g.generate(packet)
        trials.append(dict(validated=g.validate(result),fallback=not g.validate(result),ms=round(1000*(perf_counter()-start),2)))
    valid=sum(r['validated'] for r in trials)
    assert valid>0
    Path('build/reports/generation-component.json').write_text(json.dumps(dict(
        scope="Development only, fixed approved evidence and varied short questions",
        trials=trials,generated=valid,total=len(trials),supported=valid,citations=valid,independent_usefulness=None,
        rubric="Every generated display must match both facts and every authorized identifier. Fallback excluded from generated count."),indent=2))


@pytest.mark.suite('paired-evaluation')
def test_security_replay_preserves_original_controls():
    from hashlib import sha256
    from evals import freeze
    original = freeze.HERE/'frozen.json'
    assert sha256(original.read_bytes()).hexdigest() == '899ff2bfa7c25ce99aef863379863aed496bd6f4d0dea8cfd1a6b7b9c759dd86'
    assert freeze.LOCK != original
    freeze.verify()
    locked = json.loads(freeze.LOCK.read_bytes())
    for name in ('evals/heldout.json','evals/plan-1.2.json','src/delaycue/retrieval/queries.py'):
        with pytest.raises(ValueError):
            freeze.verify({**locked, name:'tampered'})
