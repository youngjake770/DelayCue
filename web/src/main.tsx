import { useEffect, useState, type ReactNode } from "react"
import { createRoot } from "react-dom/client"
import { ArrowRight, Building2, ChevronDown, FlaskConical, LogOut, RefreshCw, WifiOff } from "lucide-react"
import { auth, checkHealth, type Session } from "./api"
import "./theme.css"
import { date, et } from "./format"

const roles = {lead:"Warehouse lead", employee:"Employee", engineer:"Engineer", auditor:"Auditor"}
const staff = {
  lead:"Maya Chen · Warehouse lead", amy:"Amy Kim · Employee", ben:"Ben Reed · Employee",
  eng:"Ian Cole · Engineer", audit:"Jo Blake · Auditor",
}
const companies = {a:"Harbor Goods", b:"Pine Supply"}
const visited = "delaycue:visited"

function Brand() {
  return <picture className="brand">
    <source media="(max-width: 600px)" srcSet="/brand/delaycue-icon.png"/>
    <img src="/brand/delaycue-logo.png" width="156" height="52" alt="DelayCue" />
  </picture>
}

function Simulation() {
  return <span className="simulation"><FlaskConical size={16} aria-hidden/>Simulated data</span>
}

function Switcher({value, choices, label, change, children}: {
  value: string, choices: Record<string,string>, label:string, change: (v:string)=>void, children:ReactNode
}) {
  return <label className="switcher">
    {children}<ChevronDown size={16} aria-hidden/>
    <select value={value} aria-label={label} onChange={e => change(e.target.value)}>
      {Object.entries(choices).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
    </select>
  </label>
}

function Masthead({user, login, logout}: {user:Session | null, login:(id:string)=>void, logout:()=>void}) {
  const [company, person] = user?.identity.split("-") || []
  return <header className="mast">
    <div className="wrap row">
      <Brand/>
      {user && <Switcher value={company} choices={companies} label="Workspace" change={id => login(id + "-" + person)}>
        <Building2 size={18} aria-hidden/>{user.company}
      </Switcher>}
      <Simulation/>
      {user && <>
        <Switcher value={person} choices={staff} label="Signed-in identity" change={id => login(company + "-" + id)}>
          <span className="avatar" aria-hidden>{user.name.split(" ").map(x => x[0]).join("")}</span>
          <span>{user.name}<small>{roles[user.role]}</small></span>
        </Switcher>
        <button className="icon" aria-label="Sign out" title="Sign out" onClick={logout}><LogOut size={18}/></button>
      </>}
    </div>
  </header>
}

function SignIn({login}: {login:(id:string)=>void}) {
  return <form className="signin" onSubmit={e => {
    e.preventDefault()
    const fields = new FormData(e.currentTarget)
    login(fields.get("company") + "-" + fields.get("person"))
  }}>
    <label>Workspace<select name="company">{Object.entries(companies).map(([id,n]) => <option key={id} value={id}>{n}</option>)}</select></label>
    <label>Demo identity<select name="person">{Object.entries(staff).map(([id,n]) => <option key={id} value={id}>{n}</option>)}</select></label>
    <button className="primary">Sign in<ArrowRight size={18} aria-hidden/></button>
  </form>
}

function Welcome({children}: {children:ReactNode}) {
  return <main className="wrap">
    <section className="panel welcome">
      <p className="eyebrow">AI-Powered Business Risk Intelligence</p>
      <h1>See what could go wrong.<br/>Understand why. Act early.</h1>
      {children}
    </section>
  </main>
}

function App() {
  const [status, setStatus] = useState<"loading"|"offline"|"ready"|"signed-out">("loading")
  const [user, setUser] = useState<Session | null>(null)
  function signedOut() {
    setUser(null)
    setStatus("signed-out")
  }
  async function connect(identity?: string) {
    setUser(null)
    setStatus("loading")
    try {
      await checkHealth()
      let session: Session
      if (identity === "logout") {
        if (user) await auth.logout(user)
        return signedOut()
      } else if (identity) {
        session = await auth.login(identity)
      } else {
        const existing = await auth.current()
        if (!existing && localStorage.getItem(visited)) return signedOut()
        session = existing ?? await auth.login("a-lead")
      }
      localStorage.setItem(visited, "yes")
      setUser(session)
      setStatus("ready")
    } catch { setStatus("offline") }
  }
  useEffect(() => {
    void connect()
    window.addEventListener("signed-out", signedOut)
    return () => window.removeEventListener("signed-out", signedOut)
  }, [])
  return <>
    <Masthead user={user} login={connect} logout={() => connect("logout")}/>
    {user ? <main className="wrap">
      <div className="status">
        <span className={user.age > 10 ? "stale" : "fresh"}>
          Warehouse sync {user.age ? user.age + " min ago" : "just now"}
        </span>
        <span>{date(user.now)} · {et(user.now)}</span>
      </div>
      <section className="panel welcome">
        <p className="eyebrow">{user.company} · {user.site}</p>
        <h1>{user.name}</h1>
        <p role="status">{roles[user.role]} · No cases to display.</p>
      </section>
    </main> : <Welcome>
      {status === "signed-out" && <SignIn login={connect}/>}
      {status === "loading" && <p role="status">Opening the local workspace…</p>}
      {status === "offline" && <>
        <p role="alert" className="connection"><WifiOff aria-hidden/>Workspace unavailable. Check your local services.</p>
        <button className="primary" onClick={() => connect()}><RefreshCw size={18} aria-hidden/>Try again</button>
      </>}
    </Welcome>}
  </>
}
createRoot(document.getElementById("root")!).render(<App/>)
