import { useEffect, useState, type FormEvent } from "react"
import { BookOpenCheck, ChevronRight, ExternalLink, Lightbulb, RefreshCw, ShieldCheck } from "lucide-react"
import { knowledge, previewText, type Case, type Decision, type Fix, type Item, type Session } from "./api"
import { et, order } from "./format"
import "./knowledge.css"

const labels:Record<keyof Fix,string> = {
  fix:"What worked?", applies:"When does it apply?", excludes:"When should it be avoided?", verified:"How did you verify the result?",
}
const keys = Object.keys(labels) as (keyof Fix)[]
const blank:Fix = {fix:"",applies:"",excludes:"",verified:""}
const failure = (err:unknown)=>err instanceof Error ? err.message : "Please retry."
type Commit = (task:()=>Promise<Item>)=>Promise<boolean>

function useSubmissions(incidents:Case[] | null = null, loadingCases=false) {
  const [items, setItems] = useState<Item[]>([])
  const [working, setWorking] = useState(false)
  const [loadedFor, setLoadedFor] = useState<Case[] | null>()
  const [error, setError] = useState("")
  const busy = working || loadingCases || loadedFor !== incidents
  async function refresh() {
    setWorking(true)
    setError("")
    try { setItems(await knowledge.items()) }
    catch(err) { setItems([]); setError(failure(err)) }
    finally { setLoadedFor(incidents); setWorking(false) }
  }
  // Each workspace refresh replaces the case list. Finish any in-flight
  // review before reading submissions for the new list.
  useEffect(()=> {
    if (!working && !loadingCases && loadedFor !== incidents) void refresh()
  }, [working, loadingCases, loadedFor, incidents])
  const commit: Commit = async task => {
    if (busy) return false
    setWorking(true)
    setError("")
    try {
      const next = await task()
      setItems(old=> [next,...old.filter(x=> x.id !== next.id)])
      return true
    } catch(err) { setError(failure(err)); return false }
    finally { setWorking(false) }
  }
  return {items, busy, error, commit, refresh}
}

function FixView({item, redact=false}: {item:Fix, redact?:boolean}) {
  return <dl className="reported">{keys.map(key=><div key={key}>
    <dt>{labels[key]}</dt><dd>{redact ? previewText(item[key]) : item[key]}</dd></div>)}</dl>
}

export function Citation({version,label}: {version:string,label:string}) {
  return <a className="citation" target="_blank" rel="noopener" href={"/api/citations/"+encodeURIComponent(version)}>
    {label} <ExternalLink size={14} aria-label="Opens in a new tab"/>
  </a>
}

function ItemStatus({item}: {item:Item}) {
  return <div className="subtitle">
    <span className="badge">{item.status}</span>
    {item.edition && <b>Version {item.edition}</b>}
    {item.reason && <p>{item.reason}</p>}
    {item.status === "published" && <p>Check each parcel’s tracking reference</p>}
  </div>
}

export function Share({user,c}: {user:Session,c:Case}) {
  const {items, busy, error, commit,refresh} = useSubmissions()
  const [fix,setFix] = useState<Fix>(blank)
  const [preview,setPreview] = useState(false)
  const [withdraw,setWithdraw] = useState<Item>()
  const supporting = items.filter(it=> it.case_id === c.id)
  const flagged = keys.some(k=>previewText(fix[k]) !== fix[k])
  async function submit(e:FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (!preview) return setPreview(true)
    if (flagged) return
    const ok = await commit(()=>knowledge.share(c.id,{...fix,consent:true},user))
    if (ok) {
      setPreview(false)
      setFix(blank)
    }
  }
  return <details className="expand share">
    <summary><Lightbulb size={18} aria-hidden/>Share what worked{supporting.length>0 && <span className="badge">{supporting[0].status}</span>}<ChevronRight size={18} aria-hidden/></summary>
    <div className="actions">
      <strong>I fixed it another way</strong>
      <button className="plain" disabled={busy} onClick={refresh}><RefreshCw size={14} aria-hidden/>Check status</button>
    </div>
    <p>Optional and private until reviewed. Only an independent engineer can publish a sanitized checklist. Leave out customer details and identifiers.</p>
    {supporting.map(item=><section className="submission" key={item.id}>
      <ItemStatus item={item}/>
      {["pending","published","details","suspended"].includes(item.status) && (
        withdraw?.id === item.id && withdraw.rev === item.rev ?
        <div className="actions">
          <p>Withdraw this contribution and stop reuse of its checklist?</p>
          <button disabled={busy} onClick={async ()=>{
            if (await commit(()=>knowledge.withdraw(item,user))) {
              setWithdraw(undefined)
              setPreview(false)
              setFix({fix:item.fix,applies:item.applies,excludes:item.excludes,verified:item.verified})
            }
          }}>Confirm withdrawal</button>
          <button onClick={()=>setWithdraw(undefined)}>Cancel</button>
        </div> : <button className="plain" onClick={()=>setWithdraw(item)}>Withdraw</button>)}
    </section>)}
    {error && <p role="alert">{error}</p>}
    {!supporting.some(it=>["pending","published"].includes(it.status)) &&
      <form className="fields edit" onSubmit={submit}>
        {preview ? <>
          <h3>Private preview</h3>
          <FixView item={fix} redact/>
          {flagged ? <p role="alert">Remove sensitive details before submitting.</p> :
            <label className="check"><input type="checkbox" required/>Share this fix with Engineering for review</label>}
          <div className="actions">
            {!flagged && <button className="primary" disabled={busy}>Submit for review</button>}
            <button type="button" onClick={()=>setPreview(false)}>Edit fix</button>
          </div>
        </> : <>
          <p><b>Issue</b> · {c.issue}</p>
          <p><b>Tried</b> · {[c.tried,...c.events.filter(e=>e.action==="attempt").map(e=>e.text)].join(" · ")}</p>
          {keys.map(k=><label key={k}>{labels[k]}
            <textarea rows={2} required minLength={3} maxLength={180} value={fix[k]} onChange={e=>setFix({...fix,[k]:e.target.value})}/>
          </label>)}
          <button className="primary" disabled={busy}>Preview fix</button>
        </>}
      </form>}
  </details>
}

