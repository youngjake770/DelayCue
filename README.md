<img src="assets/brand/delaycue-logo.png" alt="DelayCue" width="264">

# DelayCue | AI-Powered Business Risk Intelligence

**See what could go wrong. Understand why. Act early.**

At 3:35 PM, a warehouse has 25 minutes until pickup. Similar orders usually take 45 minutes to prepare. DelayCue shows the lead where the 20-minute shortfall comes from and withholds the estimate if the feed goes stale.

Core 1.0 also helps employees resolve missing pickup scans. A colleague can reuse a reviewed procedure while the original conversation stays private. The demo runs locally with two fictional US companies, a resettable clock and synthetic records.

**Stack** · React and TypeScript · FastAPI · PostgreSQL 17 and pgvector · Optional ONNX inference

[Five-minute demo](docs/demo.md) · [Milestone guides and timeline](docs/timeline.md) · [Engineering handoff](docs/handoff.md) · [Screenshots](docs/gallery.md) · [Results](docs/results.md) · [Test evidence](docs/acceptance.md) · [Bandit review](docs/static.md)

## Start locally

Use Docker Engine with BuildKit and Compose v2 on Linux amd64. Setup needs access to the pinned public base images and package registries. From the project root, with port 8761 free, run

```sh
docker compose up --build
```

