import {test} from "node:test"
import assert from "node:assert/strict"
import {reports} from "../src/api.ts"
import {points} from "../src/format.ts"

test("paired differences show signed percentage points including negative bounds", () => {
  assert.equal(points(-.03333),"−3.3 pp")
  assert.equal(points(0),"0.0 pp")
  assert.equal(points(.15),"+15.0 pp")
})

test("an absent evaluation stays absent and a denied scorecard remains inaccessible", async t => {
  const net = t.mock.method(globalThis,"fetch",async()=>Response.json(null))
  assert.equal(await reports.evaluation(), null)
  assert.equal(net.mock.calls[0].arguments[0],"/api/evaluation")
  net.mock.mockImplementationOnce(async()=>new Response("",{status:403}))
  await assert.rejects(reports.evaluation(), e=>e.status===403)
})
