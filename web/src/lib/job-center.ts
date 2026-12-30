/**
 * Global task center: polls `jobs()` so the topbar badge, popover and home recent-tasks stay in sync
 * regardless of which page submitted a task (or whether the user navigated away while it ran).
 *
 * - Jobs tracked by a page's `useTaskRunner` are "claimed": that page shows its own progress/toast.
 * - Jobs finished while nobody is tracking them (page unmounted / started elsewhere) get a global
 *   completion/failure toast and refresh `get_state()`.
 */
import { reactive } from 'vue'
import { callSilent } from './bridge'
import { taskLabel } from './derived'
import { humanizeError } from './errors'
import { t, tm } from './i18n'
import { refreshState, setup } from './store'
import { toast } from './toast'
import type { Job, JobSummary } from './types'

const claimed = new Set<string>()
const prevStatus = new Map<string, string>()

let pollTimer = 0
let started = false
let refreshing = false
let refreshAgain = false
let refreshStateQueued = false
let refreshStateTimer = 0

export const jobCenter = reactive({
  jobs: [] as JobSummary[],
  loaded: false,
  open: false,
  expandedId: null as string | null,
  expandedJob: null as Job | null,
  expandedLoading: false,
  lastUpdated: 0,
})

export function runningJobCount(): number {
  return jobCenter.jobs.filter((j) => j.status === 'queued' || j.status === 'running').length
}

export function claimJob(id: string): void {
  if (id) claimed.add(id)
}

export function isClaimed(id: string): boolean {
  return claimed.has(id)
}

function scheduleStateRefresh(): void {
  if (refreshStateQueued) return
  refreshStateQueued = true
  refreshStateTimer = window.setTimeout(() => {
    refreshStateQueued = false
    void refreshState({ silent: true, force: true })
  }, 350)
}

function detectTransitions(next: JobSummary[]): void {
  let dirty = false
  for (const j of next) {
    const prev = prevStatus.get(j.id)
    const becameFinished = (j.status === 'done' || j.status === 'error') && (prev === 'queued' || prev === 'running')
    if (becameFinished) {
      dirty = true
      if (!claimed.has(j.id)) {
        if (j.status === 'done') {
          toast.success(t('「{task}」已完成', { task: taskLabel(j.task) }), tm(j.message || ''))
        } else {
          toast.error(t('「{task}」失败：{msg}', { task: taskLabel(j.task), msg: humanizeError(j.error || j.message || t('任务失败')) }))
        }
      }
    }
  }
  prevStatus.clear()
  for (const j of next) prevStatus.set(j.id, j.status)
  if (dirty) scheduleStateRefresh()
}

export async function refreshJobs(): Promise<void> {
  if (setup.active) return
  if (refreshing) {
    refreshAgain = true
    return
  }
  refreshing = true
  try {
    const list = await callSilent<JobSummary[]>('jobs', [14], { timeoutMs: 15_000 })
    if (Array.isArray(list)) {
      detectTransitions(list)
      jobCenter.jobs = list
      jobCenter.loaded = true
      jobCenter.lastUpdated = Date.now()
      if (jobCenter.expandedId) {
        const summary = list.find((j) => j.id === jobCenter.expandedId)
        if (!summary) {
          jobCenter.expandedId = null
          jobCenter.expandedJob = null
        } else if (jobCenter.expandedJob && jobCenter.expandedJob.id === summary.id) {
          // keep expanded detail fresh (status/progress/log)
          void refreshExpanded()
        }
      }
    }
  } catch {
    /* backend may be down; keep last snapshot */
  } finally {
    refreshing = false
    if (refreshAgain) {
      refreshAgain = false
      void refreshJobs()
    }
  }
}

export async function refreshExpanded(): Promise<void> {
  if (setup.active) return
  const id = jobCenter.expandedId
  if (!id) return
  jobCenter.expandedLoading = true
  try {
    const job = await callSilent<Job | null>('job', [id], { timeoutMs: 15_000 })
    if (jobCenter.expandedId !== id) return
    jobCenter.expandedJob = job
  } catch {
    /* keep previous */
  } finally {
    jobCenter.expandedLoading = false
  }
}

export function bumpJobs(): void {
  void refreshJobs()
  if (jobCenter.expandedId) void refreshExpanded()
}

export function openPanel(): void {
  jobCenter.open = true
  void refreshJobs()
  if (jobCenter.expandedId) void refreshExpanded()
}

export function closePanel(): void {
  jobCenter.open = false
}

export function togglePanel(): void {
  if (jobCenter.open) closePanel()
  else openPanel()
}

export function toggleExpand(id: string): void {
  if (jobCenter.expandedId === id) {
    jobCenter.expandedId = null
    jobCenter.expandedJob = null
    return
  }
  jobCenter.expandedId = id
  jobCenter.expandedJob = null
  void refreshExpanded()
}

/** Poll interval: faster while something is running or the panel is open; slower when idle/hidden. */
function nextDelay(): number {
  if (typeof document !== 'undefined' && document.hidden) return 5000
  if (runningJobCount() > 0 || jobCenter.open) return 1500
  return 3000
}

function tick(): void {
  if (!started) return
  void refreshJobs().finally(() => {
    if (!started) return
    pollTimer = window.setTimeout(tick, nextDelay())
  })
}

export function startJobCenter(): void {
  if (started) return
  started = true
  window.clearTimeout(pollTimer)
  pollTimer = window.setTimeout(tick, 500)
}

export function stopJobCenter(): void {
  started = false
  window.clearTimeout(pollTimer)
  pollTimer = 0
  window.clearTimeout(refreshStateTimer)
  refreshStateTimer = 0
  refreshStateQueued = false
}

/** Reset transient state (used when the bridge goes away / reconnect). */
export function resetJobCenter(): void {
  stopJobCenter()
  claimed.clear()
  prevStatus.clear()
  jobCenter.jobs = []
  jobCenter.loaded = false
  jobCenter.open = false
  jobCenter.expandedId = null
  jobCenter.expandedJob = null
  jobCenter.expandedLoading = false
}
