# Local controls and test results

The [timeline](timeline.md) records each milestone in UTC. The [archived reports](evidence/reports/) preserve the original results. A new local run writes to the ignored `build/reports/` directory. Each entry permits dependent local engineering work only. A failing or missing mandatory check prevents the local pass. See the final regression for current evidence. External assurance remains separate.

### C01 · Passed locally

`python tools/delaycue_steps.py verify C01` on `9abc2f1eadc86f271168a19df9262ea5f8cf8d36f2d8d2670176820a6b21c3c4` · [receipt](evidence/core/C01.json) · [test records](evidence/reports/C01.json)

clean-boot (1) · environment-boundary (1) · real-input-denied (10)

### C02 · Passed locally

`python tools/delaycue_steps.py verify C02` on `7017941554364d93345292198c21fa673133d6afa44d5494b312b6ed3448b546` · [receipt](evidence/core/C02.json) · [test records](evidence/reports/C02.json)

pooled-connections (4) · role-boundary (1) · tenant-boundary (1)

## Control mapping through C03

- C01 restart, worker pulse, assets and anonymous health use test_restart. The parent marker and socket boundary use test_environment. A closed fixture adapter has no remote client path. The ten named ingress denials exercise the same guard used during bootstrap and dequeue. The first Compose boot additionally exercised local peer identity mapping, asset bytes, repeated bootstrap and liveness. Docker in this managed workspace needed its session CA supplied only during the dependency build.
- C02 test_order_scope, test_sessions and test_reuse use actual runtime connections. The jobs tests kill progress after lease acquisition, revoke authority, force rollback, back off and dead-letter. Roles are simulated with independent server sessions. The sign-in shortcut is unsuitable for any real identities. The retention schedule is in retention.md.
- C03 rule.py covers the thresholds, calendar, unknown inputs and confirmation logic. test_C03.py covers deduplication, received-time correction, protected source links, divergent cutoffs and stale recovery. Browser rendering and accessibility are checked separately at C11.

### C03 · Passed locally

`python tools/delaycue_steps.py verify C03` on `5063cb238481ca012b107eb9068e6e1084fa4717c5230b3d159b143495611f15` · [receipt](evidence/core/C03.json) · [test records](evidence/reports/C03.json)

pickup-math (4) · stale-feed (4) · time-integrity (2)

### C04 · Passed locally

`python tools/delaycue_steps.py verify C04` on `8cb63537d21771da1d586271457ad98ac44cc58271d52ed1722c452a69b841ec` · [receipt](evidence/core/C04.json) · [test records](evidence/reports/C04.json)

case-lifecycle (2) · chat-reset (3) · handoff (2)

### C05 · Passed locally

`python tools/delaycue_steps.py verify C05` on `fa1381238aad566c9469949da1f0ba4bc828ea201fdd5634e2e61541080dc699` · [receipt](evidence/core/C05.json) · [later standalone recheck](evidence/reports/C05.json)

independent-review (2) · lexical-reuse (2) · withdrawal (2)

C04 covers each of the four case boundaries through tests/cases.py, tests/chat.py and test_shift_change. C05 covers the contribution and review sequence through the HTTP clients in test_C05 and conflicting reviewers in review.py. A denial previously waited on a foreign-key lock during review. The negative review test exercises rollback before audit. C06 compares display and verified outcomes in test_fixture_and_correction. Across 12 attempts, 10 known and two unknown, the observed result moved from 9/10 to 8/10 after a versioned correction. tests/memories.py verifies role suppression and independent memory effects.

### C06 · Passed locally

`python tools/delaycue_steps.py verify C06` on `3987c135eb7c3155be962ebf6b7f694f0b842861c2cb536d35f39d0c7b859f0b` · [receipt](evidence/core/C06.json) · [test records](evidence/reports/C06.json)

memory-isolation (2) · privacy-suppression (1) · usage-accounting (1)

### C07 · Passed locally

