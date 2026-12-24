import type * as Wire from "./contracts"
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

export type Session = Wire.User
export class ApiError extends Error {
  status: number
  constructor(status: number, detail?: string) {
    super(status === 401 ? "Your session ended. Sign in again." :
      status === 403 ? "Your role does not have access." :
      status === 404 ? "This record is no longer available. Refresh the workspace." :
      status === 429 ? "Too many requests. Try again shortly." :
      status === 409 ? "This record changed. Refresh and try again." :
      status === 422 ? detail || "Check the required fields." : "Workspace unavailable. Check your local services.")
    this.status = status
  }
}

export async function request<T>(path: string, data?: object, session?: Session): Promise<T> {
  const response = await fetch("/api/" + path, {
    ...local, signal: AbortSignal.timeout(30000),
    ...(data && {method:"POST", body:JSON.stringify(data),
      headers:{"Content-Type":"application/json", ...(session && {"X-CSRF":session.csrf})}}),
  }).catch(() => { throw new ApiError(0) })
  if (!response.ok) {
    if (response.status === 401 && path !== "me") window.dispatchEvent(new Event("signed-out"))
    const body = response.status === 422 && await response.json()
    throw new ApiError(response.status, typeof body.detail === "string" ? body.detail : undefined)
  }
  return response.json()
}

export const auth = {
  current: () => request<Session|null>("session"),
  me: () => request<Session>("me"),
  login: (identity: string) => request<Session>("login", {identity}),
  logout: (session: Session) => request<{ok:true}>("logout", {}, session),
}

export type Risk = Wire.Risk
export type ClockAction = "stale"|"restore"|"advance"|"reset"
export const risk = {
  get: () => request<Risk>("risk"),
  clock: (action:ClockAction, user:Session) => request<Session>("clock", {action}, user),
}
