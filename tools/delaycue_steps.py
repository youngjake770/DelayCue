"""DelayCue Core 1.0 only. Single writer. No release authority. Python 3.10+."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import shutil
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "DELAYCUE_MASTER_PROMPT.md"
STATE = ROOT / ".delaycue" / "core-v1.json"
EVIDENCE = ROOT / "docs" / "evidence" / "core"


def fail(message: str):
    raise SystemExit(message)


def local_path(path: Path) -> Path:
    if path.resolve() != path or not path.is_relative_to(ROOT):
        fail("Use a regular project-local path without symlinks.")
    return path


def read_plan():
    rows = {}
    for line in SPEC.read_text(encoding="utf-8").splitlines():
        if not re.match(r"^\| C\d\d \|", line):
            continue
        cols = [s.strip() for s in line.strip("|").split("|")]
        if len(cols) != 5:
            fail(f"Malformed milestone row {cols[0]}.")
        ident, title, deps, actions, goal = cols
        suites = [name.strip() for name in goal.split(",")]
        if not all(re.fullmatch(r"[a-z][a-z0-9-]+", name) for name in suites):
            fail(f"Invalid suite name for {ident}.")
        if len(set(suites)) != len(suites) or set(suites) & suites_for("C12", rows):
            fail("Each mandatory suite needs one unique owner.")
        needs = [] if deps == "—" else [p.strip() for p in deps.split(",")]
        if ident != f"C{len(rows)+1:02}" or any(k not in rows for k in needs):
            fail(f"Invalid ID or dependency on {ident}. Check the master table.")
        rows[ident] = (title, needs, actions, goal, sha256(line.encode()).hexdigest())
    if len(rows) != 12:
        fail("Expected exactly C01 through C12. Future work has no local gates.")
    required = {"C12"}
    for code in reversed(rows):
        if code in required:
            required.update(rows[code][1])
    if required != set(rows):
        fail("The final gate must depend on all core milestones.")
    return rows


def read_state(plan):
    if not local_path(STATE).exists():
        return {}
    data = json.loads(STATE.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema") != "core-v1":
        fail("Unknown checkpoint format. Preserve the file and inspect it.")
    rows = data.get("steps")
    if not isinstance(rows, dict) or set(rows) - set(plan):
        fail("Checkpoint IDs do not match the specification.")
    for key, record in rows.items():
        if not isinstance(record, dict) or record.get("state") not in {"active", "blocked", "passed", "pending"}:
            fail(f"Invalid checkpoint {key}.")
    if sum(r["state"] == "active" for r in rows.values()) > 1:
        fail("Conflicting active milestones. Resolve the checkpoint merge first.")
    return rows


def save(rows):
    local_path(STATE)
    STATE.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=STATE.parent, delete=False) as out:
        json.dump({"schema": "core-v1", "steps": rows}, out, indent=2, sort_keys=True)
        out.write("\n")
        out.flush()
        os.fsync(out.fileno())
    os.replace(out.name, STATE)


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def receipt(key):
    return local_path(EVIDENCE / f"{key}.json")


def fingerprint(path):
    if not path.is_file():
        return None
    info = path.stat()
    return info.st_ino, info.st_mtime_ns, info.st_ctime_ns


# Source identity is local coordination evidence only. Independent CI owns provenance.
INPUT_DIRS = frozenset({
    "src", "app", "apps", "api", "frontend", "backend", "web", "tests", "test", "tools",
    "config", "configs", "assets", "migrations", "alembic", "infra", "fixtures",
    "evals", "sql", "scripts", "deploy", "ci", "docker", "packages", ".github",
})
SKIP = frozenset({
    ".git", ".delaycue", ".venv", "venv", "__pycache__", "node_modules", ".cache",
    ".pytest_cache", ".mypy_cache", ".ruff_cache", "dist", "build", "coverage",
    "test-results", "playwright-report", ".next", ".vite",
})
EXT = (".py", ".js", ".ts", ".cjs", ".mjs", ".tsx", ".jsx", ".sh", ".toml", ".lock",
       ".json", ".yaml", ".yml", ".sql", ".ini", ".cfg", ".conf", ".mk", ".html",
       ".css", ".go", ".rs", ".mod", ".sum", ".txt", ".env.example", ".in")


def source_id():
    """Hash local source and tracked configuration, independent of reported results."""
    digest = sha256()

    def add(path):
        name = path.relative_to(ROOT).as_posix()
        if path.is_symlink() or not path.is_file():
            fail(f"Expected regular local source input at {name}.")
        content = sha256()
        with path.open("rb") as stream:
            for part in iter(lambda: stream.read(65536), b""):
                content.update(part)
        digest.update(name.encode("utf-8") + b"\0" + content.digest())

    def scan(directory):
        for path in sorted(directory.iterdir()):
            name = path.name
            if name in SKIP or name.endswith((".pyc", ".pyo", ".tsbuildinfo", ".log")):
                continue
            if name.startswith(".env") and name != ".env.example":
                continue
            if directory == ROOT and name not in INPUT_DIRS:
                if name in (SPEC.name, "AGENTS.md", ".dockerignore", "Makefile", "GNUmakefile", "makefile") or (
                    name.startswith(("Dockerfile", "Containerfile")) or name.endswith(EXT)
                ):
                    if path.is_symlink() or not path.is_dir():
                        add(path)
                continue
            if path.is_symlink():
                fail("Use regular files for gate inputs, not symlinks.")
            if path.is_dir():
                scan(path)
            else:
                add(path)
    scan(ROOT)
    return digest.hexdigest()


def suites_for(key, plan):
    selected = list(plan) if key == "C12" else [key]
    return {s.strip() for k in selected for s in plan[k][3].split(",")}


def validate(item, key, revision, run_id, plan):
    if not isinstance(item, dict) or set(item) != {"milestone", "revision", "run_id", "suites"}:
        fail("Gate receipt does not match the core schema.")
    if item["milestone"] != key or item["revision"] != revision or item["run_id"] != run_id:
        fail("Wrong milestone, input fingerprint or gate invocation.")
    suites = item["suites"]
    expected = suites_for(key, plan)
    if not isinstance(suites, dict) or set(suites) != expected:
        fail("Expected exactly these suites: " + ", ".join(sorted(expected)))
    for suite, counts in suites.items():
        if not isinstance(counts, dict) or set(counts) != {"passed", "failed", "skipped"}:
            fail(f"Supply passed, failed and skipped counts for {suite}.")
        if not all(type(n) is int for n in counts.values()):
            fail("Use integer test totals only.")
        if counts["passed"] < 1 or counts["failed"] != 0 or counts["skipped"] != 0:
            fail(f"Required suite {suite} has missing, failed or skipped checks.")
    return sum(counts["passed"] for counts in suites.values())


def unique_keys(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            fail("Duplicate JSON fields are not valid gate evidence.")
        obj[k] = v
    return obj


def verify(key, plan, rows):
    path = local_path(ROOT / "build" / "gates" / f"{key}.json")
    before = fingerprint(path)
    revision, run_id = source_id(), uuid.uuid4().hex
    make = shutil.which("make", path=os.defpath + os.pathsep + "/usr/local/bin")
    if not make:
        fail("Make is required in the isolated local development environment.")
    command = [make, f"gate-{key}"]
    print("Running", *command, flush=True)
    # Use only a reviewed runner. A clean process environment is not an OS sandbox.
    work = local_path(ROOT / "build" / "gate-work")
    work.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=work) as private:
        env = {
            "HOME": private, "TMPDIR": private, "XDG_CACHE_HOME": private,
            "PATH": str(Path(sys.executable).parent) + os.pathsep + os.defpath + os.pathsep + "/usr/local/bin",
            "LANG": "C", "TZ": "UTC", "PYTHONUTF8": "1", "PYTHONNOUSERSITE": "1",
            "PYTHONDONTWRITEBYTECODE": "1", "DELAYCUE_PROFILE": "synthetic",
            "DELAYCUE_SOURCE_ID": revision, "DELAYCUE_RUN_ID": run_id,
        }
        result = subprocess.run(command, cwd=ROOT, env=env, stdin=subprocess.DEVNULL, check=False)
    if result.returncode:
        fail(f"{key} gate failed. Repair and retry the active milestone.")
    if source_id() != revision:
        fail("Source changed during verification. Rerun against stable inputs.")
    if fingerprint(local_path(path)) == before or not path.is_file():
        fail(f"No fresh result in build/gates/{key}.json.")
    if path.stat().st_size > 65536:
        fail("Keep local gate receipts small and sanitized.")
    raw = path.read_bytes()
    item = json.loads(raw, object_pairs_hook=unique_keys)
    total = validate(item, key, revision, run_id, plan)
    destination = receipt(key)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="wb", dir=destination.parent, delete=False) as result_file:
        result_file.write(raw)
        result_file.flush()
        os.fsync(result_file.fileno())
    os.replace(result_file.name, destination)
    rows[key] = dict(state="passed", time=stamp(), revision=revision, passed=total,
                     receipt=sha256(raw).hexdigest(), row=plan[key][4])
    save(rows)
    print(f"{key} local check passed with {total} tests. Update PROGRESS.md.")
    if key == "C12":
        print("STOP. Hand off Core 1.0. No further release or external access is authorized.")


def main():
    plan = read_plan()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", default="next",
                        choices=["next", "status", "source", "start", "note", "block", "retry", "reopen", "verify"])
    parser.add_argument("id", nargs="?", choices=list(plan))
    parser.add_argument("detail", nargs="?")
    args = parser.parse_args()
    action, key, detail = args.action, args.id, (args.detail or "").strip()
    if action in ("status", "next", "source") and key:
        parser.error("No milestone ID needed.")
    if action not in ("status", "next", "source") and not key:
        parser.error("Supply a milestone ID.")
    if action in ("note", "block", "reopen") and not detail:
        parser.error("Add a quoted, non-sensitive next action or reason.")
    if action not in ("note", "block", "reopen") and args.detail is not None:
        parser.error("Unexpected extra argument.")
    if action == "source":
        print(source_id())
        return
    rows = read_state(plan)
    states = {}
    for code, (_, deps, _, _, row_hash) in plan.items():
        recorded = rows.get(code, {})
        state = recorded.get("state", "pending")
        ready = all(states[dep] == "passed" for dep in deps)
        if state == "passed":
            path = receipt(code)
            if (not ready or recorded.get("row") != row_hash or not path.is_file()
                    or (code == "C12" and recorded.get("revision") != source_id())
                    or sha256(path.read_bytes()).hexdigest() != recorded.get("receipt")):
                state = "stale"
        elif state == "pending":
            state = "ready" if ready else "waiting"
        elif state == "active" and not ready:
            state = "stale"
        states[code] = state
    if action == "status":
        for code, state in states.items():
            print(f"{code} {state:8} {plan[code][0]} {rows.get(code, {}).get('detail', '')}".rstrip())
        return
    if action == "reopen":
        if key not in rows:
            fail("No saved work to reopen.")
        affected = {key}
        for code, (_, deps, *_) in plan.items():
            if affected.intersection(deps):
                affected.add(code)
        for code in affected.intersection(rows):
            rows[code] = dict(state="pending", detail=f"Recheck after {key}. {detail}", time=stamp())
        save(rows)
        print("Reopened the milestone and invalidated dependent receipts. Source files are unchanged.")
        return
    stale = next((k for k in plan if states[k] == "stale"), None)
    if stale:
        fail(f"Inspect stale evidence for {stale}, then reopen it with a reason.")
    active = next((k for k in plan if states[k] == "active"), None)
    focus = active or next((k for k in plan if states[k] == "ready"), None)
    if action == "next":
        print(f"{list(states.values()).count('passed')}/{len(plan)} local gates passed.")
        prior = [r for r in rows.values() if r["state"] == "passed"]
        if prior and max(prior, key=lambda r: r["time"])["revision"] != source_id():
            print("Local inputs changed since previous evidence. Review the diff and rerun affected checks.")
        if focus:
            title, _, actions, goal, _ = plan[focus]
            print(f"{focus} {title} ({states[focus]})")
            print(actions)
            print("Required suites", goal)
            if rows.get(focus, {}).get("detail"):
                print("Resume", rows[focus]["detail"])
        else:
            blocked = [k for k in plan if states[k] == "blocked"]
            if blocked:
                print("Blocked milestones", ", ".join(blocked))
            else:
                print("STOP. Core 1.0 locally complete. No future work or external access authorized.")
        return
    if action == "retry":
        if states[key] != "blocked":
            fail("Only blocked milestones can be retried.")
        rows[key] = dict(state="pending", detail=rows[key]["detail"], time=stamp())
    elif action == "start":
        if key != focus or active:
            fail("Use next to find the eligible milestone. Resume any active work first.")
        rows[key] = dict(state="active", detail=rows.get(key, {}).get("detail", ""), time=stamp())
    elif key != active:
        fail("This milestone is not active. Use next before starting or resuming.")
    elif action == "verify":
        verify(key, plan, rows)
        return
    else:
        rows[key] = dict(state="blocked" if action == "block" else "active", detail=detail, time=stamp())
    save(rows)
    print(key, rows[key]["state"])


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        fail(f"Checkpoint error. {error}")
