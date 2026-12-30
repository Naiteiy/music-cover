<script setup lang="ts">
/**
 * 独立工具 · 分离台：上传/选择原曲 → ephemeral import → separate（自动链式）→ 结果分轨
 * （波形/试听/在 Finder 显示/删除）→ 清空当前临时结果 / 清理全部临时项目。
 * 不进入项目列表，不调用 set_active_project；会话状态保存在 localStorage，刷新/切页可恢复。
 */
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import BottomActionBar from '@/components/BottomActionBar.vue'
import DropZone from '@/components/DropZone.vue'
import EmptyState from '@/components/EmptyState.vue'
import JobProgress from '@/components/JobProgress.vue'
import PageHeader from '@/components/PageHeader.vue'
import SeparateOptions from '@/components/SeparateOptions.vue'
import StemCard from '@/components/StemCard.vue'
import SubTabs from '@/components/SubTabs.vue'
import {
  fileAuditionKey,
  isAuditionLoading,
  isAuditionPaused,
  isAuditionPlaying,
  stopAudition,
  toggleFileAudition,
} from '@/lib/audition'
import { call, callSilent } from '@/lib/bridge'
import { t, tm } from '@/lib/i18n'
import { confirmDialog } from '@/lib/confirm'
import { convertedChildrenOf, diarizationStatus, uvrBlockers } from '@/lib/derived'
import { cleanDisplayName, fileNameOf, formatDuration, formatTimeAgo, sortStems, stemAbsPath } from '@/lib/format'
import {
  ephemeralProjects,
  hasBackend,
  navigateTo,
  needsSetup,
  projectById,
  refreshState,
  state,
} from '@/lib/store'
import { toast } from '@/lib/toast'
import { loadSeparateSession, saveSeparateSession, DEFAULT_SEPARATE_OPTIONS } from '@/lib/tool-session'
import { useFileIntake } from '@/lib/uploader'
import { useStemPayloads } from '@/lib/use-stem-payloads'
import { useTaskRunner } from '@/lib/use-task-runner'
import type { Job, Project, SeparationOptions, Stem } from '@/lib/types'

const backendOk = computed(() => hasBackend.value && !needsSetup.value)

/* ------------------------------------------------------------ session state */

const session = loadSeparateSession()
const currentId = ref<string | null>(session.projectId || '')
const pendingImportJobId = ref<string | null>(session.pendingImportJobId || '')
const newSourcePath = ref<string>(session.sourcePath || '')
const newSourceName = ref<string>(session.sourceName || '')
const options = ref<SeparationOptions>({ ...(session.options || DEFAULT_SEPARATE_OPTIONS) })
const optionsOpen = ref(false)
const attempted = ref(false)
const chainBusy = ref(false)
const alive = ref(true)

const intake = useFileIntake({ multiple: false })
const uploading = computed(() => intake.uploading.value || intake.upload.active)

const project = computed<Project | null>(() => (currentId.value ? projectById(currentId.value) : null))
const projectValid = computed(() => !!project.value)
const stems = computed<Stem[]>(() => sortStems(project.value?.stems || []))
const hasStems = computed(() => stems.value.length > 0)
const { entries, retry } = useStemPayloads(computed(() => (projectValid.value ? currentId.value : null)), stems)

const recent = computed<Project[]>(() => [...ephemeralProjects.value].sort((a, b) => (b.updated_at || '').localeCompare(a.updated_at || '')))

/* ------------------------------------------------------------ sub-tabs (分离设置 | 分离结果(N)) */

type TabKey = 'settings' | 'results'
// Restored session with stems → open results; otherwise start from settings (upload / options).
const tab = ref<TabKey>(currentId.value && (projectById(currentId.value)?.stems || []).length ? 'results' : 'settings')
const tabs = computed(() => [
  { key: 'settings', label: t('分离设置'), icon: 'sliders' },
  { key: 'results', label: t('分离结果'), icon: 'waveform', count: stems.value.length },
])

function scrollMainTop(): void {
  const el = document.getElementById('app-main')
  if (el) el.scrollTo({ top: 0, behavior: 'instant' as ScrollBehavior })
}

function setTab(key: string): void {
  const k = key === 'results' ? 'results' : 'settings'
  // Opening the results tab without a selected temp project: load the latest temp result that has stems,
  // so the tab is never an empty dead-end while recent results exist.
  if (k === 'results' && !currentId.value && !newSourcePath.value && !pendingImportJobId.value) {
    const latest = recent.value.find((p) => (p.stems || []).length > 0)
    if (latest) {
      currentId.value = latest.id
      persist()
    }
  }
  if (tab.value === k) return
  tab.value = k
  scrollMainTop()
}

const diar = computed(() => diarizationStatus(state.value))
const diarReady = computed(() => diar.value.ready)

