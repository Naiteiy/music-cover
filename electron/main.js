'use strict'
/**
 * MusicCover Studio · Electron 主进程（v0.2）
 *
 * 职责：
 *  - 创建窗口（macOS hiddenInset 保留红绿灯；Windows/Linux frame:false + 自绘按钮），加载 web/dist/index.html
 *  - 定位 Python 并 spawn `backend/rpc_server.py`（stdio 逐行 JSON 协议，见 docs/CONTRACT_V2.md §2/§4）
 *  - 实现原生 IPC 方法：pick_files/pick_folder/reveal/open_workspace/窗口控制/runtime_info/run_setup/setup_status
 *  - 安全基线：contextIsolation + sandbox + 无 nodeIntegration；拦截导航/新窗口/webview；IPC 校验来源+白名单
 *  - QA 钩子：--test-js / --test-wait / --test-timeout / --headless / --screenshot / --print-runtime / --qa
 *  - 单实例锁；退出时终止 Python 与安装子进程树（POSIX killpg / Windows taskkill /T /F）
 *
 * 完整说明见 docs/ELECTRON.md。
 */
const { app, BrowserWindow, Menu, dialog, ipcMain, session, shell, clipboard, net } = require('electron')
const { spawn, spawnSync } = require('node:child_process')
const fs = require('node:fs')
const fsp = require('node:fs/promises')
const os = require('node:os')
const path = require('node:path')
const { pathToFileURL } = require('node:url')
const { isInsideDir, revealCandidates } = require('./path_guard')
const updater = require('./updater')

const APP_NAME = 'MusicCover Studio'
const APP_ID = 'com.naiteiy.musiccover'
const BG_COLOR = '#1C1C1E'
const MIN_WIDTH = 1120
const MIN_HEIGHT = 720
const WIN_WIDTH = 1440
const WIN_HEIGHT = 920
const MAX_LOG_TAIL = 16000
const MAX_PY_LOG_BYTES = 5 * 1024 * 1024
const MAX_SETUP_TAIL_BUFFER = 64000

// 应用名必须尽早确定（任何 ready 之前）：菜单栏/关于面板/用户数据目录都基于它；
// 打包产物同时由 productName 决定 .app 名、可执行名与 Info.plist。
app.setName(APP_NAME)

/** 与 backend/rpc_server.py ALLOWED_METHODS 保持一致。 */
const BACKEND_METHODS = new Set([
  'ping', 'get_state', 'submit', 'job', 'jobs', 'audio', 'checkpoint_audio', 'save_upload',
  'delete_project', 'delete_stem', 'set_active_project', 'set_active_checkpoint', 'delete_model',
  'save_settings', 'audio_file', 'get_project', 'cleanup_tool_projects',
  'project_cover',
])
const NATIVE_METHODS = new Set([
  'pick_files', 'pick_folder', 'reveal', 'open_workspace', 'copy_text',
  'update_check', 'update_download', 'update_install',
  'window_minimize', 'window_toggle_maximize', 'window_close', 'window_is_maximized',
  'runtime_info', 'run_setup', 'setup_status',
])

const PICK_FILTERS = {
  audio: [
    { name: '音频 / 视频 / NCM', extensions: ['mp3', 'wav', 'flac', 'm4a', 'aac', 'ogg', 'opus', 'wma', 'ncm', 'mp4', 'mkv', 'mov', 'webm'] },
    { name: '所有文件', extensions: ['*'] },
  ],
  model: [
    { name: 'RVC 模型 / 索引 / 参考音频', extensions: ['pth', 'index', 'wav', 'mp3', 'flac', 'm4a', 'ogg', 'aac', 'opus', 'wma'] },
    { name: '所有文件', extensions: ['*'] },
  ],
  any: [{ name: '所有文件', extensions: ['*'] }],
}

// ---------------------------------------------------------------------------
// CLI 参数（dev 与 packaged 共用同一套）
// ---------------------------------------------------------------------------
function parseArgs(argv) {
  const out = {
    testJs: '',
    testWait: 3,
    testTimeout: 240,
    windowSize: '',
    headless: false,
    debug: false,
    qa: false,
    screenshotDir: '',
    dataDir: '',
    enginesDir: '',
    userDataDir: '',
    python: '',
    rpcScript: '',
    noPython: false,
    allowMultiple: false,
    printRuntime: false,
    appVersion: false,
    setupArgs: '',
  }
  const valueFlags = {
    '--test-js': 'testJs',
    '--test-wait': 'testWait',
    '--test-timeout': 'testTimeout',
    '--window-size': 'windowSize',
    '--screenshot': 'screenshotDir',
    '--data-dir': 'dataDir',
    '--engines-dir': 'enginesDir',
    '--user-data-dir': 'userDataDir',
    '--python': 'python',
    '--rpc-script': 'rpcScript',
    '--setup-args': 'setupArgs',
  }
  const boolFlags = {
    '--headless': 'headless',
    '--mc-debug': 'debug',
    '--qa': 'qa',
    '--no-python': 'noPython',
    '--allow-multiple-instances': 'allowMultiple',
    '--print-runtime': 'printRuntime',
    '--app-version': 'appVersion',
  }
  for (let i = 1; i < argv.length; i++) {
    let arg = String(argv[i])
    let inlineValue = null
    if (arg.startsWith('--')) {
      const eq = arg.indexOf('=')
      if (eq > 0) {
        inlineValue = arg.slice(eq + 1)
        arg = arg.slice(0, eq)
      }
    }
    if (Object.prototype.hasOwnProperty.call(valueFlags, arg)) {
      let v = inlineValue
      if (v === null) {
        v = i + 1 < argv.length ? String(argv[++i]) : ''
      }
      out[valueFlags[arg]] = v
      continue
    }
    if (Object.prototype.hasOwnProperty.call(boolFlags, arg)) {
      out[boolFlags[arg]] = true
    }
  }
  const wait = Number(out.testWait)
  out.testWait = Number.isFinite(wait) && wait >= 0 ? wait : 3
  const timeout = Number(out.testTimeout)
  out.testTimeout = Number.isFinite(timeout) && timeout > 0 ? timeout : 240
  return out
}

function parseWindowSize(raw) {
  const m = /^(\d{2,5})\s*[xX×]\s*(\d{2,5})$/.exec(String(raw || '').trim())
  if (!m) return null
  const width = parseInt(m[1], 10)
  const height = parseInt(m[2], 10)
  if (!Number.isFinite(width) || !Number.isFinite(height) || width < 400 || height < 300) return null
  return { width, height }
}

// 禁用 Chromium 双指捏合缩放（补充：setVisualZoomLevelLimits(1,1) + zoom-changed 复位）
try {
  app.commandLine.appendSwitch('disable-pinch')
} catch (_err) {
  /* ignore */
}

const opts = parseArgs(process.argv)
// --debug 会被 Electron/Node 自身当作已废弃的 node --debug 而拒绝（DEP0062，exit 9），
// 因此 Electron 实际收到的调试开关为 --mc-debug；`npm run electron:dev -- --debug` 与启动脚本会自动映射。
// 直接执行 Electron 二进制时请用 --mc-debug，或设 MUSIC_COVER_DEBUG=1。
if (process.env.MUSIC_COVER_DEBUG === '1') opts.debug = true
const WINDOW_SIZE_RAW = String(opts.windowSize || '').trim()
const WINDOW_SIZE = WINDOW_SIZE_RAW ? parseWindowSize(WINDOW_SIZE_RAW) : null
const WINDOW_SIZE_INVALID = Boolean(WINDOW_SIZE_RAW) && !WINDOW_SIZE
const INITIAL_WIDTH = WINDOW_SIZE ? Math.max(MIN_WIDTH, WINDOW_SIZE.width) : WIN_WIDTH
const INITIAL_HEIGHT = WINDOW_SIZE ? Math.max(MIN_HEIGHT, WINDOW_SIZE.height) : WIN_HEIGHT
const APP_DIR = app.getAppPath()
const PACKAGED = app.isPackaged

function expandPath(p) {
  const raw = String(p || '')
  if (!raw) return ''
  if (raw === '~') return os.homedir()
  if (raw.startsWith('~/') || raw.startsWith('~\\')) return path.join(os.homedir(), raw.slice(2))
  return raw
}

function resolveUserDataDir() {
  const fromCli = expandPath(opts.userDataDir || process.env.MUSIC_COVER_USER_DATA || '')
  if (fromCli) return path.resolve(fromCli)
  return path.join(app.getPath('appData'), APP_NAME)
}

