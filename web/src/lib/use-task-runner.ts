/**
 * Background task runner: submit → poll `job(id)` (500–800 ms) → refresh state on completion.
 *
 * - Polling stops when the component unmounts (tab switch) or the runner is stopped; the backend
 *   job keeps running, and `resume()` re-attaches to a queued/running job of the same task when the
 *   page is opened again.
 * - While the page is hidden the poll interval is slowed down (contract §7).
 * - `autoRefreshMs` periodically refreshes `get_state()` during long tasks (training progress).
 */
import { computed, onBeforeUnmount, ref } from 'vue'
import { BridgeError, call, callSilent, jobIdFromSubmit } from './bridge'
import { taskLabel } from './derived'
import { humanizeError } from './errors'
import { t } from './i18n'
import { bumpJobs, claimJob } from './job-center'
import { refreshState } from './store'
import { toast } from './toast'
import type { Job, JobSummary } from './types'

export interface TaskRunnerOptions {
  task: string
  projectId?: () => string | null | undefined
  ephemeral?: boolean
  /** Called after the job finished and state was refreshed. */
  onDone?: (job: Job) => void | Promise<void>
  /** Called after a failed job (state is refreshed silently, a toast is already shown). */
  onError?: (job: Job) => void | Promise<void>
  /** Poll interval while visible (ms). Default 650 ms (contract: 500–800 ms). */
  pollMs?: number
  /** Refresh get_state() every N ms while the job runs (0 = disabled). */
  autoRefreshMs?: number
  /** Refresh state when the job completes. Default true. */
  refreshOnDone?: boolean
  /** Resume a running/queued job of this task on mount. Default true. */
  autoResume?: boolean
}

const HIDDEN_POLL_MIN = 2200
const lastSubmitted = new Map<string, string>()