// A separation result arriving (e.g. job completed while the page was mounting, or via background refresh)
// should reveal the 分离结果 tab instead of leaving the user on the settings tab.
watch(
  () => stems.value.length > 0,
  (now, prev) => {
    if (now && !prev && !pendingImportJobId.value) setTab('results')
  },
)
const blockers = computed(() => uvrBlockers(state.value, options.value))
const optionsSummary = computed(() => {
  const modelLabel = options.value.vocal_model === 'kim' ? 'Kim' : options.value.vocal_model === 'karaoke' ? 'Karaoke' : 'HQ3'
  const parts = [modelLabel]
  if (options.value.dereverb) parts.push(t('去混响'))
  if (options.value.denoise) parts.push(t('降噪'))
  parts.push(options.value.multi_singer && diarReady.value ? t('多人声分轨') : t('单人声'))
  return parts.join(' · ')
})

/* v0.2.3 slim bar options: model + enabled processing only (no redundant 单人声) */
const barOptionsSummary = computed(() => {
  const modelLabel = options.value.vocal_model === 'kim' ? 'Kim' : options.value.vocal_model === 'karaoke' ? 'Karaoke' : 'HQ3'
  const parts = [modelLabel]
  if (options.value.dereverb) parts.push(t('去混响'))
  if (options.value.denoise) parts.push(t('降噪'))
  if (options.value.multi_singer && diarReady.value) parts.push(t('多人声分轨'))
  return parts.join(' · ')
})

function persist(extra: Record<string, unknown> = {}): void {
  saveSeparateSession({
    projectId: currentId.value,
    pendingImportJobId: pendingImportJobId.value,
    sourcePath: newSourcePath.value || null,
    sourceName: newSourceName.value || null,
    options: { ...options.value },
    ...extra,
  })
}

watch(
  () => options.value,
  () => {
    persist()
  },
  { deep: true },
)

watch(diarReady, (ready) => {
  if (!ready && options.value.multi_singer) options.value = { ...options.value, multi_singer: false }
})

/* ------------------------------------------------------------ runners */

const importRunner = useTaskRunner({ task: 'import', ephemeral: true, onDone: (job) => void onImportDone(job) })
const separateRunner = useTaskRunner({
  task: 'separate',
  projectId: () => currentId.value,
  onDone(job) {
    const res = (job.result || {}) as { stem_ids?: string[] }
    const n = Array.isArray(res.stem_ids) ? res.stem_ids.length : stems.value.length
    toast.success(t('临时分离完成，已生成 {n} 个分轨', { n }), t('结果保存在临时项目；可试听、在 Finder 显示，或清理临时结果'))
    setTab('results')
    void refreshResults()
  },
})
const importJob = computed(() => importRunner.job.value)
const separateJob = computed(() => separateRunner.job.value)
const job = computed<Job | null>(() => {
  if (importRunner.isBusy.value) return importJob.value
  if (separateRunner.isBusy.value) return separateJob.value
  if (chainBusy.value) return importJob.value || separateJob.value
  return separateJob.value || importJob.value
})
const busy = computed(() => importRunner.isBusy.value || separateRunner.isBusy.value || chainBusy.value || uploading.value)
const anyJob = computed(() => importRunner.isBusy.value || separateRunner.isBusy.value || chainBusy.value)

/* ------------------------------------------------------------ source & chain */

const selectedSource = computed(() => {
  if (project.value && project.value.source) {
    const src = project.value.source
    const abs = state.value.workspace && project.value.id && src.rel ? `${String(state.value.workspace).replace(/[\\/]+$/, '')}/projects/${project.value.id}/${src.rel}` : ''
    return { kind: 'project' as const, name: src.filename || project.value.name, path: abs, duration: src.duration || 0 }
  }
  if (newSourcePath.value) {
    return { kind: 'new' as const, name: newSourceName.value || cleanDisplayName(fileNameOf(newSourcePath.value)), path: newSourcePath.value, duration: 0 }
  }
  return null
})

const sourceAuditionKey = computed(() => (selectedSource.value?.path ? fileAuditionKey(selectedSource.value.path) : ''))
const sourcePlaying = computed(() => isAuditionPlaying(sourceAuditionKey.value))
const sourceLoading = computed(() => isAuditionLoading(sourceAuditionKey.value))
const sourcePaused = computed(() => isAuditionPaused(sourceAuditionKey.value))

function playSource(): void {
  const s = selectedSource.value
  if (!s?.path) return
  void toggleFileAudition(s.path, s.name)
}

async function onPickSource(): Promise<void> {
  if (busy.value || !backendOk.value) return
  const paths = await intake.pickPaths()
  if (paths.length) setNewSource(paths[0])
}

async function onDropSource(files: File[]): Promise<void> {
  if (busy.value || !backendOk.value) return
  const paths = await intake.uploadFiles(files)
  if (paths.length) setNewSource(paths[0])
}

