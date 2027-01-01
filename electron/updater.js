'use strict'
/**
 * MusicCover Studio · in-app updater core (v0.2.8)
 *
 * Flow (driven by electron/main.js native methods update_check / update_download / update_install):
 *   1. Fetch the latest GitHub Release JSON (api.github.com) and compare its version with the
 *      running app version.
 *   2. Pick the asset for the current platform / arch:
 *        macOS arm64 -> *-arm64.zip     macOS x64 -> *-x64.zip
 *        Windows x64 -> *-x64-win.zip  (fallback: *-x64-setup.exe)
 *      Release asset names may contain spaces or dots (GitHub normalises spaces to dots), so
 *      matching only looks at the `-<arch>.zip` / `-x64-win.zip` suffix.
 *   3. Download the asset with progress, verify SHA-256 (GitHub API `digest`), extract it and
 *      validate the staged app (Info.plist version + codesign on macOS).
 *   4. Install: spawn a detached helper that waits for the current process to exit, swaps the
 *      app bundle / install dir, optionally relaunches, and keeps a log in <userData>/logs/update.log.
 *
 * The module is Electron-free (net.fetch is passed in by main) so it can be unit-tested with Node.
 */
const fs = require('node:fs')
const fsp = require('node:fs/promises')
const path = require('node:path')
const os = require('node:os')
const crypto = require('node:crypto')
const { spawn, spawnSync } = require('node:child_process')

const REPO = 'Naiteiy/music-cover'
const DEFAULT_FEED_URL = `https://api.github.com/repos/${REPO}/releases/latest`
const USER_AGENT = 'MusicCover-Studio-Updater'
const FEED_TIMEOUT_MS = 20_000
const DOWNLOAD_IDLE_TIMEOUT_MS = 90_000
const ALLOWED_RELEASE_HOSTS = new Set([
  'api.github.com',
  'github.com',
  'objects.githubusercontent.com',
  'release-assets.githubusercontent.com',
])

// ---------------------------------------------------------------------------
// Versions
// ---------------------------------------------------------------------------

/** "v0.2.8" / "0.2.8" / "0.2.8-beta.1" -> { nums:[0,2,8], pre:'beta.1' } */
function parseVersion(raw) {
  const s = String(raw == null ? '' : raw).trim().replace(/^v/i, '')
  const m = s.match(/^(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:[-+](.*))?$/)
  if (!m) return null
  return {
    nums: [Number(m[1] || 0), Number(m[2] || 0), Number(m[3] || 0)],
    pre: m[4] ? String(m[4]) : '',
  }
}

function normalizeVersion(raw) {
  const v = parseVersion(raw)
  if (!v) return String(raw == null ? '' : raw).trim().replace(/^v/i, '')
  return v.nums.join('.')
}

/** Semver-ish compare (numeric x.y.z; a pre-release is older than its final release). */
function compareVersions(a, b) {
  const va = parseVersion(a) || { nums: [0, 0, 0], pre: '' }
  const vb = parseVersion(b) || { nums: [0, 0, 0], pre: '' }
  for (let i = 0; i < 3; i++) {
    if (va.nums[i] !== vb.nums[i]) return va.nums[i] > vb.nums[i] ? 1 : -1
  }
  if (!va.pre && vb.pre) return 1
  if (va.pre && !vb.pre) return -1
  if (va.pre === vb.pre) return 0
  return va.pre > vb.pre ? 1 : -1
}

function isNewer(latest, current) {
  return compareVersions(latest, current) > 0
}

// ---------------------------------------------------------------------------
// Release feed
// ---------------------------------------------------------------------------

function extractSha256(value) {
  const s = String(value == null ? '' : value).trim().toLowerCase()
  if (!s) return ''
  const m = s.match(/(?:sha256:)?([0-9a-f]{64})/)
  return m ? m[1] : ''
}

function normalizeAsset(a) {
  const name = String((a && a.name) || '')
  return {
    id: Number(a && a.id) || 0,
    name,
    size: Number(a && a.size) || 0,
    digest: String((a && a.digest) || ''),
    sha256: extractSha256(a && a.digest),
    url: String((a && a.url) || ''),
    browserUrl: String((a && (a.browser_download_url || a.browserUrl)) || ''),
  }
}

