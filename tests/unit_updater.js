'use strict'
/**
 * Unit tests for electron/updater.js — run: node tests/unit_updater.js
 * Covers version compare, release feed parsing, asset selection, URL trust,
 * download+SHA verification (mock HTTP), macOS helper script swap (in a temp dir)
 * and installUpdate dry-run validation.
 */
const assert = require('node:assert')
const crypto = require('node:crypto')
const fs = require('node:fs')
const http = require('node:http')
const os = require('node:os')
const path = require('node:path')
const { spawn, spawnSync } = require('node:child_process')
const U = require('../electron/updater')

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'mc-updater-'))
let passed = 0
function ok(name, fn) {
  try {
    fn()
    passed++
    console.log('PASS', name)
  } catch (e) {
    console.error('FAIL', name, '\n  ', e && e.message)
    process.exitCode = 1
  }
}
async function okAsync(name, fn) {
  try {
    await fn()
    passed++
    console.log('PASS', name)
  } catch (e) {
    console.error('FAIL', name, '\n  ', e && e.message)
    process.exitCode = 1
  }
}

ok('normalize/compare versions', () => {
  assert.equal(U.normalizeVersion('v0.2.8'), '0.2.8')
  assert.equal(U.normalizeVersion('0.2.8-beta.1'), '0.2.8')
  assert.equal(U.compareVersions('0.2.8', '0.2.7'), 1)
  assert.equal(U.compareVersions('0.2.7', '0.2.8'), -1)
  assert.equal(U.compareVersions('v0.2.8', '0.2.8'), 0)
  assert.equal(U.compareVersions('0.2.10', '0.2.9'), 1)
  assert.equal(U.compareVersions('0.2.8', '0.2.8-beta.1'), 1)
  assert.equal(U.isNewer('0.2.8', '0.2.7'), true)
  assert.equal(U.isNewer('0.2.7', '0.2.8'), false)
})

const assets = [
  { name: 'MusicCover.Studio-0.2.8-arm64.dmg', size: 130000000, digest: 'sha256:' + 'a'.repeat(64), url: 'https://api.github.com/repos/Naiteiy/music-cover/releases/assets/1', browser_download_url: 'https://github.com/Naiteiy/music-cover/releases/download/v0.2.8/a.dmg' },
  { name: 'MusicCover.Studio-0.2.8-arm64.zip', size: 117000000, digest: 'sha256:' + 'b'.repeat(64), url: 'https://api.github.com/repos/Naiteiy/music-cover/releases/assets/2', browser_download_url: 'https://github.com/Naiteiy/music-cover/releases/download/v0.2.8/b.zip' },
  { name: 'MusicCover.Studio-0.2.8-x64.zip', size: 123000000, digest: 'sha256:' + 'c'.repeat(64), url: 'https://api.github.com/repos/Naiteiy/music-cover/releases/assets/3', browser_download_url: 'https://github.com/Naiteiy/music-cover/releases/download/v0.2.8/c.zip' },
  { name: 'MusicCover.Studio-0.2.8-x64-win.zip', size: 154000000, digest: 'sha256:' + 'd'.repeat(64), url: 'https://api.github.com/repos/Naiteiy/music-cover/releases/assets/4', browser_download_url: 'https://github.com/Naiteiy/music-cover/releases/download/v0.2.8/d.zip' },
  { name: 'MusicCover.Studio-0.2.8-x64-setup.exe', size: 122000000, digest: 'sha256:' + 'e'.repeat(64), url: 'https://api.github.com/repos/Naiteiy/music-cover/releases/assets/5', browser_download_url: 'https://github.com/Naiteiy/music-cover/releases/download/v0.2.8/e.exe' }
]
ok('selectAsset macOS arm64 -> arm64 zip', () => {
  const a = U.selectAsset(assets, 'darwin', 'arm64')
  assert.equal(a.name, 'MusicCover.Studio-0.2.8-arm64.zip')
  assert.equal(a.kind, 'zip')
  assert.equal(a.sha256, 'b'.repeat(64))
})
ok('selectAsset macOS x64 -> x64 zip (not win zip)', () => {
  const a = U.selectAsset(assets, 'darwin', 'x64')
  assert.equal(a.name, 'MusicCover.Studio-0.2.8-x64.zip')
})
ok('selectAsset Windows -> x64-win zip', () => {
  const a = U.selectAsset(assets, 'win32', 'x64')
  assert.equal(a.name, 'MusicCover.Studio-0.2.8-x64-win.zip')
  assert.equal(a.kind, 'zip')
})
ok('selectAsset Windows never uses setup.exe for auto-upgrade', () => {
  const a = U.selectAsset(assets.filter((x) => !/-win\.zip$/.test(x.name)), 'win32', 'x64')
  assert.equal(a, null)
})
ok('selectAsset unknown/unsupported -> null', () => {
  assert.equal(U.selectAsset(assets, 'linux', 'x64'), null)
  assert.equal(U.selectAsset([], 'darwin', 'arm64'), null)
})