function setNewSource(path: string): void {
  stopAudition()
  currentId.value = null
  pendingImportJobId.value = null
  newSourcePath.value = path
  newSourceName.value = cleanDisplayName(fileNameOf(path))
  attempted.value = false
  persist()
}

function clearSource(): void {
  if (busy.value) return
  stopAudition()
  if (project.value) {
    // Drop current temporary result selection (file kept until cleanup).
    currentId.value = null
  }
  newSourcePath.value = ''
  newSourceName.value = ''
  pendingImportJobId.value = null
  persist()
}

function selectRecent(p: Project): void {
  if (busy.value) return
  stopAudition()
  currentId.value = p.id
  pendingImportJobId.value = null
  newSourcePath.value = ''
  newSourceName.value = ''
  persist()
  setTab('results')
}

function clearCurrentRefs(): void {
  currentId.value = null
  pendingImportJobId.value = null
  persist()
}

const sourceError = computed(() => {
  if (!attempted.value) return ''
  if (!selectedSource.value) return t('请先上传或选择原曲文件')
  return ''
})

const startBlockReason = computed(() => {
  if (!backendOk.value) return t('本地后端未就绪，请先到设置页安装/修复运行环境')
  if (uploading.value || anyJob.value) return t('任务进行中…')
  if (blockers.value.length) return tm(blockers.value[0])
  if (!selectedSource.value) return t('请先上传或选择原曲文件')
  return ''
})
const canStart = computed(() => !startBlockReason.value)
const startLabel = computed(() => {
  if (uploading.value) return t('正在上传原曲…')
  if (importRunner.isBusy.value) return t('正在导入原曲…')
  if (separateRunner.isBusy.value) return t('正在分离…')
  if (project.value && hasStems.value && !newSourcePath.value) return t('重新分离')
  return t('开始分离')
})

const chaining = ref(false)

async function onImportDone(job: Job): Promise<void> {
  // Only chain imports that belong to this tool session.
  if (!pendingImportJobId.value) return
  if (job.id !== pendingImportJobId.value) {
    const pj = await callSilent<Job | null>('job', [pendingImportJobId.value], { timeoutMs: 12000 }).catch(() => null)
    if (pj && pj.status === 'done') await chainImportResult(pj)
    return
  }
  await chainImportResult(job)
}

async function chainImportResult(job: Job): Promise<void> {
  if (chaining.value) return
  chaining.value = true
  chainBusy.value = true
  try {
    const res = (job.result || {}) as { project_ids?: string[] }
    const ids = Array.isArray(res.project_ids) ? res.project_ids.filter((x) => typeof x === 'string') : []
    if (!ids.length) {
      toast.error(t('导入完成但未生成临时项目'), t('请展开任务日志查看原因'))
      pendingImportJobId.value = null
      persist()
      return
    }
    const pid = ids[0]
    currentId.value = pid
    pendingImportJobId.value = null
    newSourcePath.value = ''
    newSourceName.value = ''
    persist()
    if (!projectById(pid)) await refreshState({ silent: true, force: true })
    // MPS / GPU serial: wait for import to finish (it has) then submit separate.
    const ok = await separateRunner.submit({
      project_id: pid,
      options: { ...options.value, multi_singer: options.value.multi_singer && diarReady.value },
    })
    if (!ok) toast.warning(t('临时项目已创建，但自动分离未能启动'), t('可点击「重新分离」再次尝试'))
  } finally {
    chaining.value = false
    chainBusy.value = false
  }
}

let recoverTimer = 0

async function recoverPending(): Promise<void> {
  const pending = pendingImportJobId.value
  if (!pending || !alive.value) return
  const pj = await callSilent<Job | null>('job', [pending], { timeoutMs: 12000 }).catch(() => null)
  if (!alive.value) return
  if (!pj) {
    pendingImportJobId.value = null
    persist()
    return
  }
  if (pj.status === 'done') {
    await chainImportResult(pj)
    return
  }
  if (pj.status === 'error') {
    pendingImportJobId.value = null
    persist()
    toast.error(t('原曲导入失败：{err}', { err: tm(String(pj.error || pj.message || t('未知错误'))) }))
    return
  }
  recoverTimer = window.setTimeout(() => void recoverPending(), 800)
}

async function onStart(): Promise<void> {
  attempted.value = true
  if (startBlockReason.value) {
    toast.warning(startBlockReason.value, blockers.value.length ? t('可在设置页一键下载缺失模型，或关闭缺少模型的选项') : undefined)
    // No source yet → guide the user to the upload/options tab instead of failing silently from the results tab.
    if (!selectedSource.value) setTab('settings')
    return
  }
  stopAudition()
  const opts = { ...options.value, multi_singer: options.value.multi_singer && diarReady.value }

  // Case A: operate on the currently selected temporary project (re-separate).
  if (currentId.value && !newSourcePath.value) {
    if (hasStems.value) {
      const ok = await confirmDialog({
        title: t('重新分离会清空当前临时结果'),
        message: t('将删除当前临时项目里的 {n} 个分轨并按新选项重新分离。\n临时项目的原曲会保留；当前分离结果无法恢复。\n\n确定继续？', { n: stems.value.length }),
        confirmText: t('重新分离'),
        danger: true,
      })
      if (!ok) return
    }
    await separateRunner.submit({ project_id: currentId.value, options: opts })
    return
  }

  // Case B: new source → ephemeral import then auto separate.
  if (newSourcePath.value) {
    const id = await importRunner.submit({ paths: [newSourcePath.value], ephemeral: true })
    if (id) {
      pendingImportJobId.value = id
      persist()
    }
    return
  }
}

