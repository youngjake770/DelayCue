const local = {
  mode: "same-origin",
  credentials: "same-origin",
  redirect: "error",
  cache: "no-store",
} as const

export async function checkHealth(): Promise<void> {
  const response = await fetch("/api/health", { ...local, signal: AbortSignal.timeout(6000) })
  if (response.ok) {
    const health: unknown = await response.json()
    if (health && typeof health === "object" && "status" in health && "mode" in health &&
        health.status === "ok" && health.mode === "synthetic") return
  }
  throw new Error("Workspace unavailable")
}
