import { test } from 'node:test'
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { tmpdir } from 'node:os'
import { CHAMPIONS, ROUTES, bestFor } from '../src/router.mjs'

const bin = new URL('../bin/studio-gen', import.meta.url).pathname
// A throwaway HOME and cwd prove the command needs no key and no account.
const run = (...args) => execFileSync(bin, ['models', ...args], {
  cwd: tmpdir(), env: { ...process.env, HOME: tmpdir() }, encoding: 'utf8',
})

test('every champion axis names a wired route', () => {
  for (const [axis, r] of Object.entries(CHAMPIONS.axes)) assert.ok(ROUTES[r], `${axis} → ${r}`)
  assert.match(CHAMPIONS.date, /^\d{4}-\d{2}/)
  assert.ok(CHAMPIONS.source)
})

test('models --json lists every route with its axes', () => {
  const m = JSON.parse(run('--json'))
  assert.equal(m.date, CHAMPIONS.date)
  assert.deepEqual(m.routes.map((r) => r.name), Object.keys(ROUTES))
  for (const r of m.routes) {
    assert.deepEqual(r.bestFor, bestFor(r.name))
    if (r.kind === 'video') {
      assert.equal(r.frames, true)
      assert.deepEqual(r.seconds, ROUTES[r.name].seconds)
      assert.deepEqual(r.ratios, ROUTES[r.name].ratios)
    } else {
      assert.equal(r.frames, undefined)
      assert.equal(r.seconds, undefined)
    }
  }
  const covered = m.routes.flatMap((r) => r.bestFor).sort()
  assert.deepEqual(covered, Object.keys(CHAMPIONS.axes).sort())
})

test('models prints a table with the date', () => {
  const out = run()
  assert.match(out, new RegExp(`champions as of ${CHAMPIONS.date}`))
  for (const name of Object.keys(ROUTES)) assert.match(out, new RegExp(`^${name}\\b`, 'm'))
})
