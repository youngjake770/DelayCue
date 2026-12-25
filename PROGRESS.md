# DelayCue Core 1.0 · local execution log

### C01 · 1

Inspected clean kit, matching prompt, artwork, helper and all three helper tests (passed separately). Created progress, acceptance, requirements.in and hash lock. No inherited state.

Source `2ef94830b3195994ed93b63369c259c498b50d285c3d9a229fe7b8a29181c8d5` · schema `none` · models None · lexical. Next tests/test_C01.py then python tools/delaycue_steps.py verify C01

### C01 · 2

Built locked web UI and Python packages, PostgreSQL 17.12, branded assets, socket-only database bootstrap, health and heartbeat worker. Initial boot tests failed at import before implementation.

Source `59786b97c924ee9fdd93d4f3fa8e4dfba91c216bc5a751ace5458c79475a915c` · schema `migrations/001.sql` · models None · lexical. Next tools/isolated and tests/test_C01.py via make gate-C01

### C01 · 3

tools/check and gate.py ran 12 tests in disposable Docker with only loopback and read-only source. Repeated bootstrap preserved the installation. Synthetic-only ingress tests passed.

Source `9abc2f1eadc86f271168a19df9262ea5f8cf8d36f2d8d2670176820a6b21c3c4` · schema `migrations/001.sql` · models None · lexical. Next Run python tools/delaycue_steps.py verify C01 and inspect build/reports/C01.json

C01 local gate passed at `9abc2f1eadc86f271168a19df9262ea5f8cf8d36f2d8d2670176820a6b21c3c4`. See [acceptance](docs/acceptance.md).

### C02 · 1

Wrote tests/test_C02.py and support.py (initial missing identity import). Added migrations/002.sql with forced row security, scoped memberships and isolated non-owner request and worker logins.

Source `ffafb23356d3b042c257d929dcc715a6421df2f2bb681a714ad7c5e736501c6a` · schema `migrations/002.sql` · models None · lexical. Next src/delaycue/identity and API, test_sessions via make gate-C02

### C02 · 2

Added server sessions, csrf, role checks, rotated credentials, audited access, retention matrix and UI switcher. Verified C01 container assets and peer protection in Compose.

Source `4c774c94de01c09e2dc460d3ef8fee55da98ee650d7aef8823e80a65ffaea796` · schema `migrations/002.sql` · models None · lexical. Next tests/jobs.py and tests/test_C02.py via make gate-C02

### C02 · 3

All six role, cross-tenant, connection rollback, atomic job, lease expiry and retry tests passed. Added automatic grant revision bump on role or access change. No external review.

Source `7017941554364d93345292198c21fa673133d6afa44d5494b312b6ed3448b546` · schema `migrations/002b.sql` · models None · lexical. Next Inspect build/reports/C02.json after python tools/delaycue_steps.py verify C02

C02 local gate passed at `7017941554364d93345292198c21fa673133d6afa44d5494b312b6ed3448b546`. See [acceptance](docs/acceptance.md).

### C03 · 1

Added migrations/003.sql, validated fixtures/sites.json and deterministic event replay in domain. Test initially failed importing seed. UTC event and received time gate linked revisions, 31 comparables per tenant.

Source `2923cb7b5487a869484ff911e2d44f7acc7db5638c921f7110dab4ed47750b56` · schema `migrations/003.sql` · models None · lexical. Next domain/rule.py and test_C03.py via make gate-C03

### C03 · 2

domain/rule.py pure checks passed six examples including freshness, holiday and fallback branches. Added API and calculated scenario.

Source `43c4268db8258e8305ab885a3d973a07e8c67401cfe40a6ab454386991f736ab` · schema `migrations/003.sql` · models None · lexical. Next web/src and tests/test_C03.py via make gate-C03

### C03 · 3

Nine isolated domain and API tests passed on computed A and B, including stale feed and restoration. Added actual Chromium switch and recovery test, UI build comparison and database reseed per suite module.

Source `098a59c96bb5ac6d2609008e9b463fcd75962adc118539d38d87d0c4113caa84` · schema `migrations/003.sql` · models None · lexical. Next Verify UI in tests/test_C03.py with python tools/delaycue_steps.py verify C03

C03 local gate passed at `5063cb238481ca012b107eb9068e6e1084fa4717c5230b3d159b143495611f15`. See [acceptance](docs/acceptance.md).

### C04 · 1

Added shipment scenarios and initial failing shift-change tests, case form and schema in progress. Incident and entry permissions follow the current assignee and lead, independent of chat.

Source `176ea351726744df502fd0f61b13df6f59c59f96cb8828fb0632912c2d29b69c` · schema `migrations/004a.sql` · models None · lexical. Next src/delaycue/api/cases.py and test_shift_change via make gate-C04

### C04 · 2

Integrated read-only tools, question handling, manual handoff and clock sweep. Added OpenAPI wire type generation and static compatibility checks. UI and role tests under integration.

Source `0d59a8175b1a812efc099bcebaf157f689cb53a4fa8062af6d690371aca787a1` · schema `migrations/004b.sql` · models None · lexical. Next make contracts then make gate-C04 with tests/chat.py and tests/cases.py

### C04 · 3

Seven isolated tests passed across chat expiry, handoff and case lifecycle. Aligned generated response defaults with the TypeScript checks. Fresh production bundle built.

Source `8cb63537d21771da1d586271457ad98ac44cc58271d52ed1722c452a69b841ec` · schema `migrations/004b.sql` · models None · lexical. Next Inspect build/reports/C04.json from python tools/delaycue_steps.py verify C04

C04 local gate passed at `8cb63537d21771da1d586271457ad98ac44cc58271d52ed1722c452a69b841ec`. See [acceptance](docs/acceptance.md).

### C05 · 1

Defined private opt-in submission and fixed public checklist contract. Added red lexical tests, scoped candidate SQL and suggestion to feedback bindings. Review source remains separate from shared text.

Source `a5fa0ba0aaa00d7e386257174769ee74490f95a652094acd13779ed6d5032d73` · schema `migrations/005b.sql` · models None · lexical. Next knowledge/store.py, tests/review.py and make gate-C05

### C05 · 2

Added migrations/005.sql and 005b, separate contribution, review and version records. Reviewer publication writes only the vetted checklist. The app links feedback to an actual display.

Source `b9b7071e2d34691f4d1861285350e5874a1bb9924893db3de397eec774c9bfe6` · schema `migrations/005b.sql` · models None · lexical. Next tests/test_C05.py through make contracts and make gate-C05

### C05 · 3

Six isolated tests passed including pending, separate reviewer, lexical reuse, wrong scope, revocation and safety suspension. Fixed denied review locking by rolling back before writing audit. Rollback retires to a safe no-advice baseline.

Source `fa1381238aad566c9469949da1f0ba4bc828ea201fdd5634e2e61541080dc699` · schema `migrations/005b.sql` · models None · lexical. Next Check build/reports/C05.json with python tools/delaycue_steps.py verify C05

C05 local gate passed at `fa1381238aad566c9469949da1f0ba4bc828ea201fdd5634e2e61541080dc699`. See [acceptance](docs/acceptance.md).

### C06 · 1

Wrote the 12-episode reconciliation test and append-only usage and request records. Each episode and edition counts once, corrections have contiguous revisions.

Source `d15dbae31e0729ad87af3f9fc34a1e4b8689b722e05aa1be35e4cfe3517a9a43` · schema `migrations/006.sql` · models None · lexical. Next src/delaycue/memory/performance.py then test_fixture_and_correction via make gate-C06

### C06 · 2

tests/test_C06.py measured 9/10 verified resolved with 10/12 coverage. Correcting one outcome gave 8/10 at 10/12 coverage. Duplicate attempts and stale revisions did not change totals.

Source `3987c135eb7c3155be962ebf6b7f694f0b842861c2cb536d35f39d0c7b859f0b` · schema `migrations/006.sql` · models None · lexical. Next tests/memories.py privacy check with make gate-C06

### C06 · 3

Four isolated tests passed. Added Reports.tsx with separate engineer adjudication, denominator reporting and restricted CSV plus sanitized audit. Small cohorts stay suppressed.

Source `3987c135eb7c3155be962ebf6b7f694f0b842861c2cb536d35f39d0c7b859f0b` · schema `migrations/006.sql` · models None · lexical. Next Check build/reports/C06.json via python tools/delaycue_steps.py verify C06

C06 local gate passed at `3987c135eb7c3155be962ebf6b7f694f0b842861c2cb536d35f39d0c7b859f0b`. See [acceptance](docs/acceptance.md).

### C07 · 1

Installed CPU ONNX Runtime, tokenizers and numpy from a separate hash lock. Encoder setup pins the public Apache-2.0 MiniLM revision. Initial pgvector suite failed before encoder implementation.

Source `2432cad70f32ecd6514403067204c3670915a31f644f17078ee7b4a6ef736244` · schema `migrations/006.sql` · models config/encoder.json · generation 1. Next tools/encoder.py verification and make gate-C07

### C07 · 2

make models-prepare verified the encoder and tokenizer. Added lexical, exact cosine and fused channel selection, worker dispatch and authorized outage controls. Smoke data includes a closer cross-tenant item.

Source `0eeafc00030ae9f728597aff561dc593d45f764285802c1d39b3863ce5aae6a1` · schema `migrations/007b.sql` · models config/encoder.json · generation 1. Next tests/search.py and tests/indexing.py via make gate-C07

### C07 · 3

Nine isolated checks passed, including upgrade catalog, encoder corruption and budget, six eligible procedures, two paraphrases, standby dimension and rollback, revocation and stale feed. Smoke timings recorded separately.

Source `d00f9ba1c9513ba64f04fd7203a6ce9a938b35838341a663ea913ceff1490935` · schema `migrations/007b.sql` · models config/encoder.json · generation 1. Next Confirm build/reports/retrieval-smoke.json via python tools/delaycue_steps.py verify C07

C07 local gate passed at `d00f9ba1c9513ba64f04fd7203a6ce9a938b35838341a663ea913ceff1490935`. See [acceptance](docs/acceptance.md).

### C08 · 1

Failing real generation and claim grammar tests written. Grounding now binds one approved step to two verified facts, expected observation and stop condition. No raw question or customer identifier enters model context.

Source `3fc4fa94bee77c5d3253992cfb30696ab2c62e550d0b00e081cf43e793de70bb` · schema `migrations/008.sql` · models config/encoder.json + config/generator.json · generation 1. Next assistant/model.py, grounding.py and tests/test_C08.py via make gate-C08

### C08 · 2

Implemented two-transaction buffering, fresh grant/version and chat checks, integrity-checked step rendering, local structured inference and minimized traces. Deterministic response stays independently validated.

Source `54929444d14d4f5bbc4d847683392f057abab56ee5525b24de0d06e2bd106e5d` · schema `migrations/008.sql` · models config/encoder.json + config/generator.json · generation 1. Next tests/validation.py and tests/generator.py via make gate-C08

### C08 · 3

Ten checks passed, one exposed excessive abstention on a fully supported development question. Clarified both fact requirements and response mode. Five additional development probes selected grounded answers. Verification retains the original failure as a regression test.

