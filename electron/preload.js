'use strict'
/**
 * MusicCover Studio · Electron preload
 *
 * 唯一职责：通过 contextBridge 暴露只读、冻结的 `window.musicCover`。
 * 不暴露 ipcRenderer / require / process / shell；渲染层只能调用白名单方法。
 *
 * 后端（Python RPC）方法：ipcRenderer.invoke('mc:rpc', method, args)
 * 原生（主进程）方法：    ipcRenderer.invoke('mc:native', method, args)
 * 两者都由主进程再次校验方法白名单与调用来源，并返回 {ok, result|error} 信封；
 * 这里把失败统一转成干净的 Error(message)，成功则返回 result。
 *
 * 安全说明：本文件运行在 sandbox 中（sandbox: true, contextIsolation: true, nodeIntegration: false），
 * 只使用 Electron 注入的 contextBridge / ipcRenderer。
 */
const { contextBridge, ipcRenderer } = require('electron')

/** 与 backend/rpc_server.py 的 ALLOWED_METHODS 保持一致。 */
const BACKEND_METHODS = Object.freeze([
  'ping',
  'get_state',
  'submit',
  'job',
  'jobs',
  'audio',
  'checkpoint_audio',
  'save_upload',
  'delete_project',
  'delete_stem',
  'set_active_project',
  'set_active_checkpoint',
  'delete_model',
  'save_settings',
  'audio_file',
  'get_project',
  'cleanup_tool_projects',
  'project_cover',
])

/** 由 Electron 主进程实现的原生方法（CONTRACT_V2 §2）。 */
const NATIVE_METHODS = Object.freeze([
  'pick_files', // (kind?: 'audio' | 'model' | 'any') → 工作区内 staging 路径
  'pick_folder',
  'reveal',
  'open_workspace',
  'copy_text',
  'update_check',
  'update_download',
  'update_install',
  'window_minimize',
  'window_toggle_maximize',
  'window_close',
  'window_is_maximized',
  'runtime_info',
  'run_setup',
  'setup_status',
])

/** 同步拿一次启动信息（版本 / 平台 / 是否 QA 模式）；失败时回退到最小默认值。 */
let bootstrap = {}
try {
  bootstrap = ipcRenderer.sendSync('mc:bootstrap') || {}
} catch (_err) {
  bootstrap = {}
}

const isQa = bootstrap.qa === true

function cleanArgs(args) {
  const out = []
  for (let i = 0; i < args.length; i++) out.push(args[i])
  // 允许调用方以 undefined 占位可选参数；IPC/JSON 不支持 undefined，尾部直接丢弃。
  while (out.length > 0 && out[out.length - 1] === undefined) out.pop()
  return out
}

function unwrap(res) {
  if (!res || typeof res !== 'object') {
    throw new Error('Electron 桥接返回异常（内部错误）')
  }
  if (res.ok !== true) {
    const message = typeof res.error === 'string' && res.error.trim() ? res.error.trim() : '操作失败（未知错误）'
    throw new Error(message)
  }
  return res.result === undefined ? null : res.result
}

function callBackend(method, args) {
  return ipcRenderer.invoke('mc:rpc', method, cleanArgs(args)).then(unwrap)
}

function callNative(method, args) {
  return ipcRenderer.invoke('mc:native', method, cleanArgs(args)).then(unwrap)
}

const api = {}
for (const method of BACKEND_METHODS) {
  Object.defineProperty(api, method, {
    value: (...args) => callBackend(method, args),
    enumerable: true,
    writable: false,
    configurable: false,
  })
}
for (const method of NATIVE_METHODS) {
  Object.defineProperty(api, method, {
    value: (...args) => callNative(method, args),
    enumerable: true,
    writable: false,
    configurable: false,
  })
}

const versions = Object.freeze({
  electron: String(bootstrap.versions?.electron || ''),
  chrome: String(bootstrap.versions?.chrome || ''),
  node: String(bootstrap.versions?.node || ''),
  app: String(bootstrap.versions?.app || ''),
})

// v0.2.8: updater progress events (main -> preload -> renderer callback).
const updateListeners = new Set()
try {
  ipcRenderer.on('mc:update-progress', (_event, payload) => {
    for (const cb of updateListeners) {
      try {
        cb(payload)
      } catch (_err) {
        /* renderer callback errors must not break the bridge */
      }
    }
  })
} catch (_err) {
  /* ignore */
}
function onUpdateProgress(cb) {
  if (typeof cb === 'function') updateListeners.add(cb)
}
function offUpdateProgress(cb) {
  updateListeners.delete(cb)
}

const musicCover = Object.freeze({
  isElectron: true,
  platform: String(bootstrap.platform || process.platform || ''),
  versions,
  api: Object.freeze(api),
  onUpdateProgress,
  offUpdateProgress,
})

contextBridge.exposeInMainWorld('musicCover', musicCover)

// 仅 QA 自动化模式（--test-js / --screenshot / --qa）注入：用于多步流程中的命名截图。
// 生产运行时不会挂载这个全局对象。
if (isQa) {
  const qa = {
    shot: (name) => ipcRenderer.invoke('mc:qa-shot', String(name == null ? 'shot' : name)).then(unwrap),
    resize: (width, height) => ipcRenderer.invoke('mc:qa-resize', width, height).then(unwrap),
    // 只读诊断信息：缩放/窗口/DPR/可视缩放（用于防模糊与布局断言）
    info: async () => {
      const base = await ipcRenderer.invoke('mc:qa-info').then(unwrap)
      return Object.freeze({
        ...base,
        dpr: window.devicePixelRatio,
        inner: { width: window.innerWidth, height: window.innerHeight },
        outer: { width: window.outerWidth, height: window.outerHeight },
        visualScale: window.visualViewport ? window.visualViewport.scale : 1,
      })
    },
    // 模拟真实缩放快捷键（Cmd/Ctrl + '+' / '-' / '0'），返回前后 zoomFactor 与拦截计数
    triggerZoom: (action) => ipcRenderer.invoke('mc:qa-zoom', String(action == null ? '' : action)).then(unwrap),
  }
  contextBridge.exposeInMainWorld('__musicCoverQA', Object.freeze(qa))
}
