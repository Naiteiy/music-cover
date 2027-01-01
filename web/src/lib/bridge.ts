/**
 * Electron bridge wrapper for `window.musicCover` (preload contextBridge → IPC → Python RPC / native).
 *
 * - All methods return Promises; `call(name, ...args)` is the single entry point used by the UI.
 * - Timeouts and errors are converted to readable Chinese messages and surfaced as toasts (unless silent).
 * - No HTTP calls to any local Python server are made.
 * - `window.musicCover` is injected by Electron's preload before page scripts run; the dev mock
 *   installs an identically-shaped object. `waitForBridge()` still polls briefly to be resilient.
 */
import { humanizeError } from './errors'
import { t } from './i18n'
import { toast } from './toast'

export type BridgeErrorCode = 'unavailable' | 'unsupported' | 'timeout' | 'failed' | 'backend'

export class BridgeError extends Error {
  code: BridgeErrorCode
  constructor(message: string, code: BridgeErrorCode = 'failed') {
    super(message)
    this.name = 'BridgeError'
    this.code = code
  }
}

const METHOD_LABELS: Record<string, string> = {
  get_state: t('读取工作区状态'),
  submit: t('提交任务'),
  job: t('查询任务进度'),
  jobs: t('读取任务列表'),
  pick_files: t('打开文件选择框'),
  pick_folder: t('打开文件夹选择框'),
  save_upload: t('上传音频文件'),
  audio: t('加载音频波形'),
  audio_file: t('加载音频波形'),
  checkpoint_audio: t('加载试听音频'),
  get_project: t('读取项目'),
  project_cover: t('读取专辑封面'),
  cleanup_tool_projects: t('清理临时工具项目'),
  delete_project: t('删除项目'),
  delete_stem: t('删除音轨'),
  set_active_project: t('切换当前项目'),
  set_active_checkpoint: t('设置当前保存点'),
  delete_model: t('删除模型'),
  reveal: t('在文件夹中显示'),
  save_settings: t('保存设置'),
  open_workspace: t('打开工作目录'),
  ping: t('连接桌面后端'),
  window_minimize: t('最小化窗口'),
  window_toggle_maximize: t('切换窗口大小'),
  window_close: t('关闭窗口'),
  window_is_maximized: t('读取窗口状态'),
  runtime_info: t('读取运行环境信息'),
  run_setup: t('启动运行环境安装'),
  setup_status: t('读取安装进度'),
  update_check: t('检查更新'),
  update_download: t('下载更新包'),
  update_install: t('安装更新'),
}

const METHOD_TIMEOUTS: Record<string, number> = {
  get_state: 120_000,
  ping: 30_000,
  job: 20_000,
  jobs: 20_000,
  submit: 30_000,
  audio: 120_000,
  audio_file: 120_000,
  checkpoint_audio: 120_000,
  get_project: 20_000,
  project_cover: 15_000,
  cleanup_tool_projects: 60_000,
  pick_files: 0, // native dialog: user may take as long as they like
  pick_folder: 0,
  save_upload: 300_000,
  reveal: 15_000,
  open_workspace: 15_000,
  save_settings: 30_000,
  window_minimize: 8_000,
  window_toggle_maximize: 8_000,
  window_close: 8_000,
  window_is_maximized: 8_000,
  runtime_info: 20_000,
  run_setup: 30_000,
  setup_status: 15_000,
  update_check: 30_000,
  update_download: 0,
  update_install: 20_000,
  delete_project: 30_000,
  delete_stem: 30_000,
  set_active_project: 20_000,
  set_active_checkpoint: 20_000,
  delete_model: 30_000,
}

const DEFAULT_TIMEOUT = 30_000

export function bridgeRoot(): MusicCoverRoot | undefined {
  if (typeof window === 'undefined') return undefined
  return window.musicCover
}

export function bridgeApi(): Record<string, (...args: unknown[]) => unknown> | undefined {
  return bridgeRoot()?.api
}

export function bridgePlatform(): string {
  const p = bridgeRoot()?.platform
  if (typeof p === 'string' && p) return p
  return 'darwin'
}

export function isMac(): boolean {
  return bridgePlatform().toLowerCase().startsWith('darwin')
}

export function bridgeVersions(): Record<string, string> {
  return bridgeRoot()?.versions || {}
}

export function hasBridgeApi(api: Record<string, (...args: unknown[]) => unknown> | undefined): boolean {
  if (!api || typeof api !== 'object') return false
  return (
    typeof api.get_state === 'function' &&
    typeof api.submit === 'function' &&
    typeof api.job === 'function'
  )
}

export function isBridgeReady(): boolean {
  return hasBridgeApi(bridgeApi())
}

export function isBridgePresent(): boolean {
  return !!bridgeRoot()
}

/** `__MOCK_MODE__` is false in production builds → the whole expression is stripped from web/dist. */
export function isMockMode(): boolean {
  return __MOCK_MODE__ && typeof window !== 'undefined' && !!window.__MUSICCOVER_MOCK__
}

/**
 * Wait for `window.musicCover.api` to expose callable methods. Electron preload injects it
 * synchronously before page scripts; polling covers dev setups and slow preloads.
 */