Source `6740569648d662c6719fd4cc4132cf3520b0edcec66d3f9d0f32ae408323f04b` · schema `migrations/008.sql` · models config/encoder.json + config/generator.json · generation 1. Next Recheck tests/test_C08.py real model output via python tools/delaycue_steps.py verify C08

C08 local gate passed at `6740569648d662c6719fd4cc4132cf3520b0edcec66d3f9d0f32ae408323f04b`. See [acceptance](docs/acceptance.md).

### C09 · 1

Predeclared 72 paired decisions in 12 family clusters, limits and tie rule. Locked data, corpus, policy, runtime manifests, model integration and scoring before measuring held-out results.

Source `ab7d7963a6269878f745806d48078dcd64fb6f950414908b9970860e8db0a8b3` · schema `migrations/009.sql` · models config/encoder.json + config/generator.json · generation 1. Next evals/replay.py and tests/test_C09.py via make evaluate

### C09 · 2

Run 1.0 stopped when a reference to the word address hit a false-positive privacy screen. Preserved digests, fixed validation and froze 1.1, reusing the same exposed set. All 288 paired observations complete. A 67/72, B and C 71/72, V 66/72. No mandatory misses.

Source `478bfc9447a4a253762a05372904c24ae983fb0c7a40f119c5ab6fc3028963c9` · schema `migrations/009.sql` · models config/encoder.json + config/generator.json · generation 1. Next docs/results.md from python tools/card.py and decision-record via make gate-C09

### C09 · 3

Retained A because the paired family interval spans zero. Added machine results card, 12-family errors, fixed-evidence checks and six decision records. Reported costs in CPU units. Human review pending.

Source `478bfc9447a4a253762a05372904c24ae983fb0c7a40f119c5ab6fc3028963c9` · schema `migrations/009.sql` · models config/encoder.json + config/generator.json · generation 1. Next Run python tools/delaycue_steps.py verify C09 and inspect build/reports/evaluation.json

C09 local gate passed at `478bfc9447a4a253762a05372904c24ae983fb0c7a40f119c5ab6fc3028963c9`. See [acceptance](docs/acceptance.md).

### C10 · 1

Added grant and company changes invalidating sessions, a server recheck for each displayed recommendation, offline and in-flight withdrawal tests. Verified earlier C08 denial paths. First collection failed before recovery code.

Source `75d8eb8d634a3a269a6a49b10153e62c2e7c2d1c8621e829a12b67575aea5444` · schema `migrations/010b.sql` · models config/encoder.json + config/generator.json · generation 1. Next Check tests/access.py and tests/test_C10.py via make gate-C10

### C10 · 2

Initial access tests passed on open connections, company suspension and downgrade. Added current lease checks to worker context, an active recommendation recheck in web/src/Case.tsx and purge/restore integration tests.

Source `0980bea7ab02f79777a6a3bf9c261b3d58d03d72c64e1f78bce7fb5bc7cb89d0` · schema `migrations/010b.sql` · models config/encoder.json + config/generator.json · generation 1. Next tests/purge.py and tests/restore.py via make test-recovery

### C10 · 3

Measured zero active copies, two-minute removal, five-minute expiry and intentional six-minute delay with one overdue alert. Restore replay blocked both runtime logins before the ledger. Adjusted the positive remaining-index query to terms in the sanitized vocabulary.

Source `e0433b8c4d1eca5e9f45ee229ab19953f45df9930ca3c1e5a064b90d6db53ea0` · schema `migrations/010b.sql` · models config/encoder.json + config/generator.json · generation 1. Next Verify build/reports/purge.json and restore proof via python tools/delaycue_steps.py verify C10

C10 local gate passed at `e0433b8c4d1eca5e9f45ee229ab19953f45df9930ca3c1e5a064b90d6db53ea0`. See [acceptance](docs/acceptance.md).

### C11 · 1

Started real browser exercise with a journey through separate employee, engineering and colleague sessions. Initial 390px screen loaded and offline recovery passed. A control-label heuristic raised an issue for review, adding axe-core checks on the rendered accessibility tree.

Source `6d1e172df5896048023fbb043754ee52e24c83f1d9cdc1f4f41e72f6504c2afe` · schema `migrations/010b.sql` · models config/encoder.json + config/generator.json · generation 1. Next tests/journey.py, tests/test_C11.py and make gate-C11

### C11 · 2

tests/journey.py passed in Chromium with separate browser profiles. tests/test_C11.py passed touch, focus, keyboard, error recovery and six viewport widths. Axe returned zero violations in the two inbox checks. Added explicit assertions and a 2× visual zoom check for the gate.

Source `0d90eb793c9eb3d58034bcdde9a22279b3d59f80a2d5ffb8eee0d43a5d53e7bd` · schema `migrations/010b.sql` · models config/encoder.json + config/generator.json · generation 1. Next Review docs/demo.md and docs/operator-exercise.md then run C11

### C11 · 3

docs/demo.md and docs/operator-exercise.md include dispute and revocation. No authorized human reviewer available. Independent usability, human outcomes and adoption remain unverified.

Source `0d90eb793c9eb3d58034bcdde9a22279b3d59f80a2d5ffb8eee0d43a5d53e7bd` · schema `migrations/010b.sql` · models config/encoder.json + config/generator.json · generation 1. Next Run python tools/delaycue_steps.py verify C11 then tests/test_C12.py

C11 local gate passed at `0d90eb793c9eb3d58034bcdde9a22279b3d59f80a2d5ffb8eee0d43a5d53e7bd`. See [acceptance](docs/acceptance.md).

### C12 · 1

make evidence passed 95 pytest checks across 37 named suites plus 12 web tests on a fresh offline database. tests/journey.py observed both companies, real local generation, offline checklist, revocation and denial after restoration. tests/replacement.py exercised the CLS standby and rollback. Verified actual native make demo-rag readiness and final Compose UID and socket checks.

Source `63c572423afb121cf0e05aca19c89307a47f865a99af0293a2bde3558d77b910` · schema `migrations/010b.sql` · models config/encoder.json + config/generator.json · generation 1. Next Inspect tests/promotion.py, ci/verify.py and docs/static.md for C12.2

### C12 · 2

Verified tests/promotion.py and tests/test_C12.py refusal of stale, changed, incomplete and substituted results. Isolated restore again kept the ledger mandatory. Actual independent CI remains unverified. Local Bandit 1.8.3 reported 17 medium and 3 low findings after two corrections. See docs/static.md and docs/ci.md. Promotion blocked.

Source `63c572423afb121cf0e05aca19c89307a47f865a99af0293a2bde3558d77b910` · schema `migrations/010b.sql` · models config/encoder.json + config/generator.json · generation 1. Next Inspect README.md, docs/handoff.md and tools/evidence.py then run python tools/delaycue_steps.py verify C12

### C12 · 3

Checked README and operator protocols, approved PNGs, real screenshots, evaluation card and digest-matched evidence ZIP. Two-model offline bundle separately verified. Final helper repetition required on this exact snapshot. No further release activity.

Source `63c572423afb121cf0e05aca19c89307a47f865a99af0293a2bde3558d77b910` · schema `migrations/010b.sql` · models config/encoder.json + config/generator.json · generation 1. Next Run python tools/delaycue_steps.py verify C12 and close with the sanitized local handoff

C12 local gate passed at `63c572423afb121cf0e05aca19c89307a47f865a99af0293a2bde3558d77b910`. See [acceptance](docs/acceptance.md).

## Original C12 close before security maintenance

All 12 milestone gates passed locally on their recorded snapshots. The complete C12 repeat ran 37 suites with 95 pytest checks and 12 additional web tests on `63c572423afb121cf0e05aca19c89307a47f865a99af0293a2bde3558d77b910`. Verified receipt, per-test inventory and report digests. The source and offline model archives are separate.

Independent CI, scan clearance and human review remain outstanding. See [handoff](docs/handoff.md) and [acceptance](docs/acceptance.md). **Stop.** No merchant connection, deployment or further release is authorized.

## C12 reopened for local security maintenance

Only Core 1.0 changed. The previous close and its scan describe the prior candidate. Reproduced all 20 findings from the same Python inputs. The [baseline metadata](docs/evidence/bandit-before.json) preserves both locations on the repeated line.

### C12 · 1

Replaced broad listener binding, shared runner paths and formatted SQL. Rebuilt Compose and confirmed restart, authentication boundaries, runtime parity and the numeric listener. Focused PostgreSQL, retrieval and browser checks passed. Preserved the original benchmark and locked the exposed security replay separately.

Source `4cb9561a8211421b119dbed205b47ec9312e12d6005907104a76e02a02d95b57` · schema `migrations/010b.sql` · models config/encoder.json + config/generator.json · generation 1. Next Validate both Bandit modes, the refusal tests and exact C12 inventory.

### C12 · 2

The isolated Bandit 1.8.3 policy passed. The audit mode confirmed only B311, B404 and B603. Targeted static, policy, fixture and freeze tests passed. Collection retained all 95 prior pytest nodes and added 11 cases. External checks and approval remain outstanding.

Source `4cb9561a8211421b119dbed205b47ec9312e12d6005907104a76e02a02d95b57` · schema `migrations/010b.sql` · models config/encoder.json + config/generator.json · generation 1. Next Check handoff and evidence, then run the complete offline regression on the same snapshot.

### C12 · 3

Included both Bandit outputs in the fresh-run manifest and checked run identity during packaging. Reviewed C12 commands and evidence paths. Recheck the two-company demo, both models, recovery, accessibility and denial controls.

Source `4cb9561a8211421b119dbed205b47ec9312e12d6005907104a76e02a02d95b57` · schema `migrations/010b.sql` · models config/encoder.json + config/generator.json · generation 1. Next Run python tools/delaycue_steps.py verify C12 and regenerate the local handoff from its receipt.

## Closed after Bandit maintenance

C12 passed locally on `4cb9561a8211421b119dbed205b47ec9312e12d6005907104a76e02a02d95b57`, run `8995e9f3ce3a489e814c658266595317`. All 106 pytest checks in 37 suites and all 12 web tests passed. The [scan review](docs/static.md) accounts for 17 code remediations and three specific exceptions, with zero findings under normal policy. Verified the full C12 inventory, scan coverage, [manifest](docs/evidence/reports/manifest.json), original evaluation controls and the replay decisions. See [acceptance](docs/acceptance.md) and the [updated handoff](docs/handoff.md).

**Stop at Core 1.0.** Independent CI and review remain outstanding. No connected use, deployment or later release is authorized.

## Core 1.0 maintenance · C12 reopened

### 1 · Reproduce two operator issues

On `490e0e19e0daeb8b390f5833acbfbbb75f6dd7e7b6b33696d6a44863c91ae3e5`, `make gate-C03` failed the new comparison-window example in `tests/test_C03.py` with 31 jobs instead of 30. The proposed test inventory adds this time-integrity check. In `tests/journey.py`, `make gate-C11` confirmed that pressing Escape on a reported case left its inbox entry expanded. The remaining ten C03 checks and three C11 checks passed. C01–C11 receipts remain historical.

