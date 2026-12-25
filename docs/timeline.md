# DelayCue Core 1.0 · Engineering timeline

**24–25 December 2026 · Local verification with synthetic data**

The final regression passed **138 Python tests across 37 suites** with no failures or skips. All **13 web tests** also passed. The approved text checklist remains the default.

## Milestone guides and receipts

Select a milestone number for a worked example with source and test links. Select its receipt for the recorded suite results. Times show when local verification passed, to the second, from the [milestone tracker](../.delaycue/core-v1.json). Git commit timestamps record the later import and documentation work. C01–C11 passed on December 24 UTC. The latest C12 run on December 25 UTC includes three [case refresh checks](milestones/C11.md#refresh-a-case-during-a-handoff), the [owner filter check](milestones/C11.md#check-the-owner-filter-after-a-handoff) and three [shipment evidence checks](milestones/C03.md#check-the-shipment-after-cutoff).

| Guide and receipt | UTC | What changed | First pass | Final C12 |
|---|---|---|---|---|
| [C01](milestones/C01.md) · [receipt](evidence/core/C01.json) | 16:23:41 | The local app, worker and database survived a restart with real-data inputs blocked. | 12 | 14 |
| [C02](milestones/C02.md) · [receipt](evidence/core/C02.json) | 16:25:43 | Tenant and role checks isolated identical order numbers, even on reused connections. | 6 | 6 |
| [C03](milestones/C03.md) · [receipt](evidence/core/C03.json) | 16:29:19 | The inbox explained why order #4821 had 20 minutes too little preparation time. The [comparison check](milestones/C03.md#exclude-the-current-shipment) excludes the order itself. The [pickup chart](milestones/C03.md#check-a-half-minute-delay) shows a 30-second delay. Stale data hid the estimate. | 10 | 16 |
| [C04](milestones/C04.md) · [receipt](evidence/core/C04.json) | 16:32:24 | A chat reset cleared private details while confirmed steps survived a shift handoff. [Transfers after escalation](milestones/C04.md#transfer-an-escalated-case) and [overdue actions](milestones/C04.md#acknowledge-or-snooze-after-escalation) kept the original deadline and a single escalation. | 7 | 10 |
| [C05](milestones/C05.md) · [receipt](evidence/core/C05.json) | 16:36:13 | A second person had to review a submitted fix before colleagues could find it. Withdrawal ended reuse. | 6 | 6 |
| [C06](milestones/C06.md) · [receipt](evidence/core/C06.json) | 16:38:20 | Reports separated displays from verified outcomes. A correction changed the result from 9 of 10 to 8 of 10 known outcomes. | 4 | 5 |
| [C07](milestones/C07.md) · [receipt](evidence/core/C07.json) | 16:42:32 | MiniLM and pgvector found an approved procedure for a paraphrase while excluding a closer match from another company. | 9 | 10 |
| [C08](milestones/C08.md) · [receipt](evidence/core/C08.json) | 16:46:03 | The server validated local model output and checked access again before showing a cited answer. | 11 | 11 |
| [C09](milestones/C09.md) · [receipt](evidence/core/C09.json) | 16:51:49 | The [paired evaluation](results.md) kept text search as the default because the hybrid advantage could be zero. | 7 | 8 |
| [C10](milestones/C10.md) · [receipt](evidence/core/C10.json) | 16:55:56 | Withdrawal blocked access before cleanup. The [restore drill](recovery.md) required replaying revocations before reopening access. | 10 | 13 |
| [C11](milestones/C11.md) · [receipt](evidence/core/C11.json) | 17:00:19 | Separate sessions exercised the [review queue](milestones/C11.md#refresh-the-review-queue), recovery after a case read failed and [withdrawal after publication](milestones/C11.md#check-status-before-withdrawing-a-fix). The [handoff after help](milestones/C11.md#hand-off-after-asking-for-help) kept the confirmed result. [Layout checks](gallery.md) covered six widths, [keyboard assignment](milestones/C11.md#assign-a-case-by-keyboard), [text composition](milestones/C11.md#cancel-text-composition), touch and [focus on return](milestones/C11.md#return-to-the-inbox-in-landscape). | 4 | 25 |
| [C12](milestones/C12.md) · [receipt](evidence/core/C12.json) | 11:13:46 | The [two-company demo](demo.md) verified local generation, fallback during a vector outage and continued denial after recovery. | 9 | 14 |
| **All milestones** | | **Python tests** | **95** | **138** |

The columns count Python tests by milestone. C01–C11 use the original receipts and the [final test inventory](../ci/inventory.json). The original C12 contribution is derived from the [first full run](../PROGRESS.md#original-c12-close-before-security-maintenance) of 95 tests less the 86 earlier checks. The refreshed C12 receipt covers all 138 tests, including 14 specific to C12.

## C12 security review

The [Bandit review](static.md) traced 20 findings. Restricting listener addresses, isolating temporary storage and binding SQL parameters removed all 17 medium warnings. The normal scan returned zero findings. A second scan with exceptions disabled reproduced three low warnings for the seeded fixture shuffle and the recovery subprocess. The regression retained all 95 original tests and added 11 checks.

The [security replay](results.md) preserved all 288 decisions on the same synthetic cases. Independent [CI verification](ci.md), security sign-off and [operator testing](operator-exercise.md) remain outstanding. The [engineering handoff](handoff.md) covers local use only. Merchant access and deployment remain blocked.

## Core 1.0 maintenance

The [pickup regression](milestones/C03.md) now checks that an old revision cannot reappear when a corrected completion leaves the 56-day comparison window. The [keyboard journey](milestones/C11.md) confirms that Escape restores focus to the reported case and Enter reopens it. The integrated rerun retained all 106 previous tests and added one time-integrity check. Both local model paths and both Bandit passes ran again.

The [contribution guide](../CONTRIBUTING.md) and [accessibility statement](../ACCESSIBILITY.md) describe how to report a reproducible problem. Adding the GitHub forms changed the C12 source fingerprint. The full regression passed again with the same application, test inventory and models.

The [calendar check](milestones/C03.md) caught a four-hour discrepancy when the carrier expressed a June pickup in UTC. The evidence now shows the same Eastern time as the assignment. The new test checks both the warning and the linked source record.

A long case history could hide the latest result and the lead’s deadline from a [manual handoff](milestones/C11.md). The draft now reserves space for both. The browser journey verifies that the full notes and original deadline survive the transfer.