const USER_DATA_DIR = resolveUserDataDir()
try {
  app.setPath('userData', USER_DATA_DIR)
  app.setPath('sessionData', USER_DATA_DIR)
} catch (err) {
  console.error(`[electron] 设置 userData 失败：${err && err.message ? err.message : err}`)
}

// 应用身份：Windows 任务栏分组/通知使用 AppUserModelID；macOS「关于」面板显示应用名/版本/版权（而非 Electron）
if (process.platform === 'win32') {
  try {
    app.setAppUserModelId(APP_ID)
  } catch (_err) {
    /* ignore */
  }
}
try {
  app.setAboutPanelOptions({
    applicationName: APP_NAME,
    applicationVersion: app.getVersion(),
    version: app.getVersion(),
    copyright: 'Copyright © 2026 Naiteiy · MusicCover Studio',
    credits: 'MusicCover Studio · 本地 AI 翻唱工作台',
    authors: ['Naiteiy'],
    iconPath: path.join(APP_DIR, 'build', 'icon.png'),
  })
} catch (_err) {
  /* ignore */
}

const DEV_FALLBACK_PYTHON = PACKAGED ? '' : path.join(APP_DIR, '..', 'envs', 'uvr')
const DATA_DIR = path.resolve(
  expandPath(opts.dataDir || process.env.MUSIC_COVER_DATA || (PACKAGED ? path.join(USER_DATA_DIR, 'workspace') : path.join(APP_DIR, 'workspace'))),
)
const ENGINES_DIR = path.resolve(
  expandPath(opts.enginesDir || process.env.MUSIC_COVER_ENGINES_DIR || (PACKAGED ? path.join(USER_DATA_DIR, 'engines') : path.join(APP_DIR, 'engines'))),
)
const LOGS_DIR = path.join(USER_DATA_DIR, 'logs')
const RPC_SCRIPT = path.resolve(expandPath(opts.rpcScript || process.env.MUSIC_COVER_RPC_SCRIPT || path.join(APP_DIR, 'backend', 'rpc_server.py')))
const SETUP_SCRIPT = path.join(APP_DIR, 'scripts', process.platform === 'win32' ? 'setup_windows.ps1' : 'setup_macos.sh')
const DIST_HTML = path.join(APP_DIR, 'web', 'dist', 'index.html')
const DIST_URL = pathToFileURL(DIST_HTML).href
const SCREENSHOT_DIR = path.resolve(expandPath(opts.screenshotDir || path.join(USER_DATA_DIR, 'screenshots')))
const PYTHON_EXPLICIT = expandPath(opts.python || process.env.MUSIC_COVER_PYTHON || '')
const NO_PYTHON = Boolean(opts.noPython || process.env.MUSIC_COVER_NO_PYTHON === '1')
const QA_MODE = Boolean(opts.testJs || opts.screenshotDir || opts.qa)
const READONLY_MODE = Boolean(opts.printRuntime || opts.appVersion)
const RPC_TIMEOUT_MS = (() => {
  const raw = Number(process.env.MUSIC_COVER_RPC_TIMEOUT_MS)
  return Number.isFinite(raw) && raw >= 1000 ? raw : 180000
})()

if (DEV_FALLBACK_PYTHON && PACKAGED) {
  // packaged 不探测 ../envs/uvr；保留常量仅为文档清晰
}

let win = null
let shuttingDown = false
let shutdownFinished = false
let qaFinished = false
// 缩放锁定：固定 100%（防止 Cmd/Ctrl +/-/0、滚轮/捏合缩放导致字体发虚）
let zoomBlockedCount = 0
let lastZoomInput = ''

// ---------------------------------------------------------------------------
// 日志与输出
// ---------------------------------------------------------------------------
function printLine(line) {
  try {
    fs.writeSync(1, `${String(line)}\n`)
  } catch (_err) {
    try {
      console.log(String(line))
    } catch (_e) {
      /* ignore */
    }
  }
}

function errMessage(err) {
  if (err && typeof err === 'object' && 'message' in err) return String(err.message || '操作失败')
  return String(err == null ? '操作失败' : err)
}

function appendElectronLog(text) {
  try {
    fs.mkdirSync(LOGS_DIR, { recursive: true })
    fs.appendFileSync(path.join(LOGS_DIR, 'electron.log'), `[${new Date().toISOString()}] ${text}\n`)
  } catch (_err) {
    /* ignore */
  }
}

function appendPythonLog(text) {
  try {
    fs.mkdirSync(LOGS_DIR, { recursive: true })
    const file = path.join(LOGS_DIR, 'python.log')
    try {
      if (fs.existsSync(file) && fs.statSync(file).size > MAX_PY_LOG_BYTES) fs.truncateSync(file, 0)
    } catch (_e) {
      /* ignore */
    }
    fs.appendFileSync(file, text)
  } catch (_err) {
    /* ignore */
  }
}