Schema `migrations/010b.sql`, both local models and index generation 1 are unchanged. Next, fix the history projection and reported-case keyboard behavior, rebuild the UI and repeat both focused gates.

### 2 · Correct the projection and keyboard return

On `7da2f96de3c5f7e2de07f87e2d53baf1cf46b7f64727ead2b7e4939eff7ba12f`, `src/delaycue/domain/__init__.py` now selects the latest known completion before applying the policy window. `web/src/Case.tsx` returns focus to the inbox entry on Escape. The rebuilt UI matched the isolated build byte for byte. `make gate-C03` passed 11 checks and `make gate-C11` passed four. Both ran the 12 web tests. `make test-static` returned zero policy findings and the same three reviewed exceptions across 28 application files.

Schema, model manifests and index generation remain unchanged. Next, run `python3 tools/delaycue_steps.py verify C12` and compare the fresh decision records and scan metadata against the previous candidate.

### 3 · Verify and hand off Core 1.0

`python3 tools/delaycue_steps.py verify C12` passed 107 Python checks across 37 suites and 12 web tests with no failures or skips on `7da2f96de3c5f7e2de07f87e2d53baf1cf46b7f64727ead2b7e4939eff7ba12f`, run `744c0321d95f417baa12bb2e24e37a18`. The [manifest](docs/evidence/reports/manifest.json) binds the fresh reports to the [receipt](docs/evidence/core/C12.json). The replay preserved all 288 decisions and changed two text result ranks. The normal Bandit scan was clean and the audit confirmed the same three low warnings. See [acceptance](docs/acceptance.md) and the [handoff](docs/handoff.md).

Schema `migrations/010b.sql`, encoder, generator, index generation 1 and the frozen evaluation remain unchanged. The earlier Compose image has a separate verification record. Independent CI, operator review and promotion remain pending. This closes the maintenance run at C12. All later releases remain inactive.

## Core 1.0 community guidance · C12 reopened

### 1 · Check the existing reporting paths

The public repository had a README and security guide. A local template check found no issue forms or pull request template. GitHub private vulnerability reporting was disabled. The security guide now explains how to request a private channel without posting incident details. No repository security settings changed.

### 2 · Validate the new forms

The bug and accessibility forms under `.github/ISSUE_TEMPLATE/` parsed with distinct field IDs and the expected reproduction, observed and expected result fields. The pull request template asks for reproducible checks and scope. The contribution guide links to both forms. The accessibility statement describes the coverage and limits of the C11 browser checks.

The C12 fingerprint includes the templates. Schema `migrations/010b.sql`, the application, local models, generation 1 and the evaluation plan are unchanged. Next, verify the full synthetic regression on `246c000e92535db7cf7981c82ec6fe31f7df475a4456bba2c117e0154732b35e` and refresh the handoff.

### 3 · Verify the community update

`python3 tools/delaycue_steps.py verify C12` passed on `246c000e92535db7cf7981c82ec6fe31f7df475a4456bba2c117e0154732b35e`, run `129505621b324b22919e6777a10aa805`. The [receipt](docs/evidence/core/C12.json) records 107 Python checks in 37 suites. All 12 web tests passed. Bandit reported zero policy findings and the audit confirmed three previously reviewed exceptions. All 288 synthetic decisions matched the prior run. The two forms passed SchemaStore validation. See the [handoff](docs/handoff.md) for the reporting paths.

This closes C12 with the same schema, models, index generation and release limits. Independent CI and operator review remain pending. All future releases remain inactive.

## Core 1.0 pickup evidence · C12 reopened

### 1 · Reproduce the time discrepancy

On `b522188199858a2373cab18ffaf80d4c48c70fb576922c879f8a05f9d228a7eb`, the new API regression in `tests/test_C03.py` was the only failure in `make gate-C03`. For a calendar revision specifying 20:00 UTC on June 16, Newark's evidence showed 8 PM ET. The warning still used the correct 4 PM ET cutoff, 25 minutes remaining and −20 minutes of slack. The other 11 checks and 12 web tests passed. The proposed `ci/inventory.json` retains all prior assignments.

Schema `migrations/010b.sql`, encoder and generator manifests, and index generation 1 are unchanged. Next, convert the calendar label in `src/delaycue/domain/__init__.py` and repeat `make gate-C03`.

### 2 · Align the decision and its source

On `091692e7e55ec7cf9467e635857333f1f64e90062e4d2db60595981a30211db7`, the projection converts the carrier timestamp to America/New_York before formatting it. Both the risk response and its linked fact now show 4 PM ET. The original timestamp and pickup calculation are unchanged. `make gate-C03` passed all 12 Python and 12 web checks. `make test-static` confirmed zero policy findings and the three reviewed exceptions across 28 files.

Schema, models and index generation are unchanged. Next, run `python3 tools/delaycue_steps.py verify C12` and compare the decision records, paired evaluation and Bandit reports.

### 3 · Verify and close C12

`python3 tools/delaycue_steps.py verify C12` passed 108 checks across 37 suites with zero failures or skips on `091692e7e55ec7cf9467e635857333f1f64e90062e4d2db60595981a30211db7`, run `6c21f2688bf04e269a424e1b863aa1cd`. The 12 web tests passed. Both Bandit scans reproduced the focused results. All 288 replay decisions matched the previous run. Seventeen retrieval ranks changed without affecting top-three recall. The [manifest](docs/evidence/reports/manifest.json) verified all 31 outputs. See [acceptance](docs/acceptance.md) and the [handoff](docs/handoff.md).

Schema `migrations/010b.sql`, both local models, index generation 1 and the frozen evaluation are unchanged. Independent CI and operator review remain pending. Stop at Core 1.0. Future releases remain inactive.

## Core 1.0 manual handoff · C12 reopened

### 1 · Reproduce the missing deadline

On `e07b2e9bdfa542638b961fda36b3ba9374072f922f53670e8b7c188a0d9d0868`, the new `tests/test_C11.py` browser journey was the only failure in `make gate-C11`. Amy's short manual handoff showed the lead's 3:40 PM ET deadline. After she saved a long note and a later check, the draft ended inside the earlier note. The deadline and latest result were missing. The other four C11 checks and all 12 web tests passed. The proposed `ci/inventory.json` adds the journey and retains all earlier tests.

Schema `migrations/010b.sql`, encoder and generator manifests and index generation 1 are unchanged. Next, fix the draft in `web/src/Case.tsx`, rebuild the frontend and repeat `make gate-C11`.

### 2 · Preserve the deadline and the most recent check

On `0bb79a96e53b4cd7b625bfeb113c4dbacc739da2fad211f78b0d8ddfe1f69877`, `web/src/Case.tsx` keeps short drafts intact. Long drafts put the lead and deadline first and include the latest saved check, with an ellipsis and a pointer to the case timeline when space runs out. The rebuilt frontend passed `make gate-C11` with all five Python checks and 12 web tests. The expanded regression also checked a long note containing emoji, the draft's UTF-16 length, retention of both full notes, the receiving lead and the unchanged deadline. `make test-static` reported zero policy findings and the same three reviewed warnings.

Schema, model manifests and index generation are unchanged. Next, run `python3 tools/delaycue_steps.py verify C12` and inspect the evidence before updating the handoff.

The first C12 run on this source stopped with 107 passes and two failures. In the generated journey, the heading for the reopened report existed but lacked keyboard focus. The interrupted journey then left the outage screenshot unavailable for the evidence check. The inbox queued focus for the next animation frame, which could precede React replacing the report form. Next, focus the selected view after React commits it, keep the existing focus and evidence requirements, and repeat both gates.

On `63594599048de6770af943e54aca6595ddc692b6e821d29ff8e53950ebe17df5`, `web/src/Inbox.tsx` focuses the destination after the view change commits. The manual handoff test now also checks focus on initial report submission. The existing duplicate-report, Escape and Enter assertions are unchanged. After rebuilding, `make gate-C11` passed five checks and 12 web tests. `make test-static` was clean with the same three audit warnings. Next, repeat the full C12 run and require all reports from that run.

### 3 · Verify and close C12

`python3 tools/delaycue_steps.py verify C12` passed 109 Python checks across 37 suites with zero failures or skips on `63594599048de6770af943e54aca6595ddc692b6e821d29ff8e53950ebe17df5`, run `d92fd7659f1f4640aff971ac61064231`. All 12 web tests passed. Both Bandit scans matched the focused run. All 288 decisions, citations and fallback choices matched the previous replay. The [handoff](docs/handoff.md) records updated timings and rank differences. The [manifest](docs/evidence/reports/manifest.json) covers 31 verified reports.

Schema `migrations/010b.sql`, the local models, index generation 1 and frozen evaluation remain unchanged. Independent CI, review and the operator exercise remain pending. Stop at Core 1.0. All later releases remain inactive.

## Core 1.0 shared warehouse clock · C12 reopened

### 1 · Reproduce conflicting warehouse status

On `59872d64cdfa90bce19f69d7b58c953231ea239f8c62d296944fbc18d931a926`, the new two-session check in `tests/test_C11.py` reproduced a stale toolbar. After Maya simulated an outage and Amy refreshed, Amy saw “Pickup status unknown” with “Warehouse sync just now”. The incomplete journey left the feed stale for the following recovery test. The new test now restores the disposable database on teardown, including on failure.

On `0e8f40492aa1dd969ca50271f4b3f2f1afc5fb8e860ee64c985cbf1ab20dbb66`, `make gate-C11` reproduced the same mismatch as the only failure. The other five checks and all 12 web tests passed. The proposed `ci/inventory.json` adds the browser journey and retains all prior entries.

Schema `migrations/010b.sql`, both model manifests and index generation 1 remain unchanged. Next, update `web/src/Inbox.tsx` to use the pickup decision's clock and sync time, rebuild and repeat `make gate-C11`.

### 2 · Synchronize the risk inbox on refresh

`web/src/Inbox.tsx` now takes the displayed time and warehouse age from the same pickup response. On `8677d697e5d95856f80a71bc654f3741e1f72d2a863d16fd7a38e0d9a1ba19c1`, the rebuilt frontend passed all six C11 checks, 12 web tests and both Bandit scans. Review identified a brief inconsistency during a lead's own clock change. The inbox now waits for the refreshed pickup before displaying the new clock, retaining the successful clock change if the read fails. The browser check also confirms that #5302 stays open after the old answer disappears.

After rebuilding on `d9e25d233df02526cc2f43b83f55282338ec01fee90d1100c54325a7bfdc46e4`, `make gate-C11` passed all six checks and 12 web tests. `make test-static` checked 28 Python files with no policy findings and the same three reviewed warnings. Schema, local model manifests and index generation are unchanged. Next, run `python3 tools/delaycue_steps.py verify C12` and compare the reports with the previous replay.

### 3 · Verify and close C12