function parseReleaseFeed(json) {
  if (!json || typeof json !== 'object') throw new Error('更新源返回了无法解析的数据')
  const tag = String(json.tag_name || json.tag || json.name || '').trim()
  if (!tag) throw new Error('更新源缺少版本号（tag_name）')
  const assets = Array.isArray(json.assets) ? json.assets.map(normalizeAsset) : []
  return {
    tag,
    version: normalizeVersion(tag),
    name: String(json.name || tag),
    notes: String(json.body || ''),
    htmlUrl: String(json.html_url || `https://github.com/${REPO}/releases/latest`),
    publishedAt: String(json.published_at || json.created_at || ''),
    prerelease: Boolean(json.prerelease),
    draft: Boolean(json.draft),
    assets,
  }
}

/** Pick the update asset for the current platform/arch (see module header). */
function selectAsset(assets, platform, arch) {
  const list = Array.isArray(assets) ? assets.map(normalizeAsset) : []
  const pick = (re) => list.find((a) => re.test(a.name))
  let asset = null
  let kind = ''
  if (platform === 'darwin') {
    asset = pick(arch === 'arm64' ? /-arm64\.zip$/i : /-x64\.zip$/i)
    kind = 'zip'
  } else if (platform === 'win32') {
    // Auto-upgrade replaces the install directory in place, so it needs the portable zip;
    // setup.exe is intentionally NOT used for auto-upgrade (no silent installer execution).
    asset = pick(/-x64-win\.zip$/i)
    if (asset) kind = 'zip'
  }
  if (!asset) return null
  return { ...asset, kind }
}

/** Build the update descriptor returned to the renderer. */
function buildUpdateInfo({ current, feed, platform, arch }) {
  const currentVersion = normalizeVersion(current)
  const latest = feed.version || normalizeVersion(feed.tag)
  const hasUpdate = !feed.prerelease && !feed.draft && isNewer(latest, currentVersion)
  const asset = hasUpdate ? selectAsset(feed.assets, platform, arch) : null
  return {
    current: currentVersion,
    latest,
    tag: feed.tag,
    hasUpdate,
    notes: feed.notes,
    publishedAt: feed.publishedAt,
    htmlUrl: feed.htmlUrl,
    name: feed.name,
    platform,
    arch,
    asset,
    assetMissing: Boolean(hasUpdate && !asset),
  }
}

function isAllowedFeedUrl(url, override) {
  if (override) return /^https?:\/\//i.test(String(url || ''))
  try {
    const u = new URL(String(url))
    return u.protocol === 'https:' && u.hostname === 'api.github.com'
  } catch (_err) {
    return false
  }
}

function isAllowedAssetUrl(url, override) {
  if (override) return /^https?:\/\//i.test(String(url || ''))
  try {
    const u = new URL(String(url))
    return u.protocol === 'https:' && ALLOWED_RELEASE_HOSTS.has(u.hostname)
  } catch (_err) {
    return false
  }
}

async function fetchRelease({ feedUrl, override = false, fetchImpl }) {
  if (typeof fetchImpl !== 'function') throw new Error('更新器未配置网络实现')
  if (!isAllowedFeedUrl(feedUrl, override)) throw new Error('更新源地址不受信任')
  const ac = new AbortController()
  const timer = setTimeout(() => ac.abort(), FEED_TIMEOUT_MS)
  try {
    const headers = {
      'User-Agent': USER_AGENT,
      Accept: 'application/vnd.github+json',
    }
    const res = await fetchImpl(feedUrl, { headers, signal: ac.signal, redirect: 'follow' })
    if (!res || !res.ok) {
      const status = res ? res.status : 0
      const err = new Error(`检查更新失败（GitHub 返回 ${status || '无响应'}）`)
      err.status = status
      throw err
    }
    let json
    try {
      json = await res.json()
    } catch (_err) {
      throw new Error('更新源返回了无法解析的数据')
    }
    return parseReleaseFeed(json)
  } finally {
    clearTimeout(timer)
  }
}

