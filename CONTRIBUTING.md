# Contributing to DelayCue Core 1.0

A useful change makes a delivery decision easier to explain, a case easier to handle or a boundary easier to verify. Keep examples local and synthetic. Future releases remain inactive.

## Report a problem

Search [existing issues](https://github.com/youngjake770/DelayCue/issues) first. Use the [bug form](https://github.com/youngjake770/DelayCue/issues/new?template=bug.yml) for a reproducible error or the [accessibility form](https://github.com/youngjake770/DelayCue/issues/new?template=accessibility.yml) for a barrier. A short text description is enough.

For example, a report about a stale estimate should include the fictional company, role, simulated time, last sync and what the inbox displayed. Leave out real shipment details, personal information, credentials, conversations and raw logs. For a suspected vulnerability, follow the [security reporting guidance](docs/security.md#reporting-a-security-concern) before opening an issue.

## Make a focused change

1. Start a branch from current `main` in your fork. Read the [architecture](docs/architecture.md) and find the affected [milestone](docs/timeline.md).
2. Reproduce the problem using the [local demonstration](README.md#start-locally). For a behavior change, first write a failing regression and cover a relevant boundary or refusal.
3. Use the [native setup](README.md#native-and-full-ai-profiles) for the isolated checks. Keep the database disposable, model files local and credentials outside the runner. Never run a database test against an existing installation.
4. Fix the cause. Add a migration if needed and preserve existing migrations. Run `make contracts` for API changes. Rebuild the UI with `npm --prefix web run build` after changing the frontend.
5. Review the diff with `git diff --check`. Commit related code and tests together. Describe the behavior and why it changed.

## Choose the checks

| Change | Focused check |
|---|---|
| Pickup calculations and freshness | `make gate-C03` |
| Access and case history | `make test-isolation` and `make test-memory` |
| Approval and withdrawal | `make test-knowledge` and `make test-recovery` |
| Search or grounded answers | `make test-retrieval` and `make test-rag` |
| UI and accessibility | `make test-e2e` and the [keyboard walkthrough](docs/milestones/C11.md) |
| Application security | `make test-static` |

For the complete candidate, run `make verify-core` after preparing both local models. Report missing prerequisites, failures and skipped checks explicitly. A documentation-only change can use link and example checks when the source fingerprint is unchanged. Files under `.github/` are included in the fingerprint.

## Open a pull request

Explain the previous result, the corrected result and how a reviewer can reproduce both. List the commands you ran. For UI changes include the keyboard path and narrow-screen behavior. If you attach a screenshot, use the fictional demo and describe the important result in text.

Keep model weights, local databases, private files and raw traces out of Git. Preserve existing tests, frozen evaluations and security checks. Add new pytest cases to the [proposed inventory](ci/inventory.json) and flag changes to verification controls for [independent review](docs/ci.md). Passing local checks does not authorize deployment or access to real stores.

Please follow the [code of conduct](CODE_OF_CONDUCT.md) and [accessibility guidance](ACCESSIBILITY.md).
