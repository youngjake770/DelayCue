# Accessibility in DelayCue Core 1.0

Warehouse and support staff should be able to inspect a pickup warning, report a missing scan and reach a human handoff using a keyboard. The inbox pairs status icons with text. The pickup chart also gives the timing and slack in minutes, so the result can be read without comparing bar lengths or colors.

## Using the local demo

- Press Tab or Shift+Tab to move between controls. Press Enter on **Preview +30 min** to compare a later pickup.
- Press Escape inside a reported case to return focus to its inbox entry. Press Enter to reopen it and focus the heading. On a narrow screen, use **Risk inbox** to return to the list.
- If the app cannot reach its local service, restore the service and choose **Try again**.

## Tested coverage and limits

The [Chromium checks](docs/milestones/C11.md) use the local Linux demo with reduced motion requested. They exercise keyboard controls at widths of 1366 and 1440 CSS pixels and simulated touch at 320, 390, 683 and 768 pixels. A separate [landscape check](docs/milestones/C11.md#return-to-the-inbox-in-landscape) combines keyboard and simulated touch at 683 × 384 to verify that the focused control stays in view on return to the inbox. At 1366 pixels, the layout suite also checks that the decision heading remains visible at 2× page scale. See the [layout results](docs/evidence/reports/layout.json) and [screenshots with descriptions](docs/gallery.md).

Automated axe checks reported no violations of the selected WCAG 2.0 and 2.1 Level A and AA rules on the initial inbox at [390 × 844](docs/evidence/reports/access-390.json) and [1440 × 900](docs/evidence/reports/access-1440.json). Those scans cover one screen. Screen readers, other browsers, physical touch devices, full zoom and reflow, and [independent operator testing](docs/operator-exercise.md) still need review. We make no claim of full WCAG conformance.

## Report a barrier

[Open an accessibility report](https://github.com/youngjake770/DelayCue/issues/new?template=accessibility.yml). Mention the task, the control you reached and what prevented you from continuing. Browser, zoom and assistive technology details are optional. A plain-text report is welcome. No diagnosis, recording or screenshot is needed.

GitHub issues are public. Use only fictional examples and omit personal data. If the form itself is a barrier, use [a blank issue](https://github.com/youngjake770/DelayCue/issues/new) and put “Accessibility” in the title.