`python3 tools/delaycue_steps.py verify C12` passed 110 Python checks in 37 suites with no failures or skips on `d9e25d233df02526cc2f43b83f55282338ec01fee90d1100c54325a7bfdc46e4`, run `1370a3bd7c084a10bbbecd3df376d49f`. All 12 web tests passed. The six viewports had no overflow or recorded errors. Both Bandit scans matched the focused results. All 288 decisions, citations and fallback choices matched the manual handoff run. Nine result ranks changed with unchanged top-three recall.

The [acceptance record](docs/acceptance.md), [evaluation](docs/results.md) and [handoff](docs/handoff.md) reflect this run. All 31 [report digests](docs/evidence/reports/manifest.json) and all 24 frozen inputs verified. Schema `migrations/010b.sql`, both local models and index generation 1 are unchanged. Independent verification and the operator exercise remain pending. Stop at Core 1.0 with future releases inactive.

## Core 1.0 resolution timing · C12 reopened

### 1 · Reproduce delayed verification

On `edccae77fad18deb37efa2c6f73adb72a81a0e3d5304ceec68c34cfe577ea3f2`, `make gate-C06` passed four checks and failed only the new regression in `tests/test_C06.py`. Five cases closed five minutes after opening. A sixth had no resolution event. At minute ten an engineer independently verified all six outcomes, and the reported median was ten minutes. The query measured the delay to review. The proposed `ci/inventory.json` adds the new check without dropping any existing entries.

Schema `migrations/010b.sql`, both local model manifests and index generation 1 are unchanged. Next, measure recorded resolution events in `src/delaycue/memory/performance.py`, show the timing sample size in the report, rebuild and repeat `make gate-C06`.

### 2 · Tie elapsed time to a recorded closure

A first fix based on timestamps passed the delayed review case. Extending `tests/test_C06.py` on `35c66320b51904b3f7f4f6666acb83c8c6e3772d3329746e13d65bb645ea174e` exposed another failure. Reopening and resolving at the same clock reading kept five timed cases when only four still had a matching review.

[Migration 010c](migrations/010c.sql) adds a nullable reference to the closure revision within the same tenant and incident. `src/delaycue/memory/performance.py` records this reference during verification. A previous review can no longer time a replacement closure. The report and CSV show the timing denominator. `web/src/Reports.tsx`, `web/src/api.ts` and `web/src/contracts.ts` reflect the added count.

On `518e298fe328a533ca9bc793eaf0effa2183edc04ef2b0228a54ebae08619f7f`, `make gate-C06` passed five checks, including the five-minute median, matching export and both reopen paths. `make gate-C11` passed six checks and 12 web tests. `make test-static` checked 28 files with zero policy findings and three reviewed low warnings when exceptions were disabled. The local models and index generation 1 are unchanged. Next, run `python3 tools/delaycue_steps.py verify C12` and inspect `build/reports` before updating the handoff.

#### Review a pending verification before closing C12

Run `d62dfd77ca6e4c78be6f1253e3f9f051` passed 111 checks on the preceding revision. Review identified a case that the initial test missed. On `26999ab3fcca21a364f41783f59ca60039fb0008fa3f174fa56f6292fbbe5913`, `make gate-C11` exposed the missing case revision in `web/tests/reports.test.mjs`. In `make gate-C06`, an old review form received HTTP 200 after the case had closed again.

The client now sends the revision of the case timeline the engineer saw. The API checks it before linking the review to the closure. The expanded regression rejects stale and missing revisions for that closure with HTTP 409 and accepts a refreshed review. On `16e82ed5316a6a9496fff41b5c6d352110dea60e3700d13934b347165e2acc0a`, all five C06 checks, six C11 checks and 12 web tests passed. Both scans in `make test-static` matched the expected findings. Schema `010c`, model manifests and index generation 1 are unchanged from the preceding run. Next, repeat `python3 tools/delaycue_steps.py verify C12` for the complete change and check `build/reports/manifest.json`.

### 3 · Verify and close C12

`python3 tools/delaycue_steps.py verify C12` passed all 111 Python checks across 37 suites with zero failures or skips, plus 12 web tests, on `16e82ed5316a6a9496fff41b5c6d352110dea60e3700d13934b347165e2acc0a`, run `9eeb5b87afa641d7980d11eb417e8c32`. Both Bandit scans matched the standalone results. Six viewports had no recorded overflow or errors. The two local models yielded unchanged decisions, citations and fallback choices across all 288 comparisons. Seventeen retrieval ranks changed with unchanged top-three recall. The restore drill passed and all three purge checks left zero copies.

The [acceptance record](docs/acceptance.md), [results](docs/results.md) and [handoff](docs/handoff.md) describe the verified build and migration [010c](migrations/010c.sql). All 31 [report digests](docs/evidence/reports/manifest.json) and all 24 frozen inputs verified. Both model manifests and index generation 1 are unchanged. Independent review and the operator exercise remain pending. Stop at Core 1.0 with later releases inactive.

## Core 1.0 outcome report refresh · C12 reopened

### 1 · Reproduce an outdated case timeline

On `a0cb15093b57d71c205be1e76c2cad39340d0032cfcd408ed9c181c1bafab293`, `make gate-C11` passed six checks and failed the new journey in `tests/test_C11.py`. Ben resolved #5302 after Ian opened the outcome review. **Refresh report** returned the unchanged outcome, but Ian still saw only the original case report and the draft he had entered before closure. The proposed `ci/inventory.json` adds the journey and retains the previous 111 checks.

Schema `migrations/010c.sql`, both local model manifests and index generation 1 are unchanged. Next, refresh the evidence and outcome together in `web/src/Reports.tsx`, rebuild and rerun `make gate-C11`.

### 2 · Refresh the review and its supporting case

The report in `web/src/Reports.tsx` now reads the outcome and case lists together. It ignores superseded reads, disables verification during refresh and displays both revision numbers. The draft survives an unchanged refresh and clears when its evidence changes.

The expanded journey in `tests/test_C11.py` caught a second stale value. On `80b6d73eb2cdc125e34cfc91b97288b3350359121a7367ca6ff85f0102b29f4e`, six checks passed but the saved confirmation remained visible after Ben reopened #5302. The confirmation now requires the matching outcome and case revisions.

On `588f0c6a3a7a2b45483d466005b2b80cc0a712a59eb0ac4177be4f6eab9552b6`, `make gate-C11` passed seven checks and 12 web tests. Ian saw the new closure, saved the verification with the current case revision and saw the reopened timeline without the old confirmation. `make test-static` returned zero policy findings and the same three reviewed low warnings in the audit. Schema `010c`, model manifests and index generation 1 are unchanged. Next, run `python3 tools/delaycue_steps.py verify C12` and inspect `build/reports/manifest.json`.

### 3 · Verify and close C12

`python3 tools/delaycue_steps.py verify C12` passed 112 Python checks in 37 suites with no failures or skips, plus 12 web tests, on `588f0c6a3a7a2b45483d466005b2b80cc0a712a59eb0ac4177be4f6eab9552b6`, run `12aba0dd54694051a420d162b7fc0c87`. Both Bandit scans matched the standalone findings. Six viewports showed no overflow or recorded errors. The restore drill passed and all three purge checks left zero copies. The local model replay preserved decisions, citations and fallback choices across all 288 comparisons. Seven ranks changed with unchanged top-three recall.

The [acceptance record](docs/acceptance.md), [results](docs/results.md) and [handoff](docs/handoff.md) cover the same run. All 31 [report digests](docs/evidence/reports/manifest.json) and 24 frozen inputs verified. Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Independent review and the operator exercise remain pending. Stop at Core 1.0 with future releases inactive.

## Core 1.0 delivery report recovery · C12 reopened

### 1 · Reproduce draft loss on retry

The first mobile check timed out on the shipment label. After switching to its accessible combobox name, `make gate-C11` passed seven checks and failed the new journey in `tests/test_C11.py` on `9f706234eaa4f81dc95351b6ed853714e87b3dd91f18e979446e2939c1dfa5f8`. The operator selected #5302. After a failed pickup read and a successful retry the form showed #5301. The proposed `ci/inventory.json` retains all 112 prior checks.

Schema `migrations/010c.sql`, both model manifests and index generation 1 are unchanged. Next, keep the form mounted in `web/src/Inbox.tsx`, add retry inside `web/src/Case.tsx`, rebuild and rerun `make gate-C11`.

### 2 · Keep the report editable during recovery

`web/src/Inbox.tsx` now keeps the active form mounted. `web/src/Case.tsx` explains the failed refresh, offers a retry and blocks submission until the inbox recovers. The draft lives only in the open form.

On `fc820992f3086f3ef63c9653cd7452b6fc2b4ab3dc1f70ca3d749956fb3d62c0`, `make gate-C11` passed eight checks and all 12 web tests. At 390 × 844, #5302 and the three answers survived retry, including an edit during the outage. Retry made no report request. **Open case** submitted exactly once. `make test-static` reported zero policy findings and the three reviewed low warnings with exceptions disabled. Schema `010c`, model manifests and index generation 1 are unchanged. Next, run `python3 tools/delaycue_steps.py verify C12` and inspect `build/reports/manifest.json`.

### 3 · Verify and close C12

`python3 tools/delaycue_steps.py verify C12` passed 113 Python checks in 37 suites with zero failures or skips, plus all 12 web tests. Run `f617ccbc88c644239fb94147f26681ba` covered `fc820992f3086f3ef63c9653cd7452b6fc2b4ab3dc1f70ca3d749956fb3d62c0`. Both Bandit passes matched the standalone results. Six viewports had no overflow or recorded errors. The restore drill passed. Each purge left zero copies. The local model replay preserved decisions, citations, top-three recall and fallback choices across 288 comparisons. Retrieval rank changed in 13 comparisons.

The [acceptance record](docs/acceptance.md), [results](docs/results.md) and [handoff](docs/handoff.md) cover this run. All 31 [report digests](docs/evidence/reports/manifest.json) and 24 frozen inputs verified. Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Independent review and the operator exercise remain pending. Stop at Core 1.0 with all future releases inactive.

## Core 1.0 auditor workspace refresh · C12 reopened

### 1 · Reproduce the stale audit view

On `1226cd4039c1772c3e1d77427bddeafe81b09674d2274fdd1c8ec42887e3de36`, `make gate-C11` passed eight checks and failed the new two-session test in `tests/test_C11.py`. The lead advanced the clock to 3:40 PM ET. The auditor chose **Refresh** but still saw 3:35 PM ET and “sync just now”. The proposed `ci/inventory.json` keeps all 113 earlier checks.

Schema `migrations/010c.sql`, both local model manifests and index generation 1 are unchanged. Next, refresh the auditor’s clock and audit timeline in `web/src/Inbox.tsx` and `web/src/Reports.tsx`. Rebuild and run `make gate-C11` to check the read scope.

### 2 · Refresh the clock and log together

The toolbar correction in `web/src/Inbox.tsx` passed nine C11 checks. I added a second regression in `tests/test_C11.py` and `ci/inventory.json` for an interrupted read and two tabs. After correcting the test to use a shared browser context, nine checks passed and one failed on `bc42b105e5888b4dbd856da689a54a8be5327f03faf5dff20d162651aa61c4df`. **Refresh report** kept the Harbor Goods heading after the other tab switched to Pine Supply.

