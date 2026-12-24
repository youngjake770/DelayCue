#!/usr/bin/env bash
# Protected runner copy only. No untrusted workflow may select this runner.
set -euo pipefail
umask 077
policy=/opt/delaycue-policy
export PATH="$policy/bin:/usr/local/bin:/usr/bin:/bin"
export SYFT_CHECK_FOR_APP_UPDATE=false
test -z "$(git status --porcelain)"
test ! -e build
sha256sum --quiet --check "$policy/controls.sha256"
for file in requirements-static.lock src/delaycue/domain/__init__.py src/delaycue/recovery.py; do
    test -f "$file" && test ! -L "$file" || exit 1
    grep -Fxq -- "$(sha256sum "$file")" "$policy/controls.sha256"
done
sha256sum --quiet --check "$policy/scanners.sha256"
gitleaks version | grep -F '8.24.2'
bandit --version | grep -F '1.8.3'
trivy --version | grep -F '0.62.1'
syft version | grep -F '1.23.1'
cmp ci/inventory.json "$policy/inventory.json"
mkdir -p build/ci
out=build/ci
gitleaks dir --redact --no-banner --report-format json --report-path "$out/secrets.json" .
bandit -q -r src -f json -o "$out/static.json"
# Provision an up-to-date trusted advisory snapshot offline or fail closed.
test -n "$(find "$policy/trivy/db" -name trivy.db -type f -mmin -1440)"
trivy_flags=(--cache-dir "$policy/trivy" --skip-db-update --offline-scan --skip-java-db-update
    --scanners vuln --severity HIGH,CRITICAL --exit-code 1 --format json)
mkdir -p build/locks/runtime build/locks/ai build/locks/static
cp requirements.lock build/locks/runtime/requirements.txt
cp requirements-ai.lock build/locks/ai/requirements.txt
cp requirements-static.lock build/locks/static/requirements.txt
trivy fs "${trivy_flags[@]}" --output "$out/dependencies.json" .
for target in application database; do
    if [[ $target == application ]]; then tag=app; report=image; bill=sbom
    else tag=db; report=database; bill=database_sbom; fi
    docker build --target "$target" --tag "delaycue-$tag:ci" .
    docker image save "delaycue-$tag:ci" -o "build/$tag.tar"
    trivy image "${trivy_flags[@]}" --input "build/$tag.tar" --output "$out/$report.json"
    syft "docker-archive:build/$tag.tar" --output "cyclonedx-json=$out/$bill.json"
done
# The protected runner prepares the exact dependency set and pinned model files.
npm_config_ignore_scripts=true make setup
make setup-ai
mkdir -p build/models
cp -R "$policy/models/." build/models/
make models-prepare
env -i HOME="$HOME" PATH="$PATH" DELAYCUE_PARENT_MARKER=isolated bash tools/isolated C12
cp build/reports/C12.json "$out/"
# A second clean database measures the installed generation, independently of
# the C12 result document. Reuse all isolation flags and the test mount layout.
sed 's|bash tools/check "\$@"|bash -ec '\''tools/postgres.sh start "$DELAYCUE_SOCKET"; python -m delaycue bootstrap; python ci/probe.py'\''|' tools/isolated >build/probe
grep -q 'python ci/probe.py' build/probe
env -i HOME="$HOME" PATH="$PATH" bash build/probe
python3 -I -c 'import runpy,sys; sys.path.insert(0,"/opt/delaycue-policy/ci"); runpy.run_module("measure",run_name="__main__")' measure