/* ------------------------------------------------------------ results & cleanup */

async function refreshResults(): Promise<void> {
  await refreshState({ silent: true, force: true })
  if (currentId.value && !projectById(currentId.value)) {
    clearCurrentRefs()
  }
}

function sourceLabelOf(stem: Stem): string {
  const src = (project.value?.stems || []).find((s) => s.id === stem.source_stem_id)
  return src?.label || ''
}
function modelLabelOf(): string {
  return ''
}
function childrenOf(stem: Stem): Stem[] {
  return convertedChildrenOf(project.value, stem.id)
}

async function onDeleteStem(stem: Stem): Promise<void> {
  if (!project.value || busy.value) {
    toast.warning(t('任务运行中，暂不能删除分轨'))
    return
  }
  const kids = childrenOf(stem)
  const ok = await confirmDialog({
    title: t('删除分轨「{name}」？', { name: stem.label }),
    message: kids.length ? t('该操作会一并删除由它转换出的 {n} 个版本。', { n: kids.length }) : t('该分轨会从临时项目中移除，且无法恢复（临时项目不会进入项目列表）。'),
    confirmText: t('删除分轨'),
    danger: true,
  })
  if (!ok) return
  stopAudition()
  try {
    await call('delete_stem', project.value.id, stem.id)
    await refreshState({ silent: true, force: true })
    toast.success(t('已删除「{name}」', { name: stem.label }))
  } catch {
    /* call() already toasted */
  }
}

async function onRevealStem(stem: Stem): Promise<void> {
  if (!project.value) return
  const abs = stemAbsPath(state.value.workspace, project.value.id, stem)
  try {
    const ok = await call<boolean>('reveal', abs)
    if (ok === false) toast.warning(t('无法在文件夹中显示'), t('文件可能已被移动：{path}', { path: abs }))
    else toast.success(t('已在文件夹中显示'), abs)
  } catch {
    /* call() already toasted */
  }
}

async function revealProjectDir(): Promise<void> {
  if (!project.value) return
  const dir = `${String(state.value.workspace || '').replace(/[\\/]+$/, '')}/projects/${project.value.id}`
  try {
    const ok = await call<boolean>('reveal', dir)
    if (ok === false) toast.warning(t('无法在文件夹中显示'), dir)
    else toast.success(t('已在文件夹中显示临时项目目录'))
  } catch {
    /* call() already toasted */
  }
}

async function clearCurrent(): Promise<void> {
  if (!project.value || busy.value) return
  const ok = await confirmDialog({
    title: t('清空当前临时结果？'),
    message: t('将删除临时项目「{name}」及其 {n} 个分轨。\n\n不会影响正式项目、原始文件与已导出的文件。', { name: project.value.name, n: stems.value.length }),
    confirmText: t('清空临时结果'),
    danger: true,
  })
  if (!ok) return
  stopAudition()
  try {
    await call('delete_project', project.value.id)
    currentId.value = null
    persist()
    await refreshState({ silent: true, force: true })
    toast.success(t('已清空当前临时结果'))
  } catch {
    await refreshState({ silent: true, force: true })
    if (currentId.value && !projectById(currentId.value)) clearCurrentRefs()
  }
}

async function cleanupAll(): Promise<void> {
  if (busy.value) {
    toast.warning(t('任务进行中，请等待完成后再清理临时项目'))
    return
  }
  if (!recent.value.length) {
    toast.info(t('没有需要清理的临时项目'))
    return
  }
  const ok = await confirmDialog({
    title: t('清理全部 {n} 个临时项目？', { n: recent.value.length }),
    message: t('将删除所有由独立工具产生的临时项目及其音频文件（正在运行任务的临时项目会被跳过）。\n\n正式项目、模型与已导出文件不受影响。'),
    confirmText: t('全部清理'),
    danger: true,
  })
  if (!ok) return
  stopAudition()
  try {
    const res = await call<{ deleted?: number; failed?: string[] }>('cleanup_tool_projects')
    const n = Number(res?.deleted) || 0
    await refreshState({ silent: true, force: true })
    if (currentId.value && !projectById(currentId.value)) clearCurrentRefs()
    if (res?.failed?.length) {
      toast.warning(t('已清理 {n} 个临时项目，{failed} 个清理失败', { n, failed: res.failed.length }), tm(res.failed[0]))
      return
    }
    toast.success(n > 0 ? t('已清理 {n} 个临时项目', { n }) : t('没有可清理的临时项目'), n > 0 ? t('工作区中对应临时项目目录已删除') : t('可能仍有任务在运行，请稍后再试'))
  } catch {
    /* call() already toasted */
  }
}

