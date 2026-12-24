"""Collect only names and status. No captured payloads go to a report."""
import json,os,sys,uuid,time
from evidence import coverage,inspect_reports,REQUIRED
from pathlib import Path
import pytest
from delaycue_steps import read_plan,suites_for,source_id

key=sys.argv[1]
plan=read_plan()
expected=suites_for(key,plan)
revision=source_id()
run=os.getenv("DELAYCUE_RUN_ID") or uuid.uuid4().hex
os.environ['DELAYCUE_RUN_ID']=run
if os.getenv("DELAYCUE_SOURCE_ID") and revision!=os.environ['DELAYCUE_SOURCE_ID']:
    raise SystemExit("Snapshot mismatch")
tests={}
class Collector:
    def pytest_collection_modifyitems(self,items):
        for item in items:
            markers=list(item.iter_markers("suite"))
            assert len(markers)==1
            name=markers[0].args[0]
            assert name in expected and item.nodeid not in tests
            tests[item.nodeid]={"suite":name,"status":"failed"}
    def pytest_runtest_logreport(self,report):
        if report.failed or report.skipped or report.when=="call":
            tests[report.nodeid]["status"]=report.outcome

paths=[f"tests/test_{code}.py" for code in plan if key=='C12' or code==key]
start=time.time_ns()
status=pytest.main(["-q","--tb=short",*paths],plugins=[Collector()])
suites={name:{k:sum(t==dict(suite=name,status=k) for t in tests.values()) for k in ("passed","failed","skipped")} for name in sorted(expected)}
receipt=dict(milestone=key,revision=revision,run_id=run,suites=suites)
Path(f'build/reports/{key}.json').write_text(json.dumps(dict(**receipt,tests=tests),indent=2))
if status or not tests or any(r["failed"] or r["skipped"] or not r["passed"] for r in suites.values()):sys.exit(1)
if key=="C12":
    coverage({n:t["suite"] for n,t in tests.items()},expected)
    files=inspect_reports((*REQUIRED,"C12.json"),since_ns=start)
    manifest=dict(revision=revision,run_id=run,files=files,authority="local synthetic review only")
    Path("build/reports/manifest.json").write_text(json.dumps(manifest,indent=2))
if source_id()!=revision:
    raise SystemExit("Source changed during regression")
Path(f'build/gates/{key}.json').write_text(json.dumps(receipt,indent=2))
