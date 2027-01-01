<script setup lang="ts">
/**
 * 设置：运行环境（Python/安装脚本）、引擎状态、缺失依赖一键下载、数据与工作区清理、
 * 高级路径设置、关于与合规（版本/开源许可/版权/单实例与并发风险）。
 */
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import JobProgress from '@/components/JobProgress.vue'
import PageHeader from '@/components/PageHeader.vue'
import LanguageSwitch from '@/components/LanguageSwitch.vue'
import RuntimeSetupCard from '@/components/RuntimeSetupCard.vue'
import { call } from '@/lib/bridge'
import { copyTextToClipboard } from '@/lib/clipboard'
import { t, tm } from '@/lib/i18n'
import { confirmDialog } from '@/lib/confirm'
import { depsForModule, engineIssues } from '@/lib/derived'
import { formatBytes, platformLabel } from '@/lib/format'
import { clearAllAudio } from '@/lib/audio'
import { stopAudition } from '@/lib/audition'
import {
  app,
  ephemeralProjects,
  hasBackend,
  loadRuntime,
  navigateTo,
  needsSetup,
  refreshState,
  reloadBackend,
  state,
} from '@/lib/store'
import { toast } from '@/lib/toast'
import { checkForUpdate, isUpdateSupported, updateState } from '@/lib/updater'
import { useTaskRunner } from '@/lib/use-task-runner'
import type { AppSettings, DepItem } from '@/lib/types'

const refreshing = ref(false)
const opening = ref(false)
const cleaningTemp = ref(false)
const saving = ref(false)
const advOpen = ref(false)
const advDirty = ref(false)

function engineState(key: string): { ok?: boolean; message?: string } | undefined {
  return (state.value.engines as unknown as Record<string, { ok?: boolean; message?: string } | undefined>)?.[key]
}

const engineCards = computed(() => {
  const e = state.value.engines as unknown as Record<string, { ok?: boolean; message?: string } | undefined> | undefined
  const diarDeps = depsForModule(state.value, 'diarization')
  const ff = e?.ffmpeg
  return [
    {
      key: 'uvr',
      name: t('UVR 人声分离'),
      icon: 'separate',
      desc: t('HQ3 / Kim / Karaoke 分离模型 · 去混响 · 降噪'),
      ok: e?.uvr ? !!e.uvr.ok : false,
      message: e?.uvr?.message || '',
      deps: depsForModule(state.value, 'uvr'),
      optional: false,
    },
    {
      key: 'rvc',
      name: t('RVC 音色转换 / 训练'),
      icon: 'rvc',
      desc: t('Applio · ContentVec · rmvpe / fcpe · 40k 预训练'),
      ok: e?.rvc ? !!e.rvc.ok : false,
      message: e?.rvc?.message || '',
      deps: depsForModule(state.value, 'rvc'),
      optional: false,
    },
    {
      key: 'diarization',
      name: t('多人声分轨'),
      icon: 'layers',
      desc: t('sherpa-onnx 离线说话人分离 · 重叠段检测'),
      ok: (e?.diarization ? !!e.diarization.ok : false) && diarDeps.length === 0,
      message: e?.diarization?.message || (diarDeps.length ? t('缺少多人声离线模型') : ''),
      deps: diarDeps,
      optional: true,
    },
    {
      key: 'ffmpeg',
      name: t('FFmpeg 音频工具'),
      icon: 'waveform',
      desc: t('MP3 导出 · 视频音轨提取 · 音频转码'),
      ok: ff ? !!ff.ok : false,
      message: ff?.message || (ff ? '' : t('未返回 FFmpeg 状态；若导出 MP3 失败请检查本机 FFmpeg')),
      deps: [] as DepItem[],
      optional: true,
    },
  ]
})

const deps = computed<DepItem[]>(() => state.value.deps || [])
const depsSizeMB = computed(() => deps.value.reduce((s, d) => s + (Number(d.size_mb) || 0), 0))
const depsSizeLabel = computed(() => Math.round(depsSizeMB.value))
const tempCount = computed(() => ephemeralProjects.value.length)
const issues = computed(() => engineIssues(state.value))
/** “检测到 N 项需要处理” 的计数：优先 issues + 任务错误；仅缺依赖而无 issues 时退回依赖项数。 */
const warningCount = computed(() => issues.value.length + taskErrorEntries.value.length || deps.value.length)

/* ------------------------------------------------------------ refresh / workspace */

async function onRefresh(): Promise<void> {
  if (refreshing.value) return
  refreshing.value = true
  try {
    await loadRuntime()
    const ok = await reloadBackend({ silent: true })
    if (ok) toast.success(t('已刷新运行环境与引擎状态'))
  } finally {
    refreshing.value = false
  }
}

async function onOpenWorkspace(): Promise<void> {
  if (opening.value) return
  opening.value = true
  try {
    await call('open_workspace')
  } catch {
    /* call() already toasted */
  } finally {
    opening.value = false
  }
}

async function copyText(text: string, what: string): Promise<void> {
  if (await copyTextToClipboard(text)) toast.success(t('已复制{what}', { what }))
  else toast.warning(t('复制失败，请手动选择文本复制'))
}

/* ------------------------------------------------------------ deps download */

