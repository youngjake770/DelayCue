import pytest
from support import *
from delaycue.domain import seed,project,BASE
from datetime import timedelta
from rule import *

@pytest.mark.suite("time-integrity")
def test_replay_and_correction():
    with admin.begin() as c:
        n=sql(c,"select count(*) from fact").scalar()
        seed(c)
        assert n==sql(c,"select count(*) from fact").scalar()
    with scope() as (c,u):
        orig=project(c)
        with admin.begin() as a:
            sql(a,"""insert into fact(tenant,entity,source,revision,event,received,watermark,payload,prior)
            select tenant,entity,source,2,event-interval '1 minute',timestamptz '2026-06-16 19:36Z',watermark,'{"state":"canceled"}',id
            from fact where tenant='a' and source='Order' and revision=1""")
        try:
            assert project(c)==orig
            assert project(c,BASE+timedelta(minutes=2)).status=="not_applicable"
            assert project(c).status=='at_risk'
        finally:
            with admin.begin() as a:sql(a,"delete from fact where revision=2 and source='Order'")

@pytest.mark.suite("pickup-math")
def test_cutoffs():
    for tenant,left,slack,status in [('a',25,-20,'at_risk'),('b',145,100,'normal')]:
        cl=browser(tenant+'-lead')
        p=cl.get('/api/risk').json()
        assert (p["remaining"],p["prep"],p["slack"],p["status"])==(left,45,slack,status)
        assert p['sample']>=30 and p['scenario']==slack+30
        assert cl.get('/api/facts/'+p['facts'][0]['id']).status_code==200
        assert browser(('b' if tenant=='a' else 'a')+'-amy').get('/api/facts/'+p['facts'][0]['id']).status_code==404
    assert browser('a-audit').get('/api/risk').status_code==403

@pytest.mark.suite("stale-feed")
def test_clock_and_availability():
    assert browser('a-amy').post('/api/clock',json={"action":"restore"}).status_code==403
    for t in 'ab':
        cl=browser(t+'-lead')
        def clock(action):return cl.post('/api/clock',json={'action':action}).json()
        def current():return cl.get('/api/risk').json()
        before=current()
        assert clock('stale')['age']==55
        assert current()['status']=='unknown' and current()['slack'] is None
        clock('restore')
        assert current()==before
        clock('advance')
        assert current()['remaining']==before['remaining']-5
        clock('reset')

@pytest.mark.suite("stale-feed")
def test_render_recovery():
    from browser import live
    from playwright.sync_api import expect
    with live() as chrome:
        page=chrome.new_page(viewport={"width":1366,"height":768})
        page.goto(ORIGIN)
        heading=page.locator("#decision")
        expect(heading).to_have_text("Pickup at risk in 25 minutes")
        page.get_by_role("button",name="Simulate stale feed").click()
        expect(heading).to_have_text("Pickup status unknown")
        page.locator("article").get_by_role("button",name="Restore feed").click()
        expect(heading).to_have_text("Pickup at risk in 25 minutes")
        page.get_by_label("Workspace",exact=True).select_option("b")
        expect(heading).to_have_text("Pickup on track")
