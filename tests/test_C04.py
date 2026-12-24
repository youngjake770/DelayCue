import pytest
from support import *
from cases import *
from chat import *

@pytest.mark.suite("handoff")
def test_shift_change():
    amy=browser('a-amy')
    data={"number":"5302","issue":"One pickup scan missing","expected":"Two scans","tried":"Checked summary"}
    case=amy.post('/api/report',json=data).json()
    assert amy.post('/api/report',json=data).json()['id']==case['id']
    prefix=f"/api/cases/{case['id']}/"
    def help(client,action):
        return client.post(prefix+'help',json={"question":"Both parcels?","action":action})
    assert 'cannot' in help(amy,'ask').json()['message'].lower()
    assert 'second' in help(amy,'checked').json()['message'].lower()
    assert help(browser('a-ben'),'ask').status_code==404
    assert not help(amy,'reset').json()['step']
    res=amy.post(prefix+'action',json=dict(rev=case['rev'],action='attempt',text='Manifest inspected'))
    assert res.status_code==200
    summary=help(amy,'ask').json()['summary']
    assert 'Manifest inspected' in summary
    rev=res.json()['rev']
    result=amy.post(prefix+'action',json=dict(rev=rev,action='handoff',text=summary))
    assert result.json()['due']==case['due']
    assert amy.post(prefix+'action',json=dict(rev=rev,action='handoff',text=summary)).status_code in (403,409)
    lead=browser()
    assert any('Manifest inspected' in e['text'] for i in lead.get('/api/cases').json() if i['id']==case['id'] for e in i['events'])
    assert 'Both parcels?' not in str(lead.get('/api/cases').json())
    assert help(lead,'ask').json()['citation'] is None

@pytest.mark.suite("case-lifecycle")
def test_tools():
    cl=browser()
    for name in ('explain_case','list_due_cases','get_source_health'):
        assert cl.get('/api/tools/'+name).json()['result']
    assert cl.get('/api/tools/change_order').status_code in (404,422)
    assert browser('a-audit').get('/api/tools/explain_case').status_code==403
    assert cl.post('/api/report',json=dict(number="5304",issue="call me@example.org",expected="Two parcels",tried="None")).status_code==422