const depsRunner = useTaskRunner({
  task: 'download_deps',
  autoRefreshMs: 2500,
  onDone() {
    toast.success(t('缺失依赖下载完成'), t('已重新检测引擎状态，可继续分离 / 转换 / 训练'))
  },
})
const depsJob = computed(() => depsRunner.job.value)
const downloading = computed(() => depsRunner.isBusy.value)
const canDownload = computed(() => hasBackend.value && !needsSetup.value && deps.value.length > 0 && !downloading.value)

async function onDownloadDeps(): Promise<void> {
  if (!canDownload.value) return
  if (downloading.value) return
  await depsRunner.submit({})
}

function depModuleLabel(d: DepItem): string {
  const mod = String(d.module || '')
  if (mod === 'uvr') return 'UVR'
  if (mod === 'rvc') return 'RVC'
  if (mod === 'diarization') return t('多人声')
  if (mod === 'ffmpeg') return 'FFmpeg'
  return mod || t('资源')
}

/* ------------------------------------------------------------ data cleanup */

async function onCleanupTemp(): Promise<void> {
  if (cleaningTemp.value || !hasBackend.value) return
  if (!tempCount.value) {
    toast.info(t('没有需要清理的临时工具项目'))
    return
  }
  const ok = await confirmDialog({
    title: t('清理全部 {n} 个临时工具项目？', { n: tempCount.value }),
    message: t('将删除独立工具页产生的临时项目及其音频文件（正在运行任务的临时项目会被跳过）。\n\n正式项目、模型、工具转换结果与已导出文件不受影响。'),
    confirmText: t('清理临时项目'),
    danger: true,
  })
  if (!ok) return
  cleaningTemp.value = true
  stopAudition()
  try {
    const res = await call<{ deleted?: number }>('cleanup_tool_projects')
    const n = Number(res?.deleted) || 0
    await refreshState({ silent: true, force: true })
    toast.success(n > 0 ? t('已清理 {n} 个临时项目', { n }) : t('没有可清理的临时项目'), n > 0 ? t('工作区中对应临时项目目录已删除') : t('可能仍有任务在运行，请稍后再试'))
  } catch {
    /* call() already toasted */
  } finally {
    cleaningTemp.value = false
  }
}

function onClearAudioCache(): void {
  stopAudition()
  clearAllAudio()
  toast.success(t('已清理音频预览缓存'), t('仅释放内存中的解码/波形缓存，不会删除任何磁盘文件'))
}

/* ------------------------------------------------------------ advanced paths */

const PATH_FIELDS: Array<{ key: keyof AppSettings; label: string; hint: string; placeholder: string }> = [
  { key: 'uvr_python', label: t('UVR Python 解释器'), hint: t('UVR 分离使用的 Python（含 audio-separator）'), placeholder: t('留空自动探测，如 envs/uvr/bin/python') },
  { key: 'rvc_dir', label: t('Applio (RVC) 目录'), hint: t('RVC 推理/训练引擎所在目录'), placeholder: t('留空自动探测，如 rvc/Applio') },
  { key: 'rvc_python', label: t('RVC Python 解释器'), hint: t('RVC 使用的 Python 解释器'), placeholder: t('留空自动探测（通常位于 rvc_dir 内）') },
  { key: 'uvr_models_dir', label: t('UVR 模型目录'), hint: t('存放 UVR 分离 / 去混响 / 降噪模型'), placeholder: t('留空使用默认 engines 下模型目录') },
  { key: 'rvc_models_dir', label: t('RVC 音色库目录'), hint: t('训练/导入的模型保存在此处；修改后已有模型不会自动迁移'), placeholder: t('留空使用默认 workspace 下模型目录') },
  { key: 'ffmpeg', label: t('FFmpeg 可执行文件'), hint: t('用于 MP3 导出、视频音轨提取与转码'), placeholder: t('留空自动探测（PATH 或 engines 内 ffmpeg）') },
]

const advForm = reactive<Record<string, string>>({})
const advOriginal = ref<Record<string, string>>({})

function currentSettings(): Record<string, string> {
  const s = state.value.settings || {}
  const out: Record<string, string> = {}
  for (const f of PATH_FIELDS) out[f.key as string] = String(s[f.key] || '')
  return out
}

function syncAdv(): void {
  const cur = currentSettings()
  for (const f of PATH_FIELDS) advForm[f.key as string] = cur[f.key as string] || ''
  advOriginal.value = { ...cur }
  advDirty.value = false
}

watch(
  () => state.value.settings,
  () => {
    if (!advDirty.value) syncAdv()
  },
  { immediate: true, deep: true },
)

watch(
  advForm,
  () => {
    advDirty.value = PATH_FIELDS.some((f) => (advForm[f.key as string] || '') !== (advOriginal.value[f.key as string] || ''))
  },
  { deep: true },
)

function buildPatch(): Record<string, string> {
  const patch: Record<string, string> = {}
  for (const f of PATH_FIELDS) patch[f.key as string] = (advForm[f.key as string] || '').trim()
  return patch
}

async function savePaths(reset = false): Promise<void> {
  if (saving.value) return
  saving.value = true
  try {
    const patch = reset ? Object.fromEntries(PATH_FIELDS.map((f) => [f.key as string, ''])) : buildPatch()
    await call('save_settings', patch)
    await loadRuntime()
    await refreshState({ silent: true, force: true })
    syncAdv()
    toast.success(reset ? t('已清空路径设置并恢复自动探测') : t('路径设置已保存，并已重新检测引擎状态'))
  } catch {
    /* call() already toasted */
  } finally {
    saving.value = false
  }
}

