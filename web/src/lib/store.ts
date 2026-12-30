/** Global reactive application state, v0.2 hash router and backend/runtime lifecycle helpers. */
import { computed, reactive, ref } from 'vue'
import {
  BridgeError,
  bridgeApi,
  bridgePlatform,
  bridgeVersions,
  call,
  callSilent,
  isBridgeReady,
  isMockMode,
  waitForBridge,
} from './bridge'
import { humanizeError } from './errors'
import { syncLanguageFromSettings, t, tm, uiLang } from './i18n'
import {
  hashOf,
  parseHash,
  routePath,
  stageLabel,
  type RouteName,
  type RouteState,
  type StageKey,
} from './router'
import { loadExportedIds, saveExportedIds } from './tool-session'
import { toast } from './toast'
import type { AppState, Model, Project, RuntimeInfo, SetupStatus } from './types'

/* ------------------------------------------------------------ navigation metadata */

export const NAV_ITEMS: Array<{ key: string; label: string; icon: string; route: RouteName; desc: string }> = [
  { key: 'home', label: t('首页'), icon: 'home', route: 'home', desc: t('工作台概览与最近动态') },
  { key: 'projects', label: t('项目'), icon: 'projects', route: 'projects', desc: t('歌曲项目与制作进度') },
]

export const TOOL_NAV: Array<{ key: string; label: string; icon: string; route: RouteName; desc: string }> = [
  { key: 'separate', label: t('分离台'), icon: 'separate', route: 'tool-separate', desc: t('快速分离任意歌曲的人声与伴奏') },
  { key: 'voice', label: t('音色转换'), icon: 'wand', route: 'tool-voice', desc: t('用任意人声文件直接转换音色') },
  { key: 'train', label: t('人声训练'), icon: 'train', route: 'tool-train', desc: t('训练专属 RVC 音色模型') },
  { key: 'mixer', label: t('混音台'), icon: 'mixer', route: 'tool-mixer', desc: t('多轨混音预览与导出') },
]

export const TOOL_TITLES: Record<string, string> = {
  'tool-separate': t('分离台'),
  'tool-voice': t('音色转换'),
  'tool-train': t('人声训练'),
  'tool-mixer': t('混音台'),
}

const EMPTY_STATE: AppState = {
  version: '0.2.7',
  platform: bridgePlatform(),
  workspace: '',
  engines: {
    uvr: { ok: false, message: t('后端未就绪') },
    rvc: { ok: false, message: t('后端未就绪') },
    diarization: { ok: false, message: t('后端未就绪') },
  },
  deps: [],
  models: [],
  projects: [],
  active_project_id: null,
  settings: {},
  recent_jobs: [],
  task_errors: {},
  tasks: [],
}

/* ------------------------------------------------------------ reactive app state */

export const app = reactive({
  /** connecting: waiting for Electron bridge; ready: shell usable; no-bridge: opened outside Electron. */
  phase: 'connecting' as 'connecting' | 'ready' | 'no-bridge',
  booting: true,
  state: null as AppState | null,
  route: parseHash(typeof location !== 'undefined' ? location.hash : '') as RouteState,
  refreshing: false,
  refreshError: '',
  bootError: '',
  backendError: '',
  mock: isMockMode(),
  platform: bridgePlatform(),
  versions: bridgeVersions() as Record<string, string>,
  runtime: null as RuntimeInfo | null,
  runtimeError: '',
  runtimeLoading: false,
  lastRefreshAt: 0,
})

/** Runtime setup (Electron native `run_setup` / `setup_status`), shared by Home onboarding + Settings. */
export const setup = reactive({
  active: false,
  state: 'idle' as SetupStatus['state'],
  tail: '',
  error: '',
  startedAt: 0,
})

const exportedIds = ref<string[]>(loadExportedIds())

/* ------------------------------------------------------------ derived getters */

const fallbackState = (): AppState => ({
  ...EMPTY_STATE,
  platform: app.platform,
  engines: {
    uvr: { ok: false, message: app.runtime ? t('运行环境未就绪') : t('后端未就绪') },
    rvc: { ok: false, message: app.runtime ? t('运行环境未就绪') : t('后端未就绪') },
    diarization: { ok: false, message: app.runtime ? t('运行环境未就绪') : t('后端未就绪') },
  },
})

