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


@pytest.mark.suite("usage-accounting")
def test_resolution_time_excludes_review_delay(fresh_memory):
    import csv
    from memories import _read, _worked
    from test_C05 import _success

    _, ben, eng, _, case, live = fresh_memory
    lead = browser("a-lead")
    # Add five comparable cases so the real report clears its privacy threshold.
    with admin.begin() as c:
        sql(c, """with shipments as (
            insert into shipment(tenant,number,parcels,scans,second_scan)
            select 'a','T'||n,2,1,true from generate_series(1,5) n returning id,tenant)
            insert into incident(tenant,shipment,reporter,owner,opened,due,issue,expected,tried)
            select tenant,id,'a-ben','a-ben',clock,clock+interval '5 minutes',
                   'Missing scan','Two scans','Checked summary'
            from shipments join company using(tenant)""")
    attempts = [row for row in _read(ben, "cases") if row["owner"] == "a-ben"]
    assert len(attempts) == 6
    for row in attempts:
        assert ask(ben, row)["version"] == live["version"]
        _worked(ben, row, live["version"])

    def advance():
        _success(lead.post("/api/clock", json={"action": "advance"}))

    def act(row, action):
        return _success(ben.post(f"/api/cases/{row['id']}/action", json={
            "rev": row["rev"], "action": action, "text": "Checked the carrier records"}))

    def cohort():
        return _read(eng, "performance")["cohorts"][0]

    def review(row, rev):
        return {"case_id": row["id"], "case_rev": row["rev"],
                "version": live["version"], "rev": rev, "result": "resolved",
                "evidence": "Independently confirmed both scans"}

    def verify(row, rev):
        _success(eng.post("/api/outcomes", json=review(row, rev)))

    advance()
    closed = [act(row, "resolve") for row in _read(ben, "cases")
              if row["owner"] == "a-ben" and row["id"] != case["id"]]
    assert len(closed) == 5
    assert cohort()["median_minutes"] is None  # No independent confirmation yet.
    advance()
    for row in _read(ben, "cases"):
        if row["owner"] == "a-ben":
            verify(row, 0)
    result = cohort()
    assert result["median_minutes"] == 5
    assert result["timed_resolutions"] == 5 and result["resolved"] == 6
    exported = list(csv.DictReader(eng.get("/api/export").text.splitlines()))
    assert len(exported) == 1 and float(exported[0]["median_minutes"]) == 5
    assert exported[0]["timed_resolutions"] == "5"
    reopened = act(closed[0], "reopen")
    assert cohort()["timed_resolutions"] == 4
    advance()
    current = next(row for row in _read(ben, "cases") if row["id"] == reopened["id"])
    again = act(current, "resolve")
    assert cohort()["timed_resolutions"] == 4  # Previous review predates the new resolution.
    verify(again, 1)
    assert cohort()["timed_resolutions"] == 5
    # Reopening and closing again need not advance the warehouse clock.
    pending = {"case_id": again["id"], "version": live["version"], "rev": 2,
               "result": "resolved", "evidence": "Checked the previous closure"}
    same_tick = act(act(again, "reopen"), "resolve")
    assert cohort()["timed_resolutions"] == 4
    assert eng.post("/api/outcomes", json=pending).status_code == 409
    assert eng.post("/api/outcomes", json=pending | {"case_rev": again["rev"]}).status_code == 409
    assert cohort()["timed_resolutions"] == 4
    verify(same_tick, 2)
    assert cohort()["timed_resolutions"] == 5