/* ------------------------------------------------------------ about */

const versionText = computed(() => state.value.version || '0.2.8')

/* ------------------------------------------------------------ update */
const updateSupported = computed(() => isUpdateSupported())
const releaseNotesUrl = 'https://github.com/Naiteiy/music-cover/releases/latest'
const updateStatusKind = computed<'idle' | 'ok' | 'warn' | 'err'>(() => {
  if (updateState.checking) return 'idle'
  if (updateState.phase === 'error') return 'err'
  if (updateState.info?.hasUpdate) return 'warn'
  if (updateState.info && updateState.lastCheckedAt) return 'ok'
  return 'idle'
})
const updateStatusText = computed(() => {
  if (!updateSupported.value) return t('当前环境不支持应用内更新（仅桌面应用可用）')
  if (updateState.checking) return t('正在检查更新…')
  if (updateState.phase === 'error') return updateState.error || t('检查更新失败')
  if (updateState.info?.hasUpdate) return t('发现新版本 v{version}，请升级后继续使用。', { version: updateState.info.latest })
  if (updateState.info && updateState.lastCheckedAt) {
    return t('已是最新版本 v{version}', { version: updateState.info.current || updateState.info.latest || versionText.value })
  }
  return t('尚未检查更新，点击「检查更新」立即检测。')
})
async function onCheckUpdate(): Promise<void> {
  if (updateState.checking || !updateSupported.value) return
  await checkForUpdate({ manual: true })
}
const modeText = computed(() => (app.mock ? t('浏览器 Mock 演示模式（非真实后端）') : t('Electron 桌面应用')))
const platformText = computed(() => platformLabel(state.value.platform || app.platform))
const versionsText = computed(() => {
  const v = app.versions
  if (!v) return ''
  return [v.app ? `App ${v.app}` : '', v.electron ? `Electron ${v.electron}` : '', v.chrome ? `Chrome ${v.chrome}` : '', v.node ? `Node ${v.node}` : '']
    .filter(Boolean)
    .join(' · ')
})
const adoptedTasks = computed(() => state.value.tasks || [])
const taskErrorEntries = computed(() => Object.entries(state.value.task_errors || {}).filter(([, v]) => !!v))

const OPEN_SOURCE = [
  t('Applio（RVC 推理与训练，MIT）'),
  t('audio-separator / UVR 分离与去混响、降噪模型'),
  t('sherpa-onnx（离线多人声说话人分离）'),
  t('ncmdump（.ncm 解密）· FFmpeg（转码/导出）'),
  t('Vue 3 · Vite · Electron（界面与桌面壳）'),
]

onMounted(() => {
  void loadRuntime()
  void depsRunner.resume()
  syncAdv()
})

onBeforeUnmount(() => {
  /* runner cleans itself */
})
</script>