async function checkForUpdate({ current, feedUrl, override = false, fetchImpl, platform, arch }) {
  const feed = await fetchRelease({ feedUrl, override, fetchImpl })
  return buildUpdateInfo({ current, feed, platform, arch })
}

// ---------------------------------------------------------------------------
// Download + verify + extract
// ---------------------------------------------------------------------------

function formatBytes(bytes) {
  const n = Number(bytes) || 0
  if (n < 1024) return `${n} B`
  if (n < 1048576) return `${(n / 1024).toFixed(1)} KB`
  return `${(n / 1048576).toFixed(1)} MB`
}

function sha256File(file) {
  return new Promise((resolve, reject) => {
    const h = crypto.createHash('sha256')
    const rs = fs.createReadStream(file)
    rs.on('data', (c) => h.update(c))
    rs.on('error', reject)
    rs.on('end', () => resolve(h.digest('hex')))
  })
}

async function verifyFileSha256(file, expectedHex) {
  const want = extractSha256(expectedHex)
  if (!want) return { ok: true, skipped: true, actual: '' }
  const actual = await sha256File(file)
  return { ok: actual === want, skipped: false, actual }
}

/** Ordered download candidates: API asset endpoint (works even when github.com is blocked) then browser URL. */
function downloadCandidates(asset, override) {
  const out = []
  const add = (url, headers) => {
    const u = String(url || '').trim()
    if (!u) return
    if (!isAllowedAssetUrl(u, override)) return
    if (out.some((c) => c.url === u)) return
    out.push({ url: u, headers: headers || {} })
  }
  if (override) {
    add(asset.browserUrl, {})
    add(asset.url, { Accept: 'application/octet-stream' })
    return out
  }
  add(asset.url, { Accept: 'application/octet-stream' })
  add(asset.browserUrl, {})
  return out
}

/**
 * Download the update asset to `workDir`, verify SHA-256, extract & validate it.
 * Resolves to staged info:
 *   macOS   -> { platform:'darwin', stagedApp, extractDir, zipPath, version, ... }
 *   Windows -> { platform:'win32', stagedDir, exeName, extractDir, zipPath, version, ... }
 */