const decisions:Record<Decision,string> = {
  publish:"Publish", details:"Request details", decline:"Decline", merge:"Merge", revoke:"Revoke", rollback:"Roll back",
}
function ReviewForm({item,user,c,busy,commit}: {
  item:Item,user:Session,c?:Case,busy:boolean,commit:Commit
}) {
  const options:Decision[] = item.status === "published" ? ["revoke","rollback"] :
    item.status === "suspended" ? ["revoke"] :
    item.status === "pending" ? ["publish","details","decline","merge"] : []
  const [decision,setDecision] = useState<Decision>(options[0])
  const [caseRev,setCaseRev] = useState(c?.rev)
  // A failed case read blocks approval without invalidating a draft.
  if (c && c.rev !== caseRev) {
    setCaseRev(c.rev)
    setDecision(options[0])
  }
  if (!options.length) return null
  const approval = ["publish","merge"].includes(decision)
  async function submit(e:FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (busy || (approval && !c)) return
    const data = new FormData(e.currentTarget)
    await commit(()=>knowledge.review(item,{
      decision,reason:String(data.get("reason")).trim(),evidence:String(data.get("evidence")).trim(),
      reproduced:data.has("reproduced"),counterexample:data.has("counterexample"),compatible:data.has("compatible"),
    },user))
  }
  return <form key={caseRev} className="fields" onSubmit={submit}>
    <label>Review decision<select value={decision} onChange={e=>setDecision(e.target.value as Decision)}>
      {options.map(d=><option key={d} value={d}>{decisions[d]}</option>)}
    </select></label>
    {decision === "rollback" && <p>This retires the current version. A new approval is required before reuse.</p>}
    {approval && <>
      <div className="answer">
        <h3>Check each parcel’s tracking reference</h3>
        <p>{user.site} · Arrow · Split shipments with one pickup scan</p>
        <p>Engineering · Review in 30 days</p>
        <p>Open the packing manifest and compare each parcel’s tracking reference with its own carrier record. Check for an acceptance scan on the second reference.</p>
        <p>Exclude single parcels and other carriers. If the scan is absent, stale or unclear, stop and hand off to the warehouse lead.</p>
      </div>
      <label className="check"><input name="reproduced" type="checkbox" required/>I verified the manifest and acceptance scan.</label>
      <label className="check"><input name="counterexample" type="checkbox" required/>I tested a single-parcel counterexample.</label>
      <label className="check"><input name="compatible" type="checkbox" required/>I confirmed compatibility with the current policy.</label>
    </>}
    <label>Supporting evidence<textarea rows={2} name="evidence" maxLength={300} minLength={3} required={approval}/></label>
    <label>Reason for decision<textarea rows={2} name="reason" maxLength={180} minLength={3} required/></label>
    {!c && approval ? <p role="alert">Refresh to load the supporting case before approval.</p> :
      <div className="actions"><button className="primary" disabled={busy}>{decisions[decision]}</button></div>}
  </form>
}

export function ReviewQueue({user, incidents, workspace}: {
  user:Session, incidents:Case[], workspace:{busy:boolean, refresh:()=>void}
}) {
  const {items,busy,error,commit} = useSubmissions(incidents, workspace.busy)
  return <section className="review-queue">
    <div className="row">
      <h2>Engineering review</h2>
      <button onClick={workspace.refresh} disabled={busy}><RefreshCw size={16} aria-hidden/>Refresh queue</button>
    </div>
    <p>Employee submissions · {user.site} · {et(user.now)}</p>
    {busy && <p role="status">Checking the review queue…</p>}
    {error && <p role="alert">{error}</p>}
    {!busy && !items.length && !error && <div className="panel empty"><ShieldCheck size={24} aria-hidden/>No submissions to review.</div>}
    {items.map(item=>{
      const c = incidents.find(x=>x.id === item.case_id)
      return <article key={item.id} className="panel review">
        <div className="review-body">
          <h2>{c ? order(c.number) : "Submission"} · Revision {item.rev}</h2>
          <ItemStatus item={item}/>
          <FixView item={item}/>
          <h3>Advisory assessment</h3>
          <ul>{item.assessment.map((line,i)=><li key={i}>{line}</li>)}</ul>
          {c && <details className="expand">
            <summary><BookOpenCheck size={18} aria-hidden/>Supporting case<ChevronRight size={18} aria-hidden/></summary>
            <p>{c.issue} · {c.carrier} · {c.parcels} {c.parcels===1?"parcel":"parcels"} · {c.scans} {c.scans===1?"scan":"scans"}</p>
            <p>{c.manifest}</p>
            <ol className="sources">{c.events.map((event,i)=><li key={i}>
              <b>{et(event.at)} · {event.action}</b><p>{event.text}</p>
            </li>)}</ol>
          </details>}
        </div>
        <ReviewForm key={item.rev} item={item} user={user} c={c} busy={busy} commit={commit}/>
      </article>
    })}
    {items.some(x=>x.edition) && <section className="panel history">
      <h2>Version history</h2>
      {items.filter(x=>x.edition).map(x=><ItemStatus key={x.id} item={x}/>)}
    </section>}
  </section>
}