Both auditor buttons now use the same workspace check in `web/src/Inbox.tsx` and `web/src/Reports.tsx`. A matching session refreshes the clock and log even if the time stayed fixed. A failed session read hides the timeline and offers retry. A changed workspace returns the old tab to the existing sign-in view before another audit read. Server permissions and authentication are unchanged.

On `fa87bc9e7a4f8c76bd15fff8c074d47b057b7385ec2deffa760fb12fccc05131`, `make gate-C11` passed ten checks and all 12 web tests. The three successful refreshes requested only session and audit data. `make test-static` found zero policy issues and the same three reviewed low warnings with exceptions disabled. Schema `010c`, model manifests and index generation 1 are unchanged. Next, run `python3 tools/delaycue_steps.py verify C12` and inspect `build/reports/manifest.json`.

### 3 · Verify and close C12

`python3 tools/delaycue_steps.py verify C12` passed 115 Python checks across 37 suites with zero failures or skips, plus all 12 web tests. Run `2f6ca270e8994b78aa71f408c7e493bd` covered `fa87bc9e7a4f8c76bd15fff8c074d47b057b7385ec2deffa760fb12fccc05131`. Both Bandit passes matched the standalone checks. The six layout checks found no overflow or browser errors. Restore passed and all three purges left zero copies. Across 288 comparisons the local models preserved decisions, citations, top-three recall and fallback choices. Retrieval rank changed in 12 comparisons.

The [acceptance record](docs/acceptance.md), [results](docs/results.md) and [handoff](docs/handoff.md) describe this run. All 31 [report digests](docs/evidence/reports/manifest.json) and 24 frozen inputs verified. Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Independent review and the operator exercise remain pending. Stop at Core 1.0 with all future releases inactive.

## Core 1.0 maintenance · C03 shipment evidence in C12

### 1 · Reproduce missing pickup evidence

On `54f3c9a06ac7372e3d415d6dbe710ff3e3ea69e6599e26b8157b124b7b2ebb20`, `make gate-C03` passed 12 Python checks and all 12 web tests. Three new cases in `tests/test_C03.py` failed on the shipment label. At 4:05 PM ET a reported miss showed “Handoff unconfirmed”. A conflicting on-time handoff and a handoff just past cutoff both showed “Handoff recorded”. R01 returned the correct status in each case. The proposed `ci/inventory.json` keeps all 115 earlier checks.

Schema `migrations/010c.sql`, both local model manifests and index generation 1 are unchanged. Next, preserve the shipment evidence in `src/delaycue/domain/__init__.py` and rerun `make gate-C03` and `make test-static`.

### 2 · Show the two observations independently

The projection in `src/delaycue/domain/__init__.py` now uses the same handoff timestamp and miss flag as R01. It preserves subsecond precision at the inclusive cutoff and keeps both facts visible when they disagree. The no-scan label, policy, access checks and stored records are unchanged.

On `ca829f073d83a630ff1720643099a63433e48956aab869ee7933a65a75d12e0b`, `make gate-C03` passed 15 Python checks and all 12 web tests. The three new checks verified the earlier view, the linked fact at receipt and denial to the other company. `make test-static` covered 2,154 lines in 28 files with zero policy findings and three reviewed low warnings with exceptions disabled. Schema `010c`, model manifests and index generation 1 are unchanged. Next, run `python3 tools/delaycue_steps.py verify C12` and inspect `build/reports/manifest.json`.

### 3 · Verify and close C12

`python3 tools/delaycue_steps.py verify C12` passed 118 Python checks across 37 suites with zero failures or skips, plus all 12 web tests. Run `50fc0aace38740e48c7b7d1ce69adf7a` covered `ca829f073d83a630ff1720643099a63433e48956aab869ee7933a65a75d12e0b`. Both Bandit passes matched the standalone checks. The six layout checks found no overflow or browser errors. Restore passed and all three purges left zero copies. Across 288 comparisons the local models preserved decisions, citations, top-three recall and fallback choices. Retrieval rank changed in 19 comparisons.

The [acceptance record](docs/acceptance.md), [results](docs/results.md) and [handoff](docs/handoff.md) describe this run. All 31 [report digests](docs/evidence/reports/manifest.json) and 24 frozen inputs verified. Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Independent review and the operator exercise remain pending. Stop at Core 1.0 with all future releases inactive.

## Core 1.0 maintenance · C11 owner filter after a handoff

### 1 · Reproduce the hidden filter

At `27676ad30cdfa6f7e1f6c516822282ec87929731ca131f01b8bf77c99dc8f370`, `make gate-C11` passed ten checks and all 12 web tests. The new two-session regression in `tests/test_C11.py` failed. Amy handed her only report to Maya. Maya refreshed her inbox while filtering by Amy. The list showed “No matching cases” but the accessible owner menu showed “All owners” selected. The proposed `ci/inventory.json` keeps all 118 earlier checks.

Schema `migrations/010c.sql`, both local model manifests and index generation 1 are unchanged. Next, preserve the active selection in `web/src/Inbox.tsx`. Rebuild the frontend and run `make gate-C11` to check handoff and filter recovery.

### 2 · Keep the active owner visible

The menu in `web/src/Inbox.tsx` now includes the selected owner when a refresh leaves that person with no cases. The list stays filtered until the lead changes the selection. Selecting **All owners** reveals the transferred case and removes the unused name. **Unassigned** appears once, and **Clear filters** restores the list.

On `804b9af537eca6ae97b595d0398bcda402e53601e4b38012dfd4bd1134f45af1`, the rebuilt client passed `make gate-C11` with 11 Python checks and all 12 web tests. `make test-static` found no policy issues in 28 files and reproduced the three documented low warnings with exceptions disabled. Schema `010c`, both model manifests and index generation 1 are unchanged. Next, run `python3 tools/delaycue_steps.py verify C12` and compare `build/reports/manifest.json` with the previous evidence.

### 3 · Verify and close C12

`python3 tools/delaycue_steps.py verify C12` passed 119 Python checks across 37 suites with zero failures or skips, plus all 12 web tests. Run `7faf5749cb234921847c1e9cdb179e53` covered `804b9af537eca6ae97b595d0398bcda402e53601e4b38012dfd4bd1134f45af1`. Both Bandit passes matched the standalone checks. The six layout checks found no overflow or browser errors. Restore passed and all three purges left zero copies. Across 288 comparisons the local models preserved decisions, citations, top-three recall and fallback choices. Retrieval rank changed in 3 comparisons.

The [acceptance record](docs/acceptance.md), [results](docs/results.md) and [handoff](docs/handoff.md) describe this run. All 31 [report digests](docs/evidence/reports/manifest.json) and 24 frozen inputs verified. Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Independent review and the operator exercise remain pending. Stop at Core 1.0 with all future releases inactive.

## Core 1.0 maintenance · C11 case drafts after refresh

### 1 · Reproduce stale case actions

Two sessions opened a synthetic delivery report. A lead added a check while Amy edited the handoff summary. After refresh the send button stayed enabled on the old draft. In a second case the resolution editor remained visible after reassignment to Ben. The first run at `08c43c5020520313a601e19880194cf637f7e3599a97a44fe77bf5d07564eff1` also exposed an ambiguous timeline selector in the new test. After targeting the disclosure directly, `make gate-C11` on `4de3ed9c3e3b6cfdce9efdac4f37274ddcb893927fcfea5ba1604a996a498885` failed both new checks in `tests/test_C11.py` and passed the other 11. The proposed `ci/inventory.json` retains all 119 existing checks.

Schema `migrations/010c.sql`, both model manifests and index generation 1 are unchanged. Next, bind case action drafts to the revision in `web/src/Case.tsx`, rebuild and run `make gate-C11` and `make test-static`.

### 2 · Keep drafts tied to the case

`web/src/Case.tsx` now records the revision when an action opens. An unchanged refresh keeps edits. A later revision leaves the old text available to copy while blocking submission. Reassignment removes the editor for the former owner. At `5875116512c0a0d427d31f4af34d1b8f5d1fc8e36477c05f5613dd65f4e82470`, `make gate-C11` passed 13 checks and 12 web tests. `make test-static` found zero policy issues and confirmed the three documented warnings.

One timing issue remained. The third new check in `tests/test_C11.py` delayed a real local help response until after a lead saved a check and Amy refreshed. On `6c1a90f87581cdedb4c89fac34d4e3f4a491e1b260364446deddea99b5e732b8`, 13 checks passed and the new one failed. The draft still said “none confirmed.” Schema `010c`, both model manifests and index generation 1 are unchanged. Next, discard obsolete replies in `web/src/Case.tsx`, rebuild and repeat both checks.

The help request now records which case revision and warehouse clock were current when it started. A refresh that changes either invalidates the pending reply. On `030e6fb2624228187bb15e95a4242ea1766eb02e001691cdd8926a3f05c2ed47`, the rebuilt client passed all 14 checks in `make gate-C11` and all 12 web tests. `make test-static` verified 28 files, zero policy findings and the same three documented exceptions. Schema `010c`, both model manifests and index generation 1 are unchanged. Next, run `python3 tools/delaycue_steps.py verify C12` and inspect `build/reports/manifest.json`.

### 3 · Verify and close C12

`python3 tools/delaycue_steps.py verify C12` passed 122 Python checks across 37 suites with zero failures or skips, plus all 12 web tests. Run `0b8a0e8252d24e8c8c8e702223f39845` covered `030e6fb2624228187bb15e95a4242ea1766eb02e001691cdd8926a3f05c2ed47`. Both Bandit passes matched the standalone checks. The six layout checks found no overflow or browser errors. Restore passed and all three purges left zero copies. Across 288 comparisons the local models preserved decisions, citations, top-three recall and fallback choices. Retrieval rank changed in 17 comparisons.

The [acceptance record](docs/acceptance.md), [results](docs/results.md) and [handoff](docs/handoff.md) describe this run. All 31 [report digests](docs/evidence/reports/manifest.json) and 24 frozen inputs verified. Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Independent review and the operator exercise remain pending. Stop at Core 1.0 with all future releases inactive.

## Core 1.0 maintenance · C11 visible focus on return to the inbox

### 1 · Reproduce the landscape failure

At `09047650fe9ee15b08636093ad8b3e10c00615cda854723ebf0faa94e77cbf19`, `make gate-C11` passed the 14 existing checks. The new check in `tests/test_C11.py` failed in a 683 × 384 viewport. Pressing Escape after reporting #5302 focused its collapsed inbox entry, but the visible fraction was zero. The proposed `ci/inventory.json` retains all 122 prior tests.

Schema `migrations/010c.sql`, both local model manifests and index generation 1 are unchanged. Next, correct return scrolling in `web/src/Inbox.tsx`, rebuild and run `make gate-C11` and `make test-static`.

### 2 · Let focus bring the inbox control into view

`web/src/Inbox.tsx` scrolls to the top when a case or report opens. Returning to the list now lets the browser scroll to the focused control. On `aafd6ea054c840179b0a6cdbea4184ed831315bcf617c68d8c60486970fc3846`, Escape and the touch back button both returned to the fully visible #5302 entry. Enter reopened the case, and closing a new report returned to its fully visible button.

