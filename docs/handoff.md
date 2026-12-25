<img src="../assets/brand/delaycue-logo.png" width="216" alt="DelayCue">

# DelayCue Core 1.0 · Engineering handoff

**Owner decision** — Keep the text checklist as the local default. Decide whether four additional correct decisions in a small synthetic replay justify an independent, blinded operator exercise. No deployment or merchant access is authorized.

## Reproduce the product

Run `docker compose up --build` from a clean project and visit [http://127.0.0.1:8761/](http://127.0.0.1:8761/) on that host. The [Compose record](compose.md) documents a new installation, peer identities, browser check and restart. In the prepared workspace the project name is `delaycuefinal`. Use `docker compose -p delaycuefinal stop` before starting another profile. Follow [the native instructions](../README.md) for `make demo-rag`, then open the same address.

Start at the [five-minute demo](demo.md). Use separate browser profiles for Amy, Ben and Ian. The [gallery](gallery.md) captures the actual interface, including a vector outage and the withdrawn answer. The [ten-minute exercise](operator-exercise.md) is ready for an authorized independent reviewer. Human feedback and adoption remain pending.

## What an operator saw

At 3:35 PM ET on June 16, Newark had 25 minutes to pick up #4821. Preparation typically took 45 minutes. The lead saw −20 minutes of slack and a recommendation to check expedited picking. In Allentown the same order number had +100 minutes. A 55-minute-old feed suppressed the estimate at either site. Nothing in this evidence establishes a missed customer delivery.

Amy checked the second acceptance record on #5301 and offered a private fix. Ben reported #5302. The same company, a matching symptom and a pending submission were insufficient to show him advice.

| Point in the walkthrough | Observed result |
|---|---|
| Before publication | “The summary cannot establish what happened. No verified procedure matches yet. Hand off to the warehouse lead.” |
| After Ian's simulated engineering review | “The shipment is split into two parcels, but only one pickup scan appears in the summary.” The server showed “Open the packing manifest and compare each parcel’s tracking reference with its own carrier record.” It cited *Check each parcel's tracking reference*, v1, step 1. A second acceptance must be checked on this shipment. |
| Other company | No article, no private result, and 404 for the protected citation. |
| Vectors offline | Text search still supplied the authorized checklist. The interface changed its mode label. |
| After revocation | The open session lost the citation, then offered the original handoff. Restoring vectors did not restore access. |

## What changed the engineering decision

[Security replay 1.2](results.md) compared 72 synthetic cases across 12 related families. Text scored 67/72. Hybrid retrieval scored 71/72 with either the checklist or constrained generation. The paired hybrid improvement was 5.6 percentage points with a 95% family bootstrap interval of 0 to 12.5 points. The lower bound includes no gain. Generation produced 33 validated answers and two deterministic fallbacks among 35 displays. The other 37 decisions included clarifications, handoffs and one missed answer. All 36 mandatory negatives were handled correctly by each method. The trial detected zero unauthorized disclosures and zero unapproved actions.

All methods missed a packing-records question. A reviewer would need to examine that unnecessary handoff. The first evaluation stopped when a privacy rule rejected a general question containing “address”. The fix distinguishes a general term from address-like input. The in-app C09 card preserves the exposed 1.1 run. The 1.2 evaluation repeats those same cases and decision criteria after SQL hardening. Only the evaluation identifier changed in the plan. Its results cannot establish human usefulness or generalization. See [the decision record](decisions.md), [component example](evidence/reports/validated-answer.json) and [frozen protocol](../evals/plan-1.2.json).

The results card gives measured CPU, peak resident memory, cold start, retrieval and response latency. The two model/tokenizer pairs use 155.4 MiB. Dollar cost, time saved and verified business effects are unknown. The grammar permits a small set of supported explanations and abstention, with actions and citations rendered by the server. The migration rehearsal uses the same fixed model weights with different pooling and a separate dimension exercise. It did not test a second independently trained encoder.

## Operations and review boundary

In [Evidence → Operations](milestones/C11.md#check-warehouse-sync-in-operations), use **Refresh** or **Refresh report** to update both the toolbar and Source coverage. If the sync age changed while you were on another tab, refresh before relying on the displayed age.

Engineering owns disputed advice and review. Operations monitors source lag, retries, latency, worker heartbeat and overdue purges in Evidence. Use [the audit event names](milestones/C10.md#distinguish-queue-and-removal-alerts) to distinguish a late removal from a queue job that reached its review deadline. Use [the security guide](security.md) for containment and [the recovery drill](recovery.md) before enabling readers after an isolated restore. Restoring requires a surviving authoritative ledger. Access denial cannot recall an already viewed answer. Native database access assumes a trusted local account. Every fictional role is selectable by a local user.

See [acceptance by milestone](acceptance.md) and [the exact test inventory](../ci/inventory.json). A local gate proves only the tested synthetic behavior. The [local static scan](static.md) passed with three line-specific exceptions. Independent acceptance of these exceptions remains pending. [Independent verification](ci.md), external advisory and image checks, reviewer sign-off, operator feedback and deployment authorization are absent. **Promotion stays blocked.**

The owner selected the workflow, scope, release boundary and evaluation priorities. Codex implemented the application, wrote and ran synthetic tests, staged local models, prepared the demo and interpreted the results. No independent person has validated the implementation or supplied outcome labels. All later releases remain inactive.

## Security maintenance

The [finding register](static.md) traces all 20 baseline warnings. The changes eliminated all 17 medium findings. The app now binds one verified private address inside Docker and publishes only loopback. Tests and recovery use private storage. Search, indexing and ledger replay use fixed query structures with bound values. Start with [Compose verification](compose.md) to inspect the runtime and [recovery](recovery.md) to reproduce a quarantined restore.

Run `make test-static` after the two setup targets in the README. Bandit 1.8.3 found **zero policy findings and zero scanner errors** in 28 application files. The [audit with exceptions disabled](evidence/reports/bandit-audit.json) showed only the seeded synthetic shuffle (B311), subprocess import (B404) and restricted restore helper (B603). Review those statements again if their inputs or trust boundaries change. Before considering promotion, independent reviewers must validate the exception files and scanner lock against protected controls, review the expanded inventory, and run the [external verification process](ci.md).

## Reading resolution times

The [performance report](milestones/C06.md#check-the-time-to-resolution) measures minutes from case opening to the latest verified closure. Check **Timed / verified resolutions** for the sample size. [Export checklist outcomes CSV](milestones/C11.md#export-checklist-outcomes) appears once a version has five distinct attempted cases. The file includes `timed_resolutions` and `median_minutes`. Eligible request totals appear separately on screen. Use [either refresh control](milestones/C11.md#refresh-checklist-performance) to update Performance after another employee asks for help. A reopened case contributes no duration until an engineer verifies its new closure.

When verifying a recorded closure, send the displayed case revision as `case_rev` alongside the outcome revision `rev`. A missing or stale case revision for that closure returns HTTP 409. In **Verify outcomes**, choose **Refresh report** and read the updated timeline before resubmitting.

The [review screen](milestones/C11.md#refresh-the-outcome-timeline) loads the outcome and supporting case together. The case revision can advance while the outcome revision stays fixed. A refresh preserves drafts only while both revisions match. A reopened case loses the old save confirmation on refresh.

Run the usual bootstrap before serving an existing synthetic database. [Migration 010c](../migrations/010c.sql) links each new review of a resolved case to its closure revision. Earlier outcomes still count, but their timing stays unknown because the old records cannot establish which closure was reviewed. The [Compose rehearsal](compose.md) covered migrations through 010b. The current offline C12 run exercised 010c.

## Refreshing the risk inbox

After another operator changes the simulation, choose **Refresh**. The inbox uses the [pickup decision’s timestamps](../web/src/Inbox.tsx#L84-L96) for the displayed clock and warehouse age. A stale feed now shows the same gap in the toolbar and the pickup notice. If the clock or age changed, ask for help again to get current guidance. The [two-session walkthrough](milestones/C11.md#check-a-refresh-across-two-sessions) covers the lead and employee views.

If a refresh fails while you report a delivery issue, keep the [draft](milestones/C11.md#recover-an-unsent-delivery-report) open and choose **Try again**. You can edit it while the inbox is unavailable. Only **Open case** sends the report. Closing the form or reloading the page discards unsent changes.

## Transferring an escalated case

For [keyboard assignment](milestones/C11.md#assign-a-case-by-keyboard), press Enter on **Assign** to focus the owner list. Choose the new owner with the arrow keys, then Tab to **Confirm assign** and press Enter to save.

When you assign or hand off an escalated case, check the new owner and the original deadline. The case stays escalated. [Acknowledge and Snooze](milestones/C04.md#acknowledge-or-snooze-after-escalation) also preserve the escalation and its deadline. The [timer walkthrough](milestones/C04.md#transfer-an-escalated-case) shows when to expect a second escalation after reopening.

## Engineering review

For contributors, **Check status** keeps a [withdrawal confirmation](milestones/C11.md#check-status-before-withdrawing-a-fix) open for the same revision. If Engineering has published the fix, review the new version before choosing **Withdraw** again.

Use **Refresh queue** or the toolbar **Refresh** to load new submissions and their [supporting cases](milestones/C11.md#refresh-the-review-queue). If a case read fails, retry before approving. The form keeps your evidence on a retry with unchanged revisions. Check the timeline again if a new event clears your draft.

## Auditor refresh

From the [audit timeline](milestones/C11.md#refresh-the-audit-timeline), use **Refresh** or **Refresh report** to update the clock, warehouse sync age and log. If the session read fails, the timeline closes and **Try again** checks the workspace before loading any entries. If another tab has switched workspaces, the previous tab returns to sign-in on refresh.

## Manual handoff

After **Ask for help**, choose [**Skip to human help**](milestones/C11.md#hand-off-after-asking-for-help). If you saved an attempted step, the draft uses the case timeline so a short summary cannot silently cut off the result. Check the last sentence before sending.

If you see **Case changed** after refreshing, copy any notes you need from the read-only draft. Check **Case timeline** and choose [**Hand off** again](milestones/C11.md#refresh-a-case-during-a-handoff) to rebuild the summary. Check the deadline and latest saved step before sending. If someone reassigns the case, the former owner’s editor closes on refresh.

If an employee hands off their last case while you are filtering by their name, **Refresh** keeps the [owner filter](milestones/C11.md#check-the-owner-filter-after-a-handoff) visible. Select **All owners** to find the transferred case under the lead. **Clear filters** also resets the site selection.

A long first note could fill the 500-character draft and hide the deadline and latest result. Opening a report now moves keyboard focus to the new case heading after the form is replaced. The [manual handoff](milestones/C11.md) puts the responsible lead and deadline first when the full draft is too long. It includes the latest saved check, marks shortened text with an ellipsis and points to the full timeline. The employee can edit the draft before sending it.

## Pickup and keyboard maintenance

The [pickup comparison](milestones/C03.md#exclude-the-current-shipment) now excludes the shipment under review. A completion for #4821 leaves its evidence card available and its preparation estimate at 45 minutes.

In **Source timeline**, the [shipment entry](milestones/C03.md#check-the-shipment-after-cutoff) now shows the handoff time in Eastern time and any reported miss. If a handoff met the cutoff and the same record reports a miss, R01 keeps the status unknown. Ask the lead to verify the carrier record.

In the [half-minute example](milestones/C03.md#check-a-half-minute-delay), the 4 PM pickup and the 4:00:30 PM ET readiness estimate now show why the lead sees a warning. The Eastern time formatter preserves nonzero seconds, including the last useful start at 3:34:30 PM ET.

For a June 16 calendar revision at 20:00 UTC, the source record used to say 8 PM ET. The [pickup evidence](milestones/C03.md) now converts the timestamp to Eastern time and shows 4 PM ET in both the warning and its linked fact. The correction leaves the stored timestamp and the −20 minute slack calculation unchanged.

A corrected completion date could leave an obsolete job in the warehouse estimate. The [pickup projection](../src/delaycue/domain/__init__.py) now uses the latest known revision before it checks the 56-day window. The [boundary example](milestones/C03.md) shows the change from 31 to 30 comparables and then to the approved fallback at 29. The other company retains its own 31 records.

If you press Escape to [cancel text composition](milestones/C11.md#cancel-text-composition), the pickup case or delivery report keeps your draft. Outside composition, an unhandled Escape closes the panel and returns focus to its inbox control. On a case entry, Enter reopens the case and focuses its heading. The [landscape walkthrough](milestones/C11.md#return-to-the-inbox-in-landscape) also checks that the focused control is fully on screen after closing a case or report form. The local browser tests used a freshly built frontend. The [Compose record](compose.md) describes the previous image. Rebuild that image to see these changes in Compose.

## Community reports

Use the [contribution guide](../CONTRIBUTING.md) to reproduce an issue and choose tests. The [accessibility statement](../ACCESSIBILITY.md) lists tested interactions and unverified environments. For a potential vulnerability, use the [security reporting instructions](security.md#reporting-a-security-concern) and keep technical details private.

## Verification snapshot

The [C12 receipt](evidence/core/C12.json) covers **138 passed checks in 37 suites**, with zero failures or skips, on `4c58e48a28fb676d0b15b2f1ce2ad4c2be02ab5776f7902bb4ae90c8c7d051a8`. All 13 web tests passed. The [manifest](evidence/reports/manifest.json) and both scan records belong to the same C12 run. The pickup regression extends the existing threshold test and adds a web test. All 138 pytest identifiers and suite assignments are unchanged. Independent review is pending.

The [1.2 replay](results.md) preserved decisions, correctness, citations and fallback choices for all 288 method–incident pairs from the previous C12 run. It took 73.8 seconds and 35.1 process CPU seconds on x86_64. The process peak of 1,041.7 MiB includes earlier tests in the same runner. Separate database and browser processes are excluded. Full response p95 was 264 ms for text, 343 ms for hybrid search and 734 ms with generation.

The separate [fixed-evidence check](evidence/reports/generation-component.json) validated 5/6 generations. Remaining responses used deterministic fallback. Human usefulness remains unmeasured. No later release is active.

23 of 288 search rankings changed. Top-three recall stayed the same. The [earlier comparison](static.md#retrieval-comparison-after-c12) explains how tied scores can change rank when procedure IDs are allocated on a fresh installation.
