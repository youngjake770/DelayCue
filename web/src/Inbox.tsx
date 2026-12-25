import { useEffect, useLayoutEffect, useRef, useState } from "react"
import { ArrowRight, CheckCircle2, Clock3, CloudOff, Inbox as Tray, ShieldCheck, Package, Plus, RefreshCw, RotateCcw, Timer, UserRound, Warehouse } from "lucide-react"
import { auth, cases, type Case, risk, type Risk, type Session, type ClockAction } from "./api"
import { et, date, order } from "./format"
import { Badge, Pickup } from "./Pickup"
import "./inbox.css"
import { Evidence } from "./Reports"
import { Workflow, Delivery, ReportForm, displayName } from "./Case"

type Clock = (action?:ClockAction)=>void

function Status({user, clock, busy, evidence, show}: {user: Session, clock:Clock, busy:boolean, evidence:boolean, show:(open:boolean)=>void}) {
  return <div className="toolbar">
    <div className="wrap">
      {user.role === "engineer" ? <nav aria-label="Workspace views">
        <button aria-pressed={!evidence} onClick={()=> show(false)}><Tray size={18} aria-hidden/>Risk inbox</button>
        <button aria-pressed={evidence} onClick={()=> show(true)}><ShieldCheck size={18} aria-hidden/>Evidence</button>
      </nav> : user.role === "auditor" ? <span className="section-title"><ShieldCheck size={19} aria-hidden/>Evidence</span> : <span className="section-title"><Tray size={19} aria-hidden/>Risk inbox</span>}
      <span className={user.age > 10 ? "stale" : "fresh"}>
        {user.age > 10 ? <CloudOff size={16} aria-hidden/> : <CheckCircle2 size={16} aria-hidden/>}
        <span className="desktop">Warehouse </span>sync {user.age ? user.age + " min ago" : "just now"}
      </span>
      <span className="timestamp"><Clock3 size={16} aria-hidden/><span className="desktop">{date(user.now)} · </span>{et(user.now)}</span>
      <button className="icon" title="Refresh" aria-label="Refresh" disabled={busy} onClick={()=> clock()}><RefreshCw size={16}/></button>
    </div>
  </div>
}

function Controls({user, clock, busy}: {user: Session, clock:Clock, busy:boolean}) {
  return <section className="controls" aria-label="Simulation controls">
    <h3><Clock3 size={17} aria-hidden/>Demo clock</h3>
    <div className="clock-row">
      <button onClick={()=>clock("advance")} disabled={busy}>+5 min</button>
      <button onClick={()=>clock("reset")} disabled={busy}><RotateCcw size={15} aria-hidden/>Reset</button>
      {user.age > 10
        ? <button onClick={()=>clock("restore")} disabled={busy}>Restore feed</button>
        : <button onClick={()=>clock("stale")} disabled={busy}>Simulate stale feed</button>}
    </div>
  </section>
}

function Entry({r, selected, choose}: {r:Risk, selected:boolean, choose:()=>void}) {
  return <button id={"order-"+r.number} className="entry" aria-expanded={selected} onClick={choose}>
    <span className="row">
      <span className="order"><Package size={19} aria-hidden/>{order(r.number)}</span><Badge status={r.status}/>
    </span>
    <span className="entry-name">Carrier pickup<ArrowRight size={18} aria-hidden/></span>
    <span className="entry-meta">
      <span><Timer size={16} aria-hidden/>{r.remaining < 0 ? -r.remaining + " min past" : r.remaining + " min left"}</span>
      <span><UserRound size={16} aria-hidden/>{r.owner}</span>
    </span>
  </button>
}