/** Always safe to read; falls back to an empty snapshot when the Python backend is not up yet. */
export const state = computed<AppState>(() => app.state ?? fallbackState())
export const hasBackend = computed(() => app.state !== null)
export const needsSetup = computed(() => app.runtime !== null && app.runtime.python_found === false)
export const realProjects = computed<Project[]>(() => state.value.projects.filter((p) => !p.ephemeral))
export const ephemeralProjects = computed<Project[]>(() => state.value.projects.filter((p) => !!p.ephemeral))
export const models = computed<Model[]>(() => state.value.models)
export const deps = computed(() => state.value.deps)
export const engines = computed(() => state.value.engines)
export const layoutReady = computed(() => app.phase === 'ready')

export function projectById(id: string | null | undefined): Project | null {
  if (!id) return null
  return state.value.projects.find((p) => p.id === id) ?? null
}

export function isExported(projectId: string | null | undefined): boolean {
  return !!projectId && exportedIds.value.includes(projectId)
}

export function markExported(projectId: string | null | undefined): void {
  if (!projectId) return
  if (exportedIds.value.includes(projectId)) return
  exportedIds.value = [...exportedIds.value, projectId].slice(-80)
  saveExportedIds(exportedIds.value)
}

/* ------------------------------------------------------------ routing */

export function applyRoute(route: RouteState): void {
  app.route = route
}

export function syncRouteFromHash(): void {
  const next = parseHash(typeof location !== 'undefined' ? location.hash : '')
  const cur = app.route
  if (next.name !== cur.name || next.projectId !== cur.projectId || next.stage !== cur.stage || JSON.stringify(next.query) !== JSON.stringify(cur.query)) {
    app.route = next
  }
}

/** Navigate to a hash path like `/projects/p_x?stage=voice` (or a full `#/...` hash). */
export function navigate(target: string, opts: { replace?: boolean } = {}): void {
  const raw = String(target || '/')
  const path = raw.startsWith('#') ? raw.slice(1) : raw
  const hash = hashOf(path)
  try {
    if (opts.replace) {
      history.replaceState(null, '', hash)
    } else if (typeof location !== 'undefined' && location.hash !== hash) {
      location.hash = hash
    }
  } catch {
    /* ignore history restrictions */
  }
  app.route = parseHash(hash)
}

export function navigateTo(name: RouteName, opts: Parameters<typeof routePath>[1] = {}, navOpts: { replace?: boolean } = {}): void {
  navigate(routePath(name, opts), navOpts)
}

export function setStage(stage: StageKey): void {
  const r = app.route
  if (r.name !== 'project-detail' || !r.projectId) return
  navigate(routePath('project-detail', { id: r.projectId, stage }))
}

export const routeTitle = computed(() => {
  const r = app.route
  switch (r.name) {
    case 'home':
      return t('首页')
    case 'projects':
      return t('项目')
    case 'project-new':
      return t('新建项目')
    case 'project-detail': {
      const p = projectById(r.projectId)
      return `${p?.name || t('项目')} · ${stageLabel(r.stage)}`
    }
    case 'tool-separate':
    case 'tool-voice':
    case 'tool-train':
    case 'tool-mixer':
      return TOOL_TITLES[r.name] || t('工具')
    case 'settings':
      return t('设置')
    default:
      return t('页面不存在')
  }
})

export function setDocumentTitle(): void {
  if (typeof document !== 'undefined') document.title = `${routeTitle.value} · MusicCover Studio`
}

/** Reset scroll of the main content area on route changes. */
export function scrollMainToTop(): void {
  try {
    const el = document.getElementById('app-main')
    if (el) el.scrollTop = 0
    else window.scrollTo(0, 0)
  } catch {
    /* ignore */
  }
}

/* ------------------------------------------------------------ state refresh */

