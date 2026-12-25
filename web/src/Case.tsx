import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react"
import { ArrowLeft, ArrowRight, CalendarClock, Check, ChevronRight, ClipboardList, History, LockKeyhole, MessageCircleQuestion, Package, Truck, UserRound, X } from "lucide-react"
import { request, knowledge, type Rating, cases, type Case, type Session, type Action, type Answer, type ChatAction } from "./api"
import { date, et, order } from "./format"
import "./case.css"
import { Share, Citation } from "./Knowledge"

const operators:Record<string,string> = {amy:"Amy Kim", ben:"Ben Reed", lead:"Maya Chen", eng:"Ian Cole"}
export const displayName = (id:string) => operators[id.split("-")[1]] ?? "Team queue"
const targets = {
  "5301": "Split shipment", "5302":"Split shipment", "5303":"Single parcel",
  "5304":"Alternate carrier", "5305":"Split shipment",
}

function message(err: unknown) {
  return err instanceof Error ? err.message : "Could not save this change."
}

export function closeOnEscape(close:()=>void) {
  return (e:KeyboardEvent) => {
    if (e.key === "Escape" && !e.defaultPrevented && !e.nativeEvent.isComposing) close()
  }
}

export function ReportForm({user, done, close, refreshing, refreshError, retry}: {
  user:Session, done:(c:Case)=>void, close:()=>void,
  refreshing:boolean, refreshError:string, retry:()=>void
}) {
  const [error,setError] = useState("")
  const [busy,setBusy] = useState(false)
  const blocked = busy || refreshing || !!refreshError
  async function submit(e:FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (blocked) return
    setBusy(true)
    setError("")
    const f = new FormData(e.currentTarget)
    const read = (key:string) => String(f.get(key)).trim()
    try {
      done(await cases.report({number:read("number"), issue:read("issue"), expected:read("expected"), tried:read("tried")},user))
    } catch (err) { setError(message(err)) }
    finally { setBusy(false) }
  }
  return <section className="panel case" onKeyDown={closeOnEscape(close)}>
    <div className="case-bar"><button className="plain" onClick={close}><ArrowLeft size={18} aria-hidden/>Risk inbox</button></div>
    <form className="case-content fields" onSubmit={submit}>
      <h2 id="decision" tabIndex={-1}>Report a delivery issue</h2>
      <p>Open or return to a case at {user.site}. Leave out customer information, addresses and tracking numbers.</p>
      <label>Shipment<select name="number">{Object.entries(targets).map(([id,description]) =>
        <option key={id} value={id}>{order(id)} · {description}</option>)}</select></label>
      <label>What went wrong?<textarea name="issue" required rows={2} minLength={3} maxLength={150}/></label>
      <label>What did you expect?<input name="expected" required minLength={2} maxLength={120}/></label>
      <label>What have you tried?<input name="tried" placeholder="Enter “Nothing yet” if this is your first check" required minLength={2} maxLength={120}/></label>
      {refreshing && <p role="status">Refreshing the inbox…</p>}
      {refreshError && <div>
        <p role="alert">{refreshError} You can keep editing. Refresh the inbox before opening the case.</p>
        <button type="button" onClick={retry}>Try again</button>
      </div>}
      {error && <p role="alert">{error}</p>}
      <div className="actions">
        <button className="primary" disabled={blocked}>Open case<ArrowRight size={16} aria-hidden/></button>
        <button type="button" onClick={close}>Cancel</button>
      </div>
    </form>
  </section>
}

interface Props { c:Case, user:Session, update:(c:Case)=>void }
const choices:Record<Action,string> = {
  acknowledge:"Acknowledge", attempt:"Save attempted step", handoff:"Hand off", assign:"Assign",
  escalate:"Escalate", resolve:"Resolve", dispute:"Dispute", dismiss:"Dismiss", snooze:"Snooze", reopen:"Reopen",
}
const instructions:Partial<Record<Action,string>> = {
  attempt:"Attempted check and result", resolve:"How did you resolve it?",
  dispute:"What needs correction?", dismiss:"Reason for dismissal", handoff:"Handoff summary",
}
const actionLimit = 500

