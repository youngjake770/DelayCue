import { useEffect, useState, type ReactNode } from "react"
import { createRoot } from "react-dom/client"
import { FlaskConical, RefreshCw, WifiOff } from "lucide-react"
import { checkHealth } from "./api"
import "./theme.css"

function Brand() {
  return <picture className="brand">
    <source media="(max-width: 600px)" srcSet="/brand/delaycue-icon.png"/>
    <img src="/brand/delaycue-logo.png" width="156" height="52" alt="DelayCue" />
  </picture>
}

function Simulation() {
  return <span className="simulation"><FlaskConical size={16} aria-hidden/>Simulated data</span>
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
  const [status, setStatus] = useState<"loading"|"offline"|"ready">("loading")
  async function connect() {
    setStatus("loading")
    try {
      await checkHealth()
      setStatus("ready")
    } catch { setStatus("offline") }
  }
  useEffect(() => { void connect() }, [])
  return <>
    <header className="mast">
      <div className="wrap row"><Brand/><Simulation/></div>
    </header>
    <Welcome>
      {status === "ready" && <p role="status">The local workspace is connected. No cases to display.</p>}
      {status === "loading" && <p role="status">Opening the local workspace…</p>}
      {status === "offline" && <>
        <p role="alert" className="connection"><WifiOff aria-hidden/>Workspace unavailable. Check your local services.</p>
        <button className="primary" onClick={() => connect()}><RefreshCw size={18} aria-hidden/>Try again</button>
      </>}
    </Welcome>
  </>
}
createRoot(document.getElementById("root")!).render(<App/>)
