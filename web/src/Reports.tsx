import { useEffect, useRef, useState, type FormEvent } from "react"
import { ChartColumn, ChevronRight, FlaskConical, Download, ListChecks, RefreshCw, ShieldCheck, SquareCheckBig } from "lucide-react"
import { cases, request, readiness, reports, type Case, type Outcome, type Session } from "./api"
import { date, et, order, ratio, points } from "./format"
import { ReviewQueue } from "./Knowledge"
import "./reports.css"

type WorkspaceRefresh = {busy:boolean, refresh:()=>void}

function useReport<T>(read:()=>Promise<T>, refreshOn?:unknown, workspace?:WorkspaceRefresh) {
  const [data,setData] = useState<T>()
  const [busy,setBusy] = useState(true)
  const [error,setError] = useState("")
  const latest = useRef(0)
  async function reload() {
    // A workspace refresh can finish before an earlier report request.
    const id = ++latest.current
    setBusy(true)
    setError("")
    try {
      const result = await read()
      if (id === latest.current) setData(result)
    } catch(err) {
      if (id !== latest.current) return
      setData(undefined)
      setError(err instanceof Error ? err.message : "Report unavailable.")
    } finally { if (id === latest.current) setBusy(false) }
  }
  useEffect(()=> { void reload() }, [read,refreshOn])
  const refreshing = busy || workspace?.busy
  const controls = <div className="actions">
    <button onClick={workspace?.refresh ?? reload} disabled={refreshing}><RefreshCw size={16} aria-hidden/>Refresh report</button>
    {refreshing && <span role="status">Refreshing…</span>}
    {error && <span role="alert">{error}</span>}
  </div>
  return {data, controls, reload, busy}
}

function Performance({incidents}: {incidents:Case[]}) {
  const {data,controls} = useReport(reports.performance, incidents)
  return <>
    <div className="row">
      <h2>Checklist performance</h2>
      <div className="row">
        {data && data.cohorts.length > 0 &&
          <a className="actions" href="/api/export" download="delaycue-performance.csv">
            <Download size={16} aria-hidden/>Export checklist outcomes CSV
          </a>}
        {controls}
      </div>
    </div>
    {data && <>
      <section className="panel report-section">
        <h3>Eligible requests</h3>
        <dl className="metrics">
          <div><dt>Approved matches / eligible</dt><dd>{ratio(data.matched,data.eligible)}</dd></div>
          <div><dt>Escalations / eligible</dt><dd>{ratio(data.escalations,data.eligible)}</dd></div>
        </dl>
        {data.suppressed && <p>Groups below the privacy threshold of five are hidden.</p>}
        <p>Counts come from simulated suggestions and case outcomes. Helpfulness is self-reported. These figures cannot establish whether guidance caused a resolution.</p>
      </section>
      {data.cohorts.map(row=><section key={row.version} className="panel report-section">
        <h3>Checklist v{row.edition} · {row.displayed} displayed</h3>
        <dl className="metrics">
          <div><dt>Attempts / displayed</dt><dd>{ratio(row.attempts,row.displayed)}</dd></div>
          <div><dt>Helpful / displayed</dt><dd>{ratio(row.helpful,row.displayed)}</dd></div>
          <div><dt>Resolved / known</dt><dd>{ratio(row.resolved,row.known)}</dd></div>
          <div><dt>Failed / known</dt><dd>{ratio(row.failed,row.known)}</dd></div>
          <div><dt>Outcome coverage / attempts</dt><dd>{ratio(row.known,row.attempts)}</dd></div>
          <div><dt>Unknown / attempts</dt><dd>{ratio(row.unknown,row.attempts)}</dd></div>
          <div><dt>Escalated / displayed</dt><dd>{ratio(row.escalated,row.displayed)}</dd></div>
          <div><dt>Reopened / displayed</dt><dd>{ratio(row.reopened,row.displayed)}</dd></div>
          <div><dt>Timed / verified resolutions</dt><dd>{ratio(row.timed_resolutions,row.resolved)}</dd></div>
          <div><dt>Median time to resolution</dt><dd>{row.median_minutes === null ? "Unknown" : row.median_minutes+" min"}</dd></div>
        </dl>
        <p>Each episode counts once per checklist version. The latest independent verification determines the known outcome.
          Timing runs from case opening to the latest recorded resolution. Cases without a verified resolution time are excluded from the median.</p>
      </section>)}
      {!data.cohorts.length && <p>No versions meet the reporting threshold.</p>}
    </>}
  </>
}