<template>
  <div class="page-stack settings-page">
    <PageHeader
      :eyebrow="t('SETTINGS · 系统')"
      :title="t('设置')"
      :desc="t('运行环境安装/修复、引擎与依赖状态、数据与工作区清理、高级路径设置，以及版本与合规说明。')"
      :back-label="t('返回首页')"
      @back="navigateTo('home')"
    >
      <template #actions>
        <button type="button" class="btn" :disabled="refreshing" @click="onRefresh">
          <span v-if="refreshing" class="spinner" />
          <AppIcon v-else name="refresh" :size="14" /> {{ refreshing ? t('检测中…') : t('刷新检测') }}
        </button>
        <button type="button" class="btn" :disabled="opening || !hasBackend" @click="onOpenWorkspace">
          <span v-if="opening" class="spinner" />
          <AppIcon v-else name="folderOpen" :size="14" /> {{ t('打开工作区') }}
        </button>
      </template>
    </PageHeader>

    <!-- interface language (v0.2.6) -->
    <LanguageSwitch />

    <!-- runtime setup -->
    <RuntimeSetupCard variant="settings" />

    <!-- issue summary (issue #1: one-click download directly inside the warning callout) -->
    <div v-if="issues.length || taskErrorEntries.length || deps.length" class="callout warn" data-testid="settings-warning">
      <AppIcon name="alert" :size="16" class="callout-icon" />
      <div class="callout-body">
        <div class="callout-title">{{ t('检测到 {n} 项需要处理', { n: warningCount }) }}</div>
        <div v-for="i in issues" :key="i.key" class="issue-line">· {{ t('{label}：{detail}', { label: i.label, detail: i.detail }) }}</div>
        <div v-for="[k, v] in taskErrorEntries" :key="k" class="issue-line">· {{ t('{label}：{detail}', { label: k, detail: tm(v) }) }}</div>
        <div v-if="deps.length" class="issue-actions" data-testid="settings-warning-actions">
          <button
            type="button"
            class="btn btn-primary btn-sm warning-dl-btn"
            data-testid="settings-warning-download"
            :disabled="!canDownload"
            :aria-busy="downloading ? 'true' : 'false'"
            :title="downloading ? t('正在下载缺失依赖，请稍候…') : canDownload ? t('下载全部 {n} 项缺失模型/资源（约 {mb} MB）', { n: deps.length, mb: depsSizeLabel }) : t('当前无法下载（请先完成运行环境安装或检查后端连接）')"
            @click="onDownloadDeps"
          >
            <span v-if="downloading" class="spinner" />
            <AppIcon v-else name="download" :size="14" />
            {{ downloading ? t('正在下载…') : t('一键下载缺失依赖（约 {mb} MB）', { mb: depsSizeLabel }) }}
          </button>
          <span class="issue-action-hint">
            <template v-if="downloading">{{ t('下载中，进度见下方「缺失依赖」；完成后自动重新检测并刷新本提示。') }}</template>
            <template v-else>
              {{ t('若提示 RVC 预训练资源（contentvec / rmvpe / fcpe / f0G40k / f0D40k）缺失，点此即可补齐（RVC 预训练约 780 MB；上方按钮按全部缺失项合计约 {mb} MB）。也可重新运行上方「安装 / 修复运行环境」（现在会自动下载缺失模型）。', { mb: depsSizeLabel }) }}
            </template>
          </span>
        </div>
        <div style="margin-top: 4px; font-size: 11.5px; color: var(--muted)">{{ t('部分功能可能不可用；可点上方按钮下载缺失模型（或到下方「缺失依赖」），也可重新运行「安装 / 修复运行环境」后刷新检测。') }}</div>
      </div>
    </div>

    <!-- engines (full-width group, 2x2 equal-height cards) -->
    <section class="card card-pad" data-testid="settings-engines">
      <div class="page-section-head">
        <div>
          <div class="eyebrow">{{ t('ENGINES · 引擎状态') }}</div>
          <div class="page-section-title"><AppIcon name="cpu" :size="16" /> {{ t('本地引擎') }}</div>
        </div>
        <span class="page-section-sub">{{ t('检测结果来自本地后端；缺失项可在上方提示框或下方「缺失依赖」一键下载（安装/修复运行环境也会自动下载缺失模型）') }}</span>
      </div>
      <div class="engine-grid">
        <div v-for="e in engineCards" :key="e.key" class="engine-card" :class="{ ok: e.ok, optional: e.optional }" :data-engine="e.key">
          <div class="ec-head">
            <span class="ec-icon" :class="{ ok: e.ok }"><AppIcon :name="e.icon" :size="18" /></span>
            <div class="ec-title-wrap">
              <div class="ec-name">{{ e.name }}<span v-if="e.optional" class="ec-opt">{{ t('可选') }}</span></div>
              <div class="ec-desc">{{ e.desc }}</div>
            </div>
            <span class="badge" :class="e.ok ? 'badge-ok' : e.optional ? 'badge-warn' : 'badge-danger'">
              <span class="dot" :class="e.ok ? 'dot-ok' : e.optional ? 'dot-warn' : 'dot-danger'" />
              {{ e.ok ? t('就绪') : e.optional ? t('未就绪（可选）') : t('未就绪') }}
            </span>
          </div>
          <div v-if="!e.ok || e.deps.length" class="ec-body">
            <div v-if="e.message" class="ec-msg">{{ tm(e.message) }}</div>
            <div v-if="e.deps.length" class="ec-deps">
              <span class="ec-deps-label">{{ t('缺少 {n} 项：', { n: e.deps.length }) }}</span>
              <span v-for="d in e.deps" :key="d.id" class="badge badge-warn">{{ tm(d.label || d.filename || d.id) }}</span>
            </div>
            <div v-if="e.optional && !e.message && !e.deps.length" class="ec-msg">{{ t('该引擎为可选能力；缺失时仅相关功能不可用（不影响基础分离/转换）。') }}</div>
          </div>
        </div>
      </div>
      <div v-if="!hasBackend" class="callout warn" style="margin-top: 2px">
        <AppIcon name="alert" :size="15" class="callout-icon" />
        <div class="callout-body">{{ t('本地后端未连接，暂时无法获取引擎状态；请先修复运行环境或重试连接。') }}</div>
      </div>
    </section>

    <!-- missing deps (full-width group) -->
    <section class="card card-pad" data-testid="settings-deps">
      <div class="page-section-head">
        <div>
          <div class="eyebrow">{{ t('DEPENDENCIES · 模型资源') }}</div>
          <div class="page-section-title">
            <AppIcon name="download" :size="16" /> {{ t('缺失依赖') }}
            <span v-if="deps.length" class="badge badge-warn">{{ t('{n} 项 · 约 {mb} MB', { n: deps.length, mb: Math.round(depsSizeMB) }) }}</span>
            <span v-else-if="hasBackend && !needsSetup" class="badge badge-ok"><AppIcon name="check" :size="11" /> {{ t('全部就绪') }}</span>
          </div>
        </div>
        <button type="button" class="btn btn-primary" :disabled="!canDownload" :title="deps.length ? t('下载全部缺失的模型与资源') : t('没有缺失依赖')" @click="onDownloadDeps">
          <span v-if="downloading" class="spinner" />
          <AppIcon v-else name="download" :size="15" />
          {{ downloading ? t('正在下载…') : deps.length ? t('一键下载全部缺失依赖') : t('无缺失依赖') }}
        </button>
      </div>
      <div class="panel-sub">
        {{ t('缺失的 UVR / RVC / 多人声模型会按需下载到引擎目录（需要网络；约 {mb} MB；RVC 预训练约 780 MB，支持重试与断点续传）。下载过程中会实时刷新进度与日志，完成后自动重新检测引擎；上方提示框与本区按钮状态一致。', { mb: Math.round(depsSizeMB) || 0 }) }}
      </div>
      <JobProgress v-if="depsJob" :job="depsJob" :title="t('下载缺失依赖')" />
      <div v-if="deps.length" class="dep-list">
        <div v-for="d in deps" :key="d.id" class="dep-row">
          <span class="dep-ico"><AppIcon name="download" :size="14" /></span>
          <div class="dep-main">
            <div class="dep-title-row">
              <span class="dep-name">{{ tm(d.label || d.filename || d.id) }}</span>
              <span class="badge badge-neutral">{{ depModuleLabel(d) }}</span>
              <span v-if="d.size_mb" class="badge badge-neutral">{{ formatBytes(Number(d.size_mb) * 1024 * 1024) }}</span>
            </div>
            <div class="dep-sub mono">{{ d.filename || d.id }}{{ d.dest ? ` → ${d.dest}` : '' }}</div>
          </div>
          <span class="badge badge-warn">{{ t('待下载') }}</span>
        </div>
      </div>
      <div v-else-if="needsSetup" class="callout warn" style="margin-top: 0">
        <AppIcon name="info" :size="15" class="callout-icon" />
        <div class="callout-body">{{ t('运行环境尚未就绪，依赖列表暂不可用；请先完成上方运行环境安装，再来下载模型资源。') }}</div>
      </div>
      <div v-else class="deps-empty">
        <AppIcon name="check" :size="16" /> {{ t('所有必需模型与资源均已就绪，无需下载。') }}
      </div>
    </section>

    <!-- data & workspace (full-width group) -->
    <section class="card card-pad" data-testid="settings-data">
        <div class="page-section-head">
          <div>
            <div class="eyebrow">{{ t('DATA · 数据与工作区') }}</div>
            <div class="page-section-title"><AppIcon name="folderOpen" :size="16" /> {{ t('工作区与清理') }}</div>
          </div>
        </div>
        <div class="data-block">
          <div class="data-label">{{ t('工作区（workspace）') }}</div>
          <div class="path-box">
            <div class="path-text" :title="state.workspace">{{ state.workspace || t('未连接后端，无法读取') }}</div>
            <button type="button" class="icon-btn btn-sm" :disabled="!state.workspace" :aria-label="t('复制工作区路径')" :title="t('复制路径')" @click="copyText(state.workspace || '', t('工作区路径'))">
              <AppIcon name="copy" :size="12" />
            </button>
          </div>
          <div class="field-hint">
            {{ t('项目（projects/）、工具转换结果（tools/convert/）、混音导出（exports/）、上传副本（uploads/）都保存在工作区；应用不会上传你的音频。') }}
          </div>
        </div>

        <div class="data-rows">
          <div class="data-row">
            <div class="dr-main">
              <div class="dr-title"><AppIcon name="eraser" :size="14" /> {{ t('临时工具项目') }} <span class="badge badge-neutral">{{ t('{n} 个', { n: tempCount }) }}</span></div>
              <div class="dr-desc">{{ t('独立工具页（分离台 / 混音台等）产生的临时项目不会出现在项目列表；清理会删除其目录与音频文件（正在运行任务的会被跳过）。') }}</div>
            </div>
            <button type="button" class="btn btn-sm" :disabled="cleaningTemp || !hasBackend || !tempCount" :title="!tempCount ? t('没有临时工具项目') : t('清理全部临时工具项目')" @click="onCleanupTemp">
              <span v-if="cleaningTemp" class="spinner" />
              <AppIcon v-else name="eraser" :size="13" /> {{ t('清理') }}
            </button>
          </div>
          <div class="data-row">
            <div class="dr-main">
              <div class="dr-title"><AppIcon name="waveform" :size="14" /> {{ t('音频预览缓存') }}</div>
              <div class="dr-desc">{{ t('释放内存中的解码音频与波形缓存（不会删除磁盘文件）；长会话或切换多个项目后如觉得卡顿可清理。') }}</div>
            </div>
            <button type="button" class="btn btn-sm" @click="onClearAudioCache"><AppIcon name="refresh" :size="13" /> {{ t('清理缓存') }}</button>
          </div>
          <div class="data-row">
            <div class="dr-main">
              <div class="dr-title"><AppIcon name="folderOpen" :size="14" /> {{ t('打开工作区目录') }}</div>
              <div class="dr-desc">{{ t('在系统文件管理器中打开工作区；可手动管理 uploads/picked_* 副本、tools/convert、exports 与项目目录。') }}</div>
            </div>
            <button type="button" class="btn btn-sm" :disabled="opening || !hasBackend" @click="onOpenWorkspace"><AppIcon name="folderOpen" :size="13" /> {{ t('打开') }}</button>
          </div>
        </div>
        <div class="field-hint">
          {{ t('说明：使用「选择文件」会先把文件复制到') }} <code class="inline-code">uploads/picked_*</code> {{ t('再交给后端；拖拽上传与模型导入也会复制到') }} <code class="inline-code">uploads/</code>{{ t('。这些副本不会自动删除，可定期在设置中打开工作区手动清理。') }}
        </div>
    </section>

    <!-- update (full-width group) -->
    <section class="card card-pad" data-testid="settings-update">
      <div class="page-section-head">
        <div>
          <div class="eyebrow">{{ t('UPDATE · 更新') }}</div>
          <div class="page-section-title"><AppIcon name="download" :size="16" /> {{ t('软件更新') }}</div>
        </div>
        <span class="badge badge-accent">v{{ versionText }}</span>
      </div>
      <div class="update-row">
        <div class="update-info">
          <div class="up-line">
            <span class="up-label">{{ t('当前版本') }}</span>
            <span class="up-ver">v{{ versionText }}</span>
          </div>
          <div class="up-desc">
            {{ updateSupported
              ? t('应用会在启动时自动通过 GitHub 检测更新；发现新版本时会弹出强制升级提示。也可以在这里手动检查。')
              : t('应用内更新仅桌面应用可用；当前为浏览器预览模式。') }}
          </div>
          <div class="up-status" :class="updateStatusKind">
            <AppIcon :name="updateStatusKind === 'ok' ? 'check' : updateStatusKind === 'idle' ? 'info' : 'alert'" :size="13" />
            <span>{{ updateStatusText }}</span>
          </div>
        </div>
        <div class="update-actions">
          <button
            type="button"
            class="btn btn-primary"
            data-testid="settings-check-update"
            :disabled="updateState.checking || !updateSupported"
            @click="onCheckUpdate"
          >
            <span v-if="updateState.checking" class="spinner" />
            <AppIcon v-else name="refresh" :size="14" />
            {{ updateState.checking ? t('正在检查更新…') : t('检查更新') }}
          </button>
          <a class="btn" data-testid="settings-release-notes" :href="releaseNotesUrl" target="_blank" rel="noopener">
            <AppIcon name="external" :size="14" />
            {{ t('更新日志') }}
          </a>
        </div>
      </div>
      <div class="up-foot">
        <span>{{ t('由 GitHub Releases 提供更新') }}</span>
        <span class="faint">GitHub · Naiteiy/music-cover</span>
      </div>
    </section>

    <!-- about (full-width group) -->
    <section class="card card-pad" data-testid="settings-about">
        <div class="page-section-head">
          <div>
            <div class="eyebrow">{{ t('ABOUT · 关于') }}</div>
            <div class="page-section-title"><AppIcon name="info" :size="16" /> {{ t('关于与合规') }}</div>
          </div>
          <span class="badge badge-accent">v{{ versionText }}</span>
        </div>
        <div class="about-facts">
          <div class="af-row"><span>{{ t('应用') }}</span><span>MusicCover Studio v{{ versionText }}</span></div>
          <div class="af-row"><span>{{ t('运行模式') }}</span><span>{{ modeText }}</span></div>
          <div class="af-row"><span>{{ t('平台') }}</span><span>{{ platformText }}</span></div>
          <div v-if="versionsText" class="af-row"><span>{{ t('运行时') }}</span><span class="mono af-small">{{ versionsText }}</span></div>
          <div class="af-row"><span>{{ t('工作区') }}</span><span class="mono af-small break">{{ state.workspace || '—' }}</span></div>
          <div class="af-row"><span>{{ t('后端版本') }}</span><span>{{ state.version || '—' }}</span></div>
          <div v-if="adoptedTasks.length" class="af-row"><span>{{ t('任务类型') }}</span><span class="af-small">{{ adoptedTasks.join(' · ') }}</span></div>
        </div>

        <div class="about-block">
          <div class="ab-title"><AppIcon name="sparkles" :size="14" /> {{ t('开源与致谢') }}</div>
          <ul class="ab-list">
            <li v-for="o in OPEN_SOURCE" :key="o">{{ o }}</li>
          </ul>
          <div class="field-hint">{{ t('各组件遵循其各自开源许可；本项目仅做本地工作流整合，不修改第三方模型版权归属。') }}</div>
        </div>

        <div class="about-block">
          <div class="ab-title"><AppIcon name="shield" :size="14" /> {{ t('版权与声音授权') }}</div>
          <div class="ab-text">
            {{ t('请仅导入你合法拥有的音频（含 .ncm 解密后的音频）、模型与参考素材；请仅使用本人或已获明确授权的声音训练与转换音色。翻唱作品、音色模型与导出音频的版权与使用责任由使用者自行承担；请遵守当地法律法规与平台规则。') }}
          </div>
        </div>

        <div class="about-block">
          <div class="ab-title"><AppIcon name="alert" :size="14" /> {{ t('单实例与并发风险') }}</div>
          <div class="ab-text">
            {{ t('桌面端为单实例应用（重复启动会聚焦已有窗口），请勿同时运行多个窗口或手动启动多个后端。分离 / 转换 / 训练 / 导入模型等重型任务会串行执行（尤其在 Apple Silicon MPS 上），同一项目同时只允许一个任务；训练或转换进行中请勿关闭应用、休眠或断电，否则任务会中断、可能留下未完成的中间文件。导出文件与转换结果不会自动清理，请自行管理磁盘空间。') }}
          </div>
        </div>

        <div class="about-foot">
          <span>{{ t('音乐翻唱本地工作台 · 全部处理在本机完成') }}</span>
          <span class="faint">{{ t('文档：docs/INSTALL.md · docs/ELECTRON.md · docs/CONTRACT_V2.md') }}</span>
        </div>
    </section>

    <!-- advanced paths (full-width group) -->
    <section class="card card-pad" data-testid="settings-advanced">
      <button type="button" class="adv-head" :aria-expanded="advOpen" @click="advOpen = !advOpen">
        <div class="adv-head-main">
          <div class="eyebrow">{{ t('ADVANCED · 高级') }}</div>
          <div class="page-section-title"><AppIcon name="sliders" :size="16" /> {{ t('高级路径设置') }}</div>
        </div>
        <span class="adv-summary">{{ advDirty ? t('有未保存的修改') : t('通常无需修改 · 留空自动探测') }}</span>
        <AppIcon :name="advOpen ? 'chevronDown' : 'chevronRight'" :size="15" class="adv-chev" />
      </button>
      <div v-if="advOpen" class="adv-body">
        <div class="callout warn" style="margin-top: 0">
          <AppIcon name="alert" :size="15" class="callout-icon" />
          <div class="callout-body">
            {{ t('修改路径后应用会重新检测引擎；填错可能导致引擎不可用。留空表示自动探测（推荐）。保存后立即生效，无需重启；如修改 RVC 音色库目录，已有模型不会自动迁移。') }}
          </div>
        </div>
        <div class="adv-grid">
          <div v-for="f in PATH_FIELDS" :key="f.key as string" class="field">
            <label class="field-label" :for="`adv-${f.key}`">{{ f.label }}</label>
            <input :id="`adv-${f.key}`" v-model="advForm[f.key as string]" class="input mono" type="text" :placeholder="f.placeholder" :disabled="saving" autocomplete="off" spellcheck="false" />
            <div class="field-hint">{{ f.hint }}</div>
          </div>
        </div>
        <div class="adv-actions">
          <button type="button" class="btn btn-primary" :disabled="saving || !advDirty" :title="advDirty ? t('保存并重新检测') : t('没有修改')" @click="savePaths(false)">
            <span v-if="saving" class="spinner" />
            <AppIcon v-else name="check" :size="14" /> {{ saving ? t('保存中…') : t('保存并重新检测') }}
          </button>
          <button type="button" class="btn" :disabled="saving || !advDirty" @click="syncAdv"><AppIcon name="refresh" :size="13" /> {{ t('撤销修改') }}</button>
          <button type="button" class="btn btn-ghost" :disabled="saving" :title="t('清空全部自定义路径并恢复自动探测')" @click="savePaths(true)">
            <AppIcon name="eraser" :size="13" /> {{ t('恢复自动探测') }}
          </button>
          <span v-if="advDirty" class="adv-dirty"><span class="dot dot-warn" /> {{ t('有未保存的修改') }}</span>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.settings-page {
  gap: 14px;
}

.settings-page .card-pad {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.settings-page .page-section-head {
  margin-bottom: 0;
}

.settings-page .page-section-head .eyebrow {
  margin-bottom: 3px;
}

.issue-line {
  font-size: 12px;
  line-height: 1.65;
  word-break: break-word;
}

/* 2x2 equal-height engine cards: equal tracks so all four cards stay aligned */
.engine-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  grid-auto-rows: 1fr;
  align-items: stretch;
  gap: 9px;
}

.engine-card {
  border-radius: 8px;
  border: 1px solid var(--border);
  background: #1c1c1e;
  padding: 10px 11px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  height: 100%;
  min-height: 92px;
  min-width: 0;
}

.engine-card.ok {
  border-color: rgba(76, 217, 100, 0.24);
}

.ec-head {
  display: flex;
  align-items: flex-start;
  gap: 9px;
}

.ec-icon {
  width: 34px;
  height: 34px;
  border-radius: 10px;
  display: grid;
  place-items: center;
  flex: none;
  background: var(--danger-soft);
  border: 1px solid rgba(255, 69, 58, 0.28);
  color: #ff7a72;
}

.ec-icon.ok {
  background: var(--ok-soft);
  border-color: rgba(76, 217, 100, 0.28);
  color: #7be387;
}

.ec-title-wrap {
  flex: 1;
  min-width: 0;
}

.ec-name {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 13px;
  font-weight: 700;
  color: #fff;
  line-height: 1.4;
}

.ec-opt {
  font-size: 11px;
  font-weight: 600;
  color: var(--faint);
  border: 1px solid var(--border);
  border-radius: 5px;
  padding: 0 4px;
}

.ec-desc {
  font-size: 11px;
  color: var(--muted);
  line-height: 1.5;
  margin-top: 1px;
}

.ec-head > .badge {
  flex: none;
}

.ec-body {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding-top: 6px;
  border-top: 1px dashed var(--border);
}

.ec-msg {
  font-size: 11.5px;
  color: var(--muted);
  line-height: 1.55;
  word-break: break-word;
}

.ec-deps {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-wrap: wrap;
  font-size: 11px;
}

.ec-deps-label {
  color: var(--faint);
}

.dep-list {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.dep-row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 7px 9px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: #1c1c1e;
}

.dep-ico {
  width: 28px;
  height: 28px;
  border-radius: 8px;
  display: grid;
  place-items: center;
  flex: none;
  background: var(--warn-soft);
  border: 1px solid rgba(255, 179, 0, 0.28);
  color: #ffc94d;
}

.dep-main {
  flex: 1;
  min-width: 0;
}

.dep-title-row {
  display: flex;
  align-items: center;
  gap: 5px;
  flex-wrap: wrap;
}

.dep-name {
  font-size: 12.5px;
  font-weight: 700;
  color: var(--text);
}

.dep-sub {
  font-size: 11px;
  color: var(--faint);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  margin-top: 1px;
}

.deps-empty {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 10px;
  border-radius: 10px;
  border: 1px dashed rgba(76, 217, 100, 0.35);
  background: rgba(76, 217, 100, 0.06);
  font-size: 12px;
  color: #8bea95;
}

.data-block {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.data-label {
  font-size: 11px;
  font-weight: 650;
  color: var(--faint);
}

.data-rows {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.data-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 9px;
  border-radius: 8px;
  border: 1px solid var(--border);
  background: #1c1c1e;
  flex-wrap: wrap;
}

.dr-main {
  flex: 1;
  min-width: 180px;
}

.dr-title {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 12.5px;
  font-weight: 700;
  color: var(--text);
  flex-wrap: wrap;
}

.dr-title svg {
  color: #6ab4ff;
}

.dr-desc {
  font-size: 11px;
  color: var(--muted);
  line-height: 1.55;
  margin-top: 2px;
}

.inline-code {
  font-family: var(--mono);
  font-size: 11px;
  padding: 1px 5px;
  border-radius: 5px;
  background: rgba(77, 163, 255, 0.14);
  color: #9ecbff;
  border: 1px solid rgba(77, 163, 255, 0.24);
}

.about-facts {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 9px 10px;
  border-radius: 8px;
  border: 1px solid var(--border);
  background: #1c1c1e;
}

.af-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
  font-size: 11.5px;
  color: var(--muted);
  line-height: 1.55;
}

.af-row > span:first-child {
  flex: none;
  color: var(--faint);
}

.af-row > span:last-child {
  text-align: right;
  color: var(--text-2);
  font-weight: 550;
  min-width: 0;
  word-break: break-word;
}

.af-small {
  font-size: 11px;
}

.about-block {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding-top: 8px;
  border-top: 1px dashed var(--border);
}

.ab-title {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 12px;
  font-weight: 700;
  color: var(--text);
}

.ab-title svg {
  color: #6ab4ff;
}

.ab-text {
  font-size: 11.5px;
  color: var(--muted);
  line-height: 1.65;
}

.ab-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
  font-size: 11.5px;
  color: var(--muted);
  line-height: 1.6;
}

