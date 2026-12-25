# Bandit review · DelayCue Core 1.0

**All 20 findings have a disposition.** Changes to the application removed all 17 medium warnings. Three low warnings cover intentional operations and have individual rule-specific exceptions. They remain visible in a second scan. No directory, file, rule or severity was excluded from the recursive application scan.

| Bandit 1.8.3 scan of `src` | Python files | Code lines | High | Medium | Low | Errors | Rule exceptions applied | Exit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [Reproduced baseline](evidence/bandit-before.json) | 27 | 1,978 | 0 | 17 | 3 | 0 | 0 | 1 |
| [Current policy](evidence/reports/bandit.json) | 28 | 2,154 | 0 | 0 | 0 | 0 | 3 | 0 |
| [Current audit with exceptions disabled](evidence/reports/bandit-audit.json) | 28 | 2,154 | 0 | 0 | 3 | 0 | 0 | 1 |

The audit exit of 1 means Bandit found the expected three warnings. It would fail the local check if any finding appeared, moved or disappeared outside the exact reviewed set. Both scans use the same files. The additional file is [retrieval/queries.py](../src/delaycue/retrieval/queries.py). The baseline was reproduced on the previous Python tree with identical findings, errors and metrics. The reports retain locations and omit flagged source excerpts.

## Changes covering 17 medium findings

Locations below refer to the baseline under `src/delaycue/`. The [baseline JSON](evidence/bandit-before.json) distinguishes the two B108 findings on line 9 by column.

| Rule | Original locations | Count | Change and verification |
|---|---|---:|---|
| B104 | [`__main__.py`](../src/delaycue/__main__.py) line 12 | 1 | Native startup uses IPv4 loopback. Compose accepts one exact Docker hostname mapping, checks RFC 1918 membership and probes local ownership before binding a single address. An ambiguous mapping stops startup. The host publishes only `127.0.0.1:8761`. See [listener tests](../tests/listener.py) and [actual sockets after restart](compose.md). |
| B108 | [db.py](../src/delaycue/db.py) line 9, columns 64 and 79 | 2 | Test connections require a fresh owner-only mount with distinct source and restore directories. The active profile limits socket choices. Tests reject old paths, aliases, permissive directories and other targets. |
| B108 | [recovery.py](../src/delaycue/recovery.py) lines 17, 18, 31, 73 | 4 | Both sockets, the subprocess home, working and temporary directories and the encrypted archive use the private runner mount. The runner mounts it with mode 0700 and disables execution, device files and set-ID privileges. The encrypted file is created exclusively with mode 0600. See [recovery drill](recovery.md). |
| B608 | [recovery.py](../src/delaycue/recovery.py) lines 157, 158, 160 | 3 | Separate, fixed incident and submission queries compare revisions and bind tenant and row identifiers during removal. The real restore test checks quarantine, ledger replay and access after withdrawal. |
| B608 | [`retrieval/__init__.py`](../src/delaycue/retrieval/__init__.py) lines 52, 57, 78 | 3 | SQLAlchemy statements query the same materialized eligible set for lexical ranking, current version and count. The case, terms and identifiers remain parameters. C07 exercises tenant, role, case and approval boundaries. |
| B608 | [retrieval/index.py](../src/delaycue/retrieval/index.py) lines 96, 107, 110, 150 | 4 | Readiness, presence, vector search and validation use prebuilt statements. Inserts use the same metadata. Only integer 192 and 384 select prepared table expressions. Unknown dimensions fail closed. [Binding tests](../tests/hardening.py) and the pgvector generation and rollback tests cover both tables. |

The prior SQL fragments and table choices were internal. The scanner identified construction patterns. This review found no evidence that a request controlled an SQL identifier. Using fixed statements makes the constraint explicit and protects it against later changes.

### Retrieval comparison after C12