function sanitizeTail(text) {
  const cleaned = String(text || '')
    // eslint-disable-next-line no-control-regex
    .replace(/\x1b\[[0-9;?]*[A-Za-z]/g, '')
    .replace(/\r\n?/g, '\n')
    .replace(/\u0000/g, '')
  return cleaned.length > MAX_LOG_TAIL ? cleaned.slice(-MAX_LOG_TAIL) : cleaned
}

function truncateBigFile(file, limit) {
  try {
    if (fs.existsSync(file) && fs.statSync(file).size > limit) fs.truncateSync(file, 0)
  } catch (_err) {
    /* ignore */
  }
}

// ---------------------------------------------------------------------------
// Python 探测（CONTRACT_V2 §4）
//   MUSIC_COVER_PYTHON / --python（存在即可）→ <engines_dir>/app-venv → <engines_dir>/uvr-venv
//   → <app_dir>/engines/app-venv → <app_dir>/engines/uvr-venv → dev fallback ../envs/uvr
//   自动候选要求 `import ncmdump` 成功（v0.2 已移除旧版 Python 窗口依赖）。
// ---------------------------------------------------------------------------
let pythonCache = { at: 0, value: '' }

function invalidatePython() {
  pythonCache = { at: 0, value: '' }
}

function venvPython(base) {
  return process.platform === 'win32' ? path.join(base, 'Scripts', 'python.exe') : path.join(base, 'bin', 'python')
}

function autoPythonCandidates() {
  const seen = new Set()
  const out = []
  const add = (p) => {
    const abs = path.resolve(p)
    if (!seen.has(abs)) {
      seen.add(abs)
      out.push(abs)
    }
  }
  for (const base of [ENGINES_DIR, path.join(APP_DIR, 'engines')]) {
    add(venvPython(path.join(base, 'app-venv')))
    add(venvPython(path.join(base, 'uvr-venv')))
  }
  if (DEV_FALLBACK_PYTHON) add(venvPython(DEV_FALLBACK_PYTHON))
  return out
}

function isExecutableFile(p) {
  try {
    const st = fs.statSync(p)
    if (!st.isFile()) return false
    if (process.platform !== 'win32') fs.accessSync(p, fs.constants.X_OK)
    return true
  } catch (_err) {
    return false
  }
}

function probePython(py) {
  try {
    const res = spawnSync(py, ['-c', 'import ncmdump'], {
      cwd: APP_DIR,
      env: childEnv(),
      timeout: 10000,
      stdio: 'ignore',
      windowsHide: true,
    })
    return res.status === 0
  } catch (_err) {
    return false
  }
}

function detectPython(force = false) {
  if (NO_PYTHON) return ''
  const now = Date.now()
  if (!force && pythonCache.at && now - pythonCache.at < 1500) return pythonCache.value
  let found = ''
  if (PYTHON_EXPLICIT) {
    // 显式指定（--python / MUSIC_COVER_PYTHON）时只使用它；不存在则视为未找到，不回退自动探测。
    const explicit = path.resolve(expandPath(PYTHON_EXPLICIT))
    found = isExecutableFile(explicit) ? explicit : ''
    pythonCache = { at: now, value: found }
    return found
  }
  if (!found) {
    for (const cand of autoPythonCandidates()) {
      if (!isExecutableFile(cand)) continue
      if (probePython(cand)) {
        found = cand
        break
      }
    }
  }
  pythonCache = { at: now, value: found }
  return found
}

function runtimeInfo() {
  const py = NO_PYTHON ? '' : detectPython(false)
  return {
    python_found: Boolean(py),
    python: py || '',
    app_dir: APP_DIR,
    data_dir: DATA_DIR,
    engines_dir: ENGINES_DIR,
    setup_script: SETUP_SCRIPT,
    platform: process.platform,
  }
}

// ---------------------------------------------------------------------------
// 子进程环境（CONTRACT_V2 §4）
// ---------------------------------------------------------------------------
function childEnv() {
  const env = { ...process.env }
  delete env.ELECTRON_RUN_AS_NODE
  env.MUSIC_COVER_DATA = DATA_DIR
  env.MUSIC_COVER_ENGINES_DIR = ENGINES_DIR
  env.MUSIC_COVER_APP_DIR = APP_DIR
  env.MUSIC_COVER_SHELL = 'electron'
  env.PYTHONUNBUFFERED = '1'
  env.PYTHONUTF8 = '1'
  env.PYTHONIOENCODING = 'utf-8'
  // v0.2.7: never write __pycache__/*.pyc into the app bundle — it is inside the sealed
  // .app signature (Contents/Resources/app/backend), so a first real-bridge launch would
  // invalidate `codesign --verify` and could re-trigger Gatekeeper's "damaged" verdict.
  env.PYTHONDONTWRITEBYTECODE = '1'
  env.PYTORCH_ENABLE_MPS_FALLBACK = env.PYTORCH_ENABLE_MPS_FALLBACK || '1'
  env.OMP_NUM_THREADS = env.OMP_NUM_THREADS || '1'
  env.KMP_DUPLICATE_LIB_OK = env.KMP_DUPLICATE_LIB_OK || 'TRUE'
  if (process.platform === 'darwin') {
    // GUI 启动时 PATH 通常只有 /usr/bin:/bin:/usr/sbin:/sbin，补上 Homebrew 以便后端找到 ffmpeg 等
    const cur = String(env.PATH || '').split(':').filter(Boolean)
    for (const dir of ['/usr/local/bin', '/opt/homebrew/bin']) {
      if (!cur.includes(dir)) cur.unshift(dir)
    }
    env.PATH = cur.join(':')
  }
  for (const key of ['NO_PROXY', 'no_proxy']) {
    const parts = String(env[key] || '').split(',').map((s) => s.trim()).filter(Boolean)
    for (const host of ['localhost', '127.0.0.1', '::1']) {
      if (!parts.includes(host)) parts.push(host)
    }
    env[key] = parts.join(',')
  }
  return env
}

function sendTreeSignal(child, signal) {
  if (!child || !child.pid) return
  if (process.platform === 'win32') {
    try {
      spawnSync('taskkill', ['/PID', String(child.pid), '/T', '/F'], { windowsHide: true, stdio: 'ignore' })
    } catch (_err) {
      try {
        child.kill()
      } catch (_e) {
        /* ignore */
      }
    }
    return
  }
  try {
    process.kill(-child.pid, signal)
  } catch (_err) {
    try {
      child.kill(signal)
    } catch (_e) {
      /* ignore */
    }
  }
}

function killSpawnedTree(child, graceMs) {
  if (!child || child.exitCode !== null || child.killed) return Promise.resolve()
  return new Promise((resolve) => {
    let done = false
    const finish = () => {
      if (done) return
      done = true
      resolve()
    }
    child.once('exit', finish)
    sendTreeSignal(child, 'SIGTERM')
    const force = setTimeout(() => {
      if (!done) sendTreeSignal(child, 'SIGKILL')
    }, graceMs)
    const guard = setTimeout(() => {
      clearTimeout(force)
      finish()
    }, graceMs + 1200)
    child.once('exit', () => {
      clearTimeout(force)
      clearTimeout(guard)
    })
  })
}

// ---------------------------------------------------------------------------
// Python RPC（stdio 逐行 JSON：{"id":1,"method":"get_state","args":[]}）
// ---------------------------------------------------------------------------
const rpcPending = new Map()
let rpcChild = null
let rpcStarting = null
let rpcBuffer = ''
let rpcNextId = 1
let rpcStderrTail = ''
let rpcLogStream = null

function appendPythonStream(text) {
  rpcStderrTail = (rpcStderrTail + text).slice(-4000)
  try {
    fs.mkdirSync(LOGS_DIR, { recursive: true })
    const file = path.join(LOGS_DIR, 'python.log')
    if (!rpcLogStream) {
      truncateBigFile(file, MAX_PY_LOG_BYTES)
      rpcLogStream = fs.createWriteStream(file, { flags: 'a' })
      rpcLogStream.on('error', () => {})
    }
    rpcLogStream.write(text)
  } catch (_err) {
    /* ignore */
  }
}

function rejectAllPending(message) {
  for (const [id, entry] of rpcPending) {
    if (entry.timer) clearTimeout(entry.timer)
    rpcPending.delete(id)
    try {
      entry.reject(new Error(message))
    } catch (_err) {
      /* ignore */
    }
  }
}

function onRpcStdout(chunk) {
  rpcBuffer += chunk
  let idx
  while ((idx = rpcBuffer.indexOf('\n')) >= 0) {
    const line = rpcBuffer.slice(0, idx).trim()
    rpcBuffer = rpcBuffer.slice(idx + 1)
    if (!line) continue
    let msg
    try {
      msg = JSON.parse(line)
    } catch (_err) {
      appendPythonLog(`[electron] 忽略无法解析的 RPC 输出：${line.slice(0, 300)}\n`)
      continue
    }
    if (!msg || typeof msg !== 'object') continue
    const entry = rpcPending.get(msg.id)
    if (!entry) continue
    rpcPending.delete(msg.id)
    if (entry.timer) clearTimeout(entry.timer)
    if (msg.ok === true) {
      entry.resolve(msg.result === undefined ? null : msg.result)
    } else {
      const error = typeof msg.error === 'string' && msg.error.trim() ? msg.error.trim() : '后端处理失败'
      entry.reject(new Error(error))
    }
  }
}

function onRpcExit(child, code, signal) {
  if (rpcChild !== child) return
  rpcChild = null
  rpcBuffer = ''
  const how = code !== null && code !== undefined ? `code=${code}` : `signal=${signal || 'unknown'}`
  if (!shuttingDown) appendPythonLog(`\n[electron] Python 后端退出（${how}）\n`)
  const tail = rpcStderrTail.trim().slice(-700)
  rejectAllPending(`Python 后端已退出（${how}）${tail ? `：${tail}` : ''}`)
}

function startRpc() {
  if (rpcChild) return Promise.resolve()
  if (rpcStarting) return rpcStarting
  const py = detectPython(true)
  if (!py) {
    return Promise.reject(
      new Error('未找到 Python 运行环境：请先在「设置 → 运行环境」安装/修复运行环境，或手动运行 scripts/setup_macos.sh（Windows：scripts\\setup_windows.ps1）。'),
    )
  }
  if (!fs.existsSync(RPC_SCRIPT)) {
    return Promise.reject(new Error(`找不到后端入口：${RPC_SCRIPT}。请确认应用文件完整（backend/rpc_server.py）。`))
  }
  const args = ['-u', RPC_SCRIPT]
  if (opts.debug) args.push('--debug')
  let child
  try {
    child = spawn(py, args, {
      cwd: APP_DIR,
      env: childEnv(),
      stdio: ['pipe', 'pipe', 'pipe'],
      detached: process.platform !== 'win32',
      windowsHide: true,
    })
  } catch (err) {
    return Promise.reject(new Error(`无法启动 Python 后端：${errMessage(err)}`))
  }
  rpcChild = child
  rpcBuffer = ''
  rpcStderrTail = ''
  child.stdout.setEncoding('utf8')
  child.stdout.on('data', onRpcStdout)
  child.stdout.on('error', (err) => appendPythonLog(`[electron] Python stdout 错误：${errMessage(err)}\n`))
  child.stderr.setEncoding('utf8')
  child.stderr.on('data', (chunk) => appendPythonStream(chunk))
  child.stderr.on('error', (err) => appendPythonLog(`[electron] Python stderr 错误：${errMessage(err)}\n`))
  if (child.stdin) {
    child.stdin.on('error', (err) => {
      // 子进程崩溃瞬间写入会触发 EPIPE；记录即可，pending 由 exit 统一 reject
      appendPythonLog(`[electron] Python stdin 错误：${errMessage(err)}\n`)
    })
  }
  child.on('error', (err) => {
    appendPythonLog(`[electron] Python 后端进程错误：${errMessage(err)}\n`)
    if (rpcChild === child) {
      rpcChild = null
      rejectAllPending(`Python 后端启动失败：${errMessage(err)}`)
    }
  })
  child.on('exit', (code, signal) => onRpcExit(child, code, signal))
  rpcStarting = new Promise((resolve, reject) => {
    let settled = false
    child.once('spawn', () => {
      if (settled) return
      settled = true
      resolve()
    })
    child.once('error', (err) => {
      if (settled) return
      settled = true
      reject(new Error(`无法启动 Python 后端：${errMessage(err)}`))
    })
  })
    .then(() => {
      rpcStarting = null
    })
    .catch((err) => {
      rpcStarting = null
      if (rpcChild === child) rpcChild = null
      throw err
    })
  return rpcStarting
}

async function terminateRpc() {
  const child = rpcChild
  if (!child) return
  try {
    child.stdin.end()
  } catch (_err) {
    /* ignore */
  }
  await killSpawnedTree(child, 3000)
  if (rpcChild === child) rpcChild = null
}

async function requestRpc(method, args) {
  if (typeof method !== 'string' || !BACKEND_METHODS.has(method)) {
    throw new Error(`不允许的后端方法：${String(method)}`)
  }
  if (!Array.isArray(args)) throw new Error('后端调用参数必须是数组')
  for (const value of args) {
    const t = typeof value
    if (t === 'function' || t === 'symbol' || t === 'bigint') throw new Error('后端调用参数无法序列化')
  }
  await startRpc()
  const child = rpcChild
  if (!child || !child.stdin || child.stdin.destroyed) {
    throw new Error('Python 后端未就绪，请稍后重试')
  }
  const id = rpcNextId++
  let payload
  try {
    payload = JSON.stringify({ id, method, args })
  } catch (err) {
    throw new Error(`后端调用参数无法序列化：${errMessage(err)}`)
  }
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => {
      if (rpcPending.has(id)) {
        rpcPending.delete(id)
        reject(new Error(`后端请求超时：${method}（${Math.round(RPC_TIMEOUT_MS / 1000)} 秒）`))
      }
    }, RPC_TIMEOUT_MS)
    if (typeof timer.unref === 'function') timer.unref()
    rpcPending.set(id, { resolve, reject, timer, method })
    try {
      child.stdin.write(`${payload}\n`, 'utf8', (err) => {
        if (!err) return
        if (rpcPending.has(id)) {
          rpcPending.delete(id)
          clearTimeout(timer)
          reject(new Error(`向后端发送请求失败：${errMessage(err)}`))
        }
      })
    } catch (err) {
      if (rpcPending.has(id)) {
        rpcPending.delete(id)
        clearTimeout(timer)
      }
      reject(new Error(`向后端发送请求失败：${errMessage(err)}`))
    }
  })
}