.ab-list li {
  position: relative;
  padding-left: 10px;
}

.ab-list li::before {
  content: '';
  position: absolute;
  left: 1px;
  top: 7px;
  width: 3.5px;
  height: 3.5px;
  border-radius: 50%;
  background: #4da3ff;
}

.about-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
  padding-top: 8px;
  border-top: 1px dashed var(--border);
  font-size: 11px;
  color: var(--faint);
}

.adv-head {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  border: none;
  background: transparent;
  color: inherit;
  font-family: inherit;
  text-align: left;
  padding: 0;
  cursor: pointer;
}

.adv-head-main {
  flex: 1;
  min-width: 0;
}

.adv-head-main .eyebrow {
  margin-bottom: 2px;
}

.adv-head-main .page-section-title {
  margin: 0;
}

.adv-summary {
  font-size: 11.5px;
  color: var(--faint);
  white-space: nowrap;
}

.adv-chev {
  color: var(--faint);
  flex: none;
}

.adv-head:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 4px;
  border-radius: 8px;
}

.adv-body {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding-top: 10px;
  border-top: 1px dashed var(--border);
  animation: fadeUp 0.18s ease both;
}

.adv-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px 14px;
}

.adv-grid .field {
  gap: 3px;
}

.adv-grid .field-hint {
  font-size: 11px;
  line-height: 1.45;
}