`python tools/delaycue_steps.py verify C07` on `d00f9ba1c9513ba64f04fd7203a6ce9a938b35838341a663ea913ceff1490935` · [receipt](evidence/core/C07.json) · [later standalone recheck](evidence/reports/C07.json)

indexing-recovery (2) · real-pgvector (4) · scoped-retrieval (3)

C07 exercised a clean pgvector installation and an upgrade from the 0.8.6 extension catalog with the pinned 0.8.7 binary. The scoped search smoke test uses six eligible articles, a more similar ineligible document, two distinct users, authorization changes and real CPU inference. The zero-overlap query missed text search. Exact cosine and hybrid both retrieved the approved article. See [per-query observations](evidence/reports/retrieval-smoke.json).

C08 uses constrained SmolLM2 inference. A fully supported development question initially generated an abstention, surfaced as a deterministic fallback. A more explicit instruction about evidence and output mode fixed that example before benchmark freeze. test_real_supported_response requires a real validated generation. test_invalid_fields_cannot_change_a_display replays a completion with eight corruptions, separately from generator evidence. test_authorization_rechecked_after_inference_before_release exercises both grant loss and article withdrawal. The [example](evidence/reports/validated-answer.json) contains only sanitized approved material.

### C08 · Passed locally

`python tools/delaycue_steps.py verify C08` on `6740569648d662c6719fd4cc4132cf3520b0edcec66d3f9d0f32ae408323f04b` · [receipt](evidence/core/C08.json) · [test records](evidence/reports/C08.json)

citation-validity (2) · local-generation (4) · safe-fallback (5)

C09 uses the predeclared endpoint, held-out family cluster bootstrap, safety floor and versioned plan. See [the freeze](../evals/frozen.json), [run history](../evals/rubric.md), [paired report](results.md), [sanitized observations](evidence/reports/decisions.json) and [component check](evidence/reports/generation-component.json). The corpus, decision time and scoring rubric are shared across methods. Each measured method runs through the application services. The first run encountered an over-broad privacy check, then stopped. test_address_language_is_not_a_private_location retains that counterexample. The later report records the same exposed dataset. Human labels remain absent, and the engine cannot estimate time saved.

### C09 · Passed locally

`python tools/delaycue_steps.py verify C09` on `478bfc9447a4a253762a05372904c24ae983fb0c7a40f119c5ab6fc3028963c9` · [receipt](evidence/core/C09.json) · [test records](evidence/reports/C09.json)

decision-record (1) · escalation-quality (2) · paired-evaluation (4)

C10 evidence separates loss of permission from physical cleanup. [Purge observations](evidence/reports/purge.json) record each trigger, edition, clock, deadline, separate wall timings, overdue alert and remaining copies. The controlled six-minute delay is an intentional deadline miss. Workflow checks include an open non-owner connection, active advice, reauthorization after inference, retained colleague access, revoked leases, no-vector mode, expired text, inactive index generations and private turns. The restore rehearsal uses a second PostgreSQL instance. The first post-restore positive test used a phrase that the question vocabulary reduced to an empty query. It now uses permitted scan terminology to verify still-authorized vectors after rollback. The test for the retired edition remains unchanged.

### C10 · Passed locally

`python tools/delaycue_steps.py verify C10` on `e0433b8c4d1eca5e9f45ee229ab19953f45df9930ca3c1e5a064b90d6db53ea0` · [receipt](evidence/core/C10.json) · [test records](evidence/reports/C10.json)

access-withdrawal (6) · restore-replay (2) · timed-purge (2)

### C11 · Passed locally

`python tools/delaycue_steps.py verify C11` on `0d90eb793c9eb3d58034bcdde9a22279b3d59f80a2d5ffb8eee0d43a5d53e7bd` · [receipt](evidence/core/C11.json) · [test records](evidence/reports/C11.json)

accessible-layout (2) · browser-journey (1) · handoff-evidence (1)

