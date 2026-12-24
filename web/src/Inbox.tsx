import { useEffect, useRef, useState } from "react"
import { ArrowRight, CheckCircle2, Clock3, CloudOff, Inbox as Tray, Package, RefreshCw, RotateCcw, Timer, UserRound, Warehouse } from "lucide-react"
import { risk, type Risk, type Session, type ClockAction } from "./api"
import { et, date, order } from "./format"
import { Badge, Pickup } from "./Pickup"
import "./inbox.css"

type Clock = (action?:ClockAction)=>void

function Status({user, clock, busy}: {user: Session, clock:Clock, busy:boolean}) {
  return <div className="toolbar">
    <div className="wrap">
      <span className="section-title"><Tray size={19} aria-hidden/>Risk inbox</span>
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
  const [r, setRisk] = useState<Risk>()
  const [selected,setSelected] = useState<string>("4821")
  const [last,setLast] = useState("4821")
  const [site, setSite] = useState("")
  const [owner, setOwner] = useState("")
  const [error, setError] = useState("")
  const [busy, setBusy] = useState(true)
  const alive = useRef(true)
  async function refresh(action?:ClockAction) {
    setBusy(true)
    setError("")
    try {
      if (action) {
        const next = await risk.clock(action,user)
        if (!alive.current) return
        setUser(next)
      }
      if (user.role !== "auditor") {
        const next = await risk.get()
        if (!alive.current) return
        setRisk(next)
      }
    } catch (err) {
      setRisk(undefined)
      setError(err instanceof Error ? err.message : "Could not load the inbox.")
    } finally { setBusy(false) }
  }
  useEffect(() => {
    void refresh()
    return () => { alive.current = false }
  }, [])
  const match = (name:string) => (!site || site === user.site) && (!owner || owner === name)
  const lead = r?.owner || ""
  const prediction = r && match(lead)
  const count = prediction ? 1 : 0
  const shown = prediction && selected === r?.number
  function toggle(next:string) {
    if (next) setLast(next)
    setSelected(next)
    requestAnimationFrame(() => {
      const target = document.getElementById(next ? "decision" : "order-" + last)
      target?.focus({preventScroll:true})
      if (next || window.matchMedia("(max-width: 900px)").matches) window.scrollTo(0,0)
    })
  }
  return <>
    <Status user={user} clock={refresh} busy={busy}/>
    {user.role === "auditor" ? <main className="wrap"><div className="welcome panel">
      <h1>Case access restricted</h1>
      <p>Auditors cannot browse delivery cases.</p>
    </div></main> :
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
              {[lead].filter(name=>name && name !== user.name).map(name=><option key={name}>{name}</option>)}
              <option>Unassigned</option>
            </select>
          </label>
        </div>
        {r && prediction && <Entry r={{...r,owner:lead}} selected={!!shown} choose={()=>toggle(r.number)}/>}
        {r && !count && <div className="empty"><p>No matching cases.</p>
          <button className="plain" onClick={()=> {setOwner("");setSite("")}}>Clear filters</button></div>}
        {!r && busy && <p role="status">Loading cases…</p>}
        {user.role === "lead" && <Controls user={user} clock={refresh} busy={busy}/>}
      </div>
      {error ? <div role="alert" className="panel empty">
        <p>{error}</p><button onClick={()=> refresh()}>Try again</button>
      </div> : r && shown ? <Pickup r={{...r,owner:lead}} user={user} close={()=>toggle("")}
        restore={user.role === "lead" && !busy ? ()=>refresh("restore") : undefined}/>
      : <div className="panel empty desktop"><Tray size={28} aria-hidden/><p>{busy ? "Checking sources…" : "Select a case to view its evidence."}</p></div>}
    </main>}
  </>
}