.adv-actions {
  display: flex;
  align-items: center;
  gap: 7px;
  flex-wrap: wrap;
}

.adv-dirty {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 11px;
  color: #ffd166;
  margin-left: auto;
}

@media (max-width: 720px) {
  .engine-grid,
  .adv-grid {
    grid-template-columns: minmax(0, 1fr);
  }
  .adv-summary {
    display: none;
  }
}


/* issue #1: warning callout inline one-click download */
.issue-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 7px 9px;
  margin-top: 9px;
  min-width: 0;
}

.issue-actions .warning-dl-btn {
  flex: none;
  height: 32px;
  padding: 0 12px;
  gap: 5px;
  font-size: 12px;
  border-radius: 6px;
  white-space: nowrap;
}

.issue-action-hint {
  flex: 1 1 260px;
  min-width: 0;
  font-size: 11px;
  line-height: 1.5;
  color: var(--muted);
  word-break: break-word;
}

/* ---- v0.2.8 updater card ---- */
.update-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 18px;
  flex-wrap: wrap;
}
.update-info {
  flex: 1 1 360px;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 7px;
}
.up-line {
  display: flex;
  align-items: baseline;
  gap: 8px;
}
.up-label {
  font-size: 12px;
  color: var(--muted);
}
.up-ver {
  font-size: 15px;
  font-weight: 650;
  color: var(--text);
  font-variant-numeric: tabular-nums;
}
.up-desc {
  font-size: 12.5px;
  line-height: 1.65;
  color: var(--text-2);
}
.up-status {
  display: inline-flex;
  align-items: flex-start;
  gap: 6px;
  font-size: 12px;
  line-height: 1.5;
  color: var(--muted);
  word-break: break-word;
}
.up-status svg {
  flex: none;
  margin-top: 1px;
}
.up-status.ok { color: #7fe08b; }
.up-status.warn { color: #ffd58a; }
.up-status.err { color: #ff9a92; }
.update-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  flex: none;
}
.up-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px solid var(--border);
  font-size: 11px;
  color: var(--muted);
}

@media (max-width: 900px) {
  .update-row {
    flex-direction: column;
    align-items: stretch;
  }
  .update-actions .btn {
    flex: 1 1 auto;
    justify-content: center;
  }
  .issue-actions .warning-dl-btn {
    width: 100%;
    justify-content: center;
  }
}
</style>