The earlier security replay on `4cb9561a` retained all 288 final actions and all correctness, citation and fallback decisions. Fourteen target ranks moved from first to second between the two independently seeded C12 runs. Eight were lexical, three were hybrid checklist and three were hybrid with generation. Top-three recall was unchanged. Mean reciprocal rank fell from 0.847 to 0.764 for text and from 0.949 to 0.907 for both hybrid methods. Vector-only mean reciprocal rank was unchanged at 0.815.

To isolate query behavior, a supplemental offline check used a single fresh synthetic corpus and the same procedure IDs for both implementations. The archived lexical, presence and 384-dimensional vector statements and the new queries ran against the same 72 eligibility snapshots with the corresponding non-owner identities. Lexical rows and scores, vector rows and scores, and fused top-three rankings matched exactly in 72/72 comparisons each. All 14 changed observations involved a lexical score tie for the target on that seed. Procedure IDs break ties and can differ across installations. This diagnostic is separate from the frozen C12 results. No threshold, label or scoring rule was changed.

## Three justified false positives

Each directive names one check on one statement. There are zero blanket suppressions. The underlying operations still require the following boundaries.

| Rule | Original → current line | Why the reported risk does not apply here | When to review again |
|---|---|---|---|
| B311 | [`domain/__init__.py`](../src/delaycue/domain/__init__.py) 54 → 55 | The fixed seed orders 31 fictional preparation durations consistently for both sites. Predictability is required. Session material and archive keys come from security libraries. [C01](../tests/test_C01.py) checks the exact fixture order. | Any use for secrets, access, unpredictable identifiers or real records invalidates this rationale. |
| B404 | [recovery.py](../src/delaycue/recovery.py) 7 → 9 | Importing subprocess enables an isolated PostgreSQL dump and restore drill. A closed selector permits only start, stop, dump or restore with fixed executable paths in read-only mounts. No HTTP or worker operation selects a program. | Recheck the bundled script, pinned utilities, runner permissions and any new operation. A compromised host is outside this lab's guarantees. |
| B603 | [recovery.py](../src/delaycue/recovery.py) 30 → 61 | The call starts on line 60. Bandit reports its argument list on line 61. The lists are fixed, the shell is disabled, the environment is restricted and the timeout is 60 seconds. Only restore receives bytes on stdin. The recovery path authenticates the local encrypted dump before launch. The archive header check alone would be insufficient. [C10](../tests/restore.py) exercises refusals, invocation settings and a real restore. | Reassess any new input source, parameter, executable, connection string, environment setting or archive origin. External archives are outside scope. |

## Repeat and inspect

From the repository root, after the native prerequisites in the [README](../README.md), run `make setup`, `make setup-ai` and `make test-static`. The [scanner lock](../requirements-static.lock) is separate from the application image. The focused check needs no model files. It writes to `build/reports/standalone/` so the archived C12 files stay intact. The [runner](../tools/isolated) uses an unprivileged user, a read-only source snapshot, no external network and no Docker socket. [The check](../tools/static_check.py) runs the following commands and verifies the results.

```sh
python -m bandit -q -r src -f json
python -m bandit -q -r src -f json --ignore-nosec
```

The final candidate is `ca829f073d83a630ff1720643099a63433e48956aab869ee7933a65a75d12e0b`. The Python source-list SHA-256 is `d0d114db3a9d9ec0d2b269f9e0b623f89a719eb48472d8bfc73366791d11ba6e`.

The [C12 manifest](evidence/reports/manifest.json) binds the two current reports to the candidate and regression run. The audit summary also records the normal report hash and Python source-list hash. Recompute the latter on GNU/Linux with the following command.

```sh
find src -type f -name '*.py' -print0 | LC_ALL=C sort -z | xargs -0 sha256sum | sha256sum
```

The [protected verifier](ci.md) checks for scanner errors, missing files, incorrect line counts, extra findings and unexpected exceptions. Changes to the exception files, scanner lock and test inventory require independent review. This local result covers application Python only. External CI, secret and advisory scans, image verification and independent review remain outstanding. **Promotion remains blocked.**