export function Inbox({user, setUser}: {user:Session, setUser:(u:Session)=>void}) {
  const [evidence,show] = useState(user.role === "engineer")
  const [r, setRisk] = useState<Risk>()
  const [items,setItems] = useState<Case[]>([])
  const [view,setView] = useState({selected:"4821", focusId:""})
  const {selected} = view
  const [site, setSite] = useState("")
  const [owner, setOwner] = useState("")
  const [error, setError] = useState("")
  const [busy, setBusy] = useState(user.role !== "auditor")
  const alive = useRef(true)
  async function refresh(action?:ClockAction) {
    setBusy(true)
    let current = user
    try {
      if (user.role === "auditor") {
        // Auditors get the warehouse clock from their session, without reading cases.
        const session = await auth.current()
        if (!alive.current) return
        if (!session || session.identity !== user.identity || session.role !== user.role ||
            session.site !== user.site || session.company !== user.company) {
          window.dispatchEvent(new Event("signed-out"))
          return
        }
        setUser(session)
        setError("")
        return
      }
      setError("")
      if (action) {
        current = await risk.clock(action,user)
        if (!alive.current) return
      }
      const [next, list] = await Promise.all([risk.get(),cases.list()])
      if (!alive.current) return
      // Another session can change the clock or feed. Use the decision's own timestamps.
      const age = (Date.parse(next.at) - Date.parse(next.sync)) / 60_000
      if (action || current.now !== next.at || current.age !== age) {
        setUser({...current, now:next.at, age})
      }
      setRisk(next)
      setItems(list)
    } catch (err) {
      // A clock change may have succeeded even if the following read failed.
      if (alive.current && current !== user) setUser(current)
      setRisk(undefined)
      setItems([])
      setError(err instanceof Error ? err.message : "Could not load the inbox.")
    } finally { setBusy(false) }
  }
  useEffect(() => {
    if (user.role !== "auditor") void refresh()
    return () => { alive.current = false }
  }, [])
  const match = (name:string) => (!site || site === user.site) && (!owner || owner === name)
  const pickup = items.find(c=>c.number === r?.number)
  const lead = pickup ? displayName(pickup.owner) : r?.owner || ""
  // A handoff can remove the last match while the filter is still active.
  const ownerOptions = new Set([lead, ...items.map(c=>displayName(c.owner)), owner, "Unassigned"])
  ownerOptions.delete("")
  ownerOptions.delete(user.name)
  const reports = items.filter(c=>c.number !== r?.number && match(displayName(c.owner)))
  const chosen = reports.find(c=>c.number === selected)
  const prediction = r && match(lead)
  const count = reports.length + (prediction ? 1 : 0)
  const showingPickup = prediction && selected === r?.number
  const reporting = selected === "report"
  const shown = showingPickup || !!chosen || reporting
  const mayReport = user.role === "lead" || user.role === "employee"
  function toggle(next:string) {
    setView({selected:next, focusId:next ? "decision" : "order-" + selected})
  }
  // The form and the replacement case share a heading ID. Focus only after the swap.
  useLayoutEffect(() => {
    if (!view.focusId) return
    document.getElementById(view.focusId)?.focus({preventScroll:true})
    if (view.selected || window.matchMedia("(max-width: 900px)").matches) window.scrollTo(0,0)
  }, [view])
  function update(next: Case) {
    setItems(current=>[next,...current.filter(item=>item.id !== next.id)])
    if (!match(displayName(next.owner))) setOwner("")
  }
  return <>
    <Status user={user} clock={refresh} busy={busy} evidence={evidence} show={show}/>
    {user.role === "auditor" && error ? <main className="wrap evidence" aria-busy={busy}>
      <p role="alert">{error} The displayed clock and sync age may be outdated.</p>
      <button disabled={busy} onClick={()=>refresh()}>Try again</button>
    </main> : user.role === "auditor" || evidence && user.role === "engineer" ?
      <Evidence user={user} incidents={items} workspace={{busy, refresh:()=>refresh()}}/> :
    <main className={"workspace wrap" + (shown ? " viewing" : "")} aria-busy={busy}>
      <div className="rail">
        <h1>Cases {r && <span className="count">{count}</span>}</h1>
        <div className="filters">
          <label><Warehouse size={16} aria-hidden/>
            <select aria-label="Filter by site" value={site} onChange={e=> setSite(e.target.value)}>
              <option value="">All sites</option><option>{user.site}</option>
            </select>
          </label>
          <label><UserRound size={16} aria-hidden/>
            <select aria-label="Filter by owner" value={owner} onChange={e=> setOwner(e.target.value)}>
              <option value="">All owners</option>
              <option value={user.name}>Assigned to me</option>
              {[...ownerOptions].map(name=><option key={name}>{name}</option>)}
            </select>
          </label>
        </div>
        {r && prediction && <Entry r={{...r,owner:lead}} selected={!!showingPickup} choose={()=>toggle(r.number)}/>}
        {reports.map(c=><button key={c.id} id={"order-"+c.number} className="entry" aria-expanded={selected === c.number} onClick={()=>toggle(c.number)}>
          <span className="row"><span className="order"><Package size={19} aria-hidden/>{order(c.number)}</span><span className="badge">{c.state}</span></span>
          <span className="entry-name">Delivery issue<ArrowRight size={18} aria-hidden/></span>
          <span className="entry-meta"><span><Timer size={16} aria-hidden/>Due {et(c.due)}</span><span><UserRound size={16} aria-hidden/>{displayName(c.owner)}</span></span>
        </button>)}
        {r && !count && <div className="empty"><p>No matching cases.</p>
          <button className="plain" onClick={()=> {setOwner("");setSite("")}}>Clear filters</button></div>}
        {!r && busy && <p role="status">Loading cases…</p>}
        {mayReport && <button id="order-report" className="report" onClick={()=>toggle("report")}><Plus size={18} aria-hidden/>Report a delivery issue</button>}
        {user.role === "lead" && <Controls user={user} clock={refresh} busy={busy}/>}
      </div>
      {reporting ? <ReportForm user={user} close={()=>toggle("")} done={next=>{ update(next); toggle(next.number) }}
        refreshing={busy} refreshError={error} retry={()=>refresh()}/>
      : error ? <div role="alert" className="panel empty">
        <p>{error}</p><button onClick={()=> refresh()}>Try again</button>
      </div>
      : chosen ? <Delivery key={chosen.id} c={chosen} user={user} update={update} close={()=>toggle("")}/>
      : r && showingPickup ? <Pickup r={{...r,owner:lead}} user={user} close={()=>toggle("")}
        restore={user.role === "lead" && !busy ? ()=>refresh("restore") : undefined}>
          {pickup && <Workflow c={pickup} user={user} update={update}/>}
        </Pickup>
      : <div className="panel empty desktop"><Tray size={28} aria-hidden/><p>{busy ? "Checking sources…" : "Select a case to view its evidence."}</p></div>}
    </main>}
  </>
}
