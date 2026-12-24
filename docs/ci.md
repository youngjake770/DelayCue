# Independent verification

**Unverified and promotion blocked.** No external run, trusted key, reviewed policy, current vulnerability feed or independent approval was supplied. Local tests use transient synthetic signing keys. Their positive case checks consistency only. No workflow or verifier can grant a live read or authorize deployment.

## Local static checks

After `make setup`, run `make setup-ai` to install the hash-locked AI and scanner dependencies. Run `make test-static` for a focused check or `make verify-core` for the full C12 regression, including both Bandit 1.8.3 passes.

The normal recursive JSON scan of `src` must succeed with empty findings and errors. A second scan with `--ignore-nosec` exposes the exceptions. Expect a findings exit code and exactly the rule-specific findings below. A scanner failure, unexpected finding, missing exception or blanket suppression fails the check.

| Reviewed location | Rule | Scope |
| --- | --- | --- |
| `src/delaycue/domain/__init__.py` | B311 | Reproducible shuffle of synthetic preparation times |
| `src/delaycue/recovery.py` | B404 | Import used by the local PostgreSQL recovery drill |
| `src/delaycue/recovery.py` | B603 | Fixed PostgreSQL argument lists with the shell disabled |

Review the controls and residual risks in [Static analysis](static.md). These checks cover Python files under `src`. They cannot establish the safety of the programs invoked, the runner, dependencies or the entire application.

## Trust boundary

Use the workflow only on an independently protected main branch. Require separate reviewers for the environment and changes to workflow, test inputs, controls, lockfiles and verifier. Restrict the ephemeral runner group to this reviewed workflow revision. Never dispatch an untrusted revision. Give the checkout read access only. Provision a disposable Debian 13 amd64 runner with local rootless Docker, Python 3.12, cryptography 49.0.0, Chromium, uv and Node matching the native build. Keep build caches and the working directory fresh. Never expose host mounts containing credentials under the runner's mounted runtime directories.

The platform team must supply a read-only `/opt/delaycue-policy` outside the checkout. The runner's `ci/` there is an independently pinned copy of the verification scripts. Require `controls.sha256` with approved hashes of all host execution paths, Dockerfile, workflow, Makefile, CI scripts, bootstrap tools, full tests, suite configuration, manifests and locks. Require `inventory.json` with an externally reviewed map of every pytest node ID to its mandatory suite. The version in this repository is a proposal only. Use `index.json` with independently approved generation, revision, dimension and preprocessing values. Keep approved weights under `models/`. Pin scanner executable digests in `scanners.sha256` and supply Gitleaks 8.24.2, Bandit 1.8.3, Trivy 0.62.1 and Syft 1.23.1 under `bin/`. Review these pins for current security support before commissioning. Feed a verified Trivy database to `trivy/db` with a maximum age of 24 hours. Tools, database provenance and the runner image require independent verification.

Require exact GNU `sha256sum` entries with checkout-relative paths in `controls.sha256` for `requirements-static.lock` and both source files in the table. These pins bind the exception-bearing files to their reviewed contents. Before a new run, independently review changes to the protected scripts, controls, scanner pins and test inventory. The runner compares `ci/inventory.json` byte for byte with the protected inventory. A stale policy or inventory blocks acceptance. Never refresh trusted inputs automatically from the candidate.

Provision the Ed25519 signing identity only for the protected signing step at `/run/delaycue-signing/ed25519.pem`, outside the checkout, test mounts and environment. Pin its 32-byte public key separately as `public.raw`. Never accept a candidate-provided root. Keep the runner offline during tests. Only dependency provisioning may use approved repositories. No deployment, merchant, cloud, SSH or account credentials belong on the runner.

## Evidence and refusal

The protected runner directly invokes `bandit -q -r src -f json -o build/ci/static.json` before setup. The full C12 regression independently exercises the local checks above. The protected measurement code hashes `requirements-static.lock` as `static_lock`. It computes `static_coverage` from a canonical map of every Python source path to its nonblank, non-comment line count. The source fingerprint separately binds the contents.

Before signing and again during verification, the protected code checks the raw Bandit JSON against that independent map. It requires empty results and errors, exact file coverage, positive line counts, matching totals, zero blanket suppressions and the expected per-file counts of rule-specific skips. A valid signature cannot make a partial scan or a scan with findings acceptable. Counts alone cannot identify an exception, so the trusted file pins and the C12 comparison are both necessary.

The runner also checks for secrets, stages the runtime, AI and static locks for Trivy filesystem scanning, checks both images and generates two CycloneDX SBOMs. High or critical advisories, scanner failures or a stale feed interrupt the job. External scan results, advisory coverage and SBOM completeness remain unverified. A separate isolated probe observes the active index after real publication and indexing. The measured subjects bind the Git commit, source fingerprint, exported image bytes, locks, both models and tokenizers, migrations, security configuration, test plan, inventory and generation to each report's SHA-256 digest. Archive the exact image tar files with the protected builder for any subsequent comparison. An image tag alone has no evidentiary value.

The signed JSON and raw signature accompany immutable, run-specific report artifacts for one day. Use the protected verifier against independently measured candidate artifacts, publicly pinned root, trusted run ID and attempt, protected inventory and current time. A new build requires a new verification. Reject every absent, stale, duplicated, failed, skipped or substituted test by name, including an unchanged total. The verifier also rejects any changed artifact digest. Only a separate authority could consider promotion. Core remains synthetic even with consistent evidence.

For the local refusal rehearsal use `make verify-core`. See `build/reports/promotion-denial.json` for sanitized negative results and `build/reports/C12.json` for per-test outcomes.
