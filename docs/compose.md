# Local Compose verification

This record covers the security maintenance build before the pickup and keyboard fixes. The C12 smoke check used Docker Engine 29.9.2 and Compose v2.40.3 on Linux. It exercised the default text checklist on synthetic data. Follow [model setup](models.md) and [the walkthrough](demo.md) for local generation.

## Reproduce

From the repository root, use `docker compose up --build` on a host with normal registry and package trust. Open [the loopback app](http://127.0.0.1:8761/) on that host. Only one launch can own port 8761.

The original installation used empty volumes. This rebuild reused those named volumes and the cached, pinned dependency and frontend layers. The optional BuildKit override below supplies the host's public CA bundle for package verification. No credentials or private keys are needed.

An earlier image replacement exhausted this lab's Docker VFS disk. For the current run, `docker compose -p delaycuefinal down` released the old container layers before the build, preserving both named volumes. Free disk rose from 3.1 to 6.3 GiB. The updated Dockerfile copied the runtime inputs from read-only mounts in one network-disabled step. The rebuild finished with 2.7 GiB free. Skip the teardown for a fresh project.

```sh
docker compose -p delaycuefinal config --quiet
docker compose -p delaycuefinal -f compose.yaml -f - up --build --wait -d <<'YAML'
services:
  bootstrap:
    build:
      secrets: [proxy_ca]
secrets:
  proxy_ca:
    file: /etc/ssl/certs/ca-certificates.crt
YAML
docker compose -p delaycuefinal ps -a
docker image inspect delaycuefinal-db delaycue-core:1.0 --format '{{.Id}}'
curl --noproxy '*' -fsS http://127.0.0.1:8761/api/health
docker compose -p delaycuefinal exec -T app python - <<'PY'
from delaycue.__main__ import listen_host, check_health
from pathlib import Path
import socket
address = listen_host()
expected = socket.inet_aton(address)[::-1].hex().upper()
listeners = []
for table in ("tcp", "tcp6"):
    for line in Path("/proc/net", table).read_text().splitlines()[1:]:
        fields = line.split()
        host, port = fields[1].split(":")
        if fields[3] == "0A" and int(port, 16) == 8761:
            listeners.append((host, int(fields[7])))
if listeners != [(expected, 65534)]:
    raise SystemExit("Unexpected listener")
check_health()
print("Verified private listener", address)
PY
docker compose -p delaycuefinal exec -T db psql -XAt <<'SQL'
select version_num, (select count(*) from revisions) from alembic_version;
select * from installation;
select (select count(*) from company), (select count(*) from member),
       (select count(*) from shipment), (select count(*) from fact),
       (select count(*) from incident);
select clock_timestamp() - at from heartbeat;
show listen_addresses;
SQL
docker compose -p delaycuefinal stop
docker compose -p delaycuefinal up --no-build --wait -d
```

Repeat the health and SQL checks after restart. To switch to native mode run `docker compose -p delaycuefinal stop`. This preserves the project volumes.

## Observed results

The app and worker each matched the checkout byte for byte across source files, migrations, configuration, fixtures, brand assets and the built frontend. The following checks passed before and after the restart.

- PostgreSQL 17.12 with pgvector 0.8.7 recorded 16 migrations through `010b`. All stored migration hashes matched the checkout. Bootstrap exited 0. The installation timestamp and counts survived the rebuild and restart. Counts were 2 companies, 10 members, 74 shipments, 70 facts and 1 incident.
- The database, worker and app passed health checks. Worker heartbeat age was 1.05 seconds before restart and 0.09 seconds afterward. PostgreSQL had no TCP listener. Database, bootstrap and worker used network mode `none`. The app bridge disabled masquerading and inter-container communication. Each container had a read-only root, a non-root user, all capabilities dropped and privilege escalation disabled.
- Docker published only `127.0.0.1:8761`. Inside the app, Linux reported exactly one listener on port 8761, owned by UID 65534 at the private IPv4 address assigned to `delaycue-app` in `/etc/hosts`. Docker can assign a different address on each network. The direct probe passed with `Host: 127.0.0.1:8761` and returned 403 with the private address as Host. Launch checks rejected the worker UID, a different socket path and a non-synthetic profile.
- The app connected over the Unix socket as `dc_runtime` and the worker as `dc_worker`. Peer authentication rejected both cross-role attempts and both attempts as `postgres`.
- HTTP health returned `ok` and `synthetic`. Anonymous and signed-out requests to `/api/me` returned 401. Demo cookies used HttpOnly and SameSite Strict. Logout without CSRF returned 403. Amy received 403 for operations and export. Ian could view both, the 72-question scorecard, “Text search only” and “Verified checklist”.
- Headless Chromium 156 at 1366 × 768 loaded the built app, showed Harbor's 25-minute risk and Pine's on-track pickup, displayed **Worker online** under **Operations** as Ian, then returned to sign-in. No page errors, console errors, HTTP errors or non-local page requests occurred. Both PNGs matched the originals byte for byte. JavaScript and CSS returned 200.

Local image IDs after the rebuild

| Image | SHA-256 |
| --- | --- |
| `delaycuefinal-db` | `656f925b1d7becf773b1f126a13eb79eace268cf207c26006f9f85c3ba47a192` |
| `delaycue-core:1.0` | `472f807f87f29b55f056f0b56c7f8286d5543cff7d32797b22aa29f8ecff5cbd` |

These IDs identify this local build only. Rebuilding can change them.