export function waitForBridge(timeoutMs = 12_000): Promise<boolean> {
  if (isBridgeReady()) return Promise.resolve(true)
  return new Promise<boolean>((resolve) => {
    const started = Date.now()
    let sawRoot = !!bridgeRoot()
    const poll = window.setInterval(() => {
      if (isBridgeReady()) {
        window.clearInterval(poll)
        resolve(true)
        return
      }
      if (bridgeRoot()) sawRoot = true
      const elapsed = Date.now() - started
      // Electron preload injects `window.musicCover` before page scripts, and the dev mock installs it
      // before the app module loads. If nothing appears at all within a short grace period we are in a
      // plain browser (no desktop bridge) → show the "未连接桌面应用" guide quickly instead of waiting 12s.
      if ((!sawRoot && elapsed >= 2500) || elapsed >= timeoutMs) {
        window.clearInterval(poll)
        resolve(isBridgeReady())
      }
    }, 80)
  })
}

function withTimeout<T>(promise: Promise<T>, ms: number, label: string): Promise<T> {
  if (!ms || ms <= 0) return promise
  return new Promise<T>((resolve, reject) => {
    const timer = window.setTimeout(() => {
      reject(new BridgeError(t('「{label}」超时（{sec} 秒），请检查本地后端是否卡住后重试', { label, sec: Math.round(ms / 1000) }), 'timeout'))
    }, ms)
    promise.then(
      (value) => {
        window.clearTimeout(timer)
        resolve(value)
      },
      (err) => {
        window.clearTimeout(timer)
        reject(err)
      },
    )
  })
}

export interface CallOptions {
  /** Do not toast automatically; caller handles the error. */
  silent?: boolean
  /** Override the default per-method timeout (0 = no timeout). */
  timeoutMs?: number
}

export async function callOpts<T = unknown>(name: string, args: unknown[], opts: CallOptions = {}): Promise<T> {
  const label = METHOD_LABELS[name] || name
  const notify = (message: string) => {
    if (!opts.silent) toast.error(message)
  }
  let api = bridgeApi()
  if (!hasBridgeApi(api)) {
    // Electron preload is normally ready at document start; give a short grace period for dev setups.
    await waitForBridge(3000)
    api = bridgeApi()
  }
  if (!api) {
    const err = new BridgeError(t('未连接到 MusicCover 桌面应用，请通过 Electron 客户端启动'), 'unavailable')
    notify(err.message)
    throw err
  }
  let fn: ((...args: unknown[]) => unknown) | undefined = api[name]
  if (typeof fn !== 'function') {
    await waitForBridge(2000)
    api = bridgeApi()
    fn = api?.[name]
  }
  if (typeof fn !== 'function') {
    const err = new BridgeError(t('当前桌面桥接缺少「{name}」接口，请确认应用版本是否匹配', { name }), 'unsupported')
    notify(err.message)
    throw err
  }
  const ms = opts.timeoutMs ?? METHOD_TIMEOUTS[name] ?? DEFAULT_TIMEOUT
  try {
    const raw = fn.apply(api, args)
    const result = await withTimeout(Promise.resolve(raw), ms, label)
    return result as T
  } catch (err) {
    if (err instanceof BridgeError) {
      notify(err.message)
      throw err
    }
    const message = humanizeError(err)
    notify(message)
    throw new BridgeError(message, 'failed')
  }
}

/** Unified bridge call: `call('audio', projectId, stemId)`. Toasts on failure. */
export function call<T = unknown>(name: string, ...args: unknown[]): Promise<T> {
  return callOpts<T>(name, args, {})
}

/** Like `call`, but errors are returned to the caller instead of toasted. */
export function callSilent<T = unknown>(name: string, args: unknown[] = [], opts: Omit<CallOptions, 'silent'> = {}): Promise<T> {
  return callOpts<T>(name, args, { ...opts, silent: true })
}

/** v0.2.4 album cover result from `project_cover` (CONTRACT_V2 §11.1). */
export interface ProjectCoverResult {
  data_url: string | null
  mime: string
  size: number
}

/**
 * v0.2.4: fetch the project's embedded album cover as a data URL (never part of get_state/get_project).
 * Silent: any error / missing cover / invalid payload resolves to `null` (callers simply hide the cover).
 */
export async function getProjectCover(projectId: string): Promise<ProjectCoverResult | null> {
  if (!projectId) return null
  try {
    const res = await callSilent<ProjectCoverResult>('project_cover', [projectId], { timeoutMs: 15_000 })
    if (!res || typeof res !== 'object') return null
    if (typeof res.data_url !== 'string' || !res.data_url.startsWith('data:image/')) return null
    return { data_url: res.data_url, mime: typeof res.mime === 'string' ? res.mime : '', size: Number(res.size) || 0 }
  } catch {
    return null
  }
}

/**
 * `submit` returns `{"id": job_id}` per CONTRACT §5; accept a bare string too for backwards compatibility.
 */
export function jobIdFromSubmit(res: unknown): string {
  if (typeof res === 'string' && res.trim()) return res.trim()
  if (res && typeof res === 'object') {
    const anyRes = res as { id?: unknown; job_id?: unknown }
    if (typeof anyRes.id === 'string' && anyRes.id.trim()) return anyRes.id.trim()
    if (typeof anyRes.job_id === 'string' && anyRes.job_id.trim()) return anyRes.job_id.trim()
  }
  throw new Error(t('任务提交失败：后端没有返回任务 ID'))
}