function Verification({row,c,record,refreshing}: {
  row:Outcome, c?:Case, refreshing:boolean,
  record:(row:Outcome, c:Case, result:Outcome["result"], evidence:string)=>Promise<void>
}) {
  const [busy,setBusy] = useState(false)
  const [error,setError] = useState<{rev:number, message:string}>()
  async function save(e:FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (busy || refreshing || !c) return
    setBusy(true)
    setError(undefined)
    const data = new FormData(e.currentTarget)
    try {
      await record(row,c,String(data.get("result")) as Outcome["result"],String(data.get("evidence")).trim())
    } catch(err) { setError({rev:c.rev, message:err instanceof Error ? err.message : "Could not verify."}) }
    finally { setBusy(false) }
  }
  return <details className="expand panel report-section">
    <summary>{order(row.number)} · v{row.edition}<span className="badge">{row.result}</span><ChevronRight size={18} aria-hidden/></summary>
    {c ? <>
      <p>{c.issue} · {c.manifest}</p>
      <ol className="sources">{c.events.map((event,i)=><li key={i}><b>{event.action}</b> · {et(event.at)}<p>{event.text}</p></li>)}</ol>
      <form key={c.rev} className="fields" onSubmit={save}>
        <label>Independent outcome
          <select name="result" defaultValue={row.result}>
            <option value="unknown">Unknown</option><option value="resolved">Resolved</option><option value="failed">Failed</option>
          </select>
        </label>
        <label>Verification evidence<textarea name="evidence" rows={2} required minLength={3} maxLength={180}/></label>
        <div className="actions">
          <button className="primary" disabled={busy || refreshing}>{row.rev ? "Record correction" : "Verify outcome"}</button>
          <span>Case revision {c.rev} · Outcome revision {row.rev}</span>
        </div>
        {error?.rev === c.rev && <p role="alert">{error.message}</p>}
      </form>
    </> : <p>Refresh the workspace to check incident access.</p>}
  </details>
}

async function readVerifications() {
  // A new timeline event need not change the independent outcome revision.
  const [rows, evidence] = await Promise.all([reports.outcomes(), cases.list()])
  return rows.map(row => ({row, c:evidence.find(item => item.id === row.case_id)}))
}

function Outcomes({user,incidents}: {user:Session, incidents:Case[]}) {
  const {data,controls,reload,busy} = useReport(readVerifications, incidents)
  const [saved,setSaved] = useState<{row:Outcome, caseRev:number}>()
  async function record(row:Outcome, c:Case, result:Outcome["result"], evidence:string) {
    setSaved(undefined)
    await reports.verify(row,result,evidence,user,c.rev)
    setSaved({row,caseRev:c.rev})
    await reload()
  }
  const confirmed = saved && data?.find(({row,c}) =>
    row.case_id === saved.row.case_id && row.version === saved.row.version &&
    row.rev === saved.row.rev + 1 && c?.rev === saved.caseRev)
  return <>
    <div className="row"><h2>Independent outcomes</h2>{controls}</div>
    <p>Check case evidence before confirming a result. Corrections retain earlier decisions.</p>
    {confirmed && <p role="status">{order(confirmed.row.number)} · Verification saved</p>}
    {data?.map(({row,c})=><Verification key={row.case_id+row.version+row.rev} row={row}
      c={c} refreshing={busy} record={record}/>)}
    {data?.length === 0 && <p>No outcomes to verify yet.</p>}
  </>
}

function AuditLog({user,workspace}: {user:Session, workspace:WorkspaceRefresh}) {
  // Both auditor controls check the workspace first. A fresh session triggers
  // the log read even if the simulation clock did not advance.
  const restricted = user.role === "auditor"
  const {data,controls} = useReport(reports.audit, restricted ? user : undefined,
    restricted ? workspace : undefined)
  return <>
    <div className="row"><h2>Audit timeline</h2>{controls}</div>
    <section className="panel report-section">
      <p>Source · Access and change log · Event times in ET</p>
      <ol className="sources audit">{data?.map((row,i)=><li key={i}>
        <small>{date(row.at)} · {et(row.at)}{row.rev != null && " · Revision "+row.rev}</small>
        <p><b>{row.action}</b> · {row.reason}</p>
      </li>)}</ol>
      {data?.length === 0 && <p>No visible audit records.</p>}
    </section>
  </>
}

function Operations({user,incidents,workspace}: {user:Session, incidents:Case[], workspace:WorkspaceRefresh}) {
  // Each workspace refresh replaces the case list even when the clock stands still.
  const {data, controls, reload} = useReport(readiness, incidents, workspace)
  const [failed,setFailed] = useState(false)
  const [pending,setPending] = useState(false)
  async function simulate(enabled:boolean) {
    setFailed(false)
    setPending(true)
    try {
      await request("operations/vector",{enabled},user)
      await reload()
    } catch { setFailed(true) }
    finally { setPending(false) }
  }
  return <section className="report-section panel">
    <div className="row"><h2>Source coverage</h2>{controls}</div>
    {data && <>
      <p>{data.lag_minutes === user.age ? `Warehouse sync ${data.lag_minutes} min ago` :
        "Sync age changed. Refresh the report."} · {data.worker ? "Worker online" : "Worker heartbeat overdue"}</p>
      <p>{data.search} · {data.generation}</p>
      {data.configured && <button disabled={pending} onClick={()=>simulate(!data.enabled)}>{data.enabled ? "Simulate vector outage" : "Restore vector search"}</button>}
      {failed && <p role="alert">Unable to change search mode. Refresh and try again.</p>}
      <p>{data.approved} approved procedures · {data.pending ? "Semantic indexing pending for " + data.pending : "No pending versions"}</p>
      {data.overdue>0 && <p role="alert">{data.overdue} overdue removal alerts. Review the audit timeline.</p>}
      <p>Help requests at p95 {data.p95_ms == null ? "unavailable" : Math.round(data.p95_ms)+" ms"} · {data.abstentions} withheld · {data.errors} service errors</p>
      <p>Oldest queued work {data.queue_age_seconds} seconds · {data.retries} retries · {data.dead} dead letters</p>
    </>}
  </section>
}

