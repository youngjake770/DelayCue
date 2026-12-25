import {test} from "node:test"
import assert from "node:assert/strict"
import {headline, et, slackLabel, forecastMinutes} from "../src/format.ts"

test("ET cutoff, gap and sensitivity are duration calculations", () => {
  assert.equal(et("2026-08-03T19:35:00Z", 45), "4:20 PM ET")
  assert.equal(et("2026-01-05T20:35:00Z", 25), "4:00 PM ET")
  assert.equal(slackLabel(-20), "−20 min")
  assert.equal(slackLabel(0), "0 min")
  assert.equal(slackLabel(null), "Unknown")
  assert.equal(forecastMinutes({remaining: 25, prep: 45}), 45)
  assert.equal(forecastMinutes({remaining: 145, prep: 45}), 145)
})

test("a half-minute pickup deficit shows readiness after the cutoff", () => {
  const prep = 25.5
  assert.equal(slackLabel(25 - prep), "−0.5 min")
  assert.equal(et("2026-06-16T20:00:00Z"), "4:00 PM ET")
  assert.equal(et("2026-06-16T19:35:00Z", prep), "4:00:30 PM ET")
  assert.equal(et("2026-06-16T19:34:30Z"), "3:34:30 PM ET")
})

test("withhold estimates on a stale source and distinguish a confirmed breach", () => {
  assert.equal(headline({status:"at_risk", remaining:25}), "Pickup at risk in 25 minutes")
  assert.equal(headline({status:"at_risk", remaining:0}), "Pickup at risk now")
  assert.equal(headline({status:"unknown", remaining:25}), "Pickup status unknown")
  assert.equal(headline({status:"breached", remaining:-1}), "Missed pickup confirmed")
})
