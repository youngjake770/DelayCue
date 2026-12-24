# Runtime boundaries

```text
Browser on 127.0.0.1:8761
  | same origin, HttpOnly + CSRF
FastAPI / SQLAlchemy (dc_runtime) ---- PostgreSQL 17 through private socket
  | typed projection                     | forced row policies
Validated fixture adapter (bootstrap)    | leased outbox
                                     Worker (dc_worker)
```

One site per synthetic company. Company is the security partition and its site scope is immutable. The application receives no tenant selector in case commands. An opaque, random session argument is bound transaction-locally. Only a digest is retained in the grant table. Function-based lookups derive current company, actor and role with live membership revision. Pool rollback clears bindings. The worker claims opaque leases without general queue browsing. It sets transaction context from the claim, checks grants again at commit and retries up to three times. The dispatch role is trusted service code. PostgreSQL custom settings alone cannot defend against arbitrary SQL in a compromised worker. Runtime logins own no tables.

| Migration | Grain, key and purpose | Retention class |
|---|---|---|
| Bootstrap and 001 | revisions by file digest, Alembic head, singleton install and worker pulse | Installation |
| 002 | company per site, member per tenant and actor, grant per session digest, rate window per actor, audit per tenant and correlation UUID, shipment per tenant and UUID with local unique external number | Access, audit and shipment |
| 002b | dc_job per tenant, operation and opaque target, unique transient lease | Queue |
| 003 | Fact per tenant, shipment, source and revision. Prior ID links corrections. Event, receipt and watermark are instants. Site follows immutable tenant mapping | Shipment |

## Pickup decision

The only adapter validates the closed pair of synthetic sites and seeds with 41. The rule uses the latest received revision at the chosen instant, including corrections whose observation precedes another event. The read model recomputes from immutable facts. The demo clock and last successful sync are isolated simulation inputs. The two sites compare completed ground work at the unpicked stage in their own 56-day window. A forecast is a rule comparison in minutes. It says nothing about probability or financial loss. Sort active cases by earliest useful action time, then oldest reported time and opaque ID. A feed gap remains distinct from a confirmed breach.

| Migration | Grain and scope | Retention class |
|---|---|---|
| 004 | Incident by tenant and opaque UUID, unique shipment and episode kind. A revision per confirmed event | Case |
| 004a | Local manifest and scan flags on the shipment, never a write to an order | Shipment |
| 004b | Private conversation per grant and case, ordered minimized turns | Chat |

The synthetic order summary can omit a second reference. Manifest facts appear in the case independently of the question. Confirmed observations require a separate action and become events, while a request for help changes only sanitized, short-lived working state and access records. A handoff is editable and keeps its original deadline. The signed-in employee cannot turn a private chat turn into a verified acceptance. Deadlines follow the site clock. A clock advance sweeps due work in the update transaction, so the timer also fires after the initial queue lease is complete. A list never gives implicit permission to open a case by ID. The API and worker call the same domain service.

## Reviewed guidance

| Migration | Grain and purpose | Retention class |
|---|---|---|
| 005 | A private submission per author and incident, one independent decision per submission revision, one reviewed procedure per code and edition | Contribution and reviewed knowledge |
| 005b | One display per viewer, incident and version. One feedback record per rating on that display | Outcome events |

The reviewed checklist is deliberately narrow. The employee's private prose never becomes the published text. The engineer checks the manifest and admission record plus a single-parcel counterexample and selects a vetted procedure. A different scope needs a new review. Every search restricts company, current grant, validity window, workflow, parcel count, scan count, carrier, issue class, unresolved case, remaining deadline and source freshness before ranking. The citation endpoint repeats a visibility check. A staff member who contributed a procedure or reviews it can inspect their published version. Other readers need a relevant, current display. A client can remember what it already saw. New reads after suspension or withdrawal cannot recover the version.

## Performance records

Migration 006 keeps append-only usage events per tenant, incident, edition, action and correction revision. The SQL trigger deduplicates display, attempted use, helpfulness, failed check, reopening and escalation. An employee's Worked response counts as an attempt. Only a separate verification changes the last known outcome. Performance totals use distinct episodes and withhold cohorts below five attempts. The separate intake denominator counts ask requests, with suppression below five distinct cases. A restricted engineering review can inspect an individual case to verify it. CSV contains only aggregate numeric columns plus controlled source and time. No performance data flows to an authorization or ranking decision.

[Migration 010c](../migrations/010c.sql) adds an optional closure revision to each verified resolution. The foreign key binds it to an event on the same tenant and incident. It shares the usage event’s retention and deletion rules. The median includes only cases still resolved at the reviewed closure, with a recorded resolution between the attempt and verification. Unlinked reviews remain in the outcome counts.

## Retrieval storage

Migration 007 bootstraps pgvector with the installation owner. It keeps a generation per tenant and revision space, a stable step ordinal per procedure edition, a content digest per step, and separate 384 and 192-dimensional embedding tables keyed by generation and chunk. The second space is a migration exercise. The default remains the pinned 384-dimensional encoder. These are reviewed-knowledge derivatives. Removing a parent from service invalidates all generations. Migration 007b provides a tenant-only operations summary plus an authenticated availability switch. No employee query, raw chat or private submission is persisted in these tables.

## Recovery state

Migration 009 adds the trusted service symptom to the shipment. Migration 010 records a removal by tenant and version separately from procedure text. It persists trigger, deadline, completion and overdue state. Only code, edition and necessary redacted metadata survive the active-content sweep. The scheduling function processes a bounded batch of pending removals and expires retired records independently of the original contributor's account. Migration 010b invalidates sessions at grant changes, tracks scoped service errors without payloads and fences worker row access with a live lease. The backup drill runs on a different socket inside the offline gate. It begins with login disabled on both service roles.

## Diagnostic records and boundaries

| Migration | Key and contents | Handling |
|---|---|---|
| 006 | help_request by tenant and UUID, incident, time and matched/escalated flags | Outcome schedule, parent erasure and purge. No question text. |
| 008 | inference_trace by tenant and UUID, optional parent version, selected mode, model revisions, elapsed milliseconds, decision time and result category | Engineering reads only. Ninety simulated days at most or earlier purge. |
| 010 | removal by tenant and retired version, deadline, cause, completion, edition and overdue flag | Minimal recovery authority for the synthetic installation. Excluded from shared search. |
| 010b | runtime_error by tenant and UUID, wall timestamp | Engineering count only. No text or personal payload. Retained for this installation. |

The fixed installation, migration digests, heartbeat and revision pointer are infrastructure state. They expose no case details. The company key also fixes a single site. Catalog ownership, cross-company bootstrap and the isolated recovery drill require a separate privileged role. In Compose the bootstrap service ends before either non-owner service starts. Native mode and the regression runner rely on the owner of a private Unix socket directory.

The [model manifests](models.md) identify read-only public artifacts. No private record enters model weights. The [synthetic paired decisions](evidence/reports/decisions.json) preserve method, family, action, safety flags and elapsed time. They exclude question text. Only a restricted engineering view receives the scorecard. The Compose image contains the bundled C09 summary in config/scorecard.json. A full native run reads the most recent local replay when available. Hardware timings vary between runs.