The rebuilt client passed all 15 checks in `make gate-C11` and all 12 web tests. `make test-static` checked 28 files, found zero policy issues and confirmed the three documented warnings. Schema `010c`, both model manifests and index generation 1 are unchanged. Next, run `python3 tools/delaycue_steps.py verify C12` and check `build/reports/manifest.json`.

### 3 · Verify and close C12

`python3 tools/delaycue_steps.py verify C12` passed 123 Python checks across 37 suites with zero failures or skips, plus all 12 web tests. Run `705e5c6a1a7f48a9965cbeb740a21d12` covered `aafd6ea054c840179b0a6cdbea4184ed831315bcf617c68d8c60486970fc3846`. Both Bandit passes matched the standalone checks. The six layout checks found no overflow or browser errors. Restore passed and all three purges left zero copies. Across 288 comparisons the local models preserved decisions, citations, top-three recall and fallback choices. Retrieval rank changed in 16 comparisons.

The [acceptance record](docs/acceptance.md), [results](docs/results.md) and [handoff](docs/handoff.md) describe this run. All 31 [report digests](docs/evidence/reports/manifest.json) and 24 frozen inputs verified. Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Independent review and the operator exercise remain pending. Stop at Core 1.0 with all future releases inactive.

## Core 1.0 maintenance · C03 comparisons for the current shipment

### 1 · Reproduce the unavailable pickup

The new `tests/test_C03.py` check records a 90-minute completion against the pickup under review, order #4821. It matches Newark, ground service and the unpicked stage. On `a9f7271ccabca50677dc086c3ad503c362cb207cbaf6a340e17114bd5e46d035`, `make gate-C03` passed the original 15 checks but the new request to `/api/risk` returned 503. The projection tried to display a history row as a current fact. The proposed `ci/inventory.json` retains all 123 prior checks.

Schema `migrations/010c.sql`, both model manifests and index generation 1 are unchanged. Next, scope the fact query in `src/delaycue/domain/__init__.py` to the four R01 evidence sources and rerun `make gate-C03` to inspect the sample and source links.

### 2 · Separate the current evidence from comparison history

After restricting the current evidence to order, calendar, warehouse and shipment records, `make gate-C03` on `922b22454029f76b6186b89536740f094585e2b449f4519d2103f47d1e91f785` returned a card. The new test still failed because the order counted itself. The sample rose to 32 jobs, the median to 45.5 minutes and the preparation gap to 20.5 minutes.

The comparison query in `src/delaycue/domain/__init__.py` now excludes the current shipment by ID. At `ae4aa44dd5e71f39668fd4280fb7e1480b03b39a6f4653a3e25d92bc143e444a`, `make gate-C03` passed all 16 checks and the 12 web tests. The sample stayed at 31, the median at 45 minutes and slack at −20 minutes. The warehouse link worked and the history row was unavailable through the fact endpoint in either company. `make test-static` checked 28 files with zero policy findings and three reviewed exceptions. Schema `010c`, both model manifests and index generation 1 are unchanged. Next, run `python3 tools/delaycue_steps.py verify C12` and compare the coverage and report digests in `build/reports/`.

### 3 · Verify and close C12

`python3 tools/delaycue_steps.py verify C12` passed 124 Python checks across 37 suites with zero failures or skips, plus all 12 web tests. Run `8651443249de43b9b79ce6496e5ba7b7` covered `ae4aa44dd5e71f39668fd4280fb7e1480b03b39a6f4653a3e25d92bc143e444a`. Both Bandit passes matched the standalone checks. The six layout checks found no overflow or browser errors. Restore passed and all three purges left zero copies. Across 288 comparisons the local models preserved decisions, citations, top-three recall and fallback choices. Retrieval rank changed in 4 comparisons.

The [acceptance record](docs/acceptance.md), [results](docs/results.md) and [handoff](docs/handoff.md) describe this run. All 31 [report digests](docs/evidence/reports/manifest.json) and 24 frozen inputs verified. Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Independent review and the operator exercise remain pending. Stop at Core 1.0 with all future releases inactive.

## Core 1.0 maintenance · C11 supporting cases in Engineering review

### 1 · Reproduce a submission arriving after the queue opens

With the reviewer already signed in, the employee resolved #5301 and submitted a fix. **Refresh queue** showed a pending submission without the order number, supporting case or Publish button. The regression in `tests/test_C11.py` failed at the missing order number. On `4e165a01d15c23917ed2b0bf5925cc08059f0705aa4447564e30576fb7cb462f`, `make gate-C11` passed the 15 earlier checks and all 12 web tests. The proposed `ci/inventory.json` adds one browser journey to the 124 prior checks.

Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Next, connect the queue in `web/src/Knowledge.tsx` and `web/src/Reports.tsx` to the workspace refresh, rebuild and rerun `make gate-C11`.

### 2 · Refresh both records and keep a valid review draft

Both controls now refresh the workspace and read submissions after the case list changes. On `ffa2aaeb1647e1dc4096bb3f2089ab0363e54b6a6549276caaa5f8bb7711bdf3`, `make gate-C11` passed all 16 checks, including the first regression. A second check interrupted one case read. On `fc2295e0d097cedc351b3655e2999f5760479f5d5fad0ff6652e9246dcc119e1`, the retry restored the order but lost the evidence draft.

The form in `web/src/Knowledge.tsx` keeps the last confirmed case revision while approval is unavailable. A successful refresh with a changed revision clears the draft. After rebuilding at `d4f1aeaafb4d206c7687ad90f700f72b9ed32d80083d35c55f6249368dd6941b`, `make gate-C11` passed all 17 checks and 12 web tests. `make test-static` checked 28 files with zero policy findings and the same three reviewed exceptions. The proposed inventory retains every prior test. Schema `010c`, both model manifests and index generation 1 are unchanged. Next, run `python3 tools/delaycue_steps.py verify C12` and inspect `build/reports/` before packaging the evidence.

### 3 · Verify and close C12

`python3 tools/delaycue_steps.py verify C12` passed 126 Python checks across 37 suites with zero failures or skips, plus all 12 web tests. Run `4eaef73c5ca44404b336813b220738e3` covered `d4f1aeaafb4d206c7687ad90f700f72b9ed32d80083d35c55f6249368dd6941b`. Both Bandit passes matched the standalone checks. The six layout checks found no overflow or browser errors. Restore passed and all three purges left zero copies. Across 288 comparisons the local models preserved decisions, citations, top-three recall and fallback choices. All retrieval ranks matched the previous run.

The [acceptance record](docs/acceptance.md), [results](docs/results.md) and [handoff](docs/handoff.md) describe this run. All 31 [report digests](docs/evidence/reports/manifest.json) and 24 frozen inputs verified. Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Independent review and the operator exercise remain pending. Stop at Core 1.0 with all future releases inactive.

## Core 1.0 maintenance · C04 transfers after escalation

### 1 · Reproduce the repeated timer update

On `d7bf2759f39b133c1c768a916ca5b759695c70b45272908497226021161e2e58`, `make gate-C04` passed the seven prior checks and failed the new handoff regression in `tests/cases.py`. After #5301 escalated and the lead assigned it to Ben, a second sweep advanced the revision again at the same clock time. The proposed `ci/inventory.json` adds this test to the existing 126.

Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Next, preserve escalation on ownership changes in `src/delaycue/cases/__init__.py` and rerun `make gate-C04` and `make test-static`.

### 2 · Keep the escalation visible through both transfers

In `src/delaycue/cases/__init__.py`, assignment and handoff now keep an escalated case in that state. Both ownership changes still record their own events and revisions. The new check confirms a single escalation at the original deadline, then resolves and reopens the case and observes the next escalation five minutes later.

On `5a69dee391ffaeb35bedd34819af86495a1b94c4e40b3749c48ef93450aa441b`, `make gate-C04` passed all eight checks. `make test-static` checked 28 files with zero policy findings and the same three reviewed exceptions. Schema `010c`, model manifests and index generation 1 are unchanged. Next, run `python3 tools/delaycue_steps.py verify C12` and inspect `build/reports/` before archiving.

### 3 · Verify and close C12

`python3 tools/delaycue_steps.py verify C12` passed 127 Python checks across 37 suites with zero failures or skips, plus all 12 web tests. Run `e7dabe052d214c1f863bf17251c2fd55` covered `5a69dee391ffaeb35bedd34819af86495a1b94c4e40b3749c48ef93450aa441b`. Both Bandit passes matched the standalone checks. The six layout checks found no overflow or browser errors. Restore passed and all three purges left zero copies. Across 288 comparisons the local models preserved decisions, citations, top-three recall and fallback choices. Compared with the review queue run, 2 of 288 result ranks changed.

The [acceptance record](docs/acceptance.md), [results](docs/results.md) and [handoff](docs/handoff.md) describe this run. All 31 [report digests](docs/evidence/reports/manifest.json) and 24 frozen inputs verified. Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Independent review and the operator exercise remain pending. Stop at Core 1.0 with all future releases inactive.

## Core 1.0 maintenance · C11 withdrawal after publication

### 1 · Reproduce a confirmation that survives publication

In `tests/test_C11.py`, Amy chose **Withdraw** on a pending fix for #5301. An unchanged status check kept the confirmation open. After Engineering published Version 1, **Check status** showed the new version alongside the old **Confirm withdrawal** button. On `5f7e862ebd87e5e1838ca9607060843f92aa93de57475b16b2fe442bab80330c`, `make gate-C11` passed the 17 prior checks and 12 web tests and failed the new check at that button. The proposed `ci/inventory.json` retains the previous 127 tests.

Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Next, match the submission revision in `web/src/Knowledge.tsx`, rebuild and run `make gate-C11` and `make test-static`.

### 2 · Require a new choice on a changed revision

The contributor form in `web/src/Knowledge.tsx` compares both the submission ID and revision with the selection. An unchanged refresh preserves the prompt. Publication closes it. The new check also confirms that choosing **Withdraw** again sends the published revision and returns the withdrawn status.

After rebuilding at `608ba275a453705c275f28d0dd6a2050aab6ff51db82bd84974dc0dbdaf46df8`, `make gate-C11` passed all 18 checks and 12 web tests. `make test-static` checked 28 application files with no policy findings and the same three reviewed exceptions. Schema `010c`, both model manifests and index generation 1 are unchanged. Next, run `python3 tools/delaycue_steps.py verify C12` and inspect `build/reports/` before archiving.

### 3 · Inspect the integrated screenshots

C12 run `4fe54da3d47441deb0eb4610b30b1e64` on `608ba275a453705c275f28d0dd6a2050aab6ff51db82bd84974dc0dbdaf46df8` passed all 128 Python checks and 12 web tests. Both scans matched the standalone checks. The desktop pickup scenario captured a stretched square icon in the wordmark area. The other layout checks reported no errors. The replay kept all 288 decisions and changed seven retrieval ranks. Schema `010c`, model manifests and index generation 1 are unchanged. Next, repeat `python3 tools/delaycue_steps.py verify C12` on the same source and review `build/reports/pickup-scenario.png` before packaging one complete run.

