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

@pytest.mark.suite("time-integrity")
def test_corrected_completions_leave_the_comparison_window():
    received = BASE + timedelta(minutes=1)
    decision = BASE + timedelta(minutes=2)
    boundary = decision - timedelta(days=56)
    # One completion falls on the inclusive lower bound, the other just outside.
    with admin.begin() as a:
        ids = sql(a, """
            insert into fact(tenant,entity,source,revision,event,received,watermark,payload,prior)
            select f.tenant,f.entity,f.source,2,
                   case when s.number='H000' then :boundary else :earlier end,
                   :received,f.watermark,f.payload,f.id
            from fact f join shipment s on (s.tenant,s.id)=(f.tenant,f.entity)
            where f.tenant='a' and f.source='Completed' and f.revision=1
              and s.number in ('H000','H001')
            returning id
        """, boundary=boundary, earlier=boundary - timedelta(microseconds=1),
             received=received).scalars().all()
    try:
        assert len(ids) == 2
        with scope() as (c, _):
            original = project(c, BASE)
            assert original.sample == project(c, received).sample == 31
            current = project(c, decision)
            assert current.sample == 30 and "Median" in current.assumption
            later = project(c, decision + timedelta(microseconds=1))
            assert later.sample == 29 and "fallback" in later.assumption
            assert project(c, BASE) == original
        with scope("b-lead") as (c, _):
            assert project(c, decision).sample == 31
    finally:
        with admin.begin() as a:
            sql(a, "delete from fact where tenant='a' and id=any(:ids)", ids=ids)

@pytest.mark.suite("time-integrity")
def test_carrier_evidence_uses_eastern_time_for_utc_pickup():
    # The calendar republishes the same Newark cutoff as a UTC instant.
    with admin.begin() as a:
        revision = sql(a, """
            insert into fact(tenant,entity,source,revision,event,received,watermark,payload,prior)
            select tenant,entity,source,2,event,:received,watermark,
                   jsonb_set(payload,'{pickup}','"2026-06-16T20:00:00Z"'),id
            from fact where tenant='a' and source='Carrier calendar' and revision=1
            returning id
        """, received=BASE).scalar_one()
    try:
        lead = browser("a-lead")
        risk = lead.get("/api/risk").json()
        assert (risk["remaining"], risk["slack"], risk["status"]) == (25, -20, "at_risk")
        calendar = next(f for f in risk["facts"] if f["source"] == "Carrier calendar")
        assert calendar["id"] == str(revision)
        assert calendar["value"] == "4:00 PM ET · weekday pickup"
        assert lead.get(f"/api/facts/{revision}").json() == calendar
    finally:
        with admin.begin() as a:
            sql(a, "delete from fact where tenant='a' and id=:id", id=revision)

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


@pytest.mark.suite("time-integrity")
@pytest.mark.parametrize("handoff,missed,status,label", [
    pytest.param(None, True, "breached", "Missed pickup reported", id="reported-miss"),
    pytest.param("2026-06-16T20:00:00Z", True, "unknown",
                 "Handoff Jun 16, 2026 at 4:00:00 PM ET · Missed pickup reported", id="conflict"),
    pytest.param("2026-06-16T20:00:00.000001Z", False, "breached",
                 "Handoff Jun 16, 2026 at 4:00:00.000001 PM ET", id="late-handoff"),
])
def test_shipment_evidence_after_cutoff(handoff, missed, status, label):
    import json

    lead = browser("a-lead")
    before = lead.get("/api/risk").json()
    assert any(f["source"] == "Shipment" and f["value"] == "Handoff unconfirmed"
               for f in before["facts"])
    received = BASE + timedelta(minutes=30)
    with admin.begin() as c:
        revision = sql(c, """
            insert into fact(tenant,entity,source,revision,event,received,watermark,payload,prior)
            select tenant,entity,source,2,:at,:at,:at,cast(:payload as jsonb),id
            from fact where tenant='a' and source='Shipment' and revision=1
            returning id
        """, at=received, payload=json.dumps(dict(handoff=handoff, missed=missed))).scalar_one()
    try:
        url = f"/api/facts/{revision}"
        assert lead.get("/api/risk").json() == before
        assert lead.get(url).status_code == 404
        with admin.begin() as c:
            sql(c, "update company set clock=:at,sync_at=:at where tenant='a'", at=received)
        risk = lead.get("/api/risk").json()
        assert (risk["remaining"], risk["status"]) == (-5, status)
        fact = next(f for f in risk["facts"] if f["source"] == "Shipment")
        assert fact["id"] == str(revision)
        assert fact["value"] == label
        assert lead.get(url).json() == fact
        assert browser("b-lead").get(url).status_code == 404
    finally:
        with admin.begin() as c:
            sql(c, "update company set clock=:at,sync_at=:at where tenant='a'", at=BASE)
            sql(c, "delete from fact where tenant='a' and id=:id", id=revision)


@pytest.mark.suite("time-integrity")
def test_current_shipment_is_not_its_own_comparable():
    lead = browser("a-lead")
    before = lead.get("/api/risk").json()
    assert before["sample"] == 31
    warehouse = next(f for f in before["facts"] if f["source"] == "Warehouse")
    # A completion linked to this order matches the site, service and stage.
    with admin.begin() as c:
        completion = sql(c, """
            insert into fact(tenant,entity,source,revision,event,received,watermark,payload)
            select tenant,id,'Completed',1,:at,:at,:at,cast(:payload as jsonb)
            from shipment where tenant='a' and number='4821'
            returning id
        """, at=BASE - timedelta(minutes=1),
             payload='{"minutes":90,"stage":"unpicked","service":"ground","site":"Newark"}').scalar_one()
    try:
        response = lead.get("/api/risk")
        assert response.status_code == 200
        risk = response.json()
        assert (risk["sample"], risk["prep"], risk["slack"]) == (31, 45, -20)
        assert risk == before
        assert lead.get(f"/api/facts/{warehouse['id']}").json() == warehouse
        assert lead.get(f"/api/facts/{completion}").status_code == 404
        assert browser("b-lead").get(f"/api/facts/{completion}").status_code == 404
    finally:
        with admin.begin() as c:
            sql(c, "delete from fact where tenant='a' and id=:id", id=completion)
