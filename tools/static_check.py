"""Offline Bandit policy and second-pass audit for the local application."""
from importlib.metadata import version
from pathlib import Path
import json
import os
import subprocess
import sys

from ci.measure import static_coverage
from ci.verify import check_static, decode, digest
from delaycue_steps import source_id

ARGS = ["-q", "-r", "src", "-f", "json"]
# Pinned to the narrow statements reviewed in docs/static.md. A move needs review.
# Bandit B603 points to argv on the second line of the call.
REVIEWED = {
    ("src/delaycue/domain/__init__.py", 55, "B311"): (55, "Random(41).shuffle(durations)"),
    ("src/delaycue/recovery.py", 9, "B404"): (9, "import subprocess"),
    ("src/delaycue/recovery.py", 61, "B603"): (60, "result = subprocess.run("),
}


def validate_audit(normal, audit):
    if audit.get("errors") != [] or not isinstance(audit.get("results"), list):
        raise ValueError("Invalid exception audit")
    metrics = audit.get("metrics", {})
    if set(metrics) != set(normal["metrics"]):
        raise ValueError("Exception audit has different coverage")
    for name, row in normal["metrics"].items():
        scan = metrics[name]
        if scan.get("loc") != row["loc"] or scan.get("skipped_tests") != 0 or scan.get("nosec") != 0:
            raise ValueError("Incomplete exception audit")
    if len(audit["results"]) != len(REVIEWED):
        raise ValueError("Unexpected exception count")
    expected = REVIEWED.copy()
    for item in audit["results"]:
        key = item["filename"], item["line_number"], item["test_id"]
        if key not in expected or item["issue_severity"] != "LOW" or item["issue_confidence"] != "HIGH":
            raise ValueError("Unexpected exception")
        line, statement = expected.pop(key)
        source = Path(key[0]).read_text().splitlines()[line-1].strip()
        if line not in item["line_range"] or source != f"{statement}  # nosec {key[2]}":
            raise ValueError("Changed exception statement")
    if metrics["_totals"]["SEVERITY.LOW"] != len(REVIEWED):
        raise ValueError("Inconsistent audit total")


def scan(*options, expected):
    result = subprocess.run([sys.executable, "-m", "bandit", *ARGS, *options],
                            capture_output=True, timeout=90, check=False)
    if result.returncode != expected:
        raise ValueError("Unexpected Bandit exit status, inspect application locally")
    return result.stdout


def run(output):
    if version("bandit") != "1.8.3":
        raise ValueError("Use requirements-static.lock")
    coverage = static_coverage()
    raw = scan(expected=0)
    check_static(raw, coverage)
    normal = decode(raw)
    audit = decode(scan("--ignore-nosec", expected=1))
    validate_audit(normal, audit)
    paths = sorted(Path("src").rglob("*.py"))
    listing = "".join(f"{digest(path.read_bytes())}  {path}\n" for path in paths)
    # The ignored-directive report contains source excerpts. Retain just the finding metadata.
    summary = dict(
        tool="bandit", version=version("bandit"), generated_at=audit["generated_at"],
        revision=source_id(), run_id=os.environ.get("DELAYCUE_RUN_ID") or None,
        source_list_sha256=digest(listing.encode()), coverage_sha256=coverage,
        files=len(paths), loc=normal["metrics"]["_totals"]["loc"],
        policy=dict(args=ARGS, exit_code=0, sha256=digest(raw), findings=0,
                    errors=0, skipped_tests=normal["metrics"]["_totals"]["skipped_tests"]),
        audit=dict(args=[*ARGS, "--ignore-nosec"], exit_code=1, errors=0, skipped_tests=0,
                   findings=[{k:f[k] for k in ("test_id","filename","line_number",
                                                "issue_severity","issue_confidence")}
                             for f in audit["results"]]),
    )
    output.mkdir(exist_ok=True, parents=True)
    (output/"bandit.json").write_bytes(raw)
    (output/"bandit-audit.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(f"Bandit 1.8.3 checked {len(paths)} files. Policy clean. Audit confirmed {len(REVIEWED)} reviewed exceptions.")
    return normal, audit


if __name__ == "__main__":
    run(Path("build/reports/standalone"))