/* ------------------------------------------------------------ lifecycle */

function onVisible(): void {
  if (!document.hidden && pendingImportJobId.value) void recoverPending()
}

onMounted(async () => {
  document.addEventListener('visibilitychange', onVisible)
  // Validate restored session against live state.
  if (currentId.value && !projectById(currentId.value)) {
    currentId.value = null
    persist()
  }
  if (pendingImportJobId.value) {
    void recoverPending()
  } else {
    void separateRunner.resume()
  }
})

onBeforeUnmount(() => {
  alive.value = false
  window.clearTimeout(recoverTimer)
  document.removeEventListener('visibilitychange', onVisible)
  stopAudition()
})
</script>

<template>
  <div class="page-stack tool-separate">
    <PageHeader
      :eyebrow="t('TOOL · 独立使用')"
      :title="t('分离台')"
      :desc="t('上传任意歌曲，一键拆出伴奏与干净人声（可选去混响、降噪、多人声分轨）。结果保存在临时项目，不会进入项目列表；可试听、在 Finder 显示或随时清理。')"
      :back-label="t('返回首页')"
      @back="navigateTo('home')"
    >
      <template #actions>
        <button v-if="recent.length" type="button" class="btn" :title="t('清理所有工具页产生的临时项目')" @click="cleanupAll">
          <AppIcon name="eraser" :size="14" /> {{ t('清理全部临时项目') }}
          <span class="badge badge-neutral" style="margin-left: 2px">{{ recent.length }}</span>
        </button>
        <button type="button" class="btn" @click="navigateTo('project-new')">
          <AppIcon name="folderPlus" :size="14" /> {{ t('新建正式项目') }}
        </button>
      </template>
    </PageHeader>

    <div v-if="needsSetup" class="callout warn">
      <AppIcon name="zap" :size="16" class="callout-icon" />
      <div class="callout-body">
        <div class="callout-title">{{ t('运行环境尚未就绪') }}</div>
        <div>{{ t('分离需要 UVR 引擎。请先到设置页安装/修复运行环境，再回来使用独立分离台。') }}</div>
        <div style="margin-top: 7px">
          <button type="button" class="btn btn-sm btn-primary" @click="navigateTo('settings')"><AppIcon name="settings" :size="13" /> {{ t('前往设置安装') }}</button>
        </div>
      </div>
    </div>
    <div v-else-if="!hasBackend" class="callout danger">
      <AppIcon name="alert" :size="16" class="callout-icon" />
      <div class="callout-body">{{ t('本地后端尚未就绪，暂时无法导入与分离。') }}</div>
    </div>

    <!-- task progress pinned on top (always visible while a job exists) -->
    <JobProgress v-if="job" :job="job" :title="importRunner.isBusy.value ? t('导入原曲（临时项目）') : t('分离任务')" />

    <SubTabs :tabs="tabs" :model-value="tab" testid-prefix="separate" :aria-label="t('分离台子页签')" @update:model-value="setTab" />

    <!-- ============================ tab: 分离设置 ============================ -->
    <section
      v-if="tab === 'settings'"
      id="subtab-panel-settings"
      class="subtab-panel"
      role="tabpanel"
      aria-labelledby="subtab-settings"
      data-testid="subtab-panel-settings"
    >
      <section class="card card-pad" data-testid="tool-separate-source">
        <div class="page-section-head">
          <div>
            <div class="eyebrow">{{ t('STEP 1 · 原曲') }}</div>
            <div class="page-section-title"><AppIcon name="fileAudio" :size="16" /> {{ t('上传或选择原曲') }}</div>
          </div>
          <span class="page-section-sub">{{ t('临时项目 · 不进入项目列表') }}</span>
        </div>

        <DropZone
          v-if="!selectedSource"
          :title="t('把原曲音频拖到这里，或点击选择')"
          :desc="t('支持网易云 .ncm 自动解密，以及 mp3 / wav / flac / m4a 等常见格式。文件会复制到工作区，原始文件不会被修改。')"
          :hint="t('拖拽上传经 base64 传输，超大文件建议用「选择文件」')"
          icon="fileAudio"
          :button-text="t('选择原曲文件')"
          :busy="uploading || anyJob"
          :disabled="!backendOk"
          :progress-text="t('正在上传 {done} / {total} · {name}', { done: intake.upload.done + 1, total: intake.upload.total, name: intake.upload.current })"
          :progress-pct="intake.upload.total ? Math.round((intake.upload.done / intake.upload.total) * 100) : -1"
          :formats="['NCM', 'MP3', 'WAV', 'FLAC', 'M4A', 'AAC', 'OGG']"
          @pick="onPickSource"
          @drop="onDropSource"
        />

        <div v-else class="ts-source card-inner">
          <div class="ts-src-cover"><AppIcon name="fileAudio" :size="21" /></div>
          <div class="ts-src-body">
            <div class="ts-src-title-row">
              <span class="ts-src-name" :title="selectedSource.name">{{ selectedSource.name }}</span>
              <span v-if="project" class="badge badge-warn"><AppIcon name="eraser" :size="11" /> {{ t('临时项目') }}</span>
              <span v-else class="badge badge-info">{{ t('待导入') }}</span>
              <span v-if="selectedSource.duration" class="badge badge-neutral">{{ formatDuration(selectedSource.duration) }}</span>
            </div>
            <div class="ts-src-sub">
              <template v-if="project">{{ t('临时项目「{name}」· 原曲已保存在临时项目内', { name: project.name }) }}</template>
              <template v-else>
                <span class="mono ts-src-path" :title="selectedSource.path">{{ selectedSource.path }}</span>
              </template>
            </div>
          </div>
          <div class="ts-src-actions">
            <button
              type="button"
              class="btn btn-sm"
              :class="{ 'btn-primary': sourcePlaying }"
              :disabled="busy || !selectedSource.path"
              :aria-label="sourcePlaying ? t('暂停原曲') : t('试听原曲')"
              @click="playSource"
            >
              <span v-if="sourceLoading" class="spinner" />
              <AppIcon v-else :name="sourcePlaying ? 'pause' : 'play'" :size="12" />
              {{ sourceLoading ? t('加载中') : sourcePlaying ? t('暂停') : sourcePaused ? t('继续') : t('试听原曲') }}
            </button>
            <button type="button" class="btn btn-sm" :disabled="busy || !backendOk" @click="onPickSource">
              <AppIcon name="refresh" :size="13" /> {{ t('更换原曲') }}
            </button>
            <button type="button" class="icon-btn danger btn-sm" :disabled="busy" :aria-label="t('清空原曲选择')" :title="t('移除')" @click="clearSource">
              <AppIcon name="trash" :size="14" />
            </button>
          </div>
        </div>
        <div v-if="sourceError" class="field-error"><AppIcon name="alert" :size="12" /> {{ sourceError }}</div>
        <div v-if="intake.failed.value.length" class="callout danger" style="margin-top: 2px">
          <AppIcon name="alert" :size="15" class="callout-icon" />
          <div class="callout-body">
            <div v-for="f in intake.failed.value" :key="f.name" style="font-size: 11.5px">{{ t('· 上传失败 {name}：{err}', { name: f.name, err: f.error }) }}</div>
          </div>
        </div>
      </section>

      <section class="card card-pad" data-testid="tool-separate-options">
        <div class="page-section-head">
          <div>
            <div class="eyebrow">{{ t('STEP 2 · 分离选项') }}</div>
            <div class="page-section-title"><AppIcon name="sliders" :size="16" /> {{ t('选择分离方式') }}</div>
          </div>
          <button type="button" class="btn btn-sm btn-ghost" :aria-expanded="optionsOpen" @click="optionsOpen = !optionsOpen">
            {{ optionsOpen ? t('收起') : t('展开修改') }}
            <AppIcon :name="optionsOpen ? 'chevronDown' : 'chevronRight'" :size="13" />
          </button>
        </div>
        <div v-if="!optionsOpen" class="ts-opts-summary">
          <AppIcon name="separate" :size="14" />
          <span>{{ optionsSummary }}</span>
          <span class="faint">{{ t('（默认 HQ3 + 去混响 + 降噪；展开可切换模型、多人声分轨等）') }}</span>
        </div>
        <SeparateOptions v-else v-model="options" :disabled="busy" :show-blockers="true" compact />
        <div v-if="blockers.length && optionsOpen" class="callout warn" style="margin-top: 2px">
          <AppIcon name="alert" :size="15" class="callout-icon" />
          <div class="callout-body">
            {{ t('当前选项缺少资源，无法开始分离：') }}
            <span v-for="b in blockers" :key="b" style="display: block; font-size: 11.5px; line-height: 1.6">· {{ tm(b) }}</span>
            <div style="margin-top: 5px">
              <button type="button" class="btn btn-sm" @click="navigateTo('settings')"><AppIcon name="download" :size="13" /> {{ t('前往设置下载') }}</button>
            </div>
          </div>
        </div>
        <div class="ts-note">
          <AppIcon name="info" :size="12" /> {{ t('独立分离台使用临时项目：不会出现在项目列表，也不会更改「当前项目」；清理可在本页或设置页进行。任务进行期间可切换页面，任务会在后台继续。') }}
        </div>
      </section>
    </section>

    <!-- ============================ tab: 分离结果(N) ============================ -->
    <section
      v-else
      id="subtab-panel-results"
      class="subtab-panel"
      role="tabpanel"
      aria-labelledby="subtab-results"
      data-testid="subtab-panel-results"
    >
      <section v-if="project && hasStems" class="card card-pad results" data-testid="tool-separate-results">
        <div class="page-section-head">
          <div>
            <div class="eyebrow">{{ t('RESULT · 结果分轨') }}</div>
            <div class="page-section-title">
              <AppIcon name="waveform" :size="16" /> {{ t('分离结果') }}
              <span class="badge badge-neutral">{{ t('{n} 条分轨', { n: stems.length }) }}</span>
            </div>
          </div>
          <div class="row-wrap">
            <button type="button" class="btn btn-sm" :disabled="busy" @click="revealProjectDir">
              <AppIcon name="folderOpen" :size="13" /> {{ t('显示结果目录') }}
            </button>
            <button type="button" class="btn btn-sm btn-ghost" :disabled="busy" @click="clearCurrent">
              <AppIcon name="eraser" :size="13" /> {{ t('清空临时结果') }}
            </button>
          </div>
        </div>
        <div class="ts-result-hint">
          <AppIcon name="check" :size="13" /> {{ t('中间文件已自动清理，仅保留最终分轨；每轨可试听、拖动波形定位、在 Finder 显示或删除。') }}
        </div>
        <div class="stem-grid">
          <StemCard
            v-for="s in stems"
            :key="s.id"
            :stem="s"
            :project-id="project.id"
            :entry="entries[s.id]"
            :busy="busy"
            :source-label="sourceLabelOf(s)"
            :model-label="modelLabelOf()"
            :converted-children="childrenOf(s)"
            :revealable="true"
            :show-convert-link="false"
            @delete="onDeleteStem"
            @retry="retry"
            @reveal="onRevealStem"
          />
        </div>
      </section>

      <div v-else class="card empty-result">
        <EmptyState
          :icon="project ? 'sparkles' : 'separate'"
          :title="project ? t('正在等待分离结果') : t('分离结果会显示在这里')"
          :desc="project ? t('临时项目已创建；若分离任务尚未开始，请点击底部「重新分离」或等待任务完成。') : t('上传原曲并点击底部「开始分离」后，这里会出现伴奏、人声（或多人声分轨）卡片，可逐个试听、查看波形、在 Finder 显示与清理。')"
        >
          <button type="button" class="btn btn-primary" @click="setTab('settings')">
            <AppIcon name="upload" :size="14" /> {{ t('前往分离设置') }}
          </button>
          <button v-if="job" type="button" class="btn" @click="scrollMainTop">
            <AppIcon name="refresh" :size="13" /> {{ t('查看任务进度') }}
          </button>
        </EmptyState>
      </div>
    </section>

    <!-- recent temp results: page-level history, always reachable regardless of active tab -->
    <section v-if="recent.length" class="card card-pad recent-box" data-testid="separate-recent">
      <div class="page-section-head">
        <div class="page-section-title" style="font-size: 13px"><AppIcon name="history" :size="15" /> {{ t('最近临时结果') }} <span class="badge badge-neutral">{{ recent.length }}</span></div>
        <button type="button" class="link-text" :disabled="busy" @click="cleanupAll">
          <AppIcon name="eraser" :size="12" /> {{ t('全部清理') }}
        </button>
      </div>
      <div class="recent-list">
        <div
          v-for="p in recent"
          :key="p.id"
          class="recent-row"
          :class="{ active: p.id === currentId }"
          role="button"
          tabindex="0"
          :aria-label="t('查看临时结果 {name}', { name: p.name })"
          @click="selectRecent(p)"
          @keydown.enter.prevent="selectRecent(p)"
        >
          <span class="rr-icon"><AppIcon name="separate" :size="14" /></span>
          <span class="rr-main">
            <span class="rr-name">{{ p.name }}</span>
            <span class="rr-meta">{{ t('{n} 条分轨 · {time}', { n: (p.stems || []).length, time: tm(formatTimeAgo(p.updated_at || p.created_at)) }) }}</span>
          </span>
          <span v-if="p.id === currentId" class="badge badge-accent">{{ t('当前查看') }}</span>
          <AppIcon name="chevronRight" :size="13" class="rr-arrow" />
        </div>
      </div>
      <div class="ts-note" style="margin-top: 2px">
        <AppIcon name="info" :size="12" /> {{ t('临时项目保存在工作区 projects/ 下，名称以「临时 · 」开头；不会出现在项目列表。可在设置页统一清理，或在结果区删除单个分轨。') }}
      </div>
    </section>

    <!-- fixed bottom action bar: summary + primary "开始/重新分离" -->
    <BottomActionBar
      :primary-label="startLabel"
      :primary-icon="project && hasStems ? 'refresh' : 'separate'"
      :primary-loading="busy"
      :primary-loading-label="startLabel"
      :primary-disabled="!canStart"
      :primary-title="startBlockReason || startLabel"
      :aria-label="t('分离台操作栏')"
      @primary="onStart"
    >
      <template #summary>
        <span class="ab-text" :title="t('分离选项：{summary}', { summary: optionsSummary })"><b>{{ t('选项') }}</b> <span class="ab-ell" :title="barOptionsSummary">{{ barOptionsSummary }}</span></span>
        <span class="ab-dot" aria-hidden="true">·</span>
        <span class="ab-text" :title="t('已有 {n} 条分轨；仅保留最终片段，中间文件已自动清理', { n: stems.length })"><b>{{ t('已有') }}</b> <span class="ab-ell">{{ t('{n} 条分轨', { n: stems.length }) }}</span></span>
        <span class="ab-dot" aria-hidden="true">·</span>
        <span class="ab-text" :title="project ? (project.ephemeral ? t('临时项目 · 不进入项目列表，可随时清理') : t('正式项目')) : t('待导入 · 将创建临时项目')"><span class="ab-ell">{{ project ? (project.ephemeral ? t('临时项目') : t('项目（单数）')) : t('待导入') }}</span></span>
        <template v-if="startBlockReason">
          <span class="ab-dot" aria-hidden="true">·</span>
          <span class="ab-chip warn" :title="startBlockReason"><AppIcon name="alert" :size="12" /> <b>{{ startBlockReason }}</b></span>
        </template>
      </template>

    </BottomActionBar>
  </div>
