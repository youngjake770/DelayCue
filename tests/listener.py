"""Exercise the launch boundary without needing Docker privileges in a gate."""
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler
import socket
from socketserver import TCPServer
from threading import Thread

import pytest

import delaycue.__main__ as launcher


@contextmanager
def _container(monkeypatch, tmp_path):
    marker = tmp_path / ".dockerenv"
    marker.touch()
    hosts = tmp_path / "hosts"
    hosts.write_text("127.0.0.1 localhost\n172.19.0.2 delaycue-app\n")
    sock = tmp_path / ".s.PGSQL.5432"
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as db:
        db.bind(str(sock))
        monkeypatch.setenv("DELAYCUE_CONTAINER", "1")
        monkeypatch.setenv("DELAYCUE_PROFILE", "synthetic")
        monkeypatch.setattr(launcher.os, "getuid", lambda: 65534)
        monkeypatch.setattr(launcher.socket, "gethostname", lambda: "delaycue-app")
        monkeypatch.setattr(launcher, "SOCKET", "/var/run/postgresql")
        monkeypatch.setattr(launcher, "PG_SOCKET", sock)
        monkeypatch.setattr(launcher, "DOCKER_MARKER", marker)
        monkeypatch.setattr(launcher, "HOSTS", hosts)
        yield hosts


@pytest.mark.suite("full-regression")
def test_listener_accepts_only_own_private_address(monkeypatch, tmp_path):
    monkeypatch.delenv("DELAYCUE_CONTAINER", raising=False)
    assert launcher.listen_host() == "127.0.0.1"
    with _container(monkeypatch, tmp_path) as hosts:
        # The offline test runner has no bridge. An unassigned private IP must fail.
        with pytest.raises(PermissionError):
            launcher.listen_host()
        checked = []
        monkeypatch.setattr(launcher, "_confirm_local", checked.append)
        monkeypatch.setattr(socket, "getaddrinfo", lambda *args: pytest.fail("unexpected resolver"))
        for address in ("172.19.0.2", "10.2.3.4", "192.168.3.4"):
            hosts.write_text(f"127.0.0.1 localhost\n{address}\tdelaycue-app # Docker\n")
            assert launcher.listen_host() == address
        assert checked == ["172.19.0.2", "10.2.3.4", "192.168.3.4"]
        for mapping in (
            "", "172.19.0.2 other", "172.19.0.2 other delaycue-app",
            "172.19.0.2 delaycue-app\n172.19.0.3 delaycue-app",
            "172.19.0.2 delaycue-app\n172.19.0.2 delaycue-app",
            "172.19.0.2 delaycue-app\n::1 delaycue-app",
            "0.0.0.0 delaycue-app", "127.0.0.1 delaycue-app", "169.254.1.2 delaycue-app",
            "192.0.2.1 delaycue-app", "198.51.100.1 delaycue-app", "::1 delaycue-app",
            "invalid delaycue-app", "172.19.0.2 delaycue-app extra",
        ):
            hosts.write_text(mapping)
            with pytest.raises(PermissionError):
                launcher.listen_host()
        assert len(checked) == 3
        hosts.unlink()
        with pytest.raises(PermissionError):
            launcher.listen_host()


@pytest.mark.suite("full-regression")
def test_listener_rejects_unexpected_container(monkeypatch, tmp_path):
    with _container(monkeypatch, tmp_path):
        monkeypatch.setattr(launcher, "_confirm_local", lambda _: None)
        assert launcher.listen_host() == "172.19.0.2"
        for target, key, invalid in (
            (launcher, "SOCKET", "/other"),
            (launcher, "PG_SOCKET", launcher.HOSTS),
            (launcher, "DOCKER_MARKER", tmp_path / "missing"),
            (launcher.os, "getuid", lambda: 1),
            (launcher.socket, "gethostname", lambda: "other"),
        ):
            with monkeypatch.context() as patch:
                patch.setattr(target, key, invalid)
                with pytest.raises(PermissionError):
                    launcher.listen_host()
        monkeypatch.setenv("DELAYCUE_PROFILE", "external")
        with pytest.raises(PermissionError):
            launcher.listen_host()


@pytest.mark.suite("full-regression")
def test_listener_health_check_is_direct(monkeypatch):
    received = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            received.append((self.path, self.headers.get_all("Host")))
            self.send_response_only(200 if len(received) == 1 else 302)
            self.send_header("Location", "/unexpected")
            self.end_headers()
            self.wfile.write(b'{"status":"ok","mode":"synthetic"}')

    with TCPServer(("127.0.0.2", 0), Handler) as server:
        monkeypatch.setattr(launcher, "listen_host", lambda: "127.0.0.2")
        monkeypatch.setattr(launcher, "PORT", server.server_address[1])
        monkeypatch.setenv("http_proxy", "http://127.0.0.1:1")
        monkeypatch.setenv("no_proxy", "")
        thread = Thread(target=server.serve_forever, args=(0.05,), daemon=True)
        thread.start()
        try:
            launcher.check_health()
            with pytest.raises(RuntimeError):
                launcher.check_health()
        finally:
            server.shutdown()
            thread.join(timeout=2)
    assert received == [("/api/health", ["127.0.0.1:8761"])] * 2
