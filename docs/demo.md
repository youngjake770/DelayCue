# Five-minute DelayCue walkthrough

Can another employee reuse a verified check without inheriting the first shipment's outcome? Every identity, order and event in this walkthrough is synthetic.

## Before the timer

Use one launch at a time. Open [http://127.0.0.1:8761/](http://127.0.0.1:8761/) on the same machine. Keep the demo clock at 3:35 PM ET on June 16, 2026.

- **Text checklist.** Run `docker compose up --build` from the project root. For an additional clean run, stop the prior project and choose a new, unused Compose project name, for example `docker compose -p delaycue-review-02 up --build`. Existing data volumes stay intact.
- **Full demonstration.** From a fresh project copy with no `build/local` database, follow the [native setup](../README.md) and [model preparation](models.md), then run `make demo-rag`. This enables the local generator, indexing worker and vector outage controls. **Reset** changes the clock. It does not erase reports, prior approvals or withdrawals.
- Use three separate browser profiles with independent cookies. Ordinary tabs share sessions. The first visit opens Harbor Goods as Maya Chen, warehouse lead. Use **Signed-in identity** to switch Maya to Amy Kim after the pickup demo. In the other profiles select Ben Reed and Ian Cole, engineer. Keep Ben's profile signed in throughout. If signed out, use **Workspace**, **Demo identity** and **Sign in**. On narrow screens choose **Risk inbox** to return from the case to the controls.

## 0:00–0:45 · Explain the warning

As Maya, expand **Decision evidence** and **Source timeline** on #4821. Newark has 25 minutes to its 4 PM pickup. Typical preparation is 45 minutes, the median of 31 comparable jobs. Slack is −20 minutes. Ask the lead about expedited picking. Delivery timing remains unknown.

Choose **Preview +30 min** to see +10 minutes, then **Exit scenario**. The assigned pickup stays fixed. **Simulate stale feed** makes the status unknown because the sync is 55 minutes old. Choose **Restore feed**. Switch **Workspace** to Pine Supply. The same order number in Allentown has a 6 PM pickup and +100 minutes of slack. Return to Harbor Goods.

## 0:45–2:00 · Document the first incident

Switch to Amy. Choose **Report a delivery issue**, select #5301 and enter the following fields. Reuse these inputs on #5302 as Ben.

| Field | Example |
|---|---|
| What went wrong? | One pickup scan missing |
| What did you expect? | Two scans |
| What have you tried? | Checked summary |

Choose **Open case → Ask for help**. The summary cannot establish what happened. Review **Hand off** and the editable summary, then **Cancel** so Amy keeps the case. Expand **Check packing manifest**. Verify the separate references and the recorded second acceptance. Under **Save attempted step**, enter “Checked packing manifest and verified second parcel acceptance scan” and choose **Save to case**. Choose **Resolve**, enter “Confirmed acceptance against each parcel record” and **Confirm resolve**.

Expand **Share what worked**. The case resolution alone publishes nothing.

| Field | Example |
|---|---|
| What worked? | Compare each packing manifest reference with its carrier record. |
| When does it apply? | Split shipments with one pickup scan missing from the summary. |
| When should it be avoided? | Single parcels or another carrier. |
| How did you verify the result? | Verified a second acceptance scan under the separate reference. |

Choose **Preview fix**, inspect the redaction preview, opt in and select **Submit for review**. As Ben, open #5302 with the same report fields and **Ask for help**. No pending procedure should appear.

## 2:00–3:00 · Check before publication

As Amy, report #5303 with “Check pickup scan”, “One parcel” and “Checked summary”. Confirm it is a single parcel. As Ian, choose **Refresh** in the top bar and inspect #5303 in **Risk inbox**. Its one parcel rules out a split-shipment check.

Go to **Evidence → Review queue**. Expand #5301's **Supporting case**. Compare the recorded attempt and resolution with the manifest, the second acceptance and the proposed Arrow checklist. Check the three confirmations only after verifying the matching scope, counterexample and policy. For **Supporting evidence** use “Confirmed separate acceptance in the manifest. Single parcel excluded.” For **Reason for decision** use “Verified for Arrow split shipments with fresh records.” Select **Publish**. Confirm version 1 in **Version history**.

## 3:00–4:00 · Test reuse and isolation

In Ben's still-open #5302, ask “Missing pickup scan for the second parcel”. Expect a check against each parcel's own tracking record. Inspect **What informed this answer?** and the **Check each parcel's tracking reference · v1** citation. A citation opens a protected source in a new tab. Ask again if the answer clears when you switch views.

In the full profile, Ian can use **Evidence → Operations → Refresh report** until the worker is online, hybrid search is ready and no versions are pending. As Ben, ask “The driver took both boxes, but one still looks untouched”. Only **Hybrid search · Local AI** denotes a validated generated rationale. **Verified checklist** means the deterministic check was served. Always verify the second acceptance on this shipment. If it is absent or unclear, hand off.

In Amy's profile, switch to Pine Supply and report #5302 there. Repeat the scan question. The other company cannot use Harbor Goods' checklist.

## 4:00–5:00 · Revoke and review the evidence

In the full profile, Ian selects **Operations → Simulate vector outage**. Ben repeats the explicit scan question. Approved text remains available under **Text search only**. In either launch mode, Ian opens **Review queue**, chooses **Revoke**, gives the reason “Pause for policy review” and clicks **Revoke**. Ben asks again without signing out. The checklist and its citation should be unavailable. Choose **Hand off** to inspect the next safe action. Restore vector search in **Operations** if disabled and verify the article stays unavailable.

Open **Evidence → Evaluation** for the bundled 1.1 scorecard. In both that run and the [1.2 security replay](results.md), the keyword checklist made 67 correct decisions out of 72. Hybrid retrieval with either rendering method made 71. One packing-records question still led to an unnecessary handoff. The paired interval includes zero gain and generation added latency. Keep text search as the default. This was an exposed synthetic rerun with no independent human task measurements.

For an actual operator trial, use the [ten-minute exercise](operator-exercise.md). For deletion deadlines and restoration, see the [recovery drill](recovery.md).
