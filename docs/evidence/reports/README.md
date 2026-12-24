# Archived local results

The [C12 report](C12.json) records every test and suite on the final Core 1.0 snapshot. The [manifest](manifest.json) lists SHA-256 digests for the 31 outputs from the integrated run. The 11 individual C01–C11 reports are historical and are outside that manifest. The [acceptance record](../../acceptance.md) explains which standalone checks were repeated.

The source fingerprint comes from `python tools/delaycue_steps.py source`. It covers implementation, tests, locked inputs and the verification plan. Documentation and generated output sit outside that fingerprint. Use the [engineering timeline](../../timeline.md) for original checkpoint times and the [security review](../../static.md) for the Bandit exceptions.

To check the archived files from the repository root using Python 3, run

```sh
python - <<'PYTHON'
import hashlib, json, pathlib
root = pathlib.Path("docs/evidence/reports")
files = json.loads((root / "manifest.json").read_bytes())["files"]
for name, expected in files.items():
    if hashlib.sha256((root / name).read_bytes()).hexdigest() != expected:
        raise SystemExit(f"Mismatch in {name}")
print(f"Verified {len(files)} local outputs")
PYTHON
```

These digests detect changed files. Independent provenance and approval remain outstanding.
