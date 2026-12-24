"""Local consistency and packaging only. No ability to authorize promotion."""
import json
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from delaycue_steps import read_plan, source_id, suites_for, unique_keys

REPORTS = Path("build/reports")
REQUIRED = (
    "bandit.json", "bandit-audit.json",
    "evaluation.json", "decisions.json", "generation-component.json",
    "validated-answer.json", "retrieval-smoke.json", "restore.json", "purge.json",
    "layout.json", "access-390.json", "access-1440.json",
    "replacement.json","promotion-denial.json","outage-checklist.png","pickup-scenario.png","evaluation-card.png","withdrawn-answer.png",
    *(f"inbox-{w}.png" for w in (320,390,683,768,1366,1440)),
    *(f"{m}-{s}.png" for m in ("lexical","generated") for s in ("employee","review","citation")),
)


def coverage(actual, suites):
    inventory = json.loads(Path("ci/inventory.json").read_bytes(), object_pairs_hook=unique_keys)
    if actual != inventory or set(actual.values()) != set(suites):
        raise ValueError("Test identity or suite coverage changed. Independent review required.")


def inspect_reports(required=REQUIRED, since_ns=0):
    digests = {}
    for name in required:
        path = REPORTS / name
        if not path.is_file() or path.is_symlink() or path.stat().st_mtime_ns < since_ns:
            raise ValueError("Missing or stale evidence for "+name)
        data = path.read_bytes()
        if not data or any(red_flag in data.lower() for red_flag in
                           (b"parentonly9281",b"begin private key",b"authorization: bearer",
                            b'"prompt":',b'"cookie":',b'"password":',b'"csrf":')):
            raise ValueError("Rejected report contents in "+name)
        if path.suffix == ".json":
            json.loads(data, object_pairs_hook=unique_keys)
        elif path.suffix != ".png" or not data.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("Unknown evidence format")
        digests[name] = sha256(data).hexdigest()
    return digests


def package():
    report = json.loads((REPORTS/"C12.json").read_bytes(), object_pairs_hook=unique_keys)
    inventory = {name: item["suite"] for name, item in report["tests"].items()}
    suites = suites_for("C12", read_plan())
    coverage(inventory, suites)
    if any(item["status"] != "passed" for item in report["tests"].values()):
        raise ValueError("Incomplete test run")
    if report["revision"] != source_id() or report["milestone"] != "C12":
        raise ValueError("Re-run the full regression for this candidate")
    for suite in suites:
        if report["suites"][suite] != dict(passed=list(inventory.values()).count(suite),failed=0,skipped=0):
            raise ValueError("Mismatched test counts")
    digests = inspect_reports((*REQUIRED,"C12.json"))
    manifest = json.loads((REPORTS/"manifest.json").read_bytes(), object_pairs_hook=unique_keys)
    audit = json.loads((REPORTS/"bandit-audit.json").read_bytes(), object_pairs_hook=unique_keys)
    if any(data[field] != report[field] for data in (manifest, audit) for field in ("revision","run_id")):
        raise ValueError("Evidence belongs to another candidate or run")
    if audit["policy"]["sha256"] != digests["bandit.json"]:
        raise ValueError("Bandit report does not match the exception audit")
    if digests != manifest["files"]:
        raise ValueError("Evidence changed since the gate")
    with ZipFile("build/delaycue-evidence.zip", "w", compression=ZIP_DEFLATED) as archive:
        for name in sorted([*digests,"manifest.json"]):
            archive.write(REPORTS/name)
        for name in ("docs/static.md", "docs/evidence/bandit-before.json",
                     "evals/plan-1.2.json", "evals/frozen-1.2.json", "requirements-static.lock",
                     "docs/results.md","docs/demo.md","ci/inventory.json",
                     "assets/brand/delaycue-logo.png","evals/frozen.json","evals/plan.json",
                     "config/encoder.json","config/generator.json"):
            archive.write(name)
    print("Packaged build/delaycue-evidence.zip for local review.")


if __name__ == "__main__":
    package()
