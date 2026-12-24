"""Every module has its own freshly migrated synthetic data.

Use the privileged bootstrap connection only in the runner. Product operations
always exercise the deployed login roles.
"""
import pytest

@pytest.fixture(scope="module",autouse=True)
def clean_database(request):
    reset_database()

def reset_database():
    from support import admin
    from delaycue.db import sql,bootstrap,engine,worker
    import os
    from delaycue.db import SOCKET, TEST_SOCKET
    if os.environ.get("DELAYCUE_SOCKET") != TEST_SOCKET or SOCKET != TEST_SOCKET:
        raise RuntimeError("Database reset requires the disposable test profile")
    engine.dispose()
    worker.dispose()
    with admin.begin() as c:
        sql(c,"truncate company cascade")
        sql(c,"insert into company (tenant,company,site) values('a','Harbor Goods','Newark'),('b','Pine Supply','Allentown')")
        sql(c,"""insert into member(tenant,actor,name,role)
        select tenant,tenant||'-'||code,n,r from company cross join (values ('lead','Maya Chen','lead'),('amy','Amy Kim','employee'),('ben','Ben Reed','employee'),('eng','Ian Cole','engineer'),('audit','Jo Blake','auditor'))v(code,n,r)""")
        sql(c,"insert into shipment(tenant,number) select tenant,'4821' from company")
    bootstrap()