function excerpt(text:string, limit:number) {
  if (text.length <= limit) return text
  // The textarea counts UTF-16 units. Never leave half of a surrogate pair.
  return text.slice(0,limit-1).replace(/[\uD800-\uDBFF]$/, "").trimEnd() + "…"
}

function summary(c:Case, suggested?:string) {
  const attempts = c.events.filter(e=>e.action === "attempt").map(e=>e.text)
  // The help summary can cut the latest check mid-sentence and change its meaning.
  if (!attempts.length && suggested && suggested.length <= actionLimit) return suggested
  const facts = c.parcels + " parcels, " + c.scans + " scans. Expected "
  const deadline = "Verify outstanding evidence with the warehouse lead by " + et(c.due)
  const full = [c.issue, facts + c.expected, "Tried " + c.tried, attempts.join(". "), deadline]
    .filter(Boolean).join("\n")
  if (full.length <= actionLimit) return full

  // Reserve the deadline first, then give the latest confirmed check the remaining space.
  const intro = [deadline, excerpt(c.issue,80), facts + excerpt(c.expected,50),
    "Tried " + excerpt(c.tried,45), "Full notes in the case timeline."].join("\n")
  const latest = attempts.at(-1)
  if (!latest) return intro
  const prefix = intro + "\nLatest check · "
  return prefix + excerpt(latest, actionLimit - prefix.length)
}

function Timeline({c}: {c: Case}) {
  return <details className="expand">
    <summary><History size={18} aria-hidden/>Case timeline<span className="count">{c.events.length}</span><ChevronRight size={18} aria-hidden/></summary>
    {!c.events.length && <p>No confirmed actions yet.</p>}
    <ol className="sources">{c.events.map((event, i) => <li key={i}>
      <b>{event.action.replaceAll("_", " ")}</b> <small>{date(event.at)} · {et(event.at)}</small>
      <p>{event.text}</p></li>)}</ol>
  </details>
}