</template>

<style scoped>

/* single-column tab panels (no side-by-side unequal columns) */
.tool-separate .card-pad {
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-width: 0;
}

.tool-separate .page-section-head,
.results .page-section-head {
  margin-bottom: 0;
}

.tool-separate .eyebrow {
  margin-bottom: 3px;
}

.row-wrap {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.card-inner {
  background: #1c1c1e;
}

.ts-source {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 11px;
  border-radius: 8px;
  border: 1px solid rgba(77, 163, 255, 0.36);
  background: #2f3034;
  flex-wrap: wrap;
}

.ts-src-cover {
  width: 42px;
  height: 42px;
  border-radius: 8px;
  display: grid;
  place-items: center;
  flex: none;
  color: #fff;
  background: var(--accent-grad);
  box-shadow: none;
}

.ts-src-body {
  flex: 1;
  min-width: 180px;
}

.ts-src-title-row {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.ts-src-name {
  font-size: 13.5px;
  font-weight: 720;
  color: #fff;
  line-height: 1.4;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 100%;
}

.ts-src-sub {
  font-size: 11px;
  color: var(--muted);
  line-height: 1.5;
  margin-top: 2px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.ts-src-path {
  font-size: 11px;
  color: var(--faint);
}

.ts-src-actions {
  display: flex;
  align-items: center;
  gap: 5px;
  flex-wrap: wrap;
  flex: none;
}

.ts-opts-summary {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  padding: 8px 10px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: #1c1c1e;
  font-size: 12px;
  color: var(--text-2);
  line-height: 1.5;
}

.ts-opts-summary svg {
  color: #6ab4ff;
}

.ts-note {
  display: flex;
  align-items: flex-start;
  gap: 5px;
  font-size: 11px;
  color: var(--faint);
  line-height: 1.55;
}

.ts-note svg {
  flex: none;
  margin-top: 2px;
}

.ts-result-hint {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 11.5px;
  color: #8bea95;
  line-height: 1.5;
}

/* full-width equal-height results grid */
.stem-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  grid-auto-rows: 1fr;
  align-items: stretch;
  gap: 10px;
}

.stem-grid > * {
  min-width: 0;
  height: 100%;
}

.empty-result {
  min-height: 300px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.empty-result > .empty {
  width: 100%;
}

.recent-box {
  padding: 13px 14px;
}

.recent-list {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.recent-row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 7px 9px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: #1c1c1e;
  cursor: pointer;
  transition: border-color 0.15s ease, background 0.15s ease;
}

.recent-row:hover {
  border-color: var(--border-strong);
  background: #2a2a2d;
}

.recent-row:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}

.recent-row.active {
  border-color: rgba(77, 163, 255, 0.52);
  background: #2f3034;
}

.rr-icon {
  width: 28px;
  height: 28px;
  border-radius: 8px;
  display: grid;
  place-items: center;
  flex: none;
  background: var(--accent-soft);
  border: 1px solid rgba(77, 163, 255, 0.28);
  color: #9ecbff;
}

.rr-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.rr-name {
  font-size: 12.5px;
  font-weight: 650;
  color: var(--text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.rr-meta {
  font-size: 11px;
  color: var(--faint);
  line-height: 1.45;
}

.rr-arrow {
  color: var(--faint);
  flex: none;
}

@media (max-width: 1024px) {
  .stem-grid {
    grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  }
}

@media (max-width: 640px) {
  .stem-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