const feedJson = {
  tag_name: 'v0.2.8',
  name: 'MusicCover Studio v0.2.8',
  body: '# v0.2.8\n\n- 应用内更新\n- reveal 修复',
  html_url: 'https://github.com/Naiteiy/music-cover/releases/tag/v0.2.8',
  published_at: '2027-01-02T00:00:00Z',
  prerelease: false,
  draft: false,
  assets,
}
ok('parseReleaseFeed + buildUpdateInfo (update available)', () => {
  const feed = U.parseReleaseFeed(feedJson)
  assert.equal(feed.version, '0.2.8')
  const info = U.buildUpdateInfo({ current: '0.2.7', feed, platform: 'darwin', arch: 'arm64' })
  assert.equal(info.current, '0.2.7')
  assert.equal(info.latest, '0.2.8')
  assert.equal(info.hasUpdate, true)
  assert.equal(info.asset.name, 'MusicCover.Studio-0.2.8-arm64.zip')
  assert.equal(info.assetMissing, false)
  assert.ok(info.notes.includes('应用内更新'))
})
ok('buildUpdateInfo (already latest / newer current)', () => {
  const feed = U.parseReleaseFeed(feedJson)
  const same = U.buildUpdateInfo({ current: '0.2.8', feed, platform: 'darwin', arch: 'arm64' })
  assert.equal(same.hasUpdate, false)
  assert.equal(same.asset, null)
  const newer = U.buildUpdateInfo({ current: '0.2.9', feed, platform: 'darwin', arch: 'arm64' })
  assert.equal(newer.hasUpdate, false)
})
ok('buildUpdateInfo (no asset for platform -> assetMissing)', () => {
  const feed = U.parseReleaseFeed({ ...feedJson, assets: [assets[0]] })
  const info = U.buildUpdateInfo({ current: '0.2.7', feed, platform: 'win32', arch: 'x64' })
  assert.equal(info.hasUpdate, true)
  assert.equal(info.asset, null)
  assert.equal(info.assetMissing, true)
})
ok('prerelease / draft feeds never offer auto-update', () => {
  const pre = U.buildUpdateInfo({ current: '0.2.7', feed: U.parseReleaseFeed({ ...feedJson, prerelease: true }), platform: 'darwin', arch: 'arm64' })
  assert.equal(pre.hasUpdate, false)
  const draft = U.buildUpdateInfo({ current: '0.2.7', feed: U.parseReleaseFeed({ ...feedJson, draft: true }), platform: 'darwin', arch: 'arm64' })
  assert.equal(draft.hasUpdate, false)
})