export function Workflow({c,user,update}:Props) {
  const [draft,setDraft] = useState<{action:Action, rev:number}>()
  const choice = draft?.action
  const stale = draft !== undefined && draft.rev !== c.rev
  const [text,setText] = useState("")
  const [question,setQuestion] = useState(c.issue)
  const [answer,setAnswer] = useState<Answer>()
  const helpGeneration = useRef(0)
  const [error,setError] = useState("")
  const [status,setStatus] = useState("")
  const [busy,setBusy] = useState(false)
  const actionInput = useRef<HTMLTextAreaElement>(null)
  const ownerInput = useRef<HTMLSelectElement>(null)
  const closed = ["resolved","dismissed","closed"].includes(c.state)
  const viewer = user.role === "engineer" || (user.role === "employee" && user.identity !== c.owner)
  async function run(task:()=>Promise<void>) {
    if (busy) return
    setBusy(true)
    setStatus("")
    setError("")
    try { await task() }
    catch(err) { setError(message(err)) }
    finally { setBusy(false) }
  }
  function save(action:Action, value:string) {
    void run(async () => {
      const next = await cases.action(c,action,value,user)
      setDraft(undefined)
      setAnswer(undefined)
      setText("")
      setStatus(action === "resolve" ? "Employee-reported resolution saved." : "Case timeline updated.")
      update(next)
    })
  }
  function ask(action:ChatAction) {
    setAnswer(undefined)
    void run(async () => {
      const forget = action === "reset" || action === "forget"
      const generation = helpGeneration.current
      const response = await cases.help(c,action,action === "ask" ? question : "",user)
      if (forget) {
        setQuestion(c.issue)
        setDraft(undefined)
        setText("")
        setStatus("Private chat cleared. Confirmed case history remains.")
      } else if (generation === helpGeneration.current) setAnswer(response)
      else setStatus("The case or warehouse evidence changed. Review the latest timeline.")
    })
  }
  useEffect(() => {
    // A reply still in flight can otherwise seed a new handoff with an old summary.
    helpGeneration.current++
    setAnswer(undefined)
  }, [c.rev,user.age,user.now])
  useEffect(() => {
    if (!answer) return
    let current=true
    async function recheck() {
      try {
        const result=await request<{valid:boolean}>("recheck",{case_id:c.id,version:answer?.version},user)
        if (result.valid) return
      } catch { /* Hide a stale recommendation even during a network outage. */ }
      if (current) {
        setAnswer(undefined)
        setStatus("Guidance unavailable. Ask again or hand off to the warehouse lead.")
      }
    }
    const refresh=answer.version ? window.setInterval(recheck,3000) : undefined
    const expiry = window.setTimeout(()=>{
      setAnswer(undefined)
      setStatus("Ask again to recheck the current evidence and authorization.")
    },60_000)
    function hide() {
      if (document.hidden) setAnswer(undefined)
    }
    document.addEventListener("visibilitychange",hide)
    return () => {
      current=false
      window.clearInterval(refresh)
      window.clearTimeout(expiry)
      document.removeEventListener("visibilitychange",hide)
    }
  },[answer])
  function rate(rating:Rating) {
    const version = answer?.version
    if (!version) return
    void run(async () => {
      setAnswer(undefined)
      await knowledge.feedback(c.id,version,rating,user)
      setStatus(rating === "unsafe" ? "Checklist suspended for review. Hand off to the warehouse lead." :
        rating === "worked" ? "Your result is recorded. Resolve the case separately when ready." : "Feedback recorded for this version.")
    })
  }
  function select(action:Action) {
    const initial = action === "handoff" ? summary(c,answer?.summary) :
      action === "assign" ? user.identity[0]+"-lead" : ""
    setDraft({action,rev:c.rev})
    setText(initial)
    const input = action === "assign" ? ownerInput : actionInput
    requestAnimationFrame(() => input.current?.focus())
  }
  const actions:Action[] = closed ? ["reopen","dispute"] : ["acknowledge","snooze","escalate","dismiss","dispute"]
  if (!closed && user.role === "lead") actions.unshift("assign")
  return <section className="workflow">
    <div className="case-info">
      <span className="badge">{c.state.replaceAll("_"," ")}</span>
      <span><UserRound size={16} aria-hidden/>{displayName(c.owner)}</span>
      <span><CalendarClock size={16} aria-hidden/>Escalation {et(c.due)}</span>
    </div>
    {!viewer && !closed && <>
      <form className="fields" onSubmit={e=> {e.preventDefault(); ask("ask")}}>
        <label>Question for delivery support
          <input value={question} onChange={e=>setQuestion(e.target.value)} maxLength={180}/>
        </label>
        <div className="actions">
          <button className="primary" disabled={busy}><MessageCircleQuestion size={17} aria-hidden/>Ask for help</button>
          <button type="button" onClick={()=>select("handoff")} disabled={busy}>Hand off</button>
          <button type="button" onClick={()=>select("resolve")} disabled={busy}><Check size={16} aria-hidden/>Resolve</button>
        </div>
      </form>
      {answer && <section className="answer" aria-label="Support answer" aria-live="polite">
        <h3>{answer.mode}</h3><p>{answer.message}</p>
        {answer.step && <p><strong>{answer.step}</strong></p>}
        {answer.expected && <p>{answer.expected}</p>}
        {answer.stop && <p>{answer.stop}</p>}
        {answer.version && answer.citation && <Citation version={answer.version} label={answer.citation}/>}
        <details><summary>What informed this answer?</summary>
          <ul>{answer.facts.map((fact,index)=><li key={index}>{fact}</li>)}</ul>
        </details>
        <div className="actions">
          {answer.version && <button onClick={()=>rate("worked")} disabled={busy}>Worked</button>}
          {c.parcels>1 && <button onClick={()=> ask("checked")} disabled={busy}>I checked the manifest</button>}
          <button onClick={()=>ask("failed")} disabled={busy}>Still stuck</button>
          <button className="plain" onClick={()=>select("handoff")} disabled={busy}>Skip to human help</button>
        </div>
        {answer.version && <div className="chat-tools">
          <span>Rate this checklist</span>
          {(["helpful","ineffective","unsafe"] as const).map(rating=>
            <button className="plain" key={rating} disabled={busy} onClick={()=>rate(rating)}>{rating[0].toUpperCase()+rating.slice(1)}</button>)}
        </div>}
      </section>}
      <div className="chat-tools">
        <span><LockKeyhole size={14} aria-hidden/>Private chat</span>
        <button className="plain" disabled={busy} onClick={()=>ask("reset")}>Reset conversation</button>
        <button className="plain" disabled={busy} onClick={()=>ask("forget")}>Forget this chat</button>
      </div>
      <button className="plain" onClick={()=>select("attempt")} disabled={busy}><ClipboardList size={17} aria-hidden/>Save attempted step</button>
    </>}
    {!viewer && <details className="expand">
      <summary>Case actions<ChevronRight size={18} aria-hidden/></summary>
      <div className="actions">{actions.map(action => <button key={action} disabled={busy} onClick={()=>
        instructions[action] || action === "assign" ? select(action) : save(action,"")}>{choices[action]}</button>)}</div>
    </details>}
    {!viewer && choice && (!closed || choice === "dispute") && <form className="fields edit" onSubmit={e=> {
      e.preventDefault()
      if (!stale) save(choice,text.trim())
    }}>
      {choice === "assign" ? <label>Assign to<select ref={ownerInput} value={text} disabled={stale} onChange={e=>setText(e.target.value)}>
        {["lead","amy","ben"].map(id=><option key={id} value={user.identity[0]+"-"+id}>{operators[id]}</option>)}
      </select></label> :
      <label>{instructions[choice]}<textarea ref={actionInput} rows={choice === "handoff" ? 6 : 3}
        value={text} readOnly={stale} onChange={e=>setText(e.target.value)} maxLength={actionLimit} required/></label>}
      {stale ? <p role="alert">Case changed. Review the timeline, then choose “{choices[choice]}” again to replace this draft.</p> :
        <p>This will be saved to the case timeline. Omit personal and tracking information.</p>}
      <div className="actions">
        <button className="primary" disabled={busy || stale}>{choice === "handoff" ? "Send to internal queue" :
          choice === "attempt" ? "Save to case" : "Confirm " + choices[choice].toLowerCase()}</button>
        <button type="button" onClick={()=>setDraft(undefined)}>Cancel</button>
      </div>
    </form>}
    {error && <p role="alert">{error}</p>}
    <p role="status">{busy ? "Working…" : status}</p>
    <Timeline c={c}/>
    {!viewer && c.kind === "report" && <Share user={user} c={c}/>}
  </section>
}

