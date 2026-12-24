import {test} from "node:test"
import assert from "node:assert/strict"
import {reports} from "../src/api.ts"
import {ratio} from "../src/format.ts"

test("ratio labels distinguish suppressed and empty cohorts from observed zeros", () => {
  assert.equal(ratio(9,10),"9 / 10")
  assert.equal(ratio(10,12),"10 / 12")
  assert.equal(ratio(0,12),"0 / 12")
  assert.equal(ratio(null,null),"Suppressed")
  assert.equal(ratio(0,0),"No observations")
})

test("outcome verification is bound to the specific case, version and revision", async t => {
  const net = t.mock.method(globalThis, 'fetch', async () => Response.json({ok:true}))
  const item={case_id:"demo",number:"5302",version:"v",edition:1,rev:2,result:"failed"}
  await reports.verify(item,"resolved","Acceptance recorded",{csrf:"demo"})
  const [url, req]=net.mock.calls[0].arguments
  assert.equal(url,"/api/outcomes")
  assert.deepEqual(JSON.parse(req.body),{case_id:"demo",version:"v",rev:2,result:"resolved",evidence:"Acceptance recorded"})
  assert.equal(req.headers["X-CSRF"],"demo")
  await reports.verify(item,"resolved","Checked latest closure",{csrf:"demo"},7)
  assert.deepEqual(JSON.parse(net.mock.calls[1].arguments[1].body),{
    case_id:"demo",version:"v",rev:2,case_rev:7,result:"resolved",evidence:"Checked latest closure"
  })
})