/**
 * v0.2.6: backend-generated labels (stem names such as 伴奏 / 人声（已去混响/降噪）, checkpoint
 * labels such as 第 2 轮 · step 12) are localized once in the hydrated state for the English UI.
 * Converted stems keep their model/tone names (user data); all other labels pass through tm().
 */
function localizeStemLabel(stem: { label?: string; kind?: string }): string {
  const raw = String(stem.label || '')
  if (!raw || uiLang.value !== 'en' || stem.kind === 'converted') return raw
  return tm(raw)
}

function localizeCheckpointLabel(label: string | undefined): string {
  const raw = String(label || '')
  if (!raw || uiLang.value !== 'en') return raw
  return tm(raw)
}

function normalizeState(raw: AppState): AppState {
  const s: AppState = { ...raw }
  s.engines = s.engines && typeof s.engines === 'object' ? s.engines : ({} as AppState['engines'])
  if (!s.engines.uvr) s.engines.uvr = { ok: false, message: t('未返回 UVR 状态') }
  if (!s.engines.rvc) s.engines.rvc = { ok: false, message: t('未返回 RVC 状态') }
  if (!s.engines.diarization) s.engines.diarization = { ok: false, message: t('未返回多人声状态') }
  s.deps = Array.isArray(s.deps) ? s.deps : []
  s.models = (Array.isArray(s.models) ? s.models : []).map((m) => ({
    ...m,
    checkpoints: Array.isArray(m.checkpoints)
      ? m.checkpoints.map((c) => ({ ...c, label: localizeCheckpointLabel(c.label) }))
      : [],
  }))
  s.projects = (Array.isArray(s.projects) ? s.projects : []).map((p) => ({
    ...p,
    stems: (Array.isArray(p.stems) ? p.stems : []).map((st) => ({ ...st, label: localizeStemLabel(st) })),
  }))
  s.recent_jobs = Array.isArray(s.recent_jobs) ? s.recent_jobs : []
  s.settings = s.settings && typeof s.settings === 'object' ? s.settings : {}
  if (s.active_project_id && !s.projects.some((p) => p.id === s.active_project_id)) {
    s.active_project_id = null
  }
  return s
}

let refreshPromise: Promise<AppState | null> | null = null

export async function refreshState(
  opts: { silent?: boolean; toastOnError?: boolean; force?: boolean } = {},
): Promise<AppState | null> {
  if (setup.active) return null
  if (refreshPromise) {
    if (!opts.force) return refreshPromise
    try {
      await refreshPromise
    } catch {
      /* ignore */
    }
  }
  app.refreshing = true
  refreshPromise = (async () => {
    try {
      const raw = await callSilent<AppState>('get_state', [], { timeoutMs: 120_000 })
      if (!raw || typeof raw !== 'object' || !Array.isArray(raw.projects)) {
        throw new Error(t('工作区状态数据格式异常'))
      }
      app.state = normalizeState(raw)
      syncLanguageFromSettings(app.state.settings)
      app.refreshError = ''
      app.backendError = ''
      app.bootError = ''
      app.lastRefreshAt = Date.now()
      return app.state
    } catch (err) {
      const msg = humanizeError(err)
      app.refreshError = msg
      if (!app.state) app.bootError = msg
      if (!opts.silent && opts.toastOnError !== false) toast.error(t('读取工作区状态失败：{msg}', { msg }))
      return null
    } finally {
      app.refreshing = false
      refreshPromise = null
    }
  })()
  return refreshPromise
}

/* ------------------------------------------------------------ runtime / setup */

export async function loadRuntime(): Promise<RuntimeInfo | null> {
  app.runtimeLoading = true
  try {
    const res = await callSilent<RuntimeInfo | null>('runtime_info', [], { timeoutMs: 15_000 })
    if (res && typeof res === 'object') {
      const info: RuntimeInfo = { ...res, python_found: !!res.python_found }
      app.runtime = info
      app.runtimeError = ''
      if (info.platform && typeof info.platform === 'string' && !app.platform) app.platform = info.platform
      return info
    }
    app.runtime = null
    app.runtimeError = ''
    return null
  } catch (err) {
    if (err instanceof BridgeError && err.code === 'unsupported') {
      // Older / minimal bridge without runtime_info: treat as "no runtime info available".
      app.runtime = null
      app.runtimeError = ''
      return null
    }
    app.runtimeError = humanizeError(err)
    return null
  } finally {
    app.runtimeLoading = false
  }
}

