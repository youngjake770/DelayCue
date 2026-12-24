# Local recovery drill

The recovery owner runs `make test-recovery` from the project root after the full native test and model prerequisites in the README. This runs C10 against disposable synthetic data. The active app, its volumes and its sockets are outside this exercise. The test requires PostgreSQL 17.12, pgvector 0.8.7, the pinned encoder, the locked Python AI dependencies including cryptography and an isolated runner with an empty private temporary filesystem.

## What happens

1. The drill creates reviewed guidance, a real pgvector index, a second 192-dimensional generation and a queued retry. Both generations and the open incident predate withdrawal.
2. The recovery process sends a custom-format PostgreSQL dump through a pipe to AES-256-GCM. It excludes sessions, chats, turns and quotas. An ephemeral key stays in process memory, separate from the private ciphertext file. The creation instant is authenticated. No raw dump, key or prompt belongs in a report.
3. After the backup, the source records a procedure revocation, removes a staff grant and disables a company. Its current records and removal ledger are the independent authority for this restore. The archive cannot approve itself.
4. The drill authenticates the backup before starting another PostgreSQL cluster on a private Unix socket in `/run/delaycue-test/restore`. The original uses its own socket in `/run/delaycue-test/source`. Neither accepts TCP. Both service roles in the new cluster start with login disabled. No app or worker runs there during restore.
5. The owner reads current permissions and the removal ledger from the locked source. Stale grants are invalidated. Revoked articles are scrubbed alongside recommendations, pending work and both index generations. Changed or deleted incidents and contributions are withheld. The new cluster records a replay event and enables service logins in the same commit. Missing or incomplete authority keeps both roles disabled.
6. The test uses the actual application and worker accounts. Old cookies, former members and disabled companies must fail. Switching back to the older generation must preserve the denial while unrevoked guidance remains searchable. The recovery cluster stops and its temporary disk disappears when the runner exits.
7. The drill advances the archive clock to just before and then exactly 24 hours after creation. At the deadline it removes the managed file and drops its key reference. A later clock rewind cannot reopen the archive. Read `build/reports/restore.json` for the simulated timestamps, counted derivative rows and measured wall time.

## Recovery isolation and scanner exceptions

The recovery owner uses the isolated runner. It mounts a fresh `tmpfs` at `/run/delaycue-test` with mode `0700`, owned by the non-root runner user. The mount disables execution, device access and set-user-ID behavior. Database connections check the mount, owner, permissions and canonical directory paths. The restore socket is available only to the test profile. An existing restore directory ends the drill. The encrypted archive receives mode `0600` in a new private subdirectory on that mount. These checks address B108 for both socket and archive handling.

The process helper accepts exactly four operations. Start and stop call the bundled PostgreSQL script for the fixed restore directory. Dump reads the source with `pg_dump`. Restore sends the authenticated archive to `pg_restore` over standard input. Every executable path and argument list is fixed. Python launches these commands with `shell=False`, a 60-second timeout and a minimal environment. The working directory, home and temporary directory all point to the private mount. No operation accepts caller-provided command flags, paths or connection strings.

Bandit exceptions B404 and B603 apply only to the subprocess import and launch in `src/delaycue/recovery.py`. The process boundary remains necessary for this PostgreSQL drill. The tests `test_recovery_command_selector_is_closed` and `test_recovery_process_uses_private_runner` check rejected inputs and the actual launch settings. The full restore test exercises the tools. Recovery compares incident and submission revisions with separate fixed SQL statements and binds each tenant and record ID when removing stale rows. This addresses B608 during replay.

See [the static analysis report](static.md) for the local rescan. The process exceptions still require independent review, including the integrity of the executables and runner mounts.

## If a check fails

Keep service accounts disabled and isolate the affected workspace. The recovery owner checks the current ledger and grant source, the migration set, the model manifest and both generation pointers. A missing authority, an authentication failure or an old backup requires a fresh trusted snapshot and a new isolated run. Escalate any surviving content to operations and engineering. Review overdue purge events before resuming. Never enable a login manually to work around replay.

The synthetic lab rotates its key on every snapshot. There is no persistent key escrow, separate disaster site, scheduled backup service or proof of physical media erasure. The local authoritative source must still be available. This drill tests logical deletion, rotation and isolated restore under those assumptions. It cannot recover a lost source and lost ledger together or revoke copies a person already saw.
