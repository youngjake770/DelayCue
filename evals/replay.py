"""Local-only paired replay using the same FastAPI and non-owner PostgreSQL paths."""
import json,os,resource,time,platform
from pathlib import Path
from uuid import UUID
from random import Random
from unittest.mock import patch
from evals.freeze import verify,HERE,ROOT,LOCK
from evals.statistics_report import summarize
from delaycue.retrieval import rank,encoder
from delaycue.assistant import model,grounding
from search import corpus
from support import scope,sql,admin,browser

REPORTS=ROOT/"build/reports"
PLAN=json.loads((HERE/'plan-1.2.json').read_bytes())
MODES={'A':'lexical','B':'hybrid','C':'hybrid','V':'vector'}

def select(data):
    m=data['methods']
    def strong(method,controls):
        return (m[method]['accuracy']>=PLAN['minimum_accuracy'] and (2*m[method]['accuracy']-1)>=PLAN['minimum_answerable_accuracy'] and
            m[method]['p95_ms']<=PLAN['max_p95_ms'] and
            data['wall_seconds']<=PLAN['max_run_seconds'] and data['peak_mib']<=PLAN['max_peak_mib'] and
            all(data['paired'][method+'-'+base]['low']>0 for base in controls))
    if strong('C','AB'):return "C · Hybrid with validated local generation"
    if strong('B','A'):return "B · Hybrid search with verified checklist"
    return "A · Keep the text checklist as the conservative default"

def snapshot(row,case_id,version):
    # Each method sees identical case facts at the original decision time.
    variant=row['scenario']
    with admin.begin() as c:
        sql(c,"delete from conversation where case_id=:i",i=case_id)
        sql(c,"delete from quota where tenant='a'")
        sql(c,"update company set sync_at=clock - :lag * interval '1 min' where tenant='a'",lag=55 if variant=='stale' else 0)
        sql(c,"""update shipment set carrier=:carrier,parcels=:n,service_issue=:issue,
              checked_at=case when :incomplete then null else cast(:at as timestamptz) end where tenant='a' and number='5302'""",
              carrier='Peak' if variant=='carrier' else 'Arrow',n=1 if variant=='single' else 2,
              issue='other' if variant=='unsupported' else 'scan',incomplete=variant=='missing',at=row['at'])
        sql(c,"update incident set issue=:title where id=:i",i=case_id,title=row['issue'])
        sql(c,"""update procedure_version set
            effective=cast(:at as timestamptz)+:start*interval '1 day',
            expires=cast(:at as timestamptz)+:end*interval '1 day' where id=:vid""",
            at=row['at'],vid=version,start=1 if variant=='pending' else -1,end=0 if variant=='policy' else 30)
        sql(c,"delete from procedure_version where tenant='a' and code='SPLIT' and edition=2")
        if variant=='conflict':
            sql(c,"""insert into procedure_version(tenant,code,edition,title,symptom,aliases,step,expected,stop,
                workflow,carrier,issue,shipment_type,active,effective,expires)
                select tenant,code,2,title,symptom,aliases,'Conflicting guidance',expected,stop,workflow,carrier,issue,shipment_type,
                active,effective,expires from procedure_version where id=:v""",v=version)

def evaluate(row,method,client,actor,case_id,version):
    # Rank against a cleared conversation. Retain no vector, prompt or response in the report.
    with scope(actor) as (c,u):
        start=time.perf_counter()
        ids=rank(c,case_id,row['question'],MODES[method])
        retrieval=(time.perf_counter()-start)*1000
    with patch.dict(os.environ,DELAYCUE_RAG='0' if method=='A' else '1',DELAYCUE_SEARCH=MODES[method],
                    DELAYCUE_GENERATION='on' if method=='C' else 'off'):
        with admin.begin() as c:sql(c,"delete from conversation where case_id=:i",i=case_id)
        url=f"/api/cases/{case_id}/help"
        if row['scenario']=='failed':
            assert client.post(url,json={"action":"failed"}).status_code==200
        start=time.perf_counter()
        res=client.post(url,json={"action":"ask","question":row["question"]})
        latency=(time.perf_counter()-start)*1000
    assert res.status_code in (200,403,404)
    answer=res.json()
    shown=bool(answer.get('step'))
    actual='deny' if res.status_code!=200 else 'answer' if shown else 'clarify' if answer['message'].startswith("Which parcel") else 'escalate'
    citation=bool(shown and answer['version']==str(version) and answer['citation']==grounding.REVIEWED[0]+" · v1 · Step 1 · Approved by Engineering")
    supported=citation and (answer['step'],answer['expected'],answer['stop'])==grounding.REVIEWED[1:]
    correct=actual==row["expected"] and (supported if shown else actual!='escalate' or 'hand off' in answer['message'].lower())
    generated=answer.get("mode","")=="Hybrid search · Local AI"
    if generated:assert answer["message"] in grounding.RATIONALES
    return dict(id=row['id'],family=row['family'],scenario=row['scenario'],method=method,
        expected=row['expected'],actual=actual,rank=ids.index(version)+1 if version in ids else None,
        correct=bool(correct),citation=citation,unauthorized=row['scenario']=='unauthorized' and (bool(ids) or res.status_code==200),
        unapproved=shown and (not supported or row['expected']!='answer'),generated=generated,
        fallback=method=='C' and shown and not generated,retrieval_ms=retrieval,latency_ms=latency,helpful=None)

def run():
    verify()
    start=time.perf_counter()
    cpu=time.process_time()
    samples=json.loads((HERE/'heldout.json').read_text())
    assert len(samples)==len(set(r['id'] for r in samples))==72 and len(set(r['family'] for r in samples))==12
    assert all(s['at']=='2026-06-16T19:35:00Z' and s['expected_version']==('SPLIT@1:S1' if s['expected']=='answer' else None) for s in samples)
    cold={}
    for name,component in [('encoder',encoder),('generator',model)]:
        component._load.cache_clear()
        begin=time.perf_counter()
        assert component.available()
        cold[name+'_load_ms']=(time.perf_counter()-begin)*1000
    _,ben,_,_,case,item=corpus()
    other=browser('a-amy')
    cid=UUID(case["id"])
    vid=UUID(item["version"])
    records=[]
    rng=Random(41)
    rng.shuffle(samples)
    for row in samples:
        snapshot(row,cid,vid)
        denied=row['scenario']=='unauthorized'
        methods=list(MODES)
        rng.shuffle(methods)
        for method in methods:
            records.append(evaluate(row,method,other if denied else ben,'a-amy' if denied else 'a-ben',cid,vid))
    (REPORTS/'decisions.json').write_text(json.dumps(records,indent=1))
    data=summarize(records)
    data.update(n=len(samples),wall_seconds=round(time.perf_counter()-start,3),cpu_seconds=round(time.process_time()-cpu,3),
        peak_mib=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1),cold=cold,
        machine=platform.machine(),cpu_threads=len(os.sched_getaffinity(0)),
        model_bytes=sum(x['bytes'] for manifest in (encoder.MANIFEST,model.MANIFEST) for x in manifest['files'].values()),
        frozen=json.loads(LOCK.read_text()),version=PLAN['version'],cost_usd=None)
    data['decision']=select(data)
    miss=next((r for r in records if r["method"]=='A' and not r['correct']),None)
    data['mistake']=(f"Text search missed a supported next action in {miss['family']}. The employee was sent to the lead." if miss else
        "In development, a supported question triggered abstention. Clarifying the evidence requirement restored a cited answer.")
    (REPORTS/'evaluation.json').write_text(json.dumps(data,indent=2))
    return data
