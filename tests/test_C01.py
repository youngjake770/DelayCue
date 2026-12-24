import os, subprocess, sys, socket
import pytest
from fastapi.testclient import TestClient
from delaycue.api import app
from delaycue.db import engine, sql
from delaycue import require_synthetic

@pytest.mark.suite("clean-boot")
def test_restart():
    client = TestClient(app, base_url="http://127.0.0.1:8761")
    for _ in range(2):
        subprocess.run([sys.executable, "-m", "delaycue", "bootstrap"], check=True)
        assert client.get("/api/health").json()["status"] == "ok"
        assert 'id="root"' in client.get("/").text
        for name in ("logo","icon"):
            img=client.get(f"/brand/delaycue-{name}.png")
            assert img.content.startswith(b'\x89PNG') and img.content[25]==6
        assert client.get("/brand/other.png").status_code==404
        with engine.begin() as c:
            state=sql(c,"select installed from installation").scalar_one()
            if _: assert state==previous
            previous=state
    subprocess.run([sys.executable, "-m", "delaycue", "once"], check=True)

@pytest.mark.suite("environment-boundary")
def test_environment():
    assert not any(k in os.environ for k in ["DELAYCUE_PARENT_MARKER","SSH_AUTH_SOCK","AWS_ACCESS_KEY_ID","HTTP_PROXY","HTTPS_PROXY"])
    assert not os.path.exists('/var/run/docker.sock')
    assert socket.if_nameindex()==[(1,'lo')]
    assert os.getuid()!=0
    assert os.environ['DELAYCUE_PROFILE']=='synthetic'

@pytest.mark.suite("real-input-denied")
@pytest.mark.parametrize("kind",["production","shadow","credential","import","sync","connect","reconnect","training","commit","arbitrary-file"])
def test_no_ingress(kind,monkeypatch):
    require_synthetic("fixture")
    monkeypatch.setattr(socket,"create_connection",lambda *args:pytest.fail("outbound attempt"))
    with pytest.raises(PermissionError):
        require_synthetic(kind,{"approved":True,"grants":["read"],"current":True})
    with pytest.raises(PermissionError):
        require_synthetic("fixture",{"path":"/untrusted"})
    monkeypatch.setenv("DATABASE_URL","invalid")
    with pytest.raises(PermissionError): require_synthetic("fixture")

from hardening import test_private_socket_root


@pytest.mark.suite("clean-boot")
def test_shuffle_only_orders_synthetic_history():
    from random import Random
    from support import admin
    expected = list(range(30, 61))
    Random(41).shuffle(expected)
    with admin.begin() as c:
        for tenant in ("a", "b"):
            durations = sql(c, """select (f.payload->>'minutes')::int from fact f
                 join shipment s on f.tenant=s.tenant and f.entity=s.id
                 where f.tenant=:tenant and f.source='Completed' order by s.number""",
                 tenant=tenant).scalars().all()
            assert durations == expected