/**
 * Re-check runtime + refresh state. Used after `run_setup` / "重新检测" / retry buttons.
 * Returns true when the backend state is available.
 */
export async function reloadBackend(opts: { silent?: boolean } = {}): Promise<boolean> {
  app.bootError = ''
  await loadRuntime()
  if (app.runtime && app.runtime.python_found === false) {
    app.state = null
    app.backendError = ''
    return false
  }
  const s = await refreshState({ silent: true, force: true })
  if (!s) {
    app.backendError = app.refreshError || t('后端未启动或未返回状态')
    if (!opts.silent) toast.error(t('后端未就绪：{msg}', { msg: app.backendError }))
    return false
  }
  app.backendError = ''
  return true
}

export async function bootApp(): Promise<void> {
  app.phase = 'connecting'
  app.booting = true
  app.bootError = ''
  app.mock = isMockMode()
  app.platform = bridgePlatform()
  app.versions = bridgeVersions()
  const ok = await waitForBridge(12_000)
  if (!ok) {
    app.phase = 'no-bridge'
    app.booting = false
    return
  }
  // 1) Runtime info first (Electron native, always available even without Python).
  await loadRuntime()
  // 2) Python missing → enter the shell in "needs setup" mode; setup onboarding handles recovery.
  if (app.runtime && app.runtime.python_found === false) {
    app.state = null
    app.backendError = ''
    app.phase = 'ready'
    app.booting = false
    return
  }
  // 3) Python present → ping (best effort) then load state.
  try {
    await callSilent('ping', [], { timeoutMs: 8000 })
  } catch {
    /* get_state below will surface a readable backend error if RPC is down */
  }
  const s = await refreshState({ silent: true, force: true })
  if (!s) {
    app.backendError = app.refreshError || t('后端未启动或未返回状态')
  }
  app.phase = 'ready'
  app.booting = false
}

/** Reconnect from the no-bridge screen. */
export async function retryConnect(): Promise<void> {
  await bootApp()
}

/** Retry from backend-error / setup states. */
export async function retryBackend(): Promise<void> {
  const ok = await reloadBackend({ silent: true })
  if (ok) toast.success(t('已连接本地后端'))
  else toast.error(t('后端仍未就绪：{msg}', { msg: app.backendError || app.runtimeError || t('请检查运行环境') }))
}

export const setupManualCommand = computed(() => {
  const rt = app.runtime
  const script = rt?.setup_script || (app.platform.startsWith('win') ? 'scripts\\setup_windows.ps1' : 'scripts/setup_macos.sh')
  const engines = rt?.engines_dir || 'engines'
  if (/\.ps1$/i.test(script)) {
    const quote = (s: string) => `'${s.replace(/'/g, "''")}'`
    const data = rt?.data_dir ? ` -WorkspaceDir ${quote(rt.data_dir)}` : ''
    return `powershell.exe -NoProfile -ExecutionPolicy Bypass -File ${quote(script)} -EnginesDir ${quote(engines)}${data} -WithModels`
  }
  const quote = (s: string) => `'${s.replace(/'/g, "'\"'\"'")}'`
  const data = rt?.data_dir ? `MUSIC_COVER_DATA=${quote(rt.data_dir)} ` : ''
  return `${data}bash ${quote(script)} --engines-dir ${quote(engines)} --with-models`
})

let setupPollTimer = 0

