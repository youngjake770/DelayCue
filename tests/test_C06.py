import pytest
from support import admin,sql,browser
from test_C05 import publish,ask
from conftest import reset_database
from memories import *

@pytest.mark.suite("usage-accounting")
def test_fixture_and_correction():
    reset_database()
    _,ben,eng,_,case,item=publish()
    ask(ben,case)
    ask(ben,case)
    version=item['version']
    with admin.begin() as c:
        for i in range(12):
            sid=sql(c,"insert into shipment(tenant,number) values('a',:n) returning id",n=f'X{i}').scalar()
            id=sql(c,"""insert into incident(tenant,shipment,reporter,owner,opened,due,issue,expected,tried)
            select tenant,:s,'a-amy','a-amy',clock-interval '2 min',clock,'Scan missing','Scan','Manifest' from company where tenant='a' returning id""",s=sid).scalar()
            for event in ['display','attempt','attempt','helpful']+(['resolved'] if i<9 else ['failed'] if i==9 else []):
                sql(c,"""insert into usage_event(tenant,case_id,version,kind,actor,at,revision)
                select tenant,:id,:v,:k,:actor,clock,1 from company where tenant='a' on conflict do nothing""",
                v=version,k=event,id=id,actor='a-eng' if event in ('resolved','failed') else 'a-amy')
    def counts():
        data=eng.get('/api/performance').json()['cohorts'][0]
        return tuple(data[k] for k in ('attempts','known','resolved','failed','unknown','helpful','displayed'))
    assert counts()==(12,10,9,1,2,12,13)
    one=next(o for o in eng.get('/api/outcomes').json() if o['result']=='resolved')
    update=dict(case_id=one['case_id'],version=version,rev=one['rev'],result='failed',evidence='Independent check overturned the prior outcome')
    assert ben.post('/api/outcomes',json=update).status_code==403
    assert eng.post('/api/outcomes',json=update).status_code==200
    assert eng.post('/api/outcomes',json=update).status_code==409
    assert counts()==(12,10,8,2,2,12,13)
    assert 'X0' not in eng.get('/api/export').text
    assert not browser('b-eng').get('/api/performance').json()['cohorts']