export function useTaskRunner(opts: TaskRunnerOptions) {
  const basePoll = opts.pollMs ?? 650
  const job = ref<Job | null>(null)
  const submitting = ref(false)
  const active = ref(false)
  const jobId = ref<string | null>(null)

  let disposed = false
  let pollTimer = 0
  let refreshTimer = 0
  let pollFailures = 0
  let runToken = 0

  function scopeKey(): string {
    return JSON.stringify([opts.task, opts.projectId?.() || null, !!opts.ephemeral])
  }

  function owns(j: JobSummary): boolean {
    if (j.task !== opts.task) return false
    if (opts.task === 'import') return !!j.ephemeral === !!opts.ephemeral
    if (opts.projectId) {
      const pid = opts.projectId()
      if (!pid && (opts.task === 'separate' || opts.task === 'convert')) return false
      return (j.project_id || null) === (pid || null)
    }
    return true
  }

  const running = computed(() => {
    const s = job.value?.status
    return s === 'queued' || s === 'running'
  })
  const isBusy = computed(() => submitting.value || running.value)
  const progress = computed(() => {
    const p = job.value?.progress
    return typeof p === 'number' && Number.isFinite(p) ? Math.min(100, Math.max(0, p)) : 0
  })

  function desiredPollDelay(): number {
    if (typeof document !== 'undefined' && document.hidden) {
      return Math.max(HIDDEN_POLL_MIN, basePoll * 3)
    }
    return basePoll
  }

  function clearPoll(): void {
    if (pollTimer) {
      window.clearTimeout(pollTimer)
      pollTimer = 0
    }
  }

  function clearAutoRefresh(): void {
    if (refreshTimer) {
      window.clearInterval(refreshTimer)
      refreshTimer = 0
    }
  }

  function clearTimers(): void {
    clearPoll()
    clearAutoRefresh()
  }

  function startAutoRefresh(): void {
    clearAutoRefresh()
    const every = opts.autoRefreshMs ?? 0
    if (!every || every <= 0) return
    refreshTimer = window.setInterval(() => {
      if (!active.value || disposed) return
      if (typeof document !== 'undefined' && document.hidden) return
      void refreshState({ silent: true })
    }, every)
  }

  function schedule(delay: number): void {
    if (disposed || !active.value) return
    clearPoll()
    pollTimer = window.setTimeout(() => {
      pollTimer = 0
      void pollOnce()
    }, delay)
  }

  async function pollOnce(): Promise<void> {
    if (disposed || !active.value || !jobId.value) return
    const id = jobId.value
    const myToken = runToken
    try {
      const next = await callSilent<Job | null>('job', [id], { timeoutMs: 15_000 })
      if (disposed || !active.value || myToken !== runToken || jobId.value !== id) return
      if (!next || typeof next !== 'object') {
        handlePollFailure(t('任务记录已失效（应用可能已重启），请重新发起任务'))
        return
      }
      if (next.id !== id || !owns(next)) {
        reset()
        return
      }
      if ((next.status === 'done' || next.status === 'error') && lastSubmitted.get(scopeKey()) === id) {
        lastSubmitted.delete(scopeKey())
      }
      pollFailures = 0
      job.value = next
      if (next.status === 'done') {
        void finishJob(next)
      } else if (next.status === 'error') {
        void failJob(next)
      } else {
        schedule(desiredPollDelay())
      }
    } catch {
      if (disposed || myToken !== runToken) return
      pollFailures++
      if (pollFailures >= 4) {
        handlePollFailure(t('无法获取任务进度，请检查本地引擎后重试'))
      } else {
        schedule(Math.min(3500, desiredPollDelay() * (1 + pollFailures)))
      }
    }
  }

  function handlePollFailure(message: string): void {
    active.value = false
    clearTimers()
    bumpJobs()
    toast.error(message)
    if (job.value) {
      job.value = { ...job.value, status: 'error', error: message, message }
    }
    void refreshState({ silent: true })
  }

  async function finishJob(done: Job): Promise<void> {
    const token = runToken
    active.value = false
    clearTimers()
    job.value = done
    bumpJobs()
    if (opts.refreshOnDone !== false) {
      await refreshState({ silent: true, force: true })
    }
    if (disposed || token !== runToken || !owns(done)) return
    try {
      await opts.onDone?.(done)
    } catch (err) {
      toast.error(t('任务完成后的刷新失败：{err}', { err: humanizeError(err) }))
    }
  }

  async function failJob(failed: Job): Promise<void> {
    active.value = false
    clearTimers()
    job.value = failed
    bumpJobs()
    const raw = failed.error || failed.message || t('任务执行失败')
    const msg = humanizeError(raw)
    const label = taskLabel(opts.task)
    toast.error(t('{label}失败：{msg}', { label, msg }))
    // Partial results (e.g. saved checkpoints / cleaned stems) may exist; refresh quietly.
    void refreshState({ silent: true, force: true })
    try {
      await opts.onError?.(failed)
    } catch {
      /* ignore */
    }
  }

  function track(id: string, initial?: Partial<Job>): void {
    runToken++
    claimJob(id)
    bumpJobs()
    jobId.value = id
    active.value = true
    pollFailures = 0
    job.value = {
      id,
      task: opts.task,
      status: 'queued',
      progress: 0,
      stage: t('已提交'),
      message: t('等待后台开始…'),
      log: [],
      result: null,
      error: null,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      ...initial,
    }
    startAutoRefresh()
    schedule(300)
  }

  /** Submit a task; returns the job id or null when rejected / already busy. */
  async function submit(params: Record<string, unknown>): Promise<string | null> {
    if (disposed || submitting.value || running.value) return null
    const token = ++runToken
    const scope = scopeKey()
    submitting.value = true
    try {
      const res = await call<unknown>('submit', opts.task, params)
      const id = jobIdFromSubmit(res)
      lastSubmitted.set(scope, id)
      if (!disposed && token === runToken && scope === scopeKey()) track(id)
      return id
    } catch (err) {
      if (!(err instanceof BridgeError)) {
        toast.error(humanizeError(err))
      }
      return null
    } finally {
      submitting.value = false
    }
  }

  /**
   * Attach to a queued/running job of this task that is already running in the backend
   * (e.g. user switched tabs and came back while a long task was still running).
   */
  async function resume(): Promise<boolean> {
    if (active.value || running.value || submitting.value || disposed) return false
    const token = runToken
    try {
      const list = await callSilent<JobSummary[]>('jobs', [12, true], { timeoutMs: 12_000 })
      if (disposed || token !== runToken || !Array.isArray(list)) return false
      const matches = list.filter((j) => j && owns(j) && (j.status === 'running' || j.status === 'queued'))
      const preferred = lastSubmitted.get(scopeKey())
      const hit = matches.find((j) => j.id === preferred) || matches[0]
      if (!hit) return false
      const full = await callSilent<Job | null>('job', [hit.id], { timeoutMs: 12_000 })
      if (disposed || token !== runToken || !full || full.id !== hit.id || !owns(full)) return false
      if (full.status !== 'running' && full.status !== 'queued') return false
      track(full.id, full)
      return true
    } catch {
      return false
    }
  }

  /** Stop polling without clearing the currently displayed job (used when leaving the page). */
  function stop(): void {
    active.value = false
    clearTimers()
  }

  function reset(): void {
    stop()
    runToken++
    jobId.value = null
    job.value = null
  }

  function onVisibilityChange(): void {
    if (!active.value || disposed) return
    if (!document.hidden) {
      bumpJobs()
      // Returning to the page: poll immediately instead of waiting out the slowed interval.
      clearPoll()
      schedule(120)
    }
  }

  document.addEventListener('visibilitychange', onVisibilityChange)

  onBeforeUnmount(() => {
    disposed = true
    active.value = false
    runToken++
    clearTimers()
    document.removeEventListener('visibilitychange', onVisibilityChange)
  })

  return {
    job,
    submitting,
    active,
    running,
    isBusy,
    progress,
    submit,
    resume,
    stop,
    reset,
    track,
  }
}
