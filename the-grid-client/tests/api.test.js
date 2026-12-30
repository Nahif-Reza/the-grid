import assert from 'node:assert/strict'
import { beforeEach, test } from 'node:test'
import { runnerImport } from 'vite'

// Vite loads it, because Node doesn't have import.meta.env.
const { module: client } = await runnerImport('./src/api.js')

const store = new Map()
let onRefresh // the server's answer to POST /auth/refresh

const answer = (status, body) => new Response(JSON.stringify(body), { status })

globalThis.localStorage = {
  getItem: (key) => store.get(key) ?? null,
  setItem: (key, value) => store.set(key, value),
  removeItem: (key) => store.delete(key),
}
globalThis.window = new EventTarget()
Object.defineProperty(globalThis, 'navigator', {
  value: { locks: { request: (_name, action) => action() } },
})
// Only the access token 'new' is accepted.
globalThis.fetch = async (url, { headers }) => {
  if (url.endsWith('/auth/refresh')) return onRefresh()
  if (url.endsWith('/auth/logout')) return new Response(null, { status: 204 })
  return headers.Authorization === 'Bearer new' ? answer(200, 'ok') : answer(401, { detail: 'Not signed in' })
}

beforeEach(() => {
  store.clear()
  client.saveTokens({ access_token: 'old', refresh_token: 'old' })
})

test('an expired access token is renewed', async () => {
  onRefresh = () => answer(200, { access_token: 'new', refresh_token: 'new' })
  assert.equal(await client.api('GET', '/me'), 'ok')
  assert.equal(store.get('refresh_token'), 'new')
})

test('a refused refresh keeps the tokens that another tab just saved', async () => {
  onRefresh = () => {
    setTimeout(() => client.saveTokens({ access_token: 'new', refresh_token: 'new' }), 50)
    return answer(401, { detail: 'Invalid or expired refresh token' })
  }
  assert.equal(await client.api('GET', '/me'), 'ok')
  assert.equal(store.get('refresh_token'), 'new')
})

test('a session that has ended signs the user out', async () => {
  onRefresh = () => answer(401, { detail: 'Invalid or expired refresh token' })
  await assert.rejects(client.api('GET', '/me'), { status: 401 })
  assert.equal(client.hasTokens(), false)
})

test('signing out during a refresh stays signed out', async () => {
  onRefresh = async () => {
    await client.signOut()
    return answer(200, { access_token: 'new', refresh_token: 'new' })
  }
  await assert.rejects(client.api('GET', '/me'), { status: 401 })
  assert.equal(client.hasTokens(), false)
})