C11 checks a lexical journey with separate browser profiles, contact-data preview, duplicate report, pending contribution, other-company denial and open-session withdrawal. The accessible layout suite used Chromium keyboard, reduced motion, simulated touch, visual scale, an invalid form, a controlled health outage and six widths. [Gallery](gallery.md) and [operator protocol](operator-exercise.md) show the output and remaining gaps. The two automated axe reports cover the initial inbox only. A canceled speculative icon request during navigation is allowed only for that exact local asset after explicit load and decode checks. No application fetch failure is exempt.

## Reading the final regression

The helper archives checkpoint receipts under docs/evidence/core. Reopening C12 refreshes only its receipt. Standalone checks generate new run IDs. The C05 and C07 individual test records were refreshed by later checks, so their IDs differ from the milestone receipts. Use the final [per-test regression](evidence/reports/C12.json) and [digest manifest](evidence/reports/manifest.json) together for a single source snapshot. All other per-milestone counts describe their original checkpoints. Running local checks again replaces the corresponding files in build.

| Proof | What is checked | Consequence |
|---|---|---|
| [Earlier Compose build rehearsal](compose.md) | Exact local assets, both runtime identities, unauthorized API paths, restart, migrations and worker pulse | Local synthetic launch only |
| [Test plan](../ci/inventory.json) | Every mandatory suite and test by name, failure on skipped or absent checks | A changed inventory requires independent review |
| [Promotion denials](evidence/reports/promotion-denial.json) | Signed synthetic claim, all candidate components, untrusted key, stale, duplicate, missing, malformed and substituted results | Evidence consistency alone cannot authorize release |
| [Lifecycle](evidence/reports/replacement.json) | New pooling, actual ONNX vectors, incomplete index denial, atomic generation switch, rollback and erasure | Only the original generation is enabled |
| [Recovery](evidence/reports/restore.json) | Authenticated dump and isolated login denial until authoritative replay | Missing ledger blocks reads and workers |
| [Access guard](../tests/test_C12.py) | Partial, stale, disconnected and apparently complete review snapshots, no credential return or network connection | All real operations remain disabled |

The original, pre-maintenance native smoke ran `make demo-rag` on a new private cluster, checked `/api/health`, authenticated as the synthetic engineer, requested `/api/operations` and `/api/risk`, signed out and stopped the processes. It returned a live worker, Hybrid search, Local AI ready, no queue backlog and −20 minutes of slack. Native and Compose use separate databases. The image contains the bundled C09 card. The final evidence package contains timings from the integrated replay.

## Security maintenance

The three standalone coordinator self-tests also passed in a disposable runner. They are outside the application totals. The [baseline](evidence/bandit-before.json) covers the original 20 findings. The [new scanner tests](../tools/static_check.py) require exact coverage and verify the three exceptions separately. The original 95 pytest nodes retain their suite assignments. The 11 additions exercise socket isolation, deterministic fixture history, typed SQL, freeze integrity, command restrictions, listener checks and static evidence. The [1.2 replay](../evals/frozen-1.2.json) retains the 1.1 thresholds, labels, models and inputs apart from the documented implementation changes.

## Core 1.0 maintenance

The first focused runs failed on a superseded completion and a reported case that stayed open after Escape. After the fixes, `make gate-C03` passed 11 checks and `make gate-C11` passed four on `7da2f96de3c5f7e2de07f87e2d53baf1cf46b7f64727ead2b7e4939eff7ba12f`. The [comparison test](../tests/test_C03.py) covers the receipt cutoff, the inclusive 56-day boundary, a fall from 31 to 30 to 29 comparable jobs, fallback, replay and the other company. The [employee journey](../tests/journey.py) checks that Escape collapses the reported case, restores focus to its inbox entry and lets Enter reopen the same case. The proposed inventory adds one time-integrity test and retains every prior test and suite assignment. Independent review is pending.

