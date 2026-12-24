const zone = {timeZone:"America/New_York"}
export function et(iso: string, plusMinutes = 0) {
  return new Date(Date.parse(iso) + plusMinutes*60000).toLocaleTimeString("en-US",
    {...zone, hour:"numeric", minute:"2-digit"}) + " ET"
}

export function date(iso: string) {
  return new Date(iso).toLocaleDateString("en-US", {...zone, month:"short",day:"numeric",year:"numeric"})
}
