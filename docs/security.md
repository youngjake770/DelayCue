# Synthetic lab security and operations

Target applicable OWASP ASVS Level 2 controls for input handling, browser sessions, authorization, data protection, logging and configuration. This is a local exercise. External identity assurance, MFA, HTTPS at a real ingress, merchant key custody and independent testing remain unverified. **Anyone on the same computer can enter a simulated role.** Never attach real records or credentials. No support for privileged local adversaries or a compromised database administrator.

## Reporting a security concern

This policy covers the local Core 1.0 synthetic demo. Do not post vulnerability details, credentials, session material or reproduction steps in a public issue or pull request.

If **Report a vulnerability** is available on the [Security tab](https://github.com/youngjake770/DelayCue/security), use it to send a private report. Otherwise, [request a private reporting channel](https://github.com/youngjake770/DelayCue/issues/new) with the title “Private security contact requested” and no technical details. The request is public. Wait for a private channel before sending any details.

In private, include the affected revision, what you expected, the observed impact and a minimal example using only fictional data. Do not send passwords, tokens or raw transcripts. For a leaked credential, revoke it with its issuer immediately.

## Role matrix

| Path | Employee | Warehouse lead | Engineering | Auditor |
|---|---|---|---|---|
| R01, source, search | Site facts and own incident guidance | Site facts and team guidance | Read site facts | No |
| Case list and timeline | Reporter, current assignee or handoff participant | Team at site | Review only at site | No |
| Assign and act | Current owner, handoff to lead | Assign within team and act | No | No |
| Private chat and citations | Own session and authorized incident | Same | No | No |
| Submit or withdraw | Authorized own contribution | Same | No | No |
| Approve and retire | No | No | Independent only | No |
| Feedback | Displayed version for authorized incident | Same | Review only | No |
| Outcome confirmation, performance, export | No | No | Scoped review | No |
| Sanitized audit | No | No | Own company | Own company |

The server creates a random session and CSRF value at login. A separate, local-only login action rotates the old session. Cookies are HttpOnly and SameSite Strict. Loopback HTTP is the sole exception to secure transport. Origin and Host are exact matches and CSP disallows external resources. Grant revision, enabled company, expiry, ownership, scope and site are enforced before data use. Status bodies avoid reflecting private inputs. SQLAlchemy binds request values separately from fixed statement definitions. Requests use a small body limit, constrained fields and no query parameters. Limits operate per synthetic member. There are no credentials for merchants, user file paths, URL fetchers or outbound model tools. The only ingress is trusted setup plus a fixed validated fixture. The CLI denies non-Unix connection attempts. Peer authentication in Compose separates the installer and worker. The native development profile trusts the owner of a private socket directory.

## Abuse and control evidence

| Threat | Control and tests | Residual exposure |
|---|---|---|
| Forged tenant or direct object link | Forced RLS, composite keys, live principal, role and ID checks. tenant-boundary, role-boundary, pooled-connections | Local identity switch is a demo convenience |
| Credential or host data leakage | Source-only adapter, sanitized child environment, disposable offline Docker and allowlisted assets. real-input-denied, environment-boundary | The person running setup controls the host and Docker daemon |
| Stale or corrected evidence | Two clocks, freshness, linked revisions, no carried-forward positive result. time-integrity, stale-feed | Fixtures cover one site per tenant |
| Lost update and queue replay | Revision check, unique episode, atomic event and job, expiring leases and dead letters. case-lifecycle, handoff, pooled-connections | Bound by local Postgres durability |
| Chat leakage | Role and session predicates, whitelisted vocabulary, maximum eight turns, separate confirmation. chat-reset | An authorized participant can manually copy visible material |
| Unreviewed advice | Distinct reviewer, scoped fixed checklist, immutable editions, SQL eligibility before ranking, citation recheck. independent-review, lexical-reuse, withdrawal | An independent engineer still needs to validate real procedures |

## Listener, storage and SQL checks

Code changes addressed all 17 medium findings. With the three documented line-specific exceptions in place, the local Bandit 1.8.3 rescan reported zero findings. The audit that ignores those exceptions reported three low findings. [Static analysis](static.md) records the evidence. Independent verification and approval of the exceptions remain pending. Promotion stays blocked.

| Rule | Local control | Regression evidence |
|---|---|---|
| B104, one listener | Native mode binds to `127.0.0.1`. Compose publishes only `127.0.0.1:8761`. Inside Docker, the service checks the synthetic profile, non-root UID, Docker marker, hostname and database socket. It requires one exact `delaycue-app` mapping in `/etc/hosts` and confirms that its private IPv4 address belongs to a local interface. An ambiguous or invalid mapping aborts startup. | `tests/listener.py` checks rejected addresses, profile mismatches and the direct health probe. |
| B108, six temporary path findings | The test sockets and encrypted archive use a private owner-only mount. Connection checks reject shared directories, path aliases and sockets outside the active profile. | `tests/hardening.py` and [recovery](recovery.md) cover directory ownership, isolation and archive handling. |
| B608, ten SQL construction findings | The retrieval layer uses fixed SQLAlchemy expressions over the materialized eligible set. Only integer dimensions 384 and 192 select prebuilt embedding statements. Query terms, vectors, case IDs and versions are bound values. Restore uses separate fixed statements for incidents and submissions. | `tests/hardening.py` checks statement bindings and dimension rejection. C07 checks both generations. C10 checks replay. |

The three exceptions are intentionally narrow. B311 applies to a seeded shuffle of fictional preparation times in the fixture generator. Session tokens and backup keys use separate security libraries. B404 and B603 cover the [fixed recovery commands](recovery.md). A change to fixture randomness, the command selector, executable source or input handling requires a fresh review.

## Operating boundaries

The application owner handles session faults by invalidating grants, rotating identities and checking scope before reopening. The operations owner pauses the worker if retries grow, inspects sanitized audit actions, contains the impacted company and reproduces against fresh fixtures. Engineering investigates disputed checks and suspends unsafe sources immediately. Recovery is a separate role. Follow [retention](retention.md) for purge deadlines. Report a missed deadline as an incident, even if reads were denied. Never copy a raw transcript into a ticket.

References include [ASVS](https://owasp.org/www-project-application-security-verification-standard/), [OWASP tenancy](https://cheatsheetseries.owasp.org/cheatsheets/Multi_Tenant_Security_Cheat_Sheet.html), [row security](https://www.postgresql.org/docs/17/ddl-rowsecurity.html), [RAG](https://cheatsheetseries.owasp.org/cheatsheets/RAG_Security_Cheat_Sheet.html) and [pipeline security](https://cheatsheetseries.owasp.org/cheatsheets/CI_CD_Security_Cheat_Sheet.html).

## Search isolation

The encoder never loads executable model code from a contributor. Its ONNX and tokenizer bytes must match the pinned local manifest. The only shared model state is verified public weights. There is no shared response cache. A per-company epoch changes when visibility, clock, index selection or availability changes. A tenant-scoped join restricts eligible parents before keyword or exact vector ranking. C07 exercises an unauthorized nearer result and another employee without the case. Vector outage is a deliberate engineering-only simulation. It cannot alter authorization or eligibility. The text path needs the same evidence. Unverified membership blocks the next access even if the caller retained the URL.

## Revocation and containment

Company suspension invalidates all company sessions and stale service grants. A role change or membership loss changes the actor's grant revision and destroys that actor's private turns. Worker row visibility requires a live lease, valid membership revision, tenant binding and an unexpired claim. Setting a company name by itself does not grant access. The only unscoped worker interfaces claim a job, maintain synthetic retention and record a heartbeat. Do not issue privileged SQL from a worker.

The answer release read revalidates live permissions. While a recommendation is on screen the browser checks it again every three seconds, hides it on lost visibility and expires it after a minute. An offline or invalid response removes the actionable display. This does not recall information already seen or copied. Exports are generated in memory. Files saved outside the service cannot be erased by the service.

An engineer can simulate a vector outage in Evidence → Operations in the full profile. Restore vector search, check the heartbeat, examine scoped lag, retries, warnings, abstention count and request p95, then recheck a known synthetic source. Record an incident if managed deletion misses its deadline. Restore access only after checking the authoritative ledger, the grant revision and both index generations. Log only correlation IDs, timestamps, versions and outcome categories. Do not include prompts, employee prose or identifiers in a public report.

## Evidence for the remaining boundaries

| Asset or flow | Failure considered | Evidence and residual risk |
|---|---|---|
| Approved text → step vectors | A nearer forbidden document, changed generation or stale lease wins | C07 and C12 check scoped exact search, generation fencing and rollback. Small synthetic corpus. |
| Authorized facts → local inference → display | Untrusted text supplies a tool call or a source is revoked in flight | C08 tests eight corruptions, hostile text, model loss and concurrent membership or procedure changes. The grammar covers one workflow. |
| Ratings → performance → CSV | Duplicate evidence or a tiny cohort exposes staff activity | C06 checks distinct episodes, corrected outcomes and suppression. Files saved by an authorized person leave the service boundary. |
| Encrypted archive → isolated restore | A revoked procedure becomes readable again | C10 requires current authority before service login, then checks active and inactive generations. No external key escrow. |
| Source → build → reports | Stale or silently incomplete success is treated as authorization | C12 binds local test names and hashes. Promotion requires [independent CI](ci.md) and independent review of the [scanner exceptions](static.md). |
| Real credentials or store reads | An apparent approval enables live data | C01 and C12 test unconditional rejection, including synthetic review metadata, dequeue, shadow, reconnect and commit. No live transport exists. |

If the local database or host is suspect, stop both runtime processes, preserve only scoped diagnostic records, isolate the machine and invalidate all sessions before any further exercise. Local sessions rotate at sign-in. Rotate the separate test archive key by creating a fresh snapshot and expiring the old copy. There is no merchant key store. Synthetic review metadata is a pure equality and freshness exercise. No result is a capability.
