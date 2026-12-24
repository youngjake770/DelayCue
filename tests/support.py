from contextlib import contextmanager
from fastapi.testclient import TestClient
from delaycue.api import app,ORIGIN
from delaycue.identity import login,context
from delaycue.db import connect,engine,sql
admin=connect('postgres')

@contextmanager
def scope(who="a-lead"):
    token,_=login(who,None)
    with context(token) as pair: yield pair

def browser(who="a-lead"):
    client=TestClient(app,base_url=ORIGIN,headers={"Origin":ORIGIN})
    data=client.post("/api/login",json={"identity":who}).json()
    client.headers["X-CSRF"]=data["csrf"]
    return client