ok('URL trust (production vs QA override)', () => {
  assert.equal(U.isAllowedFeedUrl('https://api.github.com/repos/Naiteiy/music-cover/releases/latest', false), true)
  assert.equal(U.isAllowedFeedUrl('http://evil.example/latest.json', false), false)
  assert.equal(U.isAllowedFeedUrl('http://127.0.0.1:8765/latest.json', true), true)
  assert.equal(U.isAllowedAssetUrl('https://api.github.com/repos/Naiteiy/music-cover/releases/assets/1', false), true)
  assert.equal(U.isAllowedAssetUrl('https://github.com/Naiteiy/music-cover/releases/download/v0.2.8/x.zip', false), true)
  assert.equal(U.isAllowedAssetUrl('https://objects.githubusercontent.com/x.zip', false), true)
  assert.equal(U.isAllowedAssetUrl('https://evil.example/x.zip', false), false)
  assert.equal(U.isAllowedAssetUrl('http://127.0.0.1:8765/x.zip', true), true)
})
ok('downloadCandidates order (API asset URL first, browser URL fallback)', () => {
  const c = U.downloadCandidates(U.selectAsset(assets, 'darwin', 'arm64'), false)
  assert.equal(c.length, 2)
  assert.equal(c[0].url, assets[1].url)
  assert.equal(c[0].headers.Accept, 'application/octet-stream')
  assert.equal(c[1].url, assets[1].browser_download_url)
})

async function runDownloadTests() {
  const payload = Buffer.from('fake-update-archive-bytes-'.repeat(1000))
  const goodSha = crypto.createHash('sha256').update(payload).digest('hex')
  const srv = http.createServer((req, res) => {
    if (req.url === '/asset.zip') {
      res.writeHead(200, { 'Content-Type': 'application/zip', 'Content-Length': String(payload.length) })
      res.end(payload)
    } else if (req.url === '/latest.json') {
      res.writeHead(200, { 'Content-Type': 'application/json' })
      const assetUrl = `http://127.0.0.1:${srv.address().port}/asset.zip`
      res.end(JSON.stringify({
        tag_name: 'v0.2.8',
        body: 'notes',
        html_url: 'https://github.com/Naiteiy/music-cover/releases/tag/v0.2.8',
        assets: [{ name: 'MusicCover.Studio-0.2.8-arm64.zip', size: payload.length, digest: 'sha256:' + goodSha, url: assetUrl, browser_download_url: assetUrl }],
      }))
    } else {
      res.writeHead(404)
      res.end('nope')
    }
  })
  await new Promise((r) => srv.listen(0, '127.0.0.1', r))
  const port = srv.address().port
  const feedUrl = `http://127.0.0.1:${port}/latest.json`
  const fetchImpl = (url, init) => fetch(url, init)

  try {
    const info = await U.checkForUpdate({ current: '0.2.7', feedUrl, override: true, fetchImpl, platform: 'darwin', arch: 'arm64' })
    assert.equal(info.hasUpdate, true)
    assert.equal(info.latest, '0.2.8')

    const badInfo = JSON.parse(JSON.stringify(info))
    badInfo.asset.sha256 = '0'.repeat(64)
    let events = []
    await assert.rejects(
      () => U.downloadAndStage({ info: badInfo, fetchImpl, override: true, platform: 'darwin', workRoot: path.join(tmp, 'dl-bad'), onProgress: (e) => events.push(e.phase) }),
      /SHA-256/
    )
    assert.ok(events.includes('downloading') && events.includes('verifying'))

    await assert.rejects(
      () => U.downloadAndStage({ info, fetchImpl, override: true, platform: 'darwin', workRoot: path.join(tmp, 'dl-badzip') }),
      /解压更新包失败|未找到 MusicCover Studio\.app|结构异常/
    )

    const deadInfo = JSON.parse(JSON.stringify(info))
    deadInfo.asset.url = 'http://127.0.0.1:1/asset.zip'
    deadInfo.asset.browserUrl = 'http://127.0.0.1:1/asset.zip'
    await assert.rejects(
      () => U.downloadAndStage({ info: deadInfo, fetchImpl, override: true, platform: 'darwin', workRoot: path.join(tmp, 'dl-dead') }),
      /下载更新包失败|fetch failed|ECONNREFUSED|abort/i
    )
    console.log('PASS download/SHA/error paths')
    passed++
  } finally {
    srv.close()
  }
}