export function Delivery({c,user,update,close}: Props & {close:()=>void}) {
  return <article className="panel case" aria-labelledby="decision" onKeyDown={closeOnEscape(close)}>
    <div className="case-bar">
      <button className="plain back" onClick={close}><ArrowLeft size={18} aria-hidden/>Risk inbox</button>
      <span className="order"><Truck size={20} aria-hidden/>{order(c.number)}</span>
      <span className="badge">Reported</span>
      <button aria-label="Close case" className="icon close" onClick={close}><X size={20}/></button>
    </div>
    <div className="case-content">
      <div className="context"><Package size={16} aria-hidden/>{user.site} · {c.carrier} · {et(user.now)}</div>
      <h2 id="decision" tabIndex={-1}>{c.issue}</h2>
      <p className="explanation">{c.parcels} {c.parcels === 1 ? "parcel" : "parcels"} · {c.scans} pickup {c.scans === 1 ? "scan" : "scans"} in the order summary</p>
      <details className="manifest"><summary>Check packing manifest</summary><p>{c.manifest}</p></details>
      <dl className="reported"><dt>Expected</dt><dd>{c.expected}</dd><dt>Already tried</dt><dd>{c.tried}</dd></dl>
      <Workflow c={c} user={user} update={update}/>
    </div>
  </article>
}