const methods: Record<string,string> = {
  A:"Keyword checklist", B:"Hybrid checklist", C:"Hybrid with local AI", V:"Vector only · diagnostic",
}

function EvaluationCard() {
  const {data,controls} = useReport(reports.evaluation)
  return <>
    <div className="row"><h2>Evaluation</h2>{controls}</div>
    {data === null && <div className="panel empty"><p>No local benchmark is available. Run <code>make evaluate</code> with the verified local models to prepare this report.</p></div>}
    {data && <article className="panel report-section experiment">
      <p className="eyebrow">Machine evaluation · {data.n} held-out incidents</p>
      <h3>Correct next action</h3>
      <p>Each method sees the same simulated incidents. A correct choice may be a verified step, a clarification or a handoff.</p>
      <div className="score-head" aria-hidden="true">
        <span>Method</span><span>Correct / total</span><span>p50 / p95 latency</span><span>Generated / total</span>
      </div>
      {Object.keys(methods).map(id=>{
        const m = data.methods[id]
        if (!m) return <p key={id}>Method {id} unavailable.</p>
        return <section key={id} className="score-row">
          <h4><span>{id}</span>{methods[id]}</h4>
          <p><small>Correct / total</small>
            {ratio(m.correct,m.n)} <b>{(m.accuracy*100).toFixed(1)}%</b>
            <svg viewBox="0 0 100 6" preserveAspectRatio="none" aria-hidden="true">
              <rect width="100" height="6" fill="#dce3e9"/>
              <rect width={100*m.accuracy} height="6" fill="#00796e"/>
            </svg>
          </p>
          <p><small>p50 / p95 latency</small>{m.p50_ms.toFixed(1)} / {m.p95_ms.toFixed(1)} ms</p>
          <p><small>Generated / total</small>{ratio(m.generated,m.n)}</p>
        </section>
      })}
      <div className="paired">
        <section>
          <h4>Paired change in accuracy</h4>
          <p>Percentage points (pp) · cluster bootstrap over 12 incident families</p>
          <dl>{Object.entries(data.paired).map(([label,pair])=>
            <div key={label}><dt>{label.replace("-"," − ")}</dt><dd><b>{points(pair.delta)}</b> · {points(pair.low)} to {points(pair.high)}</dd></div>
          )}</dl>
        </section>
        <section>
          <h4>Recommendation</h4><p>{data.decision}</p>
          <h4>Error analysis</h4><p>{data.mistake}</p>
        </section>
      </div>
      <p><b>Local CPU</b> · {data.wall_seconds.toFixed(1)} seconds elapsed · {data.peak_mib.toFixed(1)} MiB peak memory · Dollar cost unknown</p>
      <p>Only validated model output counts as generated. The small number of families limits generalization. No human task times, savings or adoption were measured.</p>
    </article>}
  </>
}

const tabs = [
  ["Review queue", ListChecks], ["Performance", ChartColumn],
  ["Verify outcomes", SquareCheckBig], ["Audit", ShieldCheck], ["Operations", RefreshCw], ["Evaluation", FlaskConical],
] as const
export function Evidence({user,incidents,workspace}: {user:Session,incidents:Case[],workspace:WorkspaceRefresh}) {
  const [page,setPage] = useState<string>("Review queue")
  const restricted = user.role === "auditor"
  if (!restricted && user.role !== "engineer") return null
  return <main className="wrap evidence">
    <div className="row">
      <h1>Evidence</h1>
      <p>{user.company} · {user.site} · {date(user.now)}, {et(user.now)}</p>
    </div>
    {!restricted && <nav className="report-tabs" aria-label="Evidence reports">{tabs.map(([label,Icon])=>
      <button key={label} aria-pressed={page===label} onClick={()=>setPage(label)}>
        <Icon size={17} aria-hidden/>{label}
      </button>)}</nav>}
    {restricted || page === "Audit" ? <AuditLog user={user} workspace={workspace}/> :
      page === "Operations" ? <Operations user={user} incidents={incidents} workspace={workspace}/> : page === "Verify outcomes" ? <Outcomes user={user} incidents={incidents}/> :
      page === "Performance" ? <Performance incidents={incidents}/> : page === "Evaluation" ? <EvaluationCard/> :
      <ReviewQueue user={user} incidents={incidents} workspace={workspace}/>}
  </main>
}