async function runHelperTest() {
  const root = path.join(tmp, 'swap')
  const oldApp = path.join(root, 'MusicCover Studio.app')
  const newApp = path.join(root, 'staged', 'MusicCover Studio.app')
  fs.mkdirSync(path.join(oldApp, 'Contents'), { recursive: true })
  fs.writeFileSync(path.join(oldApp, 'Contents', 'marker.txt'), 'OLD')
  fs.mkdirSync(path.join(newApp, 'Contents'), { recursive: true })
  fs.writeFileSync(path.join(newApp, 'Contents', 'marker.txt'), 'NEW')
  const log = path.join(root, 'update.log')
  // The helper polls `kill -0 <pid>`; run it asynchronously so Node reaps the
  // short-lived sleeper on exit (a zombie would otherwise keep kill -0 succeeding).
  const sleeper = spawn('/bin/sleep', ['0.6'])
  await new Promise((r) => setTimeout(r, 150))
  const script = U.buildMacSwapScript({ pid: sleeper.pid, appPath: oldApp, stagedApp: newApp, relaunch: false, logFile: log })
  const scriptPath = path.join(root, 'install-update.sh')
  fs.writeFileSync(scriptPath, script, { mode: 0o755 })
  const r = await new Promise((resolve) => {
    const child = spawn('/bin/sh', [scriptPath], { stdio: ['ignore', 'pipe', 'pipe'] })
    let err = ''
    child.stderr.on('data', (d) => { err += d })
    const timer = setTimeout(() => { try { child.kill('SIGKILL') } catch (_e) {} }, 30000)
    child.on('close', (code) => { clearTimeout(timer); resolve({ status: code, stderr: err }) })
  })
  assert.equal(r.status, 0, r.stderr)
  assert.equal(fs.readFileSync(path.join(oldApp, 'Contents', 'marker.txt'), 'utf8'), 'NEW')
  assert.ok(fs.readFileSync(log, 'utf8').includes('swapped app ok'))
  console.log('PASS macOS swap helper (temp dir)')
  passed++
}

async function runInstallDryTest() {
  const root = path.join(tmp, 'dry')
  const app = path.join(root, 'MusicCover Studio.app')
  fs.mkdirSync(path.join(app, 'Contents'), { recursive: true })
  const staged = { platform: 'darwin', stagedApp: path.join(root, 'new'), workDir: root }
  const res = await U.installUpdate({ staged, info: {}, platform: 'darwin', pid: 123, relaunch: false, appPath: app, dry: true })
  assert.equal(res.dry, true)
  assert.equal(res.method, 'mac-helper')
  await assert.rejects(() => U.installUpdate({ staged, info: {}, platform: 'darwin', pid: 123, relaunch: false, appPath: path.join(root, 'nope.app'), dry: true }), /找不到当前应用/)
  console.log('PASS installUpdate dry-run validation')
  passed++
}

;(async () => {
  try {
    await runDownloadTests()
    await runHelperTest()
    await runInstallDryTest()
    const ps = U.buildWinSwapScript()
    for (const needle of ['MC_UPD_APP', 'MC_UPD_NEW', 'MC_UPD_EXE', 'Wait-Process', 'Copy-Item', 'Start-Process', 'swapped app ok']) {
      assert.ok(ps.includes(needle), 'win helper missing ' + needle)
    }
    console.log('PASS Windows helper script static checks')
    passed++
    console.log(`\nALL PASS unit_updater (${passed} groups)`)
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true })
  }
})().catch((e) => {
  console.error('FATAL', e)
  process.exit(1)
})