### 3 · Repeat verification and close C12

`python3 tools/delaycue_steps.py verify C12` passed 128 Python checks across 37 suites with zero failures or skips, plus all 12 web tests. Run `0150a9779ec0441290769ffa3676a934` covered `608ba275a453705c275f28d0dd6a2050aab6ff51db82bd84974dc0dbdaf46df8`. The pickup screenshot matched the previous commit byte for byte. Both Bandit passes matched the standalone checks. The six layout checks found no overflow or browser errors. Restore passed and all three purges left zero copies. Across 288 comparisons the local models preserved decisions, citations, top-three recall and fallback choices. Compared with the case transfer run, 8 of 288 result ranks changed.

The [acceptance record](docs/acceptance.md), [results](docs/results.md) and [handoff](docs/handoff.md) describe this run. All 31 [report digests](docs/evidence/reports/manifest.json) and 24 frozen inputs verified. Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Independent review and the operator exercise remain pending. Stop at Core 1.0 with all future releases inactive.

## Core 1.0 maintenance · C11 handoff after help

### 1 · Reproduce a missing result in the handoff draft

On `076df982911bfbb1f88987127f355d5eefde3021dcb11340b2da96b67a334ba4`, `make gate-C11` passed the 18 previous checks and 12 web tests. The new regression in `tests/test_C11.py` failed after Amy saved a check on #5302 and chose **Ask for help**, then **Skip to human help**. The saved note ended with “found the second scan was absent.” The draft ended that sentence at “found the second scan.” The proposed `ci/inventory.json` retains the previous 128 tests.

Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Next, use confirmed attempts from the timeline in `web/src/Case.tsx`, rebuild and run `make gate-C11` and `make test-static`.

### 2 · Build the handoff from confirmed checks

In `web/src/Case.tsx`, a handoff with a saved attempt now uses the same timeline formatter whether or not the employee asked for help. The draft and the handoff saved for the lead both kept “was absent” and the original deadline. A case without saved checks can still use the suggested summary.

After rebuilding on `e4e8a82716a6a4df7e886b20a05125c7b8202d19ecc296b61a284ec725747939`, `make gate-C11` passed all 19 Python checks and 12 web tests. `make test-static` checked 28 files with zero policy findings and the same three reviewed exceptions. Schema `010c`, model manifests and index generation 1 are unchanged. Next, run `python3 tools/delaycue_steps.py verify C12` and inspect `build/reports/` before archiving.

### 3 · Verify the handoff and close C12

`python3 tools/delaycue_steps.py verify C12` passed 129 Python checks across 37 suites with zero failures or skips, plus all 12 web tests. Run `bc12ba9514a4495abf5a765dcb5103f5` covered `e4e8a82716a6a4df7e886b20a05125c7b8202d19ecc296b61a284ec725747939`. Both Bandit passes matched the standalone checks. The six layout checks found no overflow or browser errors. Restore passed and all three purges left zero copies. Across 288 comparisons the local models preserved decisions, citations, top-three recall and fallback choices. Search rank changed in 17 of 288 comparisons with the previous run.

The [acceptance record](docs/acceptance.md), [results](docs/results.md) and [handoff](docs/handoff.md) describe this run. All 31 [report digests](docs/evidence/reports/manifest.json) and 24 frozen inputs verified. Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Independent review and the operator exercise remain pending. Stop at Core 1.0 with all future releases inactive.

## Core 1.0 maintenance · C11 keyboard assignment

### 1 · Reproduce the missing focus on Assign

On `b5f1a164670d27b1194c663fc3b9e3ce29bc441c55c8322dd3763c227d0b4299`, `make gate-C11` passed the 19 previous checks and 12 web tests. The new check in `tests/test_C11.py` reached **Assign** by keyboard on #4821 and pressed Enter. The **Assign to** list appeared but did not receive focus. The proposed `ci/inventory.json` adds this check to the previous 129 tests.

Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Next, focus the owner list in `web/src/Case.tsx`, rebuild and run `make gate-C11` and `make test-static`.

### 2 · Focus the owner list when Assign opens

In `web/src/Case.tsx`, opening an editor now focuses the owner list for assignment and the text area for other actions. On #4821, the lead pressed Enter on **Assign**, selected Amy with the down arrow and reached **Confirm assign** with one Tab. The saved case and the displayed owner both showed Amy.

After rebuilding on `16e1b5fbb1078ee5288810fd15eec855c304f6a7c2a87585aa01484a1112450c`, `make gate-C11` passed all 20 Python checks and 12 web tests. `make test-static` checked 28 files with zero policy findings and the same three reviewed exceptions. Schema `010c`, model manifests and index generation 1 are unchanged. Next, run `python3 tools/delaycue_steps.py verify C12` and inspect `build/reports/` before archiving.

### 3 · Verify keyboard assignment and close C12

`python3 tools/delaycue_steps.py verify C12` passed 130 Python checks across 37 suites with zero failures or skips, plus all 12 web tests. Run `e5bdacee868f4043bf982e02e7aa4e26` covered `16e1b5fbb1078ee5288810fd15eec855c304f6a7c2a87585aa01484a1112450c`. Both Bandit passes matched the standalone checks. The six layout checks found no overflow or browser errors. Restore passed and all three purges left zero copies. Across 288 comparisons the local models preserved decisions, citations, top-three recall and fallback choices. Search rank changed in 1 of 288 comparisons with the previous run.

The [acceptance record](docs/acceptance.md), [results](docs/results.md) and [handoff](docs/handoff.md) describe this run. All 31 [report digests](docs/evidence/reports/manifest.json) and 24 frozen inputs verified. Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Independent review and the operator exercise remain pending. Stop at Core 1.0 with all future releases inactive.

## Core 1.0 maintenance · C11 warehouse sync in Operations

### 1 · Reproduce conflicting warehouse sync ages

On `ded644c3461c1e52a9bebb04e2808360e2d3fe0e6f60c6e4da6e27a7476e3f52`, `make gate-C11` passed the previous 20 Python checks and 12 web tests. The new two-session check in `tests/test_C11.py` failed after the lead simulated a stale feed. The engineer refreshed the toolbar and saw a 55-minute gap there, but Source coverage still said 0 minutes. The proposed `ci/inventory.json` retains the previous 130 checks.

Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Next, connect both refresh controls in `web/src/Reports.tsx`, rebuild and run `make gate-C11` and `make test-static`.

### 2 · Refresh Source coverage with the workspace

In `web/src/Reports.tsx`, both controls now refresh the workspace and read Operations again even when the clock has not moved. If the readings differ when Ian returns from Audit, Source coverage asks him to refresh. The extended check in `tests/test_C11.py` verified both controls, a fresh health request with an unchanged clock and recovery after returning from Audit.

On the rebuilt source `8803b020aa5a1eedd86f2310cf54e5c976983ed8377e2c580cc05f2780c895e8`, `make gate-C11` passed all 21 Python checks and 12 web tests. `make test-static` checked 28 files with zero policy findings and three reviewed exceptions. Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Next, run `python3 tools/delaycue_steps.py verify C12` and inspect `build/reports/` before archiving.

### 3 · Verify warehouse sync in Operations and close C12

`python3 tools/delaycue_steps.py verify C12` passed 131 Python checks across 37 suites with zero failures or skips, plus all 12 web tests. Run `6843b8f3a8124e62b3c18c38aea57d5a` covered `8803b020aa5a1eedd86f2310cf54e5c976983ed8377e2c580cc05f2780c895e8`. Both Bandit passes matched the standalone checks. The six layout checks found no overflow or browser errors. Restore passed and all three purges left zero copies. Across 288 comparisons the local models preserved decisions, citations, top-three recall and fallback choices. Search rank changed in 12 of 288 comparisons with the previous run.

The [acceptance record](docs/acceptance.md), [results](docs/results.md) and [handoff](docs/handoff.md) describe this run. All 31 [report digests](docs/evidence/reports/manifest.json) and 24 frozen inputs verified. Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Independent review and the operator exercise remain pending. Stop at Core 1.0 with all future releases inactive.

## Core 1.0 maintenance · C11 checklist outcome export

### 1 · Reproduce a header-only download

On `49d5c43be9fc82fb6abbf3083291e4daf4b7009d3d54a3aa2cd60f49773550ae`, `make gate-C11` passed all 21 previous Python checks and 12 web tests. The new check in `tests/test_C11.py` showed five approved matches across seven requests but only four attempted cases. The CSV contained just its header. The test failed because Performance still offered **Export CSV** beside Eligible requests. The proposed `ci/inventory.json` keeps all 131 existing checks.

Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Next, tie the export link to reportable checklist outcomes in `web/src/Reports.tsx`, rebuild and run `make gate-C11`, `make gate-C06` and `make test-static`.

### 2 · Offer the export when it has outcome rows

In `web/src/Reports.tsx`, **Export checklist outcomes CSV** now appears with the report controls only when the report contains a qualifying version. The API, CSV columns and privacy rules are unchanged. In `tests/test_C11.py`, the link was absent at four attempts. After the fifth attempt and a refresh, the CSV contained one row with five displays and five attempts. Eligible request totals stayed separate.

On the rebuilt source `d45d8229215dff425351be389b71a2db2055a6b57f5c26cdcfc4aa52b2c0fe3b`, `make gate-C11` passed all 22 Python checks and 12 web tests. `make gate-C06` passed five checks. `make test-static` checked 28 files with zero policy findings and three reviewed exceptions. Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Next, run `python3 tools/delaycue_steps.py verify C12` and inspect `build/reports/` before archiving.

### 3 · Verify checklist outcome exports and close C12

`python3 tools/delaycue_steps.py verify C12` passed 132 Python checks across 37 suites with zero failures or skips, plus all 12 web tests. Run `77b408e6bac841288947968096f7be11` covered `d45d8229215dff425351be389b71a2db2055a6b57f5c26cdcfc4aa52b2c0fe3b`. Both Bandit passes matched the standalone checks. The six layout checks found no overflow or browser errors. Restore passed and all three purges left zero copies. Across 288 comparisons the local models preserved decisions, citations, top-three recall and fallback choices. Search rank changed in 7 of 288 comparisons with the previous run.

The [acceptance record](docs/acceptance.md), [results](docs/results.md) and [handoff](docs/handoff.md) describe this run. All 31 [report digests](docs/evidence/reports/manifest.json) and 24 frozen inputs verified. Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Independent review and the operator exercise remain pending. Stop at Core 1.0 with all future releases inactive.

## Core 1.0 maintenance · C10 removal alerts

### 1 · Reproduce a false removal alert

On `25afe903d1102ed5afd41f01ce5640ba62501b406bb5964018e30c2ace2c4dae`, `make gate-C10` passed the 12 existing checks. The new test in `tests/purge.py` aged a failed timer job past the 24-hour deadline. The worker logged one `queue.overdue` event and no `purge.overdue` event. Operations still showed an overdue removal, failing the new check. The proposed `ci/inventory.json` preserves the 132 existing tests.

Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Next, count the removal event in `src/delaycue/api/operations.py` and run `make gate-C10` and `make test-static`.

