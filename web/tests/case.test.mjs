import {test} from "node:test"
import assert from "node:assert/strict"
import {cases} from "../src/api.ts"

test("reported cases use explicit writes with separate chat and incident actions", async t => {
  const user = {csrf: "local"}
  const incident = {id:"s1",rev:2}
  const report = {number:"5301", issue:"Scan gap", expected:"2 scans", tried:"Checked shipment"}
  const net = t.mock.method(globalThis, 'fetch', async () => Response.json({}))
  await cases.report(report,user)
  await cases.help(incident,"reset","",user)
  await cases.action(incident,"attempt","Checked manifest",user)
  assert.deepEqual(net.mock.calls.map(c=>c.arguments[0]), ["/api/report","/api/cases/s1/help","/api/cases/s1/action"])
  for (const c of net.mock.calls) assert.equal(c.arguments[1].headers["X-CSRF"],"local")
  assert.deepEqual(net.mock.calls.map(c=>JSON.parse(c.arguments[1].body)),[
    report,{question:"",action:"reset"},{rev:2,action:"attempt",text:"Checked manifest"},
  ])
})
