import {test} from "node:test"
import assert from "node:assert/strict"
import {knowledge, previewText} from "../src/api.ts"

test("redacted preview hides contact details and tracking references", () => {
  const preview = previewText("Email demo@example.org about tracking #123456 at 42 Main Street")
  for (const sensitive of ["demo@", "123456", "42 Main"]) assert.ok(!preview.includes(sensitive))
})

test("submission consent, review, feedback and withdrawal use independent authenticated routes", async t => {
  const net = t.mock.method(globalThis, 'fetch', async () => Response.json({}))
  const employee={csrf:"case"}
  const reviewer={csrf:"review"}
  const item={id:"sub",rev:3}
  await knowledge.share("inc",{fix:"Check manifest",applies:"Split shipment",excludes:"Single parcel",verified:"Acceptance scan",consent:true}, employee)
  await knowledge.review(item,{decision:"details",reason:"Missing evidence"},reviewer)
  await knowledge.feedback("inc","approved","unsafe",employee)
  await knowledge.withdraw(item,employee)
  assert.deepEqual(net.mock.calls.map(c=>c.arguments[0]), ["/api/cases/inc/share","/api/submissions/sub/review","/api/cases/inc/feedback","/api/submissions/sub/withdraw"])
  assert.deepEqual(net.mock.calls.map(c=>c.arguments[1].headers["X-CSRF"]),["case","review","case","case"])
  const bodies=net.mock.calls.map(c=>JSON.parse(c.arguments[1].body))
  assert.equal(bodies[0].consent,true)
  assert.equal(bodies[1].rev,3)
  assert.equal(bodies[2].version,"approved")
  assert.deepEqual(bodies[3],{rev:3})
})