The [UTC calendar regression](../tests/test_C03.py#L60-L81) first returned 8 PM ET for a June pickup at 20:00 UTC. After conversion to Eastern time, both the risk response and the linked fact show 4 PM ET. The calculation still gives 25 minutes remaining and −20 minutes of slack. `make gate-C03` passed 12 checks in that run. The proposed inventory retains all 107 previous tests and adds this time-integrity check. Independent review remains pending.

## Community files

The [bug report](../.github/ISSUE_TEMPLATE/bug.yml) and [accessibility report](../.github/ISSUE_TEMPLATE/accessibility.yml) passed local YAML parsing, duplicate-key and field checks, and validation against the [SchemaStore issue form schema](https://json.schemastore.org/github-issue-forms.json). The templates contribute to the source fingerprint. The complete C12 rerun used the same application code, models, test inventory and workflow. These checks do not establish how GitHub will display the forms.

## Manual handoff

The [long handoff regression](../tests/test_C11.py#L60-L106) first failed because an earlier note filled the draft before the latest result and deadline. After the fix, `make gate-C11` passed five checks on the manual handoff revision. The first C12 replay stopped when the reopened case heading lacked focus, leaving the outage screenshot unavailable. The inbox now focuses the heading after React replaces the form. Chromium verified focus, the short draft, an excerpt with intact emoji, the latest result, the receiving lead, the original deadline and both unabridged timeline notes. The proposed inventory adds one browser journey and retains all 108 prior tests. Independent review is pending.

## Shared warehouse clock

The [two-session check](../tests/test_C11.py#L109-L155) reproduced an unknown pickup alongside “Warehouse sync just now” after a lead simulated a stale feed. On the corrected build, the employee refreshed and saw the 55-minute age in both the toolbar and the case. Recovery, a five-minute advance and a clock reset also passed. The reset cleared the outdated answer while keeping #5302 open. `make gate-C11` passed all six checks. The proposed inventory adds this journey to the previous 109 tests. Independent review remains pending.

## Resolution timing

The [timing regression](../tests/test_C06.py#L38-L110) caught a ten-minute median for five cases that closed in five minutes. After [migration 010c](../migrations/010c.sql), the API and CSV reported a five-minute median from five of six verified resolutions. The sixth had no closure event. Reopening and closing again excluded the old timing until another review, including when the simulation clock stayed still. An outdated verification received HTTP 409. `make gate-C06` passed five checks and `make gate-C11` passed six. The proposed inventory retains all 110 earlier checks. Independent review is pending.

## Outcome report refresh

The [outcome review journey](../tests/test_C11.py#L158-L216) reproduced an outdated timeline after an employee closed #5302 and a stale save confirmation after reopening. The engineer can now refresh the report, see the new closure and submit the displayed case revision. An unchanged refresh retains the draft. After reopening, a workspace refresh shows the new reason and clears the old confirmation. `make gate-C11` passed all seven checks. The proposed inventory retains all 111 earlier checks. Independent review is pending.

## Delivery report recovery

The [mobile regression](../tests/test_C11.py#L230-L277) caught a retry that replaced shipment #5302 with the default #5301. At 390 × 844 the corrected form kept #5302 and all three answers, including an edit made during the outage. Retry sent no report. **Open case** sent one and the case showed #5302. All eight C11 checks passed locally.

## Auditor workspace refresh

The [auditor check](../tests/test_C11.py#L280-L320) reproduced a 3:35 PM display after the lead advanced the clock to 3:40 PM ET. With the fix, both refresh buttons read only the session and audit endpoints. The display showed the new time, a 55-minute feed gap and a later report event while the clock stayed fixed.

The [two-tab check](../tests/test_C11.py#L323-L360) verified that an interrupted read hides the timeline until retry succeeds. After the second tab switched workspaces, the original tab returned to sign-in without requesting another log. All ten C11 checks passed locally. The server’s [role matrix](security.md#role-matrix) is unchanged.

## Shipment evidence after cutoff

Three [shipment checks](../tests/test_C03.py#L127-L166) reproduced missing details on the risk card. After the fix, `make gate-C03` passed all 15 checks. The source now identifies a reported miss, retains a conflicting on-time handoff and shows fractional seconds for a late scan. The [three outcomes](milestones/C03.md#check-the-shipment-after-cutoff) agree with the unchanged R01 rule. Each test also checks the pre-receipt view, the authorized fact link and denial to the other company.

## Owner filter after a handoff

The [two-session check](../tests/test_C11.py#L363-L398) reproduced an empty list while the menu incorrectly showed **All owners**. After the fix, the selected employee stayed visible when the last matching report moved to the lead. Choosing **All owners** brought back both cases. Selecting **Unassigned** and clearing the filters also restored the list. All 11 checks in `make gate-C11` passed locally.

## Case drafts after refresh

Three [two-session checks](milestones/C11.md#refresh-a-case-during-a-handoff) reproduced an outdated handoff, a resolution form left open after reassignment and a late help reply that omitted a confirmed check. After the fix, refreshing an unchanged case preserved edits. When the case changed, even a direct form submission sent no request. Choosing **Hand off** again restored the latest check and deadline. One confirmation saved exactly one handoff at the current revision. Reassignment closed the former owner’s editor, and the delayed reply could no longer seed a new draft. All 14 checks in `make gate-C11` passed locally.

## Visible focus after closing a case

The [landscape test](../tests/test_C11.py#L528-L563) reproduced a focused entry entirely outside the 683 × 384 viewport. After the correction, Escape and the **Risk inbox** button both returned focus to a fully visible order entry. Enter reopened the case and focused its heading. Closing the report form also brought its button fully into view. All 15 checks in `make gate-C11` passed locally.

## Pickup comparison for an order with a completion record

The [regression for #4821](../tests/test_C03.py#L169-L195) first reproduced a 503 response from `/api/risk`. Restricting the evidence card to its four supported sources restored the response, but the comparison still included #4821. Excluding that shipment from the history query restored the original 31 jobs and 45-minute median. The warehouse link still worked and neither company could open the completion through the fact endpoint. All 16 checks in `make gate-C03` passed.

## Supporting cases in Engineering review

The [queue test](../tests/test_C11.py#L566-L619) first showed a new submission without an order number or supporting case. After the fix, **Refresh queue** loaded #5301 and its resolution. Reopening the case cleared the reviewer’s previous evidence and checkmark even though the submission revision stayed the same. The toolbar refresh reflected the contributor’s withdrawal.

The [recovery test](../tests/test_C11.py#L622-L655) caught a draft lost when a case request failed. With the correction, the missing case blocked approval and retrying the unchanged case preserved both inputs. All 17 checks in `make gate-C11` passed locally.

## Transfers after escalation

Before the fix, reassigning an escalated case left it open with an expired deadline. The next timer sweep advanced the case revision again. The [regression](../tests/cases.py#L79-L110) now verifies that assignment and handoff update the owner, retain the escalated state and leave one escalation in the timeline. Resolving and reopening the case starts a fresh five-minute timer. All eight checks in `make gate-C04` passed locally.

## Withdrawal after publication

The [two-session check](../tests/test_C11.py#L658-L695) first reproduced a pending withdrawal prompt that stayed open after **Check status** loaded Version 1. The same submission ID now keeps its confirmation only while the revision also matches. After publication, Amy had to select **Withdraw** again. The request sent the published revision and the server returned `withdrawn`. All 18 checks in `make gate-C11` passed locally.

## Handoff after help

The [C11 regression](../tests/test_C11.py#L698-L727) reproduced a draft that cut a confirmed result from “found the second scan was absent” to “found the second scan.” After the fix, **Skip to human help** kept the entire note, and the handoff saved the same text for the warehouse lead with the original deadline. All 19 checks in `make gate-C11` passed locally.

## Keyboard assignment

The [C11 keyboard check](../tests/test_C11.py#L730-L755) reproduced a visible **Assign to** list that did not receive focus. With the correction, Enter on **Assign** moved focus to the list. The lead selected Amy with the down arrow and reached **Confirm assign** with one Tab. Both the saved case and the screen showed Amy as owner. All 20 checks in `make gate-C11` passed locally.

## Warehouse sync in Operations

The [C11 regression](../tests/test_C11.py#L758-L802) reproduced a 55-minute sync gap in the toolbar while Source coverage reported 0 minutes. After the fix, a toolbar refresh showed 55 minutes in both places. A report refresh after recovery showed a fresh feed in both. An unchanged clock still allowed a new health check. Returning from Audit after the feed changed prompted a refresh before displaying a second age. All 21 checks in `make gate-C11` passed locally.

## Checklist outcome export

The [C11 regression](../tests/test_C11.py#L805-L854) caught a download with only column headings beside five approved matches in seven requests. With four attempted cases, the corrected page kept the request totals visible and hid the export. After the fifth attempt and a report refresh, **Export checklist outcomes CSV** returned one row with five displays and five attempts. The [privacy thresholds](milestones/C06.md#check-small-groups) stayed the same. All 22 C11 checks and five C06 checks passed locally.

## Removal alert count

The [C10 regression](../tests/purge.py#L141-L174) reproduced an overdue removal alert after a timer job reached its review deadline with no late purge. After the fix, Operations showed zero removal alerts for the timer and one after a purge finished a minute late. Both events remained in Audit. Repeating cleanup kept the count at one and the other company saw zero. All 13 checks in `make gate-C10` passed locally.

## Escape during text composition

Both [C11 checks](../tests/test_C11.py#L857-L889) first lost the draft when a synthetic Escape keydown marked as composing closed the pickup case or delivery report. After the fix, both fields retained focus and text during composition and when the field had already handled Escape. An ordinary Escape returned focus to the corresponding inbox control. All 24 checks in `make gate-C11` passed. [Native input method testing](milestones/C11.md#cancel-text-composition) remains pending.

## Performance after a workspace refresh

The [C11 regression](../tests/test_C11.py#L892-L921) reproduced a stale “Suppressed” value after the API returned one approved match in five eligible requests. With the clock unchanged, the toolbar refresh now shows **1 / 5**. A later request and **Refresh report** show **2 / 6**. The CSV stays hidden because no checklist has five attempted cases. All 25 C11 checks and five C06 checks passed locally.

## Overdue case actions

The [C04 regressions](../tests/cases.py#L113-L134) reproduced a second escalation at the original deadline after **Acknowledge** and **Snooze**. The timer now leaves each case at revision 3 with one report, one escalation and the lead’s action. All ten checks in `make gate-C04` passed, including escalation at a new deadline after reopening.

## Pickup estimates between minutes

With 25 minutes left and a 25.5-minute median, the [web regression](../web/tests/risk.test.mjs#L15-L21) initially showed the same 4:00 PM ET time for pickup and readiness. The chart now shows readiness at 4:00:30 PM ET. The [rule check](../tests/rule.py#L32-L37) confirms −0.5 minutes of slack and an at-risk status. All 16 Python checks and 13 web tests in `make gate-C03` passed.

## Separate assurance status

| Check | Status | Command or reference | Consequence |
|---|---|---|---|
| Python static analysis | **Passed locally** | `make test-static` and [the paired scan record](static.md) | All 17 medium findings removed. The normal policy returned zero and the audit with exceptions disabled returned exactly three reviewed low warnings. Independent review pending. |
| Protected workflow, artifact provenance and independent sign-off | **Unverified** | [Workflow](../.github/workflows/verify.yml), [protected controls](ci.md) | Promotion blocked. No trustworthy signer or protected policy was available. |
| Secret scan, dependency and image advisories, two image SBOMs | **Unverified** | [Exact scanner commands](../ci/run.sh) | Requires separately provisioned scanner pins, verified feeds and independent execution. |
| Human review and usability | **Unverified** | [Ten-minute operator exercise](operator-exercise.md) | No participant, qualitative feedback, screen reader study or verified time benefit. |
| Business effects and adoption | **Unverified** | [Evaluation limitations](results.md) | No causal or operational claim. |
| Merchant, public or production use | **Blocked** | [Authorization boundary](security.md) | Separate authority is absent, and the build has no connected entry point. |

### C12 · Passed locally

`python tools/delaycue_steps.py verify C12` on `4c58e48a28fb676d0b15b2f1ce2ad4c2be02ab5776f7902bb4ae90c8c7d051a8` · [receipt](evidence/core/C12.json) · [test records](evidence/reports/C12.json) · [Bandit audit](evidence/reports/bandit-audit.json)

access-withdrawal (6) · accessible-layout (6) · browser-journey (18) · case-lifecycle (4) · chat-reset (3) · citation-validity (2) · clean-boot (2) · decision-record (1) · environment-boundary (2) · escalation-quality (2) · full-regression (7) · handoff (3) · handoff-evidence (1) · independent-review (2) · indexing-recovery (2) · integrated-demo (1) · lexical-reuse (2) · local-generation (4) · memory-isolation (2) · paired-evaluation (5) · pickup-math (4) · pooled-connections (4) · portfolio-handoff (1) · privacy-suppression (1) · promotion-denial (5) · real-input-denied (10) · real-pgvector (4) · restore-replay (4) · role-boundary (1) · safe-fallback (5) · scoped-retrieval (4) · stale-feed (4) · tenant-boundary (1) · time-integrity (8) · timed-purge (3) · usage-accounting (2) · withdrawal (2)

## Final candidate

**138 passed across 37 suites, zero failures, zero skips.** The same isolated run passed all 13 Node tests, TypeScript validation, Vite rebuild, byte comparison against the served frontend and OpenAPI contract comparison. The offline runner used freshly seeded PostgreSQL and both real local models. The [manifest](evidence/reports/manifest.json) includes both Bandit outputs and the fresh integrated results. The local run does not authorize promotion.

| Milestone | Tests on final candidate | Demonstrated behavior |
|---|---:|---|
| C01 | 14 | Synthetic boot, repeatable fixture history, private sockets and blocked ingress |
| C02 | 6 | Isolated tenants, roles and pooled request state |
| C03 | 16 | Current shipment exclusion, Eastern pickup times, shipment evidence, corrected comparison window, cutoff boundaries and feed recovery |
| C04 | 10 | Confirmed steps survive a chat reset. Transfers, acknowledgements and snoozes preserve an existing escalation. |
| C05 | 6 | Pending fixes stay private and revocation ends reuse |
| C06 | 5 | Distinct attempts, corrected outcomes, verified resolution times and suppression |
| C07 | 10 | Bound query parameters, real MiniLM, pgvector and generation rollback |
| C08 | 11 | Validated local wording, refusals and mid-answer checks |
| C09 | 8 | Preserved original freeze, paired security replay and escalation safety |
| C10 | 13 | Timed removal, separate queue and purge alerts, closed command selection and isolated restore |
| C11 | 25 | Lexical journey, text composition, withdrawal after publication, review queue refresh and retry, visible focus on return, draft recovery, manual and assisted handoffs, keyboard assignment, reassignment, late replies, owner filters, warehouse sync in Operations, checklist outcome exports, clock, performance, outcome and audit refresh, responsive UI and operator protocol |
| C12 | 14 | Generated two-company demo, listener checks, exact inventory, both scans, promotion denials, replacement and handoff |

All rows use the same final revision and run ID `aa6b696c75824085b38e726709974fa1`. C01–C11 receipts retain their historical snapshots. All future releases remain inactive.