async function downloadAndStage({ info, fetchImpl, onProgress, override = false, platform, workRoot }) {
  if (!info || !info.hasUpdate || !info.asset) throw new Error('没有可用的更新包')
  if (typeof fetchImpl !== 'function') throw new Error('更新器未配置网络实现')
  const asset = info.asset
  const root = workRoot || path.join(os.tmpdir(), 'MusicCoverStudio-update')
  const workDir = path.join(root, `v${info.latest}-${Date.now()}`)
  await fsp.rm(workDir, { recursive: true, force: true })
  await fsp.mkdir(workDir, { recursive: true })
  const safeName = String(asset.name || `update-${info.latest}.zip`).replace(/[\\/:*?"<>|]/g, '_')
  const zipPath = path.join(workDir, safeName)
  const emit = (ev) => {
    if (typeof onProgress === 'function') {
      try {
        onProgress(ev)
      } catch (_err) {
        /* progress callbacks must not break the update */
      }
    }
  }

  const candidates = downloadCandidates(asset, override)
  if (!candidates.length) throw new Error('更新包下载地址不受信任或缺失')

  let downloaded = false
  let lastError = null
  for (const cand of candidates) {
    try {
      emit({ phase: 'downloading', received: 0, total: asset.size || 0, percent: 0 })
      const ac = new AbortController()
      let idle = setTimeout(() => ac.abort(), DOWNLOAD_IDLE_TIMEOUT_MS)
      const headers = { 'User-Agent': USER_AGENT, ...cand.headers }
      let res
      try {
        res = await fetchImpl(cand.url, { headers, signal: ac.signal, redirect: 'follow' })
      } catch (err) {
        clearTimeout(idle)
        throw err
      }
      if (!res || !res.ok) {
        clearTimeout(idle)
        throw new Error(`下载更新包失败（HTTP ${res ? res.status : '无响应'}）`)
      }
      const total = Number(res.headers && res.headers.get && res.headers.get('content-length')) || asset.size || 0
      const ws = fs.createWriteStream(zipPath)
      let received = 0
      try {
        if (res.body && typeof res.body.getReader === 'function') {
          const reader = res.body.getReader()
          for (;;) {
            const { done, value } = await reader.read()
            if (done) break
            const chunk = Buffer.from(value)
            received += chunk.length
            if (!ws.write(chunk)) {
              await new Promise((resolve, reject) => {
                ws.once('drain', resolve)
                ws.once('error', reject)
              })
            }
            clearTimeout(idle)
            idle = setTimeout(() => ac.abort(), DOWNLOAD_IDLE_TIMEOUT_MS)
            emit({
              phase: 'downloading',
              received,
              total,
              percent: total > 0 ? Math.min(100, Math.round((received / total) * 100)) : 0,
            })
          }
        } else if (res.arrayBuffer) {
          const buf = Buffer.from(await res.arrayBuffer())
          received = buf.length
          ws.write(buf)
        } else {
          throw new Error('下载响应不支持流式读取')
        }
      } catch (err) {
        clearTimeout(idle)
        try {
          ws.destroy()
        } catch (_e) {
          /* ignore */
        }
        await fsp.rm(zipPath, { force: true })
        throw err
      }
      clearTimeout(idle)
      await new Promise((resolve, reject) => {
        ws.end(() => resolve())
        ws.once('error', reject)
      })
      if (asset.size && received > 0 && received !== asset.size && total === asset.size) {
        await fsp.rm(zipPath, { force: true })
        throw new Error(`更新包大小不一致（期望 ${asset.size} 字节，实际 ${received} 字节）`)
      }
      downloaded = true
      lastError = null
      break
    } catch (err) {
      lastError = err
      try {
        await fsp.rm(zipPath, { force: true })
      } catch (_e) {
        /* ignore */
      }
    }
  }
  if (!downloaded) {
    const msg = lastError && lastError.message ? lastError.message : '下载更新包失败'
    throw new Error(msg)
  }

  // ---- SHA-256 verification (GitHub API `digest`) ----
  emit({ phase: 'verifying', message: '正在校验更新包…' })
  const verify = await verifyFileSha256(zipPath, asset.sha256)
  if (!verify.ok) {
    await fsp.rm(zipPath, { force: true })
    throw new Error('更新包校验失败（SHA-256 不匹配），已中止升级')
  }

  // ---- Extract + validate ----
  emit({ phase: 'extracting', message: '正在解压更新包…' })
  const extractDir = path.join(workDir, 'extract')
  await fsp.mkdir(extractDir, { recursive: true })
  if (platform === 'darwin') {
    const staged = await stageMac({ zipPath, extractDir, expectedVersion: info.latest })
    return { ...staged, workDir, zipPath, assetName: asset.name, sha256: verify.actual || asset.sha256 || '', verified: !verify.skipped }
  }
  if (platform === 'win32') {
    const staged = await stageWin({ zipPath, extractDir, expectedVersion: info.latest })
    return { ...staged, workDir, zipPath, assetName: asset.name, sha256: verify.actual || asset.sha256 || '', verified: !verify.skipped }
  }
  throw new Error(`当前平台（${platform}）暂不支持应用内自动升级`)
}

function runSync(cmd, args, opts = {}) {
  const r = spawnSync(cmd, args, { encoding: 'utf8', timeout: opts.timeout || 180_000, ...opts })
  return { status: r.status, stdout: r.stdout || '', stderr: r.stderr || '', error: r.error || null }
}

async function stageMac({ zipPath, extractDir, expectedVersion }) {
  // ditto preserves symlinks + bundle metadata; fall back to unzip if ditto is unavailable.
  let r = runSync('/usr/bin/ditto', ['-x', '-k', zipPath, extractDir])
  if (r.status !== 0) {
    r = runSync('/usr/bin/unzip', ['-q', '-o', zipPath, '-d', extractDir])
    if (r.status !== 0) throw new Error(`解压更新包失败：${(r.stderr || r.error || '').toString().slice(0, 200)}`)
  }
  const apps = []
  for (const name of fs.readdirSync(extractDir)) {
    if (name.endsWith('.app')) apps.push(path.join(extractDir, name))
  }
  if (!apps.length) {
    for (const name of fs.readdirSync(extractDir)) {
      const sub = path.join(extractDir, name)
      try {
        if (!fs.statSync(sub).isDirectory()) continue
        for (const n2 of fs.readdirSync(sub)) {
          if (n2.endsWith('.app')) apps.push(path.join(sub, n2))
        }
      } catch (_e) {
        /* ignore */
      }
    }
  }
  let stagedApp = apps.find((p) => path.basename(p) === 'MusicCover Studio.app') || apps[0]
  if (!stagedApp) throw new Error('更新包中未找到 MusicCover Studio.app')
  const executable = path.join(stagedApp, 'Contents', 'MacOS', 'MusicCover Studio')
  if (!fs.existsSync(executable)) throw new Error('更新包结构异常：缺少可执行文件')
  // Validate version from Info.plist.
  let version = ''
  const plist = path.join(stagedApp, 'Contents', 'Info.plist')
  if (fs.existsSync(plist)) {
    const pv = runSync('/usr/libexec/PlistBuddy', ['-c', 'Print :CFBundleShortVersionString', plist], { timeout: 15_000 })
    version = (pv.stdout || '').trim()
  }
  if (expectedVersion && version && compareVersions(version, expectedVersion) !== 0) {
    throw new Error(`更新包版本不一致（期望 v${expectedVersion}，实际 v${version}）`)
  }
  // Validate the ad-hoc deep signature (release artifacts are deep ad-hoc signed since v0.2.7).
  const cs = runSync('/usr/bin/codesign', ['--verify', '--deep', '--strict', stagedApp], { timeout: 120_000 })
  if (cs.status !== 0) {
    throw new Error(`更新包签名校验失败：${(cs.stderr || cs.error || '').toString().trim().slice(0, 200)}`)
  }
  return { platform: 'darwin', stagedApp, extractDir, version: version || expectedVersion || '' }
}

async function stageWin({ zipPath, extractDir, expectedVersion }) {
  const q = (s) => String(s).replace(/'/g, "''")
  const cmd = `Expand-Archive -LiteralPath '${q(zipPath)}' -DestinationPath '${q(extractDir)}' -Force`
  let r = runSync('powershell.exe', ['-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-Command', cmd], { timeout: 300_000 })
  if (r.status !== 0) throw new Error(`解压更新包失败：${(r.stderr || r.error || '').toString().slice(0, 200)}`)
  const exeCandidates = ['MusicCover Studio.exe']
  const found = []
  const scan = (dir, depth) => {
    let entries = []
    try {
      entries = fs.readdirSync(dir, { withFileTypes: true })
    } catch (_e) {
      return
    }
    for (const ent of entries) {
      const full = path.join(dir, ent.name)
      if (ent.isFile() && exeCandidates.some((n) => ent.name.toLowerCase() === n.toLowerCase())) found.push(full)
      else if (ent.isDirectory() && depth > 0) scan(full, depth - 1)
    }
  }
  scan(extractDir, 2)
  const exePath = found[0]
  if (!exePath) throw new Error('更新包中未找到 MusicCover Studio.exe')
  let version = ''
  try {
    const vcmd = `(Get-Item -LiteralPath '${q(exePath)}').VersionInfo.ProductVersion`
    const vr = runSync('powershell.exe', ['-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-Command', vcmd], { timeout: 30_000 })
    const m = String(vr.stdout || '').match(/\d+\.\d+\.\d+/)
    if (m) version = m[0]
  } catch (_e) {
    /* version check best-effort on Windows */
  }
  if (expectedVersion && version && compareVersions(version, expectedVersion) !== 0) {
    throw new Error(`更新包版本不一致（期望 v${expectedVersion}，实际 v${version}）`)
  }
  return {
    platform: 'win32',
    stagedDir: path.dirname(exePath),
    exeName: path.basename(exePath),
    extractDir,
    version: version || expectedVersion || '',
  }
}

// ---------------------------------------------------------------------------
// Install helpers (detached swap scripts)
// ---------------------------------------------------------------------------

function shQuote(s) {
  return `'${String(s == null ? '' : s).replace(/'/g, `'\\''`)}'`
}

/** macOS helper: wait for the old PID, replace the .app bundle, strip quarantine, relaunch. */
function buildMacSwapScript({ pid, appPath, stagedApp, relaunch = true, logFile = '' }) {
  return `#!/bin/sh
# MusicCover Studio auto-update helper (generated)
LOG=${shQuote(logFile || '/tmp/musiccover-update.log')}
exec >>"$LOG" 2>&1
echo "[$(date '+%Y-%m-%d %H:%M:%S')] update helper start; pid=${pid} app=${appPath}"
PID=${Number(pid) || 0}
APP=${shQuote(appPath)}
NEW=${shQuote(stagedApp)}
RELAUNCH=${relaunch ? 1 : 0}
i=0
while [ "$i" -lt 400 ]; do
  if [ "$PID" -le 0 ] || ! kill -0 "$PID" 2>/dev/null; then break; fi
  sleep 0.3
  i=$((i + 1))
done
sleep 0.5
OLD="$APP.old.$$"
if [ -e "$APP" ]; then
  if ! mv "$APP" "$OLD" 2>/dev/null; then
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] failed to move old app: $APP"
    exit 1
  fi
fi
if /usr/bin/ditto "$NEW" "$APP"; then
  /usr/bin/xattr -dr com.apple.quarantine "$APP" 2>/dev/null || true
  echo "[$(date '+%Y-%m-%d %H:%M:%S')] swapped app ok: $APP"
  rm -rf "$OLD" 2>/dev/null || true
  if [ "$RELAUNCH" = "1" ]; then
    unset ELECTRON_RUN_AS_NODE
    /usr/bin/open -n "$APP" 2>/dev/null || echo "[$(date '+%Y-%m-%d %H:%M:%S')] relaunch failed"
  fi
else
  echo "[$(date '+%Y-%m-%d %H:%M:%S')] ditto failed; restoring old app"
  rm -rf "$APP" 2>/dev/null || true
  if [ -e "$OLD" ]; then mv "$OLD" "$APP" 2>/dev/null || true; fi
  exit 1
fi
echo "[$(date '+%Y-%m-%d %H:%M:%S')] update helper done"
exit 0
`
}

/** Windows helper (PowerShell, ASCII-only script; paths passed via environment variables). */
function buildWinSwapScript() {
  return `# MusicCover Studio auto-update helper (generated)
$ErrorActionPreference = 'Stop'
$pid0 = 0
[void][int]::TryParse($env:MC_UPD_PID, [ref]$pid0)
$app = $env:MC_UPD_APP
$new = $env:MC_UPD_NEW
$exe = $env:MC_UPD_EXE
$relaunch = $env:MC_UPD_RELAUNCH
$log = $env:MC_UPD_LOG
function Log($m) { try { Add-Content -LiteralPath $log -Value ("[" + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss') + "] " + $m) } catch {} }
try {
  Log ("update helper start; pid=" + $pid0 + " app=" + $app)
  if ($pid0 -gt 0) {
    try { Wait-Process -Id $pid0 -Timeout 120 -ErrorAction SilentlyContinue } catch {}
  }
  Start-Sleep -Milliseconds 600
  $bak = $app + ".old"
  if (Test-Path -LiteralPath $bak) { Remove-Item -LiteralPath $bak -Recurse -Force -ErrorAction SilentlyContinue }
  if (Test-Path -LiteralPath $app) { Move-Item -LiteralPath $app -Destination $bak -Force }
  try {
    New-Item -ItemType Directory -Path $app -Force | Out-Null
    Copy-Item -Path (Join-Path $new '*') -Destination $app -Recurse -Force
    Log "swapped app ok: $app"
    Remove-Item -LiteralPath $bak -Recurse -Force -ErrorAction SilentlyContinue
    if ($relaunch -eq '1') { Start-Process -FilePath (Join-Path $app $exe) }
  } catch {
    Log ("swap failed: " + $_.Exception.Message)
    if (Test-Path -LiteralPath $bak) {
      Remove-Item -LiteralPath $app -Recurse -Force -ErrorAction SilentlyContinue
      Move-Item -LiteralPath $bak -Destination $app -Force
    }
    exit 1
  }
  Log "update helper done"
  exit 0
} catch {
  Log ("update helper error: " + $_.Exception.Message)
  exit 1
}
`
}

/**
 * Spawn the detached swap helper. Returns { method, appPath, script, dry }.
 * `dry: true` (QA) validates everything but does not spawn or touch the app bundle.
 */
async function installUpdate({ staged, info, platform, pid, relaunch = true, appPath, exeName, logFile, dry = false }) {
  if (!staged) throw new Error('更新尚未下载完成')
  if (platform === 'darwin') {
    const targetApp = appPath || ''
    if (!targetApp) throw new Error('无法确定应用安装位置')
    if (!fs.existsSync(targetApp)) throw new Error(`找不到当前应用：${targetApp}`)
    let writable = false
    try {
      fs.accessSync(path.dirname(targetApp), fs.constants.W_OK)
      writable = true
    } catch (_e) {
      writable = false
    }
    if (!writable) throw new Error('无法写入应用所在目录，请手动下载安装包更新')
    if (dry) return { method: 'mac-helper', dry: true, appPath: targetApp, stagedApp: staged.stagedApp }
    const scriptPath = path.join(staged.workDir || path.dirname(staged.extractDir), 'install-update.sh')
    const script = buildMacSwapScript({ pid, appPath: targetApp, stagedApp: staged.stagedApp, relaunch, logFile })
    await fsp.writeFile(scriptPath, script, { mode: 0o755 })
    const child = spawn('/bin/sh', [scriptPath], { detached: true, stdio: 'ignore' })
    child.unref()
    return { method: 'mac-helper', appPath: targetApp, script: scriptPath, pid: child.pid || 0 }
  }
  if (platform === 'win32') {
    const targetDir = appPath || ''
    const targetExe = exeName || 'MusicCover Studio.exe'
    if (!targetDir || !fs.existsSync(path.join(targetDir, targetExe))) throw new Error('找不到当前应用安装目录')
    if (dry) return { method: 'win-helper', dry: true, appPath: targetDir, stagedDir: staged.stagedDir }
    const scriptPath = path.join(staged.workDir || path.dirname(staged.extractDir), 'install-update.ps1')
    const script = buildWinSwapScript()
    await fsp.writeFile(scriptPath, script, 'utf8')
    const env = {
      ...process.env,
      MC_UPD_PID: String(pid || 0),
      MC_UPD_APP: targetDir,
      MC_UPD_NEW: staged.stagedDir,
      MC_UPD_EXE: staged.exeName || targetExe,
      MC_UPD_RELAUNCH: relaunch ? '1' : '0',
      MC_UPD_LOG: logFile || path.join(os.tmpdir(), 'musiccover-update.log'),
    }
    const child = spawn('powershell.exe', ['-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', scriptPath], {
      detached: true,
      stdio: 'ignore',
      windowsHide: true,
      env,
    })
    child.unref()
    return { method: 'win-helper', appPath: targetDir, script: scriptPath, pid: child.pid || 0 }
  }
  throw new Error(`当前平台（${platform}）暂不支持应用内自动升级`)
}

/** Resolve the default install target (app bundle on macOS, install dir on Windows). */
function defaultAppPath(platform, execPath) {
  if (platform === 'darwin') return path.resolve(path.dirname(execPath), '../..')
  return path.dirname(execPath)
}

module.exports = {
  REPO,
  DEFAULT_FEED_URL,
  USER_AGENT,
  normalizeVersion,
  parseVersion,
  compareVersions,
  isNewer,
  extractSha256,
  parseReleaseFeed,
  selectAsset,
  buildUpdateInfo,
  isAllowedFeedUrl,
  isAllowedAssetUrl,
  fetchRelease,
  checkForUpdate,
  formatBytes,
  sha256File,
  verifyFileSha256,
  downloadCandidates,
  downloadAndStage,
  buildMacSwapScript,
  buildWinSwapScript,
  installUpdate,
  defaultAppPath,
}
