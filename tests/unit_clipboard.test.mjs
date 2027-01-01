// Unit test for web/src/lib/clipboard.ts — run: node tests/unit_clipboard.test.mjs
// Verifies preference order: native Electron clipboard → navigator.clipboard → execCommand.
import assert from 'node:assert'
import { copyTextToClipboard } from '../web/src/lib/clipboard.ts'

const state = { nativeCalls: [], webCalls: [], execCalls: [] }
function reset() {
  state.nativeCalls = []; state.webCalls = []; state.execCalls = []
}
function setEnv({ native, web, exec, bodyAppend } = {}) {
  if (native === undefined) {
    Object.defineProperty(globalThis, 'window', { value: {}, configurable: true, writable: true })
  } else {
    Object.defineProperty(globalThis, 'window', { value: { musicCover: { api: { copy_text: native } } }, configurable: true, writable: true })
  }
  const nav = web === undefined ? {} : { clipboard: { writeText: web } }
  try { Object.defineProperty(globalThis, 'navigator', { value: nav, configurable: true, writable: true }) } catch (_e) { globalThis.navigator = nav }
  if (exec === undefined) {
    Object.defineProperty(globalThis, 'document', { value: undefined, configurable: true, writable: true })
  } else {
    const ta = { value: '', style: {}, setAttribute() {}, focus() {}, select() {}, remove() { state.removed = true } }
    Object.defineProperty(globalThis, 'document', {
      value: { createElement: () => ta, body: { appendChild() {} }, execCommand: (cmd) => { state.execCalls.push(cmd); return exec } },
      configurable: true, writable: true,
    })
  }
}

// 1) native Electron clipboard is preferred
reset()
setEnv({ native: async (t) => { state.nativeCalls.push(t); return true }, web: async (t) => { state.webCalls.push(t) }, exec: false })
assert.equal(await copyTextToClipboard('hello native'), true)
assert.deepEqual(state.nativeCalls, ['hello native'])
assert.deepEqual(state.webCalls, [])
console.log('PASS native clipboard preferred')

// 2) native failure falls back to navigator.clipboard
reset()
setEnv({ native: async () => { throw new Error('native down') }, web: async (t) => { state.webCalls.push(t) }, exec: false })
assert.equal(await copyTextToClipboard('hello web'), true)
assert.deepEqual(state.webCalls, ['hello web'])
console.log('PASS navigator clipboard fallback')

// 3) navigator failure falls back to execCommand
reset()
setEnv({ native: async () => false, web: async () => { throw new Error('denied') }, exec: true })
assert.equal(await copyTextToClipboard('hello legacy'), true)
assert.deepEqual(state.execCalls, ['copy'])
console.log('PASS execCommand fallback')

// 4) all fail → false; empty input → false
reset()
setEnv({ native: async () => false, web: async () => { throw new Error('denied') }, exec: false })
assert.equal(await copyTextToClipboard('nope'), false)
assert.equal(await copyTextToClipboard(''), false)
console.log('PASS all-fail / empty')

// 5) no bridge (plain browser/mock) still works via navigator
reset()
setEnv({ native: undefined, web: async (t) => { state.webCalls.push(t) }, exec: false })
assert.equal(await copyTextToClipboard('browser'), true)
assert.deepEqual(state.webCalls, ['browser'])
console.log('PASS browser/mock (no bridge)')

console.log('ALL PASS unit_clipboard')
