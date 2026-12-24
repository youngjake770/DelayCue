import { test } from 'node:test'
import assert from 'node:assert/strict'
import { checkHealth } from '../src/api.ts'

test('the shell opens only for healthy synthetic workspaces on this origin', async t => {
  const mocked = t.mock.method(globalThis, 'fetch', async () => Response.json({status: 'ok', mode: 'synthetic'}))
  await checkHealth()
  const [url, config] = mocked.mock.calls[0].arguments
  assert.equal(url, '/api/health')
  assert.equal(config.mode, 'same-origin')
  assert.equal(config.redirect, 'error')
  assert.equal(config.cache, 'no-store')
  for (const res of [Response.json({status: 'ok', mode: 'live'}), new Response('', {status: 503}), new Response('oops')]) {
    mocked.mock.mockImplementationOnce(async () => res)
    await assert.rejects(checkHealth())
  }
})
