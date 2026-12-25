import { useState, type ReactNode } from "react"
import { ArrowLeft, ArrowRight, ChartNoAxesGantt, ChevronRight, CircleCheck, CircleHelp, CircleMinus, CircleX, ClipboardCheck, Database, GitCompareArrows, TriangleAlert, Truck, Warehouse, X } from "lucide-react"
import type { Risk, Session } from "./api"
import { closeOnEscape } from "./Case"
import { date, et, forecastMinutes, headline, order, slackLabel } from "./format"

const statuses = {
  normal: ["On track", CircleCheck],
  at_risk: ["At risk", TriangleAlert],
  unknown: ["Unknown", CircleHelp],
  breached: ["Missed", CircleX],
  not_applicable: ["Closed", CircleMinus],
} as const

export function Badge({status}: {status:Risk["status"]}) {
  const [label, Icon] = statuses[status]
  return <span className={"badge " + status}><Icon size={15} aria-hidden/>{label}</span>
}

function Comparison({r}: {r:Risk}) {
  const [preview, setPreview] = useState(false)
  const scenario = preview && r.scenario != null
  const slack = scenario ? r.scenario : r.slack
  if (r.prep == null || r.slack == null || slack == null) return null
  const remaining = scenario ? r.remaining + 30 : r.remaining
  const max = forecastMinutes({...r, remaining})
  const cutoff = Math.max(0, remaining) * 100 / max
  const prep = r.prep * 100 / max
  return <figure className="comparison">
    <figcaption>
      <h3><ChartNoAxesGantt size={20} aria-hidden/>{scenario ? "Scenario · 30 min later" : "Pickup window"}</h3>
      <strong className={slack < 0 ? "stale" : "fresh"}>Slack {slackLabel(slack)}</strong>
    </figcaption>
    <div className="timeline-row">
      <span>Time left</span>
      <svg viewBox="0 0 100 14" preserveAspectRatio="none" aria-hidden>
        <rect width="100" height="14" fill="#e8eef2"/>
        <rect width={cutoff} height="14" fill="#00796e"/>
      </svg>
      <b>{remaining} min</b>
      <span>Typical prep</span>
      <svg viewBox="0 0 100 14" preserveAspectRatio="none" aria-hidden>
        <rect width="100" height="14" fill="#e8eef2"/>
        <rect width={prep} height="14" fill="#34536e"/>
        {prep > cutoff && <rect x={cutoff} width={prep-cutoff} height="14" fill="#df811d"/>}
      </svg>
      <b>{r.prep} min</b>
    </div>
    <div className="chartnote">
      <span>{scenario ? "Scenario pickup " : "Pickup "}<b>{et(r.pickup, scenario ? 30 : 0)}</b> · Estimated ready <b>{et(r.at,r.prep)}</b></span>
      {r.scenario != null && <button className="plain" aria-pressed={scenario}
        onClick={() => setPreview(!preview)}><GitCompareArrows size={17} aria-hidden/>{scenario ? "Exit scenario" : "Preview +30 min"}</button>}
    </div>
    {scenario && <p role="status">This scenario changes only the pickup time in this chart. The assigned pickup remains {et(r.pickup)}.</p>}
  </figure>
}

function Sources({r}: {r:Risk}) {
  return <>
    <details className="expand">
      <summary><ClipboardCheck size={19} aria-hidden/>Decision evidence<ChevronRight size={18} aria-hidden/></summary>
      <dl>
        <dt>Policy</dt><dd>{r.rule} · {date(r.at)}, {et(r.at)}</dd>
        <dt>Observed</dt><dd>{r.reason}</dd>
        <dt>Estimate</dt><dd>{r.assumption}</dd>
        <dt>Slack</dt><dd>{r.prep == null || r.slack == null ? "Unknown" :
          r.remaining + " min left − " + r.prep + " min prep = " + slackLabel(r.slack)}. Below zero triggers a warning through pickup.</dd>
        <dt>What clears it</dt><dd>{r.clear}</dd>
        <dt>Confidence</dt><dd>This is a timing rule. Missing scans can reflect reporting delays. Delivery outcome, probability and cost remain unknown.</dd>
      </dl>
    </details>
    <details className="expand">
      <summary><Database size={19} aria-hidden/>Source timeline<span className="count">{r.facts.length}</span><ChevronRight size={18} aria-hidden/></summary>
      <p>Warehouse sync at {et(r.sync)}. The freshness limit is 10 minutes.</p>
      <ol className="sources">
        {[...r.facts].sort((a,b)=>Date.parse(a.event)-Date.parse(b.event)).map(f =>
          <li key={f.id} id={"source-" + f.id}>
            <a href={"/api/facts/" + f.id} target="_blank" rel="noopener">{f.source} · {f.id}</a>
            <p>{f.value}</p>
            <small>Observed {date(f.event)}, {et(f.event)} · Received {date(f.received)}, {et(f.received)}</small>
          </li>)}
      </ol>
    </details>
  </>
}

export function Pickup({r, user, close, restore, children}: {
  r: Risk, user: Session, close:()=>void, restore?:()=>void, children?:ReactNode
}) {
  return <article className="panel case" aria-labelledby="decision" onKeyDown={closeOnEscape(close)}>
    <div className="case-bar">
      <button className="plain back" onClick={close}><ArrowLeft size={18} aria-hidden/>Risk inbox</button>
      <span className="order"><Truck size={20} aria-hidden/>{order(r.number)}</span>
      <Badge status={r.status}/>
      <button aria-label="Close case" className="icon close" onClick={close}><X size={20}/></button>
    </div>
    <div className="case-content">
      <div className="context"><Warehouse size={16} aria-hidden/>{user.site} · Assigned pickup {et(r.pickup)}</div>
      <h2 id="decision" tabIndex={-1}>{headline(r)}</h2>
      <p className="explanation">{r.facts.some(f => f.value === "unpicked") && <>Picking has not started. </>}{r.reason}</p>
      {user.age > 10 && <div className="notice">
        <p>Last warehouse sync was {user.age} minutes ago. The limit is 10 minutes.</p>
        {restore && <button onClick={restore} className="primary">Restore feed</button>}
      </div>}
      <Comparison key={r.at + r.sync} r={r}/>
      <section className="next">
        <span className="next-arrow"><ArrowRight size={19} aria-hidden/></span>
        <div><h3>Recommended action</h3><p>{r.action}</p>
          <small>{r.owner}{r.latest && <> · Last useful start {et(r.latest)}</>} · Or wait for the next sync</small>
        </div>
      </section>
      <Sources r={r}/>
      {children}
    </div>
  </article>
}
