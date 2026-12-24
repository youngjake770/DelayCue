import pytest
from support import *
from jobs import *

@pytest.mark.suite("tenant-boundary")
def test_order_scope():
    for tenant in "ab":
        with scope(tenant+'-lead') as (c,u):
            assert sql(c,"select tenant from shipment where number='4821'").scalars().all()==[tenant]
            assert sql(c,"select count(*) from company join shipment using(tenant) where tenant<>:t",t=tenant).scalar()==0
            assert sql(c,"select current_user").scalar()=="dc_runtime"
            assert not sql(c,"select rolsuper or rolbypassrls from pg_roles where rolname=current_user").scalar()
            assert not sql(c,"select count(*) from pg_class where relnamespace='public'::regnamespace and relrowsecurity and not relforcerowsecurity").scalar()

@pytest.mark.suite("role-boundary")
def test_sessions():
    cl=browser("a-amy")
    assert cl.get("/api/me").json()["role"]=="employee"
    assert cl.post("/api/logout",headers={"X-CSRF":"bad"}).status_code==403
    assert cl.post("/api/logout",headers={"Origin":"http://external.invalid"}).status_code==403
    assert cl.post("/api/login",json={"identity":"a-admin"}).status_code==422
    old=cl.cookies["dc"]
    assert cl.post("/api/login",json={"identity":"a-audit"}).status_code==200
    with pytest.raises(Exception,match="Session"):
        with context(old): pass
    with scope("a-audit") as (c,u): assert sql(c,"select count(*) from shipment").scalar()==0
    cl=browser('a-ben')
    with admin.begin() as c: sql(c,"update member set rev=rev+1 where actor='a-ben'")
    assert cl.get("/api/me").status_code==401
    cl=browser()
    assert cl.post("/api/logout").status_code==200 and cl.get("/api/me").status_code==401

@pytest.mark.suite("pooled-connections")
def test_reuse():
    token,_=login("a-lead",None)
    with pytest.raises(ValueError):
        with context(token) as (c,u):
            assert sql(c,"select dc_tenant()").scalar()=="a"
            raise ValueError()
    with engine.begin() as c:
        assert sql(c,"select dc_tenant()").scalar() is None
        assert sql(c,"select count(*) from shipment").scalar()==0
    with scope('b-ben') as (c,u):assert sql(c,"select dc_tenant()").scalar()=="b"
