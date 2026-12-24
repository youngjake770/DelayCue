"""Measure actual outputs. Run the protected copy from a pristine reviewed checkout."""
from pathlib import Path
from hashlib import file_digest
import os
import subprocess
import sys
import time

if __package__:
    from .verify import check_static, decode, digest, pack, statement, verify, SCANS
else:
    from verify import check_static, decode, digest, pack, statement, verify, SCANS

policy = Path("/opt/delaycue-policy")
out = Path("build/ci")


def read(path):
    return decode(Path(path).read_bytes())


def hashed(path):
    path = Path(path)
    if not path.is_file() or path.is_symlink():
        raise ValueError("Expected regular input")
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def manifest(paths):
    return digest(pack({str(p):hashed(p) for p in paths}))


def cmd(*args):
    return subprocess.check_output(args, text=True).strip()


def static_coverage():
    # Reproduce the pinned Bandit line definition over the checkout independently.
    source = Path("src")
    if source.is_symlink() or not source.is_dir():
        raise ValueError("Missing source tree")
    paths = {}
    for path in source.rglob("*"):
        if path.is_symlink():
            raise ValueError("Unexpected link in source")
        if path.suffix == ".py":
            if not path.is_file():
                raise ValueError("Expected regular source")
            paths[str(path)] = sum(1 for line in path.read_bytes().splitlines()
                                   if line.strip() and not line.strip().startswith(b"#"))
    if not paths:
        raise ValueError("No source files")
    return digest(pack(paths))


def measure(inventory):
    if cmd("git","status","--porcelain"):
        raise ValueError("Dirty checkout")
    index = read("build/reports/installed-index.json")
    if index != read(policy/"index.json"):
        raise ValueError("Unapproved generation")
    subject = dict(
        commit=cmd("git","rev-parse","HEAD"),
        source=cmd("python3","-I","tools/delaycue_steps.py","source"),
        generation=index["generation"], index=digest(pack(index)),
        image=hashed("build/app.tar"), database_image=hashed("build/db.tar"),
        ai_lock=hashed("requirements-ai.lock"), python_lock=hashed("requirements.lock"),
        static_lock=hashed("requirements-static.lock"), static_coverage=static_coverage(),
        web_lock=hashed("web/package-lock.json"), inventory=digest(pack(inventory)),
        migrations=manifest(Path("migrations").glob("*.sql")),
        configuration=manifest([*Path("config").glob("*.json"),"compose.yaml","Dockerfile",
                                ".dockerignore","src/delaycue/api/__init__.py", "tools/isolated"]),
        plan=manifest(["DELAYCUE_MASTER_PROMPT.md", "tools/gate.py",policy/"controls.sha256",
                       policy/"scanners.sha256",policy/"index.json"]),
    )
    for kind in ("encoder","generator"):
        subject[kind]=hashed(f"build/models/{kind}/model_int8.onnx")
        subject[kind+"_tokenizer"]=hashed(f"build/models/{kind}/tokenizer.json")
    return subject


if __name__ == "__main__":
    inventory = read(policy/"inventory.json")
    candidate = measure(inventory)
    if candidate["commit"] != os.environ["GITHUB_SHA"]:
        raise ValueError("Checkout mismatch")
    run = os.environ["GITHUB_RUN_ID"] + "-" + os.environ["GITHUB_RUN_ATTEMPT"]
    scans = {name:(out/(name+".json")).read_bytes() for name in SCANS}
    report = (out/"C12.json").read_bytes()
    payload = out/"statement.json"
    if sys.argv[1:] == ["measure"]:
        check_static(scans["static"], candidate["static_coverage"])
        payload.write_bytes(pack(statement(candidate, report, scans, run=run, observed=int(time.time()))))
    elif sys.argv[1:] == ["verify"]:
        print(verify(candidate, inventory, report, scans, payload.read_bytes(),
            (out/"signature").read_bytes(), (policy/"public.raw").read_bytes(), run=run, now=int(time.time())))
    else:
        raise ValueError("Choose measure or verify")
