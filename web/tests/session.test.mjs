import { test } from 'node:test'
import assert from 'node:assert/strict'
import { auth, ApiError } from '../src/api.ts'

const person = {identity: 'a-lead', name: 'Maya Chen', company: 'Harbor Goods', site: 'East', role: 'lead', csrf: 'synthetic', now: '2026-02-02T20:35:00Z', age: 0}

test('explicit login, session lookup, and CSRF-bound logout', async t => {
  const net = t.mock.method(globalThis, 'fetch', async () => Response.json(person))
  assert.deepEqual(await auth.login('a-lead'), person)
  const [url, req] = net.mock.calls[0].arguments
  assert.equal(url, '/api/login')
  assert.equal(req.method, 'POST')
  assert.deepEqual(JSON.parse(req.body), {identity:'a-lead'})
  assert.equal(req.mode, 'same-origin')
  await auth.me()
  assert.equal(net.mock.calls[1].arguments[0], '/api/me')
  net.mock.mockImplementationOnce(async () => Response.json({ok: true}))
  assert.deepEqual(await auth.logout(person), {ok:true})
  const [path, logout] = net.mock.calls[2].arguments
  assert.equal(path, '/api/logout')
  assert.equal(logout.headers['X-CSRF'], person.csrf)
})

test('denials never produce usable sessions', async t => {
  t.mock.method(globalThis, 'fetch', async () => Response.json({detail:'private'}, {status:401}))
  await assert.rejects(auth.me(), e => e instanceof ApiError && e.status === 401 && !e.message.includes('private'))
})