// ---------------------------------------------------------------------------
// 运行环境安装（run_setup / setup_status）
// ---------------------------------------------------------------------------
let setupProc = null
let setupState = 'idle'
let setupTail = ''

function setupLogPath() {
  return path.join(LOGS_DIR, 'setup.log')
}

function appendSetupLog(text) {
  try {
    fs.mkdirSync(LOGS_DIR, { recursive: true })
    fs.appendFileSync(setupLogPath(), text)
  } catch (_err) {
    /* ignore */
  }
}

function splitSetupArgs(raw) {
  return String(raw || '')
    .trim()
    .split(/\s+/)
    .filter(Boolean)
}

function setupStatus() {
  return { state: setupState, tail: sanitizeTail(setupTail) }
}

async function runSetup() {
  if (setupProc || setupState === 'running') {
    return { started: false, message: '运行环境安装已在进行中，请稍候。' }
  }
  if (!fs.existsSync(SETUP_SCRIPT)) {
    return { started: false, message: `找不到安装脚本：${SETUP_SCRIPT}` }
  }
  try {
    fs.mkdirSync(LOGS_DIR, { recursive: true })
    fs.writeFileSync(setupLogPath(), '')
  } catch (_err) {
    /* ignore */
  }
  // issue #1（v0.2.3，本地候选）：安装/修复运行环境默认同时下载缺失模型（约 1.5 GB；RVC 预训练约 780 MB）。
  //   macOS 追加 --with-models，Windows 追加 -WithModels；模型下载失败不会让整个安装失败（脚本 warn 后继续、退出码 0），
  //   仍缺的模型可在「设置 → 缺失依赖」一键重试（或设置代理后重试）。
  // 仅 QA 模式允许追加安装参数（普通运行时忽略，避免意外改变安装行为）；QA extra 仍追加在固定参数之后。
  const extra = splitSetupArgs(QA_MODE ? opts.setupArgs || process.env.MUSIC_COVER_SETUP_ARGS || '' : '')
  let cmd
  let args
  if (process.platform === 'win32') {
    cmd = 'powershell.exe'
    args = ['-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', SETUP_SCRIPT, '-EnginesDir', ENGINES_DIR, '-Yes', '-WithModels']
  } else {
    cmd = 'bash'
    args = [SETUP_SCRIPT, '--engines-dir', ENGINES_DIR, '--yes', '--with-models']
  }
  args = args.concat(extra)
  setupState = 'running'
  setupTail = ''
  const quoted = args.map((a) => (/[\s"'\\]/.test(a) ? JSON.stringify(a) : a)).join(' ')
  appendSetupLog(`[electron] 运行环境安装开始 ${new Date().toISOString()}\n[electron] ${cmd} ${quoted}\n\n`)

  // 安装/修复前先停掉正在运行的后端，避免占用 venv 文件（完成后下次 RPC 会惰性拉起新环境）。
  if (rpcChild) {
    try {
      await terminateRpc()
    } catch (_err) {
      /* ignore */
    }
  }
  const env = childEnv()
  env.MUSIC_COVER_NONINTERACTIVE = '1'
  env.MUSIC_COVER_ENGINES_DIR = ENGINES_DIR
  env.MUSIC_COVER_DATA = DATA_DIR
  let child
  try {
    child = spawn(cmd, args, {
      cwd: APP_DIR,
      env,
      stdio: ['ignore', 'pipe', 'pipe'],
      detached: process.platform !== 'win32',
      windowsHide: true,
    })
  } catch (err) {
    const msg = `无法启动安装脚本：${errMessage(err)}`
    appendSetupLog(`\n[electron] ${msg}\n`)
    setupTail = `${msg}\n`
    setupState = 'error'
    return { started: false, message: msg }
  }
  setupProc = child
  const onChunk = (chunk) => {
    const text = chunk.toString('utf8')
    setupTail = (setupTail + text).slice(-MAX_SETUP_TAIL_BUFFER)
    appendSetupLog(text)
  }
  child.stdout.on('data', onChunk)
  child.stderr.on('data', onChunk)
  child.on('error', (err) => {
    if (setupProc !== child) return
    setupProc = null
    const msg = `\n[electron] 安装脚本启动失败：${errMessage(err)}\n`
    appendSetupLog(msg)
    setupTail = (setupTail + msg).slice(-MAX_SETUP_TAIL_BUFFER)
    setupState = 'error'
    invalidatePython()
  })
  child.on('exit', (code, signal) => {
    if (setupProc !== child) return
    setupProc = null
    const ok = code === 0
    const msg = `\n[electron] 安装脚本结束：${ok ? '成功' : '失败'}（code=${code}${signal ? ` signal=${signal}` : ''}）\n`
    appendSetupLog(msg)
    setupTail = (setupTail + msg).slice(-MAX_SETUP_TAIL_BUFFER)
    setupState = ok ? 'done' : 'error'
    invalidatePython()
  })
  return { started: true }
}

async function terminateSetup() {
  const child = setupProc
  if (!child) return
  setupProc = null
  appendSetupLog('\n[electron] 应用退出：终止安装脚本\n')
  await killSpawnedTree(child, 2000)
}

// ---------------------------------------------------------------------------
// 原生方法实现
// ---------------------------------------------------------------------------
function randomHex(bytes) {
  return cryptoRandomHex(bytes)
}

function cryptoRandomHex(bytes) {
  try {
    return require('node:crypto').randomBytes(bytes).toString('hex')
  } catch (_err) {
    return Math.random().toString(16).slice(2, 2 + bytes * 2).padEnd(bytes * 2, '0')
  }
}

function sanitizeFileName(name) {
  // eslint-disable-next-line no-control-regex
  let n = String(name || '').replace(/[\\/:*?"<>|\u0000-\u001f]/g, '_').trim()
  if (!n || n === '.' || n === '..') n = 'file'
  if (n.length > 160) {
    const ext = path.extname(n).slice(0, 16)
    n = n.slice(0, 160 - ext.length) + ext
  }
  return n
}

/** 把对话框选中的本机文件复制到 WORKSPACE/uploads/picked_<ts>_<rand>/<原名>，返回工作区内路径。 */
async function stagePickedFiles(filePaths) {
  if (!filePaths || filePaths.length === 0) return []
  await fsp.mkdir(path.join(DATA_DIR, 'uploads'), { recursive: true })
  const dir = path.join(DATA_DIR, 'uploads', `picked_${Date.now()}_${randomHex(4)}`)
  await fsp.mkdir(dir, { recursive: true })
  const out = []
  try {
    for (const raw of filePaths) {
      const source = path.resolve(String(raw))
      let st
      try {
        st = await fsp.stat(source)
      } catch (_err) {
        throw new Error(`文件不存在或无法读取：${source}`)
      }
      if (!st.isFile()) throw new Error(`只能选择文件：${source}`)
      const base = sanitizeFileName(path.basename(source))
      let dest = path.join(dir, base)
      let n = 1
      while (fs.existsSync(dest)) {
        const ext = path.extname(base)
        const stem = base.slice(0, base.length - ext.length)
        dest = path.join(dir, `${stem}-${n}${ext}`)
        n++
      }
      try {
        await fsp.copyFile(source, dest)
      } catch (err) {
        throw new Error(`复制所选文件失败：${base}（${errMessage(err)}）`)
      }
      out.push(dest)
    }
  } catch (err) {
    // 中途失败：清理本次已创建的 staging 目录，避免残留半份文件
    try {
      await fsp.rm(dir, { recursive: true, force: true })
    } catch (_e) {
      /* ignore */
    }
    throw err
  }
  return out
}

async function handlePickFiles(args) {
  const rawKind = args.length > 0 && args[0] != null ? String(args[0]) : 'audio'
  const kind = rawKind === '' ? 'audio' : rawKind
  if (!Object.prototype.hasOwnProperty.call(PICK_FILTERS, kind)) {
    throw new Error(`pick_files 不支持的类型：${kind}（可用：audio / model / any）`)
  }
  if (!win || win.isDestroyed()) throw new Error('窗口不可用')
  const title = kind === 'model' ? '选择 RVC 模型 / 索引 / 参考音频' : kind === 'any' ? '选择文件' : '选择音频文件'
  const result = await dialog.showOpenDialog(win, {
    title,
    properties: ['openFile', 'multiSelections'],
    filters: PICK_FILTERS[kind],
  })
  if (result.canceled || !result.filePaths || result.filePaths.length === 0) return []
  return stagePickedFiles(result.filePaths)
}

async function handlePickFolder() {
  if (!win || win.isDestroyed()) throw new Error('窗口不可用')
  const result = await dialog.showOpenDialog(win, {
    title: '选择文件夹',
    properties: ['openDirectory', 'createDirectory'],
  })
  if (result.canceled || !result.filePaths || result.filePaths.length === 0) return null
  return path.resolve(result.filePaths[0])
}

async function handleReveal(args) {
  const raw = args[0]
  if (typeof raw !== 'string' || !raw.trim()) throw new Error('reveal 需要文件路径')
  const candidates = revealCandidates(expandPath(raw), DATA_DIR)
  for (const target of candidates) {
    // Accept paths inside DATA_DIR / ENGINES_DIR either lexically or via realpath
    // (the workspace/engines dirs may be symlinks; the Python backend returns real paths).
    if (!isInsideDir(target, DATA_DIR) && !isInsideDir(target, ENGINES_DIR)) continue
    try {
      // QA hook: automated tests can skip actually activating Finder.
      if (process.env.MC_REVEAL_DRY !== '1') shell.showItemInFolder(target)
      return true
    } catch (_err) {
      return false
    }
  }
  return false
}

async function handleCopyText(args) {
  const text = args[0]
  if (typeof text !== 'string' || !text) throw new Error('copy_text 需要文本')
  clipboard.writeText(text)
  return true
}

// ---------------------------------------------------------------------------
// v0.2.8: in-app updater (GitHub Releases + one-click upgrade)
// ---------------------------------------------------------------------------
let updateInfoCache = null
let updateStagedCache = null

function updateFeedOverride() {
  return String(process.env.MC_UPDATE_FEED || '').trim()
}
function updateCurrentVersion() {
  // QA hook: MC_UPDATE_CURRENT_VERSION lets tests pretend to run an older build.
  return String(process.env.MC_UPDATE_CURRENT_VERSION || app.getVersion() || '').trim()
}
function updateFetch() {
  return (url, init) => net.fetch(url, init)
}
function sendUpdateProgress(ev) {
  try {
    if (win && !win.isDestroyed()) win.webContents.send('mc:update-progress', ev)
  } catch (_err) {
    /* ignore */
  }
}

async function handleUpdateCheck() {
  const override = Boolean(updateFeedOverride())
  const feedUrl = updateFeedOverride() || updater.DEFAULT_FEED_URL
  const info = await updater.checkForUpdate({
    current: updateCurrentVersion(),
    feedUrl,
    override,
    fetchImpl: updateFetch(),
    platform: process.platform,
    arch: process.arch,
  })
  updateInfoCache = info
  updateStagedCache = null
  return info
}

async function handleUpdateDownload() {
  const info = updateInfoCache
  if (!info || !info.hasUpdate || !info.asset) throw new Error('没有可用的更新包')
  const override = Boolean(updateFeedOverride())
  const staged = await updater.downloadAndStage({
    info,
    fetchImpl: updateFetch(),
    onProgress: sendUpdateProgress,
    override,
    platform: process.platform,
    workRoot: path.join(os.tmpdir(), 'MusicCoverStudio-update'),
  })
  updateStagedCache = staged
  return {
    ok: true,
    version: info.latest,
    assetName: info.asset.name,
    kind: info.asset.kind || '',
    sha256: staged.sha256 || '',
    verified: staged.verified !== false,
    dry: false,
  }
}

async function handleUpdateInstall() {
  const info = updateInfoCache
  const staged = updateStagedCache
  if (!info || !staged) throw new Error('更新尚未下载完成，请重试')
  const dry = process.env.MC_UPDATE_INSTALL_DRY === '1'
  const relaunch = process.env.MC_UPDATE_RELAUNCH !== '0'
  const appPathOverride = String(process.env.MC_UPDATE_APP_PATH || '').trim()
  const appPath = appPathOverride || updater.defaultAppPath(process.platform, process.execPath)
  const res = await updater.installUpdate({
    staged,
    info,
    platform: process.platform,
    pid: process.pid,
    relaunch,
    appPath,
    exeName: path.basename(process.execPath),
    logFile: path.join(LOGS_DIR, 'update.log'),
    dry,
  })
  if (!dry) {
    sendUpdateProgress({ phase: 'installing', message: '正在安装更新并重启…', percent: 100 })
    setTimeout(() => {
      shutdownAndExit(0)
    }, 700)
  }
  return { ok: true, dry, version: info.latest, ...res }
}

async function handleOpenWorkspace() {
  try {
    await fsp.mkdir(DATA_DIR, { recursive: true })
    const err = await shell.openPath(DATA_DIR)
    return err === ''
  } catch (_err) {
    return false
  }
}

async function dispatchNative(method, args) {
  switch (method) {
    case 'pick_files':
      return handlePickFiles(args)
    case 'pick_folder':
      return handlePickFolder()
    case 'reveal':
      return handleReveal(args)
    case 'copy_text':
      return handleCopyText(args)
    case 'update_check':
      return handleUpdateCheck()
    case 'update_download':
      return handleUpdateDownload()
    case 'update_install':
      return handleUpdateInstall()
    case 'open_workspace':
      return handleOpenWorkspace()
    case 'window_minimize': {
      if (win && !win.isDestroyed()) win.minimize()
      return true
    }
    case 'window_toggle_maximize': {
      if (!win || win.isDestroyed()) return false
      if (win.isMaximized()) win.unmaximize()
      else win.maximize()
      return win.isMaximized()
    }
    case 'window_is_maximized':
      return Boolean(win && !win.isDestroyed() && win.isMaximized())
    case 'window_close': {
      if (win && !win.isDestroyed()) {
        const target = win
        setImmediate(() => {
          try {
            if (!target.isDestroyed()) target.close()
          } catch (_err) {
            /* ignore */
          }
        })
      }
      return true
    }
    case 'runtime_info':
      return runtimeInfo()
    case 'run_setup':
      return runSetup()
    case 'setup_status':
      return setupStatus()
    default:
      throw new Error(`未知原生方法：${String(method)}`)
  }
}

// ---------------------------------------------------------------------------
// QA 截图
// ---------------------------------------------------------------------------
function sanitizeShotName(name) {
  let s = String(name == null ? 'shot' : name)
    .trim()
    .replace(/[^A-Za-z0-9._-]+/g, '_')
    .replace(/^\.+/, '')
    .slice(0, 100)
  if (!s) s = 'shot'
  return s
}

async function capturePageTo(dir, name) {
  const targetDir = path.resolve(expandPath(dir))
  await fsp.mkdir(targetDir, { recursive: true })
  if (!win || win.isDestroyed()) throw new Error('窗口不可用，无法截图')
  const image = await win.webContents.capturePage()
  if (!image || image.isEmpty()) throw new Error('截图失败：页面尚未渲染出画面')
  const safe = sanitizeShotName(name)
  const file = path.join(targetDir, safe.endsWith('.png') ? safe : `${safe}.png`)
  await fsp.writeFile(file, image.toPNG())
  return file
}

// ---------------------------------------------------------------------------
// IPC 安全校验与注册
// ---------------------------------------------------------------------------
function isAppUrl(url) {
  try {
    const parsed = new URL(String(url || ''))
    if (parsed.protocol !== 'file:') return false
    if (parsed.host !== '') return false
    const expected = new URL(DIST_URL)
    return parsed.pathname === expected.pathname
  } catch (_err) {
    return false
  }
}

function isTrustedEvent(event) {
  if (!win || win.isDestroyed()) return false
  try {
    if (event.sender !== win.webContents) return false
    const frame = event.senderFrame
    if (frame) {
      if (frame.parent) return false
      if (!isAppUrl(frame.url)) return false
    } else if (!isAppUrl(event.sender.getURL())) {
      return false
    }
    return true
  } catch (_err) {
    return false
  }
}

function okEnvelope(result) {
  return { ok: true, result: result === undefined ? null : result }
}

function failEnvelope(err) {
  return { ok: false, error: errMessage(err) }
}

function registerIpc() {
  ipcMain.on('mc:bootstrap', (event) => {
    // preload 阶段 getURL() 可能还是空/about:blank，因此这里只校验 sender 是否为主窗口；
    // 其他 IPC 在页面加载完成后才调用，使用更严格的 isTrustedEvent（含 URL 校验）。
    const trusted = !win || event.sender === win.webContents
    event.returnValue = trusted
      ? {
          version: app.getVersion(),
          platform: process.platform,
          versions: {
            electron: process.versions.electron || '',
            chrome: process.versions.chrome || '',
            node: process.versions.node || '',
            app: app.getVersion(),
          },
          qa: QA_MODE,
        }
      : { version: app.getVersion(), platform: process.platform, versions: {}, qa: false }
  })

  ipcMain.handle('mc:rpc', async (event, method, args) => {
    try {
      if (!isTrustedEvent(event)) throw new Error('未授权的调用来源')
      return okEnvelope(await requestRpc(method, args))
    } catch (err) {
      return failEnvelope(err)
    }
  })

  ipcMain.handle('mc:native', async (event, method, args) => {
    try {
      if (!isTrustedEvent(event)) throw new Error('未授权的调用来源')
      if (typeof method !== 'string' || !NATIVE_METHODS.has(method)) throw new Error(`不允许的原生方法：${String(method)}`)
      if (!Array.isArray(args)) throw new Error('原生调用参数必须是数组')
      return okEnvelope(await dispatchNative(method, args))
    } catch (err) {
      return failEnvelope(err)
    }
  })

  ipcMain.handle('mc:qa-shot', async (event, name) => {
    try {
      if (!QA_MODE) throw new Error('QA 截图仅在 --test-js / --screenshot / --qa 模式下可用')
      if (!isTrustedEvent(event)) throw new Error('未授权的调用来源')
      return okEnvelope(await capturePageTo(SCREENSHOT_DIR, name))
    } catch (err) {
      return failEnvelope(err)
    }
  })

  ipcMain.handle('mc:qa-info', async (event) => {
    try {
      if (!QA_MODE) throw new Error('QA 信息仅在 --test-js / --screenshot / --qa 模式下可用')
      if (!isTrustedEvent(event)) throw new Error('未授权的调用来源')
      if (!win || win.isDestroyed()) throw new Error('窗口不可用')
      const bounds = win.getBounds()
      const content = win.getContentBounds()
      let displayScaleFactor = null
      try {
        displayScaleFactor = require('electron').screen.getPrimaryDisplay().scaleFactor
      } catch (_err) {
        displayScaleFactor = null
      }
      let menuLabels = []
      try {
        const appMenu = Menu.getApplicationMenu()
        if (appMenu && Array.isArray(appMenu.items)) menuLabels = appMenu.items.map((item) => String(item.label || ''))
      } catch (_err) {
        menuLabels = []
      }
      return okEnvelope({
        zoomFactor: win.webContents.getZoomFactor(),
        window: { width: bounds.width, height: bounds.height, x: bounds.x, y: bounds.y },
        content: { width: content.width, height: content.height },
        maximized: win.isMaximized(),
        fullScreen: win.isFullScreen(),
        displayScaleFactor,
        zoomBlockedCount,
        lastZoomInput,
        appName: app.getName(),
        appVersion: app.getVersion(),
        appId: APP_ID,
        packaged: PACKAGED,
        menuLabels,
        menuFirstLabel: menuLabels[0] || '',
      })
    } catch (err) {
      return failEnvelope(err)
    }
  })

  ipcMain.handle('mc:qa-zoom', async (event, action) => {
    try {
      if (!QA_MODE) throw new Error('QA 缩放测试仅在 --test-js / --screenshot / --qa 模式下可用')
      if (!isTrustedEvent(event)) throw new Error('未授权的调用来源')
      if (!win || win.isDestroyed()) throw new Error('窗口不可用')
      const act = String(action == null ? '' : action).toLowerCase()
      const keyMap = {
        in: { keyCode: '=', key: '=' },
        out: { keyCode: '-', key: '-' },
        reset: { keyCode: '0', key: '0' },
      }
      if (!Object.prototype.hasOwnProperty.call(keyMap, act)) {
        throw new Error(`triggerZoom 不支持的动作：${String(action)}（可用 in / out / reset）`)
      }
      const modifiers = [process.platform === 'darwin' ? 'meta' : 'control']
      const km = keyMap[act]
      const before = { zoomFactor: win.webContents.getZoomFactor(), zoomBlockedCount }
      try {
        win.webContents.sendInputEvent({ type: 'keyDown', keyCode: km.keyCode, key: km.key, modifiers })
        win.webContents.sendInputEvent({ type: 'keyUp', keyCode: km.keyCode, key: km.key, modifiers })
      } catch (_err) {
        /* ignore */
      }
      await new Promise((resolve) => setTimeout(resolve, 200))
      enforceZoom()
      return okEnvelope({
        action: act,
        before,
        after: {
          zoomFactor: win.webContents.getZoomFactor(),
          zoomBlockedCount,
          lastZoomInput,
          window: (() => {
            const b = win.getBounds()
            return { width: b.width, height: b.height }
          })(),
        },
      })
    } catch (err) {
      return failEnvelope(err)
    }
  })

  ipcMain.handle('mc:qa-resize', async (event, width, height) => {
    try {
      if (!QA_MODE) throw new Error('QA 调整窗口仅在 --test-js / --screenshot / --qa 模式下可用')
      if (!isTrustedEvent(event)) throw new Error('未授权的调用来源')
      if (!win || win.isDestroyed()) throw new Error('窗口不可用')
      const w = Number(width)
      const h = Number(height)
      if (!Number.isFinite(w) || !Number.isFinite(h)) throw new Error('resize 需要数字宽高')
      const nw = Math.max(MIN_WIDTH, Math.round(w))
      const nh = Math.max(MIN_HEIGHT, Math.round(h))
      win.setSize(nw, nh)
      enforceZoom()
      return okEnvelope({ width: nw, height: nh, maximized: win.isMaximized() })
    } catch (err) {
      return failEnvelope(err)
    }
  })
}

// ---------------------------------------------------------------------------
// 安全：导航 / 新窗口 / webview / 权限
// ---------------------------------------------------------------------------
function openExternalIfSafe(url) {
  try {
    const parsed = new URL(String(url || ''))
    if (parsed.protocol === 'https:' || parsed.protocol === 'http:') {
      shell.openExternal(parsed.toString()).catch(() => {})
    }
  } catch (_err) {
    /* ignore */
  }
}

function registerSecurity() {
  try {
    session.defaultSession.setPermissionRequestHandler((_wc, _permission, callback) => callback(false))
    session.defaultSession.setPermissionCheckHandler(() => false)
  } catch (_err) {
    /* ignore */
  }
  app.on('web-contents-created', (_event, contents) => {
    contents.setWindowOpenHandler(({ url }) => {
      openExternalIfSafe(url)
      return { action: 'deny' }
    })
    contents.on('will-navigate', (event, url) => {
      if (!isAppUrl(url)) {
        event.preventDefault()
        openExternalIfSafe(url)
      }
    })
    contents.on('will-redirect', (event, url) => {
      if (!isAppUrl(url)) {
        event.preventDefault()
        openExternalIfSafe(url)
      }
    })
    contents.on('will-attach-webview', (event) => {
      event.preventDefault()
    })
  })
}

// ---------------------------------------------------------------------------
// 菜单（macOS 自定义应用菜单：首项固定 MusicCover Studio，覆盖 Electron 默认菜单；保留编辑/窗口/帮助）
// 生产非 debug 不提供 devtools/reload；不挂任何页面缩放 role（缩放由 before-input-event 锁定 100%）
// ---------------------------------------------------------------------------
function openLocalDoc(relPath) {
  try {
    const target = path.join(APP_DIR, 'docs', relPath)
    if (!fs.existsSync(target)) return
    const ret = shell.openPath(target)
    if (ret && typeof ret.catch === 'function') ret.catch(() => {})
  } catch (_err) {
    /* ignore */
  }
}

function toggleWindowMaximize() {
  try {
    if (!win || win.isDestroyed()) return
    if (win.isMaximized()) win.unmaximize()
    else win.maximize()
  } catch (_err) {
    /* ignore */
  }
}

function applyMenu() {
  try {
    if (process.platform === 'darwin') {
      const template = [
        {
          // 菜单栏首项（应用菜单）必须显示 MusicCover Studio；覆盖 Electron 默认菜单（dev 也不再显示 Electron）
          label: APP_NAME,
          submenu: [
            { role: 'about', label: `关于 ${APP_NAME}` },
            { type: 'separator' },
            { role: 'hide', label: `隐藏 ${APP_NAME}` },
            { role: 'hideOthers', label: '隐藏其他' },
            { role: 'unhide', label: '全部显示' },
            { type: 'separator' },
            { role: 'quit', label: `退出 ${APP_NAME}` },
          ],
        },
        {
          label: '编辑',
          submenu: [
            { role: 'undo', label: '撤销' },
            { role: 'redo', label: '重做' },
            { type: 'separator' },
            { role: 'cut', label: '剪切' },
            { role: 'copy', label: '复制' },
            { role: 'paste', label: '粘贴' },
            { role: 'selectAll', label: '全选' },
          ],
        },
        {
          label: '窗口',
          submenu: [
            { role: 'minimize', label: '最小化' },
            // 注意：这里不用 role:'zoom'（避免与页面缩放混淆/被自动化误判）；改为切换窗口最大化
            { label: '缩放窗口', click: toggleWindowMaximize },
            { type: 'separator' },
            { role: 'front', label: '前置全部窗口' },
          ],
        },
        {
          role: 'help',
          label: '帮助',
          submenu: [
            { label: '安装指南', click: () => openLocalDoc('INSTALL.md') },
            { label: '架构与开发说明', click: () => openLocalDoc('ELECTRON.md') },
            { type: 'separator' },
            {
              label: `关于 ${APP_NAME}`,
              click: () => {
                try {
                  app.showAboutPanel()
                } catch (_err) {
                  /* ignore */
                }
              },
            },
          ],
        },
      ]
      if (opts.debug) {
        template.push({
          label: '视图',
          submenu: [
            { role: 'reload', label: '重新加载' },
            { role: 'toggleDevTools', label: '开发者工具' },
          ],
        })
      }
      Menu.setApplicationMenu(Menu.buildFromTemplate(template))
    } else {
      // Windows/Linux：frame:false 自绘标题栏，不显示系统菜单栏；任务栏/进程名由 productName（打包）/ app.setName 决定
      Menu.setApplicationMenu(null)
    }
  } catch (err) {
    appendElectronLog(`applyMenu 失败：${errMessage(err)}`)
  }
}

// ---------------------------------------------------------------------------
// 缩放锁定（V2-24：保持 100%，不强制 device scale factor，保持高 DPI）
// ---------------------------------------------------------------------------
const ZOOM_KEYS = new Set(['+', '=', '-', '_', '0'])
const ZOOM_CODES = new Set(['Equal', 'Minus', 'Digit0', 'NumpadAdd', 'NumpadSubtract', 'Numpad0', 'NumpadEqual'])

function isZoomShortcutInput(input) {
  if (!input || input.type !== 'keyDown') return false
  if (!(input.control || input.meta)) return false
  return ZOOM_KEYS.has(input.key) || ZOOM_CODES.has(input.code)
}

function enforceZoom() {
  if (!win || win.isDestroyed()) return
  try {
    win.webContents.setZoomFactor(1)
  } catch (_err) {
    /* ignore */
  }
  try {
    const p = win.webContents.setVisualZoomLevelLimits(1, 1)
    if (p && typeof p.catch === 'function') p.catch(() => {})
  } catch (_err) {
    /* ignore */
  }
}

// ---------------------------------------------------------------------------
// 窗口与 QA 流程
// ---------------------------------------------------------------------------
function createWindow() {
  const isMac = process.platform === 'darwin'
  const iconPath = path.join(APP_DIR, 'build', 'icon.png')
  const windowOptions = {
    width: INITIAL_WIDTH,
    height: INITIAL_HEIGHT,
    minWidth: MIN_WIDTH,
    minHeight: MIN_HEIGHT,
    show: false,
    backgroundColor: BG_COLOR,
    title: APP_NAME,
    autoHideMenuBar: true,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
      webSecurity: true,
      webviewTag: false,
      allowRunningInsecureContent: false,
      nodeIntegrationInWorker: false,
      nodeIntegrationInSubFrames: false,
      navigateOnDragDrop: false,
      spellcheck: false,
      devTools: !PACKAGED || Boolean(opts.debug),
      backgroundThrottling: false,
      paintWhenInitiallyHidden: true,
      zoomFactor: 1,
    },
  }
  if (isMac) {
    windowOptions.titleBarStyle = 'hiddenInset'
    windowOptions.trafficLightPosition = { x: 16, y: 20 }
  } else {
    windowOptions.frame = false
  }
  if (fs.existsSync(iconPath) && !isMac) windowOptions.icon = iconPath

  win = new BrowserWindow(windowOptions)
  win.setMenuBarVisibility(false)
  win.setTitle(APP_NAME)

  // —— 缩放锁定：拦截 Cmd/Ctrl + + / - / 0（含小键盘），滚轮/捏合缩放也复位到 100% ——
  win.webContents.on('before-input-event', (event, input) => {
    if (isZoomShortcutInput(input)) {
      event.preventDefault()
      zoomBlockedCount += 1
      lastZoomInput = `${input.key || ''}/${input.code || ''}`
      enforceZoom()
    }
  })
  win.webContents.on('zoom-changed', (_event, direction) => {
    zoomBlockedCount += 1
    lastZoomInput = `zoom-changed:${direction || ''}`
    enforceZoom()
  })
  win.webContents.on('dom-ready', enforceZoom)
  win.webContents.on('did-navigate', enforceZoom)
  win.webContents.on('did-finish-load', enforceZoom)
  enforceZoom()
  if (isMac && app.dock) {
    try {
      if (fs.existsSync(iconPath)) app.dock.setIcon(iconPath)
    } catch (_err) {
      /* ignore */
    }
  }
  if (opts.headless && process.platform !== 'darwin' && typeof win.setSkipTaskbar === 'function') {
    try {
      win.setSkipTaskbar(true)
    } catch (_err) {
      /* ignore */
    }
  }

  win.once('ready-to-show', () => {
    if (!opts.headless && win && !win.isDestroyed()) {
      win.show()
      if (opts.debug) {
        try {
          win.webContents.openDevTools({ mode: 'detach' })
        } catch (_err) {
          /* ignore */
        }
      }
    }
  })
  win.on('closed', () => {
    win = null
  })
  win.webContents.once('did-finish-load', () => {
    enforceZoom()
    if (opts.testJs || opts.screenshotDir) {
      const waitMs = Math.max(0, Math.round((opts.testWait || 0) * 1000))
      setTimeout(() => {
        runQaFlow().catch((err) => {
          printLine(`TEST_JS_ERROR: ${errMessage(err)}`)
          shutdownAndExit(1)
        })
      }, waitMs)
    }
  })
  win.webContents.on('did-fail-load', (_event, errorCode, errorDescription, validatedURL, isMainFrame) => {
    if (isMainFrame === false) return
    const msg = `页面加载失败（${errorCode} ${errorDescription || ''}）：${validatedURL || DIST_HTML}`
    appendElectronLog(msg)
    if (QA_MODE) {
      printLine(`TEST_JS_ERROR: ${msg}`)
      shutdownAndExit(1)
    } else {
      try {
        dialog.showErrorBox(`${APP_NAME} 启动失败`, msg)
      } catch (_err) {
        /* ignore */
      }
      shutdownAndExit(1)
    }
  })
  win.webContents.on('render-process-gone', (_event, details) => {
    const msg = `渲染进程异常退出：${details && details.reason ? details.reason : 'unknown'}`
    appendElectronLog(msg)
    if (QA_MODE) {
      printLine(`TEST_JS_ERROR: ${msg}`)
      shutdownAndExit(1)
    }
  })
  win.loadFile(DIST_HTML)
}

async function runQaFlow() {
  if (qaFinished) return
  qaFinished = true
  let exitCode = 0
  try {
    if (opts.testJs) {
      const testArg = expandPath(opts.testJs)
      let code = opts.testJs
      let isFile = false
      try {
        isFile = fs.existsSync(path.resolve(testArg)) && fs.statSync(path.resolve(testArg)).isFile()
      } catch (_err) {
        isFile = false
      }
      if (isFile) code = fs.readFileSync(path.resolve(testArg), 'utf8')
      const timeoutMs = Math.max(1000, Math.round((opts.testTimeout || 240) * 1000))
      let timer = null
      const result = await Promise.race([
        win.webContents.executeJavaScript(code, true),
        new Promise((_resolve, reject) => {
          timer = setTimeout(() => reject(new Error(`test-js 执行超时（${Math.round(timeoutMs / 1000)} 秒）`)), timeoutMs)
        }),
      ]).finally(() => {
        if (timer) clearTimeout(timer)
      })
      let json
      try {
        json = JSON.stringify(result === undefined ? null : result)
      } catch (err) {
        json = JSON.stringify({ unserializable: errMessage(err) })
      }
      printLine(`TEST_JS_RESULT: ${json}`)
    }
    if (opts.screenshotDir) {
      try {
        const file = await capturePageTo(SCREENSHOT_DIR, 'window')
        printLine(`TEST_SCREENSHOT: ${file}`)
      } catch (err) {
        printLine(`TEST_SCREENSHOT_ERROR: ${errMessage(err)}`)
        if (opts.testJs) exitCode = 1
      }
    }
  } catch (err) {
    printLine(`TEST_JS_ERROR: ${errMessage(err)}`)
    if (opts.screenshotDir) {
      try {
        const file = await capturePageTo(SCREENSHOT_DIR, 'window')
        printLine(`TEST_SCREENSHOT: ${file}`)
      } catch (_err) {
        /* ignore */
      }
    }
    exitCode = 1
  }
  await shutdownAndExit(exitCode)
}

async function shutdownAndExit(code) {
  if (shuttingDown) return
  shuttingDown = true
  try {
    await terminateSetup()
  } catch (_err) {
    /* ignore */
  }
  try {
    await terminateRpc()
  } catch (_err) {
    /* ignore */
  }
  shutdownFinished = true
  app.exit(code)
}

// ---------------------------------------------------------------------------
// 启动
// ---------------------------------------------------------------------------
// 只读模式（--print-runtime / --app-version）不参与单实例锁，已有实例运行时也能直接执行；
// --test-js/--headless 默认仍受单实例约束，QA 可传 --allow-multiple-instances 或独立 --user-data-dir。
const gotSingleInstanceLock = opts.allowMultiple || READONLY_MODE ? true : app.requestSingleInstanceLock()

if (!gotSingleInstanceLock) {
  // 第二个实例：通知已运行的实例聚焦窗口后退出
  app.quit()
} else {
  app.on('second-instance', () => {
    if (win && !win.isDestroyed()) {
      if (win.isMinimized()) win.restore()
      win.show()
      win.focus()
    }
  })

  app.on('window-all-closed', () => {
    // macOS 也采用「关闭窗口即退出」：释放 Python/UVR/Applio 子进程，避免残留
    app.quit()
  })

  app.on('before-quit', (event) => {
    if (shutdownFinished) return
    event.preventDefault()
    if (!shuttingDown) shutdownAndExit(0)
  })

  process.on('SIGINT', () => app.quit())
  process.on('SIGTERM', () => app.quit())
  process.on('uncaughtException', (err) => {
    appendElectronLog(`uncaughtException: ${err && err.stack ? err.stack : errMessage(err)}`)
  })
  process.on('unhandledRejection', (reason) => {
    appendElectronLog(`unhandledRejection: ${reason && reason.stack ? reason.stack : errMessage(reason)}`)
  })

  app.whenReady().then(async () => {
    try {
      fs.mkdirSync(LOGS_DIR, { recursive: true })
      truncateBigFile(path.join(LOGS_DIR, 'electron.log'), MAX_PY_LOG_BYTES)
      appendElectronLog(
        `启动 ${APP_NAME} ${app.getVersion()}（packaged=${PACKAGED} platform=${process.platform} argv=${JSON.stringify(process.argv.slice(1))}）`,
      )
      appendElectronLog(`app_dir=${APP_DIR} data_dir=${DATA_DIR} engines_dir=${ENGINES_DIR} user_data=${USER_DATA_DIR}`)
    } catch (_err) {
      /* ignore */
    }

    if (opts.headless && process.platform === 'darwin' && app.dock) {
      try {
        app.dock.hide()
      } catch (_err) {
        /* ignore */
      }
    }

    registerSecurity()
    registerIpc()
    applyMenu()

    if (WINDOW_SIZE_INVALID) {
      const msg = `无效的 --window-size：${WINDOW_SIZE_RAW}（示例：--window-size 1280x800；最小 ${MIN_WIDTH}x${MIN_HEIGHT}）`
      printLine(`[electron] ${msg}`)
      if (QA_MODE) printLine(`TEST_JS_ERROR: ${msg}`)
      app.exit(2)
      return
    }
    if (opts.printRuntime) {
      printLine(JSON.stringify(runtimeInfo()))
      app.exit(0)
      return
    }
    if (opts.appVersion) {
      printLine(`${APP_NAME} ${app.getVersion()}`)
      app.exit(0)
      return
    }
    if (!fs.existsSync(DIST_HTML)) {
      const msg = `找不到前端构建产物：${DIST_HTML}。开发环境请先执行 npm run build:web（或 npm --prefix web ci && npm run build:web）。`
      printLine(`[electron] ${msg}`)
      appendElectronLog(msg)
      if (QA_MODE) printLine(`TEST_JS_ERROR: ${msg}`)
      app.exit(3)
      return
    }
    if (opts.debug) {
      printLine(`[electron] ${APP_NAME} ${app.getVersion()} | app_dir=${APP_DIR} | data_dir=${DATA_DIR} | engines_dir=${ENGINES_DIR} | user_data=${USER_DATA_DIR}`)
    }
    createWindow()
  }).catch((err) => {
    const msg = `启动失败：${errMessage(err)}`
    console.error(`[electron] ${msg}`)
    appendElectronLog(msg)
    if (QA_MODE) printLine(`TEST_JS_ERROR: ${msg}`)
    app.exit(1)
  })
}