Open [http://127.0.0.1:8761/](http://127.0.0.1:8761/) on the same machine. Use the numeric loopback address. The server checks the Host and Origin. The Compose service requires one locally assigned private IPv4 address under its fixed Docker hostname. See the [listener check](docs/compose.md). The initial screen shows Maya Chen at Harbor Goods. The text checklist works without weights or keys. The database and worker have no published ports. Check health with `docker compose ps` and `curl --noproxy '*' http://127.0.0.1:8761/api/health`. The bootstrap container exits after validating migration digests and seeding. Stop with `docker compose stop`. Reuse the same project to resume or choose a fresh project name to demonstrate from empty volumes.

**Anyone with local browser access can select any fictional role.** Run on a trusted machine only. Never use real records, credentials, public tunnels, remote access or third-party data. Core rejects real input even with an approval record. Sign-in, role simulation and HTTP are restricted to this local lab.

![Harbor Goods risk inbox. Order 4821 has 25 minutes to pickup and needs 45 minutes of preparation. The recommended action is to check expedited picking.](docs/screenshots/inbox-1366.png)

## Try the three surfaces

1. **Risk inbox** shows why Newark has −20 minutes of slack and Allentown has +100 for the same order number. Inspect the 31-job median, preview 30 extra minutes or simulate a stale feed.
2. **Delivery case** lets Amy report #5301, work through a missing scan, confirm a check, hand off or resolve, and privately offer her fix. Ben uses #5302 in a separate browser profile.
3. **Evidence** lets Ian corroborate the proposed check, test a counterexample, publish version 1 or retire it. Engineering can inspect scoped performance and evaluation. Jo has restricted audit access.

See the [step-by-step inputs](docs/demo.md) and [independent exercise](docs/operator-exercise.md). The reset button changes simulated time. It does not erase prior incidents.

## How an answer reaches an employee

```mermaid
flowchart LR
  UI[React and TypeScript] -->|Same origin| A[FastAPI and session checks]
  A --> D[Case and pickup rules]
  D --> DB[(PostgreSQL 17 with forced row policies)]
  A --> Q[Authorized evidence]
  Q --> DB
  DB -->|Leased work| W[Private worker]
  W -->|Approved versions only| V[pgvector]
  V --> Q
  Q --> T[Verified checklist]
  Q --> G[Optional local ONNX generation]
  T --> R[Recheck grant, version and citation]
  G --> R
  R --> UI
```

Private turns expire. Confirmed case events follow the authorized handoff. A reviewed checklist is reusable within scope. Performance events inform review only. No contribution retrains a model. The [architecture and schema](docs/architecture.md), [security assumptions](docs/security.md), [retention](docs/retention.md), [restore drill](docs/recovery.md) and [decisions](docs/decisions.md) explain the boundaries.

## Native and full AI profiles

The tested native platform is Debian 13 amd64 with an unprivileged account, Bash, Make, curl, tar, dpkg-deb, libpq5, libicu76, Python 3.12, uv, Node 24, npm, system Chromium and Docker. Use a short physical path without spaces. The offline test runner needs the Python interpreter and Node under /usr or the documented managed runtime paths in [tools/isolated](tools/isolated), plus /usr/lib/chromium/chromium. Use an isolated machine with no private files in those mounts. Allow several GB of free disk and at least 4 GiB RAM for the full regression. Use a fresh checkout and stop any other demo first.

```sh
make setup
# For native text-only operation, use make demo here.
make setup-ai
.venv/bin/python tools/encoder.py --fetch
.venv/bin/python tools/generator.py --fetch
make models-prepare
make demo-rag
```

The two explicit fetches are one-time setup only. For offline model installation, replace them with `.venv/bin/python tools/encoder.py --import-dir /path/to/models/encoder` and `.venv/bin/python tools/generator.py --import-dir /path/to/models/generator`. Integrity checks run before use. See [model operations](docs/models.md), [MiniLM](config/encoder.json) and [SmolLM2](config/generator.json) for exact licenses, revisions, memory and token limits. The full app uses the same loopback URL. Check worker pulse, semantic indexing and actual generation readiness under Evidence → Operations. Interrupt the native foreground process to stop the app and worker, then run `tools/postgres.sh stop "$PWD/build/local"` to stop the private cluster. The native cluster trusts its Unix directory owner. Compose uses peer authentication.

## What the tests showed

| Question | Local evidence |
|---|---|
| Can another company see the procedure? | The [two-company walkthrough](docs/demo.md) denied access to the other company, even for the same order number. |
| Does generation improve the next action? | Across [72 synthetic incidents](docs/results.md), text scored 67/72. Hybrid retrieval scored 71/72 with or without generation. The uncertainty interval included zero improvement, so text remains the default. |
| What happens after withdrawal? | The [recovery exercise](docs/recovery.md) blocked login until the current revocation ledger had been replayed. No revoked rows remained after restore. |
| How was Core 1.0 checked? | [109 Python checks](docs/evidence/reports/C12.json) and 12 web tests passed locally. [Bandit](docs/static.md) reported zero policy findings, with three documented low warnings visible when exceptions were disabled. |

The [engineering timeline](docs/timeline.md) records all twelve local checkpoints. Independent CI, security sign-off and operator trials remain pending. This repository contains a local demonstration only.

## Verify and contribute

[Contribution guide](CONTRIBUTING.md) · [Accessibility](ACCESSIBILITY.md) · [Code of conduct](CODE_OF_CONDUCT.md) · [Report a security concern](docs/security.md#reporting-a-security-concern)

From the prepared full environment run `make verify-core` for one complete offline regression or `make evidence` to repeat it and assemble `build/delaycue-evidence.zip`. Each starts a clean synthetic test database. The local helper wraps the same runner during milestone work. Never run the database tests directly against a persistent instance.

| Command | Checks |
|---|---|
| `make test-static` | After setup and setup-ai, check Bandit policy and audit all three exceptions offline. No model download required. |
| `make test-isolation` | Tenant, role, lease and connection isolation |
| `make test-memory` and `make test-knowledge` | Confirmed handoff, private chat, independent publication and withdrawal |
| `make test-retrieval` and `make test-rag` | Actual MiniLM, pgvector, constrained generation, fallback and validation |
| `make evaluate` | Frozen paired replay, safety and decision quality |
| `make test-recovery` | Revocation, purge timing and isolated encrypted restore |
| `make test-e2e` | Lexical employee journey, keyboard, responsive layout and accessibility |
| `make verify-core` | All milestone suites plus two-company generated browser demo and release denials |

Start a change with a failing case and a refusal case. Keep domain behavior shared between API, worker and evaluation. Add a migration instead of changing an applied one. Regenerate API types with `make contracts`, rebuild with `npm --prefix web run build`, and check the [mandatory inventory](ci/inventory.json) against the collected tests. Obtain independent review of any change to the protected plan. Keep the [original benchmark freeze](evals/frozen.json) and [security replay freeze](evals/frozen-1.2.json) intact. A changed trial needs a separate version. Do not commit model weights, session data, raw prompts, local volumes or secrets.

The [results card](docs/results.md) reports the security replay on 72 synthetic incidents. The interface retains the C09 version 1.1 measurements. Version 1.2 identifies the evaluation after SQL hardening. Both belong to Core 1.0. The exposed repeat and twelve related families limit the evidence. No human performance gain, independent CI pass, launch authority or real-world effect is established. Read the [separate verification controls](docs/ci.md) before interpreting a local pass. The release stops at C12.

## License

DelayCue’s original source code is available under the [Apache License, Version 2.0](LICENSE). The grant covers the original application, tests and tooling. It does not extend to the DelayCue name or logo, artwork, documentation or datasets. Third-party components and [model assets](docs/models.md) retain their respective licenses.
