'use strict'
/**
 * Unit test for electron/path_guard.js — run: node tests/unit_path_guard.js
 *
 * Regression: when the workspace is a symlink (app-support `workspace` → dev checkout),
 * the Python backend returns real paths; reveal must accept them and still reject
 * anything outside the workspace/engines roots.
 */
const assert = require('node:assert')
const fs = require('node:fs')
const os = require('node:os')
const path = require('node:path')
const { isInsideDir, revealCandidates } = require('../electron/path_guard')

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-pathguard-'))
try {
  const realRoot = path.join(tmp, 'real-workspace')
  const linkRoot = path.join(tmp, 'workspace-link')
  const file = path.join(realRoot, 'projects', 'p_test', 'exports', 'mix_x.wav')
  fs.mkdirSync(path.dirname(file), { recursive: true })
  fs.writeFileSync(file, 'x')
  const canSymlink = (() => {
    try { fs.symlinkSync(realRoot, linkRoot, 'dir'); return true } catch (_e) { return false }
  })()

  assert.equal(isInsideDir(file, realRoot), true, 'absolute path inside real root')
  assert.equal(isInsideDir(path.join(realRoot, 'projects'), realRoot), true, 'directory inside real root')
  assert.equal(isInsideDir(path.join(realRoot, 'projects', 'p_test', 'exports', 'nope.wav'), realRoot), true, 'lexically inside (existence checked separately)')
  assert.equal(isInsideDir('/etc/hosts', realRoot), false, 'outside root rejected')
  assert.equal(isInsideDir(path.join(tmp, 'other', 'x.wav'), realRoot), false, 'sibling dir rejected')
  assert.equal(isInsideDir('', realRoot), false, 'empty target rejected')

  if (canSymlink) {
    // The reported bug: target is the realpath, root is the symlink path.
    assert.equal(isInsideDir(file, linkRoot), true, 'realpath target inside symlinked root')
    assert.equal(isInsideDir(path.join(linkRoot, 'projects', 'p_test', 'exports', 'mix_x.wav'), linkRoot), true, 'symlink path target')
    assert.equal(isInsideDir('/etc/hosts', linkRoot), false, 'outside target through symlinked root rejected')
    assert.equal(isInsideDir(path.join(realRoot, '..', 'elsewhere', 'x.wav'), linkRoot), false, 'sibling real dir rejected')
  } else {
    console.log('SKIP symlink assertions (cannot create symlink on this platform)')
  }

  // revealCandidates: absolute / workspace-relative / project-relative / missing.
  assert.deepEqual(revealCandidates(file, realRoot), [file])
  assert.deepEqual(revealCandidates('exports/mix_x.wav', realRoot), [file])
  assert.deepEqual(revealCandidates('exports/mix_x.wav', linkRoot), [path.join(linkRoot, 'projects', 'p_test', 'exports', 'mix_x.wav')])
  assert.deepEqual(revealCandidates('exports/nope.wav', realRoot), [])
  assert.deepEqual(revealCandidates('', realRoot), [])
  assert.deepEqual(revealCandidates('/etc/hosts', realRoot), ['/etc/hosts'])

  console.log('PASS unit_path_guard (' + (canSymlink ? 'with' : 'without') + ' symlink)')
} finally {
  fs.rmSync(tmp, { recursive: true, force: true })
}
