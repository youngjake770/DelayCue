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

export interface Report {number:string, issue:string, expected:string, tried:string}
export type Case = Wire.Delivery
export type Action = "acknowledge" | "snooze" | "dismiss" | "resolve" | "reopen" | "attempt" |
  "handoff" | "assign" | "dispute" | "escalate"
export type ChatAction = "ask" | "checked" | "failed" | "reset" | "forget"
export type Answer = Wire.Answer
export const cases = {
  list: () => request<Case[]>("cases"),
  report: (report:Report, user:Session) => request<Case>("report", report, user),
  action: (c:Case, action:Action, text:string, user:Session) =>
    request<Case>("cases/"+c.id+"/action", {rev:c.rev,action,text}, user),
  help: (c:Case, action:ChatAction, question:string, user:Session) =>
    request<Answer>("cases/"+c.id+"/help", {question, action}, user),
}

export type Rating = "helpful" | "ineffective" | "unsafe" | "worked"
export type Decision = "publish" | "details" | "decline" | "merge" | "revoke" | "rollback"
export interface Fix { fix:string, applies:string, excludes:string, verified:string }
export type Item = Wire.Item
export interface Review {
  decision:Decision, reason:string, evidence:string, reproduced:boolean, counterexample:boolean, compatible:boolean
}
export function previewText(text:string) {
  return text.replace(/\b\d+\s+[\w .'-]+\b(?:street|st|avenue|ave|road|rd|drive|dr|way|lane|ln)\b/gi, "[address removed]")
    .replace(/\S+@\S+|https?:\S+|\b\w*\d{4,}\w*\b|\b(?:password|secret|token)\s*[:=]?\s*\S+/gi,"[removed]")
}
export const knowledge = {
  items: () => request<Item[]>("submissions"),
  share: (id:string, data:Fix & {consent:true}, user:Session) =>
    request<Item>("cases/"+id+"/share", data,user),
  review: (item:Item, data:Review, user:Session) =>
    request<Item>("submissions/"+item.id+"/review",{rev:item.rev,...data},user),
  withdraw: (item:Item,user:Session) =>
    request<Item>("submissions/"+item.id+"/withdraw",{rev:item.rev},user),
  feedback: (id:string,version:string,rating:Rating,user:Session) =>
    request<{ok:true}>("cases/"+id+"/feedback",{version,rating},user),
}

export interface Cohort {
  version:string, edition:number, attempts:number, displayed:number, helpful:number, known:number,
  resolved:number, failed:number, unknown:number, escalated:number, reopened:number,
  timed_resolutions:number, median_minutes:number|null
}
export interface Performance {
  cohorts:Cohort[], suppressed:boolean, eligible:number|null, matched:number|null, escalations:number|null
}
export interface Outcome {
  case_id:string, number:string, version:string, edition:number, rev:number, result:"resolved"|"failed"|"unknown"
}
export interface Audit { action:string, reason:string, at:string, rev:number|null }
export interface Evaluation {
  n:number
  methods:Record<string,{n:number,correct:number,accuracy:number,p50_ms:number,p95_ms:number,generated:number}>
  paired:Record<string,{delta:number,low:number,high:number}>
  decision:string, mistake:string, wall_seconds:number, peak_mib:number
}
export const reports = {
  evaluation: () => request<Evaluation|null>("evaluation"),
  performance: () => request<Performance>("performance"),
  outcomes: () => request<Outcome[]>("outcomes"),
  audit: () => request<Audit[]>("audit"),
  verify: ({case_id,version,rev}:Outcome, result:Outcome["result"], evidence:string, user:Session, case_rev:number) =>
    request<{ok:true}>("outcomes",{case_id,version,rev,result,evidence,case_rev},user),
}

export const readiness = () => request<import("./contracts").Readiness>("operations")
