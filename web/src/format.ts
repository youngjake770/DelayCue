import type { Risk } from "./api"

const zone = {timeZone:"America/New_York"}
export function et(iso: string, plusMinutes = 0) {
  const time = new Date(Date.parse(iso) + plusMinutes * 60000)
  return time.toLocaleTimeString("en-US", {
    ...zone, hour:"numeric", minute:"2-digit", second:time.getUTCSeconds() ? "2-digit" : undefined
  }) + " ET"
}

export function date(iso: string) {
  return new Date(iso).toLocaleDateString("en-US", {...zone, month:"short",day:"numeric",year:"numeric"})
}

export function slackLabel(n: number|null) {
  if (n === null) return "Unknown"
  return (n > 0 ? "+" : n < 0 ? "−" : "") + Math.abs(n) + " min"
}

export function forecastMinutes(r: Risk) {
  return Math.max(r.remaining, r.prep ?? 0, 1)
}

export function headline(r: Risk) {
  switch (r.status) {
    case "normal": return "Pickup on track"
    case "at_risk": return r.remaining
      ? "Pickup at risk in " + r.remaining + (r.remaining === 1 ? " minute" : " minutes")
      : "Pickup at risk now"
    case "unknown": return "Pickup status unknown"
    case "breached": return "Missed pickup confirmed"
    case "not_applicable": return "Pickup check no longer applies"
  }
}

export const order = (number: string) => "Order #" + String(number).replace(/^#/, "")

export function ratio(n:number|null,d:number|null) {
  if (n === null || d === null) return "Suppressed"
  return d ? n + " / " + d : "No observations"
}

export function points(delta:number) {
  const magnitude = (Math.abs(delta)*100).toFixed(1)
  return (magnitude === "0.0" ? "" : delta > 0 ? "+" : "−") + magnitude + " pp"
}
