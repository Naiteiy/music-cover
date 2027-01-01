/**
 * v0.2.8 — in-app updater state & actions (GitHub Releases + forced upgrade prompt).
 *
 * Main process owns the network/download/install work (native methods update_check /
 * update_download / update_install); this module drives the UI: startup silent check,
 * manual check from Settings, forced modal with changelog, progress & retry.
 */
import { reactive } from 'vue'
import { callOpts } from '@/lib/bridge'
import { t } from '@/lib/i18n'
import { toast } from '@/lib/toast'

export interface UpdateAssetInfo {
  name: string
  size: number
  sha256: string
  kind?: string
  url?: string
  browserUrl?: string
}

export interface UpdateInfo {
  current: string
  latest: string
  tag?: string
  hasUpdate: boolean
  notes: string
  publishedAt: string
  htmlUrl: string
  name?: string
  platform?: string
  arch?: string
  asset: UpdateAssetInfo | null
  assetMissing: boolean
}

export type UpdatePhase = 'idle' | 'checking' | 'available' | 'downloading' | 'verifying' | 'extracting' | 'installing' | 'error'

export const updateState = reactive({
  phase: 'idle' as UpdatePhase,
  info: null as UpdateInfo | null,
  checking: false,
  modalOpen: false,
  lastCheckedAt: 0,
  error: '',
  progress: { percent: 0, received: 0, total: 0 },
})

interface MusicCoverBridge {
  isElectron?: boolean
  api?: Record<string, unknown>
  onUpdateProgress?: (cb: (ev: unknown) => void) => void
  offUpdateProgress?: (cb: (ev: unknown) => void) => void
}

function bridge(): MusicCoverBridge | null {
  try {
    return ((window as unknown as { musicCover?: MusicCoverBridge }).musicCover || null) as MusicCoverBridge | null
  } catch (_err) {
    return null
  }
}

/** True when the native updater API is available (Electron app with v0.2.8+ bridge). */
export function isUpdateSupported(): boolean {
  const b = bridge()
  return Boolean(b && b.isElectron && b.api && typeof b.api.update_check === 'function')
}

export function fmtBytes(bytes: number): string {
  const n = Number(bytes) || 0
  if (n <= 0) return '0 MB'
  if (n < 1024) return `${n} B`
  if (n < 1048576) return `${(n / 1024).toFixed(1)} KB`
  return `${(n / 1048576).toFixed(1)} MB`
}

let progressBound = false

/** Subscribe to main-process download progress events (idempotent). */
export function bindUpdateProgress(): void {
  if (progressBound) return
  const b = bridge()
  if (!b || typeof b.onUpdateProgress !== 'function') return
  progressBound = true
  b.onUpdateProgress((raw: unknown) => {
    if (!raw || typeof raw !== 'object') return
    const ev = raw as Record<string, unknown>
    const phase = String(ev.phase || '')
    if (phase === 'downloading') {
      updateState.phase = 'downloading'
      updateState.progress = {
        percent: Math.max(0, Math.min(100, Number(ev.percent) || 0)),
        received: Number(ev.received) || 0,
        total: Number(ev.total) || updateState.info?.asset?.size || 0,
      }
    } else if (phase === 'verifying' || phase === 'extracting' || phase === 'installing') {
      updateState.phase = phase
      if (phase === 'installing') updateState.progress.percent = 100
    } else if (phase === 'error') {
      updateState.phase = 'error'
      updateState.error = String(ev.message || '')
    }
  })
}

function errText(err: unknown): string {
  if (err && typeof err === 'object' && 'message' in err) return String((err as { message?: unknown }).message || '')
  return String(err || '')
}

/**
 * Check GitHub for a newer release.
 * - manual=true: toasts "already latest" / failures; discovered updates force-open the modal.
 * - manual=false (startup): silent on failure / up-to-date; discovered updates force-open the modal.
 */
export async function checkForUpdate(opts: { manual?: boolean } = {}): Promise<UpdateInfo | null> {
  if (updateState.checking) return null
  if (!isUpdateSupported()) {
    if (opts.manual) toast.warning(t('当前环境不支持应用内更新（仅桌面应用可用）'))
    return null
  }
  updateState.checking = true
  if (opts.manual) {
    updateState.phase = 'checking'
    updateState.error = ''
  }
  try {
    const info = await callOpts<UpdateInfo>('update_check', [], { silent: true, timeoutMs: 30_000 })
    updateState.lastCheckedAt = Date.now()
    updateState.info = info || null
    if (info && info.hasUpdate) {
      updateState.phase = 'available'
      updateState.error = ''
      updateState.progress = { percent: 0, received: 0, total: info.asset?.size || 0 }
      updateState.modalOpen = true
      return info
    }
    updateState.phase = 'idle'
    if (opts.manual) {
      const v = (info && (info.current || info.latest)) || ''
      toast.success(t('已是最新版本 v{version}', { version: v }))
    }
    return info
  } catch (err) {
    const msg = errText(err) || t('检查更新失败')
    updateState.phase = 'error'
    updateState.error = msg
    if (opts.manual) toast.warning(t('检查更新失败'), msg)
    return null
  } finally {
    updateState.checking = false
  }
}

/** Download + verify + install the pending update (one-click upgrade). */
export async function startUpgrade(): Promise<void> {
  const info = updateState.info
  if (!info || !info.hasUpdate) return
  if (updateState.phase === 'downloading' || updateState.phase === 'installing') return
  if (!info.asset) {
    updateState.phase = 'error'
    updateState.error = t('当前平台暂无可用的更新包，请前往 Release 页面手动下载安装。')
    return
  }
  updateState.error = ''
  updateState.phase = 'downloading'
  updateState.progress = { percent: 0, received: 0, total: info.asset.size || 0 }
  try {
    await callOpts('update_download', [], { silent: true, timeoutMs: 0 })
    updateState.phase = 'installing'
    updateState.progress.percent = 100
    await callOpts('update_install', [], { silent: true, timeoutMs: 20_000 })
    // The main process schedules exit + helper relaunch; keep the modal in 'installing'.
    updateState.phase = 'installing'
  } catch (err) {
    updateState.phase = 'error'
    updateState.error = errText(err) || t('更新失败，请重试或前往 Release 页面手动下载。')
  }
}

/** Open the release page in the system browser (Electron intercepts window.open → shell.openExternal). */
export function openReleasePage(url?: string): void {
  const target = String(url || updateState.info?.htmlUrl || 'https://github.com/Naiteiy/music-cover/releases/latest')
  try {
    window.open(target, '_blank', 'noopener')
  } catch (_err) {
    /* ignore */
  }
}

/** Quit the app (used by "退出应用" in the forced update modal). */
export function quitApp(): void {
  if (!isUpdateSupported()) {
    try {
      window.close()
    } catch (_err) {
      /* ignore */
    }
    return
  }
  void callOpts('window_close', [], { silent: true, timeoutMs: 6_000 }).catch(() => {
    /* ignore */
  })
}

/** Startup check: run once shortly after the app is ready; silent on network errors. */
export function scheduleStartupUpdateCheck(delayMs = 1200): void {
  if (!isUpdateSupported()) return
  window.setTimeout(() => {
    if (updateState.modalOpen || updateState.checking) return
    if (updateState.phase === 'downloading' || updateState.phase === 'installing') return
    void checkForUpdate({ manual: false })
  }, Math.max(0, delayMs))
}
