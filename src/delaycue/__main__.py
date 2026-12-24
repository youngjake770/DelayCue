from contextlib import closing
from http.client import HTTPConnection
from ipaddress import IPv4Address, IPv4Network
import json
import os
from pathlib import Path
import socket
import sys
import time

from . import require_synthetic
from .db import bootstrap, SOCKET
from .workers import tick

PORT = 8761
APP_HOSTNAME = "delaycue-app"
HOSTS = Path("/etc/hosts")
DOCKER_MARKER = Path("/.dockerenv")
PG_SOCKET = Path("/var/run/postgresql/.s.PGSQL.5432")
PRIVATE_NETWORKS = tuple(IPv4Network(cidr) for cidr in (
    "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",
))


def _confirm_local(address: str) -> None:
    # Check ownership without sending traffic, including before a health probe.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind((address, 0))


def _container_address() -> str:
    # Docker writes the bridge address into /etc/hosts. Do not consult DNS.
    matches = []
    for line in HOSTS.read_text(encoding="ascii").splitlines():
        fields = line.partition("#")[0].split()
        if any(name.lower().rstrip(".") == APP_HOSTNAME for name in fields[1:]):
            matches.append(fields)
    if len(matches) != 1 or matches[0][1:] != [APP_HOSTNAME]:
        raise ValueError("Expected one exact container hostname mapping")
    address = IPv4Address(matches[0][0])
    if not any(address in network for network in PRIVATE_NETWORKS):
        raise ValueError("Expected a private IPv4 bridge address")
    _confirm_local(str(address))
    return str(address)


def listen_host() -> str:
    require_synthetic("fixture")
    if os.getenv("DELAYCUE_CONTAINER") != "1":
        return "127.0.0.1"
    if (os.getenv("DELAYCUE_PROFILE") != "synthetic" or os.getuid() != 65534
            or SOCKET != "/var/run/postgresql" or not PG_SOCKET.is_socket()
            or not DOCKER_MARKER.is_file() or socket.gethostname() != APP_HOSTNAME):
        raise PermissionError("Use the loopback-only Compose profile")
    try:
        return _container_address()
    except (OSError, ValueError) as exc:
        raise PermissionError("Cannot verify the private Compose address") from exc


def check_health() -> None:
    # Direct numeric target. HTTPConnection ignores proxies and never follows redirects.
    with closing(HTTPConnection(listen_host(), PORT, timeout=2)) as client:
        client.request("GET", "/api/health", headers={"Host": "127.0.0.1:8761"})
        with client.getresponse() as response:
            if response.status != 200 or json.loads(response.read(256)) != {
                "status": "ok", "mode": "synthetic"
            }:
                raise RuntimeError("Synthetic app unavailable")


def main():
    def prevent_remote(event,args):
        if event in ("socket.connect","socket.sendto") and args[0].family !=socket.AF_UNIX:
            raise PermissionError("Outbound connections disabled")
    sys.addaudithook(prevent_remote)
    require_synthetic("fixture")
    match sys.argv[1:]:
        case ["bootstrap"]: bootstrap()
        case ["serve"]:
            import uvicorn
            uvicorn.run("delaycue.api:app", host=listen_host(),port=PORT,access_log=False,proxy_headers=False,server_header=False,log_level="critical")
        case ["once"]: tick()
        case ["worker"]:
            while True:
                try: tick()
                except Exception: print("Worker tick failed",file=sys.stderr)
                time.sleep(2)
        case _: raise SystemExit("Use bootstrap, serve, worker or once")
if __name__=="__main__":main()
