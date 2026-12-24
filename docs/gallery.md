<img src="../assets/brand/delaycue-logo.png" width="216" alt="DelayCue">

# Browser walkthrough

These Chromium captures use June 16, 2026 at 3:35 PM Eastern and synthetic company data. The [browser measurements](evidence/reports/layout.json) include 320 and 683 CSS pixel reflow, keyboard focus, touch and offline recovery tests. Automated WCAG 2.0 and 2.1 A/AA checks ran on the initial inbox at [390](evidence/reports/access-390.json) and [1440](evidence/reports/access-1440.json) pixels. The desktop exercise also used a 2× visual viewport scale. This is limited automated coverage. Screen-reader review, other browsers and an independent usability test remain unverified.

## The same decision at four widths

![390 × 844. The mobile order view opens with 25 minutes left, a 45-minute estimate and advice to ask about expedited picking.](screenshots/inbox-390.png)

![768 × 1024. On a tablet the dedicated case view shows the lead, remaining time, scenario control and expandable evidence.](screenshots/inbox-768.png)

![1366 × 768. Desktop list and detail appear together with the selected Newark case and clock controls.](screenshots/inbox-1366.png)

![1440 × 900. The full inbox shows the 4 PM assigned pickup, 4:20 PM estimate, recommended action and source timeline control.](screenshots/inbox-1440.png)

## Follow one check through review and retirement

![The isolated later-pickup preview moves slack to positive ten minutes while the assigned time stays fixed.](screenshots/pickup-scenario.png)

![Amy has confirmed the separate parcel reference and privately submitted the check for review.](screenshots/lexical-employee.png)

![Ian checks supporting evidence and a single-parcel counterexample before choosing publication.](screenshots/lexical-review.png)

![Ben receives an approved text-only check, version 1, with the expected second acceptance scan and a handoff condition.](screenshots/lexical-citation.png)

![A generated explanation is labeled Hybrid search and Local AI. The same reviewed next step and protected citation remain visible.](screenshots/generated-citation.png)

![With vectors offline the user sees Text search only and Verified checklist.](screenshots/outage-checklist.png)

![After withdrawal, the open session offers a warehouse lead handoff and no procedure.](screenshots/withdrawn-answer.png)

![The evaluation card shows 67 correct decisions for the baseline, 71 for both hybrid approaches, and the conservative default.](screenshots/evaluation-card.png)