/** Run Electron native setup (install / repair runtime) and poll `setup_status` until finished. */
export async function runSetup(): Promise<void> {
  if (setup.active) return
  setup.active = true
  setup.state = 'running'
  setup.tail = ''
  setup.error = ''
  setup.startedAt = Date.now()
  let started = false
  try {
    const res = await call<{ started?: boolean; busy?: boolean; message?: string }>('run_setup')
    started = !!res?.started
    if (!started && res?.message) {
      if (res.busy) {
        setup.active = false
        setup.state = 'idle'
        toast.warning(tm(res.message))
        return
      }
      setup.error = res.message
      setup.state = 'error'
      setup.active = false
      toast.error(t('无法启动运行环境安装：{msg}', { msg: tm(res.message) }))
      return
    }
  } catch (err) {
    setup.error = humanizeError(err)
    setup.state = 'error'
    setup.active = false
    return
  }
  const poll = async (): Promise<void> => {
    if (!setup.active) return
    try {
      const st = await callSilent<SetupStatus>('setup_status', [], { timeoutMs: 15_000 })
      if (st && typeof st === 'object') {
        if (st.state) setup.state = st.state
        if (typeof st.tail === 'string') setup.tail = st.tail
        if (st.state === 'done') {
          setup.active = false
          window.clearTimeout(setupPollTimer)
          const runtime = await loadRuntime()
          const refreshed = runtime?.python_found && await refreshState({ silent: true, force: true })
          if (!refreshed) {
            toast.warning(t('安装脚本已结束，暂时无法确认模型状态，请重新检测运行环境'))
            return
          }
          // issue #1: setup now installs models too (--with-models / -WithModels); if some models are
          // still missing (e.g. network), warn with a direct retry hint instead of claiming full success.
          const leftDeps = refreshed.deps || []
          if (leftDeps.length > 0) {
            const n = leftDeps.length
            const mb = Math.round(leftDeps.reduce((sum, d) => sum + (Number(d.size_mb) || 0), 0))
            toast.warning(
              t('运行环境已就绪，仍有 {n} 项模型未下载', { n }),
              t('点「一键下载全部缺失依赖」重试（约 {mb} MB）；也可重新运行安装/修复', { mb }),
            )
          } else {
            toast.success(t('运行环境安装完成'), t('已重新检测 Python 与引擎状态；缺失模型已全部就绪'))
          }
          return
        }
        if (st.state === 'error') {
          setup.active = false
          setup.error = t('安装脚本执行失败，请查看日志并重试，或按手动命令在终端运行')
          window.clearTimeout(setupPollTimer)
          toast.error(t('运行环境安装失败'), t('可展开日志查看原因，或按下方手动命令在终端执行'))
          return
        }
      }
      const elapsed = Date.now() - setup.startedAt
      if (elapsed > 45 * 60 * 1000) {
        setup.active = false
        setup.error = t('安装超时（45 分钟），请查看日志或手动执行安装脚本')
        toast.error(t('运行环境安装超时'))
        return
      }
      setupPollTimer = window.setTimeout(() => void poll(), 1200)
    } catch {
      setupPollTimer = window.setTimeout(() => void poll(), 2000)
    }
  }
  setupPollTimer = window.setTimeout(() => void poll(), 600)
}

export function stopSetupPolling(): void {
  window.clearTimeout(setupPollTimer)
  setupPollTimer = 0
}

/* ------------------------------------------------------------ mutations */

export async function setActiveProject(projectId: string, opts: { silent?: boolean } = {}): Promise<boolean> {
  try {
    await call('set_active_project', projectId)
    await refreshState({ silent: true, force: true })
    return true
  } catch {
    if (!opts.silent) toast.error(t('切换当前项目失败'))
    return false
  }
}

/** Best-effort active project sync when opening a real project detail page. */
export async function syncActiveProject(projectId: string): Promise<void> {
  if (!projectId || !hasBackend.value) return
  // Ephemeral tool projects must never become the active project (CONTRACT_V2 §5); unknown ids are skipped too.
  const p = state.value.projects.find((x) => x.id === projectId)
  if (!p || p.ephemeral) return
  try {
    await callSilent('set_active_project', [projectId], { timeoutMs: 8000 })
  } catch {
    /* non-critical */
  }
}

export function goSettings(): void {
  navigateTo('settings')
}

/** Called by App when hash changes. */
export function onHashChange(): void {
  syncRouteFromHash()
}

export { stageLabel }
export type { RouteName, RouteState, StageKey }
