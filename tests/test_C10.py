from access import *
from purge import *
from restore import *
from test_C05 import ask,review_item
from search import corpus
from support import browser,admin,sql
import pytest

@pytest.mark.suite("access-withdrawal")
def test_current_recommendation_with_offline_vectors(monkeypatch):
    monkeypatch.setenv("DELAYCUE_RAG","1")
    _,ben,eng,_,case,item=corpus()
    answered=ask(ben,case)
    assert answered['version']==item['version']
    body=dict(case_id=case['id'],version=item['version'])
    def check():return ben.post('/api/recheck',json=body).json()['valid']
    assert check()
    assert not browser('b-ben').post('/api/recheck',json=body).json()['valid']
    assert eng.post('/api/operations/vector',json={"enabled":False}).is_success
    assert "Text search only" in ask(ben,case)["mode"]
    assert review_item(eng,item,"revoke")["status"]=="revoked"
    assert not check()
    assert not ask(ben,case)["version"]
    assert not ask(ben,case,action="checked")["step"]
    assert eng.post('/api/operations/vector',json={"enabled":True}).is_success
    assert not check() and not ask(ben,case)["step"]

@pytest.mark.suite("access-withdrawal")
def test_revoke_during_generation(monkeypatch):
    from validation import test_authorization_rechecked_after_inference_before_release as race
    race(monkeypatch,"article")

@pytest.mark.suite("access-withdrawal")
def test_worker_setting_alone_cannot_read():
    from delaycue.db import worker
    with worker.begin() as c:
        sql(c,"select set_config('dc.tenant','a',true)")
        assert sql(c,"select dc_tenant()").scalar() is None
        assert sql(c,"select count(*) from shipment").scalar()==0