### 2 · Count late removals separately from queue alerts

In `src/delaycue/api/operations.py`, the count now uses the exact `purge.overdue` audit action. In `tests/purge.py`, an expired timer left the removal count at zero. Cleanup six simulated minutes after revocation produced one removal alert. Repeating maintenance preserved that count. The queue alert remained in the audit log and the other company saw zero removal alerts.

On `dd4d5adddedef32d32672aab0aa4bf0d535442c82c91de994482213dae4200f0`, `make gate-C10` passed all 13 checks. `make test-static` checked 28 files with zero policy findings and three reviewed exceptions. Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Next, run `python3 tools/delaycue_steps.py verify C12` and inspect `build/reports/` before archiving.

### 3 · Verify the removal alert count and close C12

`python3 tools/delaycue_steps.py verify C12` passed 133 Python checks across 37 suites with zero failures or skips, plus all 12 web tests. Run `22de5a44648143f6acb2b9ce185718ca` covered `dd4d5adddedef32d32672aab0aa4bf0d535442c82c91de994482213dae4200f0`. Both Bandit passes matched the standalone checks. The six layout checks found no overflow or browser errors. Restore passed and all three purges left zero copies. Across 288 comparisons the local models preserved decisions, citations, top-three recall and fallback choices. Search rank changed in 14 of 288 comparisons with the previous run.

The [acceptance record](docs/acceptance.md), [results](docs/results.md) and [handoff](docs/handoff.md) describe this run. All 31 [report digests](docs/evidence/reports/manifest.json) and 24 frozen inputs verified. Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Independent review and the operator exercise remain pending. Stop at Core 1.0 with all future releases inactive.

## Core 1.0 maintenance · C11 Escape during text composition

### 1 · Reproduce lost drafts

On `d554cd4c2c26b8806b90c0f8dba7e3ba9af6c3dee2161023ae78d00dfcc38ac9`, `make gate-C11` passed all 22 existing checks. Both new cases in `tests/test_C11.py` failed. A synthetic Escape keydown marked as composing closed the pickup question and the unsent delivery report. Both fields disappeared before the focus check. The proposed `ci/inventory.json` retains all 133 prior tests.

Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Next, share the delivery case Escape handler in `web/src/Case.tsx` and `web/src/Pickup.tsx`, rebuild and rerun `make gate-C11`.

### 2 · Keep Escape available to the text field

The report form and pickup case now use the delivery case handler. It leaves the field open when the key event is marked as composing or a control has already handled Escape. Both drafts retained their values and focus. An ordinary Escape closed each panel and returned focus to its inbox control.

On `4979d91a8bc1fb856bbded63daf8411e6b8a708d754b2c1abac56921e851f5b6`, `make gate-C11` passed all 24 checks and 12 web tests. `make test-static` checked 28 files with zero policy findings and three reviewed exceptions. Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Next, run `python3 tools/delaycue_steps.py verify C12` and review `build/reports/` before archiving.

### 3 · Verify keyboard behavior and close C12

`python3 tools/delaycue_steps.py verify C12` passed 135 Python checks across 37 suites with zero failures or skips, plus all 12 web tests. Run `7034c9958bc5442f83859ab42f40a891` covered `4979d91a8bc1fb856bbded63daf8411e6b8a708d754b2c1abac56921e851f5b6`. Both Bandit passes matched the standalone checks. The six layout checks found no overflow or browser errors. Restore passed and all three purges left zero copies. Across 288 comparisons the local models preserved decisions, citations, top-three recall and fallback choices. Search rank changed in 7 of 288 comparisons with the previous run.

The [acceptance record](docs/acceptance.md), [results](docs/results.md) and [handoff](docs/handoff.md) describe this run. All 31 [report digests](docs/evidence/reports/manifest.json) and 24 frozen inputs verified. Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Independent review and the operator exercise remain pending. Stop at Core 1.0 with all future releases inactive.

## Core 1.0 maintenance · C11 Performance refresh

### 1 · Reproduce stale request totals

On `17e92af61d40def1f324c6f1def9bf30957d171434b800fafb04694a1990093d`, `make gate-C11` passed the 24 prior checks. In the new `tests/test_C11.py` check, a fifth case brought the Performance API to one approved match in five eligible requests. The open report still displayed “Suppressed” after the engineer used the toolbar refresh. The proposed `ci/inventory.json` retains all 135 earlier tests.

Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Next, use the refreshed case list in `web/src/Reports.tsx`, rebuild the UI and run `make gate-C11`, `make gate-C06` and `make test-static`.

### 2 · Update Performance when the workspace refreshes

In `web/src/Reports.tsx`, Performance now reloads when the workspace replaces its case list. With the demo clock paused, a toolbar refresh showed one match in five requests on the report. A later request and a report refresh showed two matches in six. The CSV stayed hidden because the version had fewer than five attempted cases.

On `f2ff3609ae3024dc936ea1a02f0f4aab520e0c03279a0a360aeddb437a0151c6`, `make gate-C11` passed 25 checks and 12 web tests. `make gate-C06` passed five checks. `make test-static` found zero policy violations and three reviewed exceptions in 28 files. Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Next, run `python3 tools/delaycue_steps.py verify C12` and inspect `build/reports/` before archiving.

### 3 · Verify the Performance refresh and close C12

`python3 tools/delaycue_steps.py verify C12` passed 136 Python checks across 37 suites with zero failures or skips, plus all 12 web tests. Run `3e2fb9c4c21f4671938c4395b73d2353` covered `f2ff3609ae3024dc936ea1a02f0f4aab520e0c03279a0a360aeddb437a0151c6`. Both Bandit passes matched the standalone checks. The six layout checks found no overflow or browser errors. Restore passed and all three purges left zero copies. Across 288 comparisons the local models preserved decisions, citations, top-three recall and fallback choices. Search rank changed in 23 of 288 comparisons with the previous run.

The [acceptance record](docs/acceptance.md), [results](docs/results.md) and [handoff](docs/handoff.md) describe this run. All 31 [report digests](docs/evidence/reports/manifest.json) and 24 frozen inputs verified. Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Independent review and the operator exercise remain pending. Stop at Core 1.0 with all future releases inactive.

## Core 1.0 maintenance · C04 overdue case actions

### 1 · Reproduce duplicate escalations

On `d987d79ecdd1ce88d7b001fcae1b22a57c99d40cfe2c83548dc2a919e7a55af6`, `make gate-C04` passed the eight earlier checks and failed both new examples in `tests/cases.py`. At the five-minute deadline, the lead acknowledged #5302 and snoozed #5303 after each had escalated. A second timer sweep at the same time added another escalation to both timelines. The proposed `ci/inventory.json` adds these two cases to all 136 prior checks.

Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Next, preserve the escalation in `src/delaycue/cases/__init__.py` and run `make gate-C04` and `make test-static`.

### 2 · Keep the original escalation visible

In `src/delaycue/cases/__init__.py`, **Acknowledge** and **Snooze** now record the lead’s action on an escalated case and preserve its state and deadline. A second timer sweep leaves each timeline at three events and the revision unchanged. Reopening a resolved case still starts a new deadline.

On `3fd9502b3a8976899aa3fda0576863f8a838870e12ed38b9af196b1ddacf09cd`, `make gate-C04` passed all ten checks. `make test-static` found zero policy violations and the same three reviewed low warnings in 28 files. Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Next, run `python3 tools/delaycue_steps.py verify C12` and check the reports in `build/reports/`.

### 3 · Verify the deadline behavior across Core 1.0

`python3 tools/delaycue_steps.py verify C12` passed 138 Python checks across 37 suites and all 12 web tests with zero failures or skips. Run `376ba82b541048d6a31dd3bf2765b8f2` covered `3fd9502b3a8976899aa3fda0576863f8a838870e12ed38b9af196b1ddacf09cd`. Both scans matched the standalone checks. Restore passed, all three purges left zero copies and six layout checks found no overflow or browser errors. Both local models ran. Decisions, citations, top-three recall and fallback choices matched the prior replay. All 288 search rankings matched the previous run.

The [acceptance record](docs/acceptance.md), [results](docs/results.md) and [handoff](docs/handoff.md) describe this run. All 31 [report digests](docs/evidence/reports/manifest.json) and 24 frozen inputs verified. Schema `migrations/010c.sql`, model manifests and index generation 1 are unchanged. Independent review and the operator exercise remain pending. Stop at Core 1.0 with all future releases inactive.

## C12 · Fractional pickup estimates

### 1 · Reproduce the cutoff discrepancy

At 3:35 PM ET, 25.5 minutes of preparation puts readiness 30 seconds after the 4 PM pickup. On `98e765f087208f51ae644025c32f2eba55b379d1264bd76eb069217e78d4a6a5`, `make gate-C03` failed the new check in `web/tests/risk.test.mjs`. The formatter showed 4:00 PM ET despite −0.5 minutes of slack. The other 12 web tests passed. The gate stopped before the new median assertions in `tests/rule.py` ran.

Schema `migrations/010c.sql`, both model manifests and index generation 1 are unchanged. Next, preserve seconds in `web/src/format.ts`, rebuild and rerun `make gate-C03`.

### 2 · Preserve the half minute

The shared Eastern time formatter checks the adjusted time for nonzero seconds. The chart now distinguishes the 4:00 PM ET pickup from 4:00:30 PM ET readiness. The last useful start is 3:34:30 PM ET. With 15 jobs taking 25 minutes and 15 taking 26, the existing rule returns −0.5 minutes of slack and flags the pickup. The rule and whole-minute labels are unchanged.

On `4c58e48a28fb676d0b15b2f1ce2ad4c2be02ab5776f7902bb4ae90c8c7d051a8`, `make gate-C03` passed 16 Python checks and 13 web tests. The new median assertions extend an existing test, so the pytest inventory is unchanged. `make test-static` scanned 28 files with zero policy findings and three reviewed low warnings. Schema `migrations/010c.sql`, both model manifests and index generation 1 are unchanged. Next, run `python3 tools/delaycue_steps.py verify C12` and inspect `build/reports/`.

### 3 · Verify the final pickup display

`python3 tools/delaycue_steps.py verify C12` passed 138 Python tests across 37 suites and 13 web tests with no failures or skips. Run `aa6b696c75824085b38e726709974fa1` covered `4c58e48a28fb676d0b15b2f1ce2ad4c2be02ab5776f7902bb4ae90c8c7d051a8`. Both scans matched the standalone checks. Restore passed, three purges left zero copies and six layout checks found no overflow or browser errors.

Both local models ran. Across 288 comparisons, 23 search rankings changed while top-three recall, decisions, citations and fallback choices stayed the same. All 24 frozen inputs and 31 [report digests](docs/evidence/reports/manifest.json) verified. The [acceptance record](docs/acceptance.md), [results](docs/results.md) and [handoff](docs/handoff.md) reflect this run. Schema `migrations/010c.sql`, both model manifests and index generation 1 are unchanged. Independent review and operator testing remain pending. Stop at Core 1.0 with future releases inactive.
