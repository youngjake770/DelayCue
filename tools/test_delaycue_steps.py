"""Test only the local coordinator. All simulated gates run in disposable copies."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

PROJECT = Path(__file__).resolve().parents[1]
# This program is written only into a temporary directory without application code.
TEST_RUNNER = r'''
import json, os, sys
from pathlib import Path
step = sys.argv[1]
assert Path.cwd().name.startswith("delaycue-fixture-")
assert "PARENT_ONLY_MARKER" not in os.environ and "DEMO_FAKE_TOKEN" not in os.environ
assert os.environ["DELAYCUE_PROFILE"] == "synthetic"
assert Path(os.environ["HOME"]).parent == Path.cwd() / "build/gate-work"
out = Path("build/gates") / (step + ".json")
out.parent.mkdir(parents=True, exist_ok=True)
behavior = Path("build/scenario").read_text().strip()
if behavior == "missing":
    sys.exit(0)
if behavior == "replay":
    raw = out.read_bytes()
    out.unlink()
    out.write_bytes(raw)
    sys.exit(0)
suites = {}
for line in Path("DELAYCUE_MASTER_PROMPT.md").read_text().splitlines():
    if not line.startswith("| C") or not line[3:5].isdigit() or line[5:7] != " |":
        continue
    fields = [v.strip() for v in line.strip("|").split("|")]
    if step == "C12" or fields[0] == step:
        if behavior == "partial-final" and fields[0] != step:
            continue
        for name in fields[-1].split(", "):
            suites[name] = dict(passed=1, failed=0, skipped=0)
doc = dict(milestone=step, revision=os.environ["DELAYCUE_SOURCE_ID"],
           run_id=os.environ["DELAYCUE_RUN_ID"], suites=suites)
first = next(iter(suites))
if behavior in ("revision", "run_id", "milestone"):
    doc[behavior] = "wrong"
if behavior in ("failed", "skipped"):
    suites[first][behavior] = 1
if behavior == "empty":
    suites[first]["passed"] = 0
if behavior == "boolean":
    suites[first]["passed"] = True
if behavior == "omit":
    del suites[first]
if behavior == "changed":
    Path("src/sample.py").write_text("x = 2\n")
raw = json.dumps(doc)
if behavior == "duplicate":
    raw = '{"milestone":"C01",' + raw[1:]
out.write_text(raw)
if behavior == "nonzero":
    sys.exit(1)
'''


class CoordinatorTests(unittest.TestCase):
    def setUp(self):
        space = tempfile.TemporaryDirectory(prefix="delaycue-fixture-")
        self.addCleanup(space.cleanup)
        self.root = Path(space.name).resolve()
        self.cli = self.root / "tools/delaycue_steps.py"
        self.cli.parent.mkdir()
        shutil.copyfile(PROJECT / "tools/delaycue_steps.py", self.cli)
        self.spec = self.root / "DELAYCUE_MASTER_PROMPT.md"
        shutil.copyfile(PROJECT / self.spec.name, self.spec)
        (self.root / "Makefile").write_text("gate-%:\n\t@python3 simulate.py $*\n")
        (self.root / "simulate.py").write_text(TEST_RUNNER)
        (self.root / "src").mkdir()
        self.sample = self.root / "src/sample.py"
        self.sample.write_text("x = 1\n")
        (self.root / "build").mkdir()
        self.scenario = self.root / "build/scenario"
        self.scenario.write_text("normal")
        self.legacy = self.root / ".delaycue/steps.json"
        self.legacy.parent.mkdir()
        self.legacy.write_text('{"M01":"historical"}')

    def call(self, *args, ok=True):
        env = dict(PATH=os.defpath, PYTHONUTF8="1", PARENT_ONLY_MARKER="test",
                   DEMO_FAKE_TOKEN="fixture", PYTHONDONTWRITEBYTECODE="1")
        r = subprocess.run([sys.executable, str(self.cli), *args], cwd=self.root,
                           env=env, text=True, capture_output=True, timeout=20)
        output = r.stdout + r.stderr
        self.assertEqual(r.returncode == 0, ok, (args, output))
        if not ok:
            self.assertNotIn("Traceback", output)
        return output

    def finish(self, step):
        self.call("start", step)
        return self.call("verify", step)

    def test_progress_and_release_stop(self):
        self.assertIn("0/12", self.call())
        for step in ("C02", "C13", "F1", "M01"):
            self.call("start", step, ok=False)
        self.call("start", "C01")
        self.call("note", "C01", "resume local tests")
        self.assertIn("resume local tests", self.call("next"))
        self.call("start", "C02", ok=False)
        self.call("verify", "C01")
        for index in range(2, 6):
            self.finish(f"C{index:02d}")
        self.call("start", "C06")
        self.call("block", "C06", "fixture prerequisite")
        self.assertIn("C07", self.call())
        self.finish("C07")
        self.assertIn("C06 blocked", self.call("status"))
        self.call("retry", "C06")
        self.finish("C06")
        for index in range(8, 12):
            self.finish(f"C{index:02d}")
        self.call("start", "C12")
        self.scenario.write_text("partial-final")
        self.assertIn("Expected exactly", self.call("verify", "C12", ok=False))
        self.scenario.write_text("normal")
        self.assertIn("STOP", self.call("verify", "C12"))
        archive = self.root / "docs/evidence/core"
        self.assertEqual(len(json.loads((archive/"C12.json").read_text())["suites"]), 37)
        self.assertIn("12/12", self.call())
        self.assertIn("STOP", self.call())
        self.call("start", "F1", ok=False)
        self.assertEqual('{"M01":"historical"}', self.legacy.read_text())
        self.sample.write_text("x = 3\n")
        self.assertIn("stale evidence for C12", self.call(ok=False))
        self.call("reopen", "C12", "new candidate")
        self.assertIn("STOP", self.finish("C12"))
        (archive/"C05.json").write_text("{}")
        self.assertIn("stale evidence for C05", self.call(ok=False))
        self.call("reopen", "C05", "recheck approvals")
        status = self.call("status")
        for marker in ("C04 passed", "C05 ready", "C06 waiting", "C07 waiting", "C12 waiting"):
            self.assertIn(marker, status)

    def test_bad_receipts_cannot_advance(self):
        self.call("start", "C01")
        for mode, message in [
            ("missing", "No fresh"), ("nonzero", "gate failed"), ("replay", "Wrong milestone"),
            ("milestone", "Wrong milestone"), ("revision", "Wrong milestone"), ("run_id", "Wrong milestone"),
            ("failed", "missing, failed or skipped"), ("skipped", "missing, failed or skipped"),
            ("empty", "missing, failed or skipped"), ("boolean", "integer"), ("omit", "Expected exactly"),
            ("duplicate", "Duplicate"), ("changed", "Source changed"),
        ]:
            with self.subTest(mode=mode):
                self.scenario.write_text(mode)
                self.assertIn(message, self.call("verify", "C01", ok=False))
                self.assertFalse((self.root/"docs/evidence/core/C01.json").exists())
        self.assertIn("C01 active", self.call("status"))
        self.scenario.write_text("normal")
        self.call("verify", "C01")
        self.assertIn("C02", self.call())

    def test_plan_integrity(self):
        self.finish("C01")
        original = self.spec.read_text(encoding="utf-8")
        for before, after, error in [
            ("| C12 |", "| F01 |", "Expected exactly"),
            ("| C02 |", "| C09 |", "Invalid ID"),
            ("| C09, C10, C11 |", "| C09, C10 |", "must depend on all"),
            ("| clean-boot,", "| tenant-boundary,", "unique owner"),
        ]:
            with self.subTest(change=before):
                self.spec.write_text(original.replace(before, after), encoding="utf-8")
                self.assertIn(error, self.call(ok=False))
        self.spec.write_text(original.replace("| Isolated local app |", "| Revised goal |"), encoding="utf-8")
        self.assertIn("stale evidence for C01", self.call(ok=False))


if __name__ == "__main__":
    unittest.main(verbosity=2)
