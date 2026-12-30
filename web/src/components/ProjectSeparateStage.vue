<script setup lang="ts">
/** Project detail "分离" stage: sub-tabs (分离设置 | 分离结果(N)) + options + (re)separate + job progress/log + stem cards.
 *  v0.2.2 layout: progress pinned on top, one tab visible at a time (no side-by-side unequal columns),
 *  fixed bottom action bar with summary + primary action. */
import { computed, onMounted, ref, watch } from 'vue'
import AppIcon from './AppIcon.vue'
import BottomActionBar from './BottomActionBar.vue'
import EmptyState from './EmptyState.vue'
import JobProgress from './JobProgress.vue'
import SeparateOptions from './SeparateOptions.vue'
import StemCard from './StemCard.vue'
import SubTabs from './SubTabs.vue'
import { call } from '@/lib/bridge'
import { t } from '@/lib/i18n'
import { confirmDialog } from '@/lib/confirm'
import {
  convertedCheckpointName,
  convertedChildrenOf,
  convertedToneName,
  diarizationStatus,
  findStem,
  uvrBlockers,
} from '@/lib/derived'
import { formatDuration, sortStems, stemAbsPath } from '@/lib/format'
import { stopAudition } from '@/lib/audition'
import { runningJobCount } from '@/lib/job-center'
import {
  hasBackend,
  navigateTo,
  refreshState,
  setStage,
  state,
} from '@/lib/store'
import { toast } from '@/lib/toast'
import { useStemPayloads } from '@/lib/use-stem-payloads'
import { useTaskRunner } from '@/lib/use-task-runner'
import { DEFAULT_SEPARATE_OPTIONS } from '@/lib/tool-session'
import type { Job, Project, SeparationOptions, Stem } from '@/lib/types'

const props = defineProps<{ project: Project }>()

const pid = computed(() => props.project.id)
const stems = computed<Stem[]>(() => sortStems(props.project.stems || []))
const { entries, retry } = useStemPayloads(pid, stems)

const options = ref<SeparationOptions>({ ...DEFAULT_SEPARATE_OPTIONS })
const diar = computed(() => diarizationStatus(state.value))
const diarReady = computed(() => diar.value.ready)
const blockers = computed(() => uvrBlockers(state.value, options.value))
const hasStems = computed(() => stems.value.length > 0)
const convertedCount = computed(() => stems.value.filter((s) => s.kind === 'converted').length)
const vocalCount = computed(() => stems.value.filter((s) => ['vocals', 'speaker', 'chorus'].includes(s.kind)).length)
const otherJobs = computed(() => runningJobCount())

/* ------------------------------------------------------------ sub-tabs */

type TabKey = 'settings' | 'results'
const tab = ref<TabKey>(stems.value.length ? 'results' : 'settings')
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
  if (tab.value === k) return
  tab.value = k
  // Tab switch must not drift: bring the scroll container back to the top of the stage.
  scrollMainTop()
}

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

function loadOptions(): void {
  const o = props.project.options || {}
  const model = o.vocal_model
  options.value = {
    vocal_model: model === 'kim' || model === 'karaoke' || model === 'hq3' ? model : 'hq3',
    dereverb: o.dereverb !== false,
    denoise: o.denoise !== false,
    multi_singer: !!o.multi_singer && diarReady.value,
  }
}

watch(
  () => props.project.id,
  () => {
    loadOptions()
    tab.value = stems.value.length ? 'results' : 'settings'
  },
  { immediate: true },
)

watch(diarReady, (ready) => {
  if (!ready && options.value.multi_singer) options.value = { ...options.value, multi_singer: false }
})

// Stems arriving from a background / auto separate job (e.g. mounted mid-job, or resumed via state refresh)
// should reveal the 分离结果 tab; the settings tab remains one click away and the bottom bar stays put.
watch(hasStems, (now, prev) => {
  if (now && !prev) setTab('results')
})

const runner = useTaskRunner({
  task: 'separate',
  projectId: () => pid.value,
  onDone(job) {
    const res = (job.result || {}) as { stem_ids?: string[] }
    const n = Array.isArray(res.stem_ids) ? res.stem_ids.length : stems.value.length
    toast.success(t('分离完成，已生成 {n} 个音频片段', { n }), t('中间文件已自动清理，只保留最终结果'))
    setTab('results')
  },
})

const job = computed(() => runner.job.value)
const busy = computed(() => runner.isBusy.value)
const actionsLocked = computed(() => busy.value || otherJobs.value > 0)

const startBlockReason = computed(() => {
  if (!hasBackend.value) return t('本地后端未就绪')
  if (busy.value) return t('分离任务进行中…')
  if (blockers.value.length) return blockers.value[0]
  return ''
})
const canStart = computed(() => !startBlockReason.value)
const startLabel = computed(() => {
  if (busy.value) return t('正在分离…')
  return hasStems.value ? t('重新分离') : t('开始分离')
})

async function onStart(): Promise<void> {
  if (startBlockReason.value) {
    toast.warning(startBlockReason.value, blockers.value.length ? t('可在设置页一键下载缺失模型') : undefined)
    return
  }
  if (hasStems.value) {
    const ok = await confirmDialog({
      title: t('重新分离会清空当前结果'),
      message: t('当前项目已有 {n} 个音频片段{extra}。\n\n重新分离会删除全部旧片段并重新生成伴奏与人声；原曲会保留，但当前分离结果与转换版本无法恢复。\n\n确定继续？', {
        n: stems.value.length,
        extra: convertedCount.value ? t('（含 {n} 个转换版本）', { n: convertedCount.value }) : '',
      }),
      confirmText: t('重新分离'),
      danger: true,
    })
    if (!ok) return
  }
  stopAudition()
  await runner.submit({
    project_id: props.project.id,
    options: { ...options.value, multi_singer: options.value.multi_singer && diarReady.value },
  })
}

function sourceLabelOf(stem: Stem): string {
  return findStem(props.project, stem.source_stem_id)?.label || ''
}
function modelLabelOf(stem: Stem): string {
  // Converted title already shows the tone name; the secondary line only carries the checkpoint.
  return convertedCheckpointName(stem, state.value)
}
function childrenOf(stem: Stem): Stem[] {
  return convertedChildrenOf(props.project, stem.id)
}

async function onDeleteStem(stem: Stem): Promise<void> {
  if (actionsLocked.value) {
    toast.warning(t('任务运行中或音频加载中，暂不能删除音频片段'))
    return
  }
  const kids = childrenOf(stem)
  const titleName = stem.kind === 'converted' ? convertedToneName(stem) : stem.label
  let msg = t('该音频文件会从项目与磁盘移除，且无法恢复。')
  if (kids.length > 0) msg = t('删除后，由它转换出的 {n} 个版本也会一并删除，且无法恢复。', { n: kids.length })
  else if (stem.kind === 'converted') msg = t('该转换版本会从项目中移除，且无法恢复；源人声不受影响。')
  const ok = await confirmDialog({ title: t('删除音频片段「{name}」？', { name: titleName }), message: msg, confirmText: t('删除片段'), danger: true })
  if (!ok) return
  stopAudition()
  try {
    await call('delete_stem', props.project.id, stem.id)
    await refreshState({ silent: true, force: true })
    toast.success(t('已删除「{name}」', { name: titleName }))
  } catch {
    /* call() already toasted */
  }
}

async function onReveal(stem: Stem): Promise<void> {
  const abs = stemAbsPath(state.value.workspace, props.project.id, stem)
  try {
    const ok = await call<boolean>('reveal', abs)
    if (ok === false) toast.warning(t('无法在文件夹中显示'), t('文件可能已被移动：{path}', { path: abs }))
    else toast.success(t('已在文件夹中显示'), abs)
  } catch {
    /* call() already toasted */
  }
}

function goVoice(stem?: Stem): void {
  void stem
  setStage('voice')
}
function goMixer(): void {
  setStage('mixer')
}

onMounted(() => {
  void runner.resume()
})
</script>

<template>
  <div class="sep-stage" data-testid="project-separate-stage">
    <!-- task progress pinned on top (always visible while a separate job exists) -->
    <JobProgress v-if="job" :job="job" :title="t('分离任务')" />

    <SubTabs :tabs="tabs" :model-value="tab" testid-prefix="separate" :aria-label="t('分离阶段子页签')" @update:model-value="setTab" />

    <!-- ============================ tab: 分离设置 ============================ -->
    <section
      v-if="tab === 'settings'"
      id="subtab-panel-settings"
      class="subtab-panel"
      role="tabpanel"
      aria-labelledby="subtab-settings"
      data-testid="subtab-panel-settings"
    >
      <section class="card card-pad options" data-testid="separate-options">
        <div class="page-section-head">
          <div>
            <div class="eyebrow">{{ t('SEPARATE · 分离选项') }}</div>
            <div class="page-section-title"><AppIcon name="sliders" :size="16" /> {{ t('选择分离方式') }}</div>
          </div>
          <span class="badge badge-accent"><AppIcon name="sparkles" :size="11" /> {{ t('默认即可开始') }}</span>
        </div>

        <SeparateOptions v-model="options" :disabled="busy" :show-blockers="true" />

        <div class="start-note">
          <AppIcon name="info" :size="12" /> {{ t('一键完成 UVR 分离 → 去混响 → 降噪 → 多人声分轨 → 清理中间文件；分离期间可切换页面，任务会在后台继续。') }}
        </div>
      </section>

      <div class="equal-grid cols-2 ss-info-grid">
        <!-- left: next-step / guidance -->
        <div v-if="hasStems && !busy" class="callout ok ss-next">
          <AppIcon name="check" :size="16" class="callout-icon" />
          <div class="callout-body">
            <div class="callout-title">{{ t('分离完成，中间文件已自动清理') }}</div>
            <div>{{ t('保留 {n} 个最终片段：{names}。', { n: stems.length, names: stems.map((s) => s.label).join(t('、')) }) }}</div>
            <div class="next-actions">
              <button type="button" class="btn btn-sm btn-primary" @click="goVoice()">
                <AppIcon name="wand" :size="13" /> {{ t('下一步：转换音色') }}
              </button>
              <button type="button" class="btn btn-sm" @click="goMixer">
                <AppIcon name="mixer" :size="13" /> {{ t('直接去混音') }}
              </button>
            </div>
          </div>
        </div>

        <div v-else-if="!hasStems && job && job.status === 'done'" class="callout info ss-next">
          <AppIcon name="info" :size="16" class="callout-icon" />
          <div class="callout-body">{{ t('任务已完成，正在等待结果刷新；若列表未更新，可点击右上角刷新按钮。') }}</div>
        </div>

        <div v-else class="card card-pad guidance">
          <div class="guidance-art" aria-hidden="true">
            <div class="ga-bar" v-for="i in 20" :key="i" :style="{ height: `${10 + Math.abs(Math.sin(i * 0.7)) * 40}px` }" />
          </div>
          <div class="page-section-title"><AppIcon name="sparkles" :size="16" /> {{ t('分离后会得到什么') }}</div>
          <ul class="guidance-list">
            <li><span class="kind-dot" style="background: #4da3ff" /> <b>{{ t('伴奏') }}</b>：{{ t('去掉人声的纯音乐轨') }}</li>
            <li><span class="kind-dot" style="background: #4cd964" /> <b>{{ t('人声') }}</b>：{{ t('已去混响 / 降噪的干净人声') }}</li>
            <li v-if="options.multi_singer">
              <span class="kind-dot" style="background: #ffb300" /> <b>{{ t('人声 A / B…') }}</b> + <span class="kind-dot" style="background: #6ab4ff" /> <b>{{ t('合唱/重叠') }}</b>
            </li>
          </ul>
          <div class="guidance-note">{{ t('所有中间文件（原始人声、去混响/降噪中间产物）都会自动清理，只保留最终结果。分离完成后可直接在本页继续转换音色与混音。') }}</div>
        </div>

        <!-- right: environment + project facts -->
        <div class="card card-pad env-card">
          <div class="page-section-head" style="margin-bottom: 0">
            <div class="page-section-title" style="font-size: 13px"><AppIcon name="cpu" :size="15" /> {{ t('当前引擎与项目') }}</div>
            <button type="button" class="link-text" @click="navigateTo('settings')">{{ t('设置') }}</button>
          </div>
          <div class="env-line">
            <span class="dot" :class="state.engines?.uvr?.ok ? 'dot-ok' : 'dot-danger'" />
            <span>{{ t('UVR 人声分离') }}</span>
            <span class="env-state" :class="state.engines?.uvr?.ok ? 'text-ok' : 'text-danger'">{{ state.engines?.uvr?.ok ? t('就绪') : t('未就绪') }}</span>
          </div>
          <div class="env-line">
            <span class="dot" :class="diarReady ? 'dot-ok' : 'dot-warn'" />
            <span>{{ t('多人声离线模型') }}</span>
            <span class="env-state" :class="diarReady ? 'text-ok' : 'text-warn'">{{ diarReady ? t('就绪') : t('未就绪') }}</span>
          </div>
          <div class="env-facts">
            <span><AppIcon name="clock" :size="11" /> {{ t('原曲 {duration}', { duration: formatDuration(project.source?.duration) }) }}</span>
            <span v-if="project.source?.sample_rate">{{ (project.source.sample_rate / 1000).toFixed(1) }} kHz</span>
            <span v-if="project.source?.channels">{{ project.source.channels === 1 ? t('单声道') : t('立体声') }}</span>
            <span>{{ t('{n} 条音轨 · {v} 条人声', { n: stems.length, v: vocalCount }) }}</span>
          </div>
        </div>
      </div>
    </section>

    <!-- ============================ tab: 分离结果 ============================ -->
    <section
      v-else
      id="subtab-panel-results"
      class="subtab-panel"
      role="tabpanel"
      aria-labelledby="subtab-results"
      data-testid="subtab-panel-results"
    >
      <section v-if="hasStems" class="card card-pad stems-card" data-testid="separate-results">
        <div class="page-section-head">
          <div>
            <div class="eyebrow">{{ t('RESULT · 结果分轨') }}</div>
            <div class="page-section-title">
              <AppIcon name="waveform" :size="16" /> {{ t('分轨结果') }}
              <span class="badge badge-neutral">{{ t('{n} 条', { n: stems.length }) }}</span>
            </div>
          </div>
          <div class="row-wrap">
            <button type="button" class="btn btn-sm btn-ghost" @click="goVoice()">
              <AppIcon name="wand" :size="13" /> {{ t('去转换音色') }}
            </button>
            <button type="button" class="btn btn-sm btn-primary" @click="goMixer">
              <AppIcon name="mixer" :size="13" /> {{ t('去混音台') }}
            </button>
          </div>
        </div>
        <div class="result-hint">
          <AppIcon name="check" :size="13" /> {{ t('仅保留最终片段，中间文件已清理；每轨可试听、拖动波形定位、在 Finder 显示或删除。') }}
        </div>
        <div class="stem-grid">
          <StemCard
            v-for="s in stems"
            :key="s.id"
            :stem="s"
            :project-id="project.id"
            :entry="entries[s.id]"
            :busy="actionsLocked"
            :source-label="sourceLabelOf(s)"
            :model-label="modelLabelOf(s)"
            :converted-children="childrenOf(s)"
            revealable
            @delete="onDeleteStem"
            @retry="retry"
            @go-voice="goVoice"
            @reveal="onReveal"
          />
        </div>
      </section>

      <div v-else class="card empty-result">
        <EmptyState
          icon="waveform"
          :title="t('还没有分离结果')"
          :desc="t('先在「分离设置」选择分离方式并点击底部「开始分离」，完成后这里会列出伴奏、人声（或多人声分轨）卡片，可逐个试听、查看波形、在 Finder 显示与删除。')"
        >
          <button type="button" class="btn btn-primary" @click="setTab('settings')">
            <AppIcon name="sliders" :size="14" /> {{ t('前往分离设置') }}
          </button>
          <button v-if="job" type="button" class="btn" @click="scrollMainTop">
            <AppIcon name="refresh" :size="13" /> {{ t('查看任务进度') }}
          </button>
        </EmptyState>
      </div>
    </section>

    <!-- fixed bottom action bar: summary + primary "开始/重新分离" -->
    <BottomActionBar
      :primary-label="startLabel"
      :primary-icon="hasStems ? 'refresh' : 'separate'"
      :primary-loading="busy"
      :primary-loading-label="startLabel"
      :primary-disabled="!canStart"
      :primary-title="startBlockReason || startLabel"
      :aria-label="t('分离操作栏')"
      @primary="onStart"
    >
      <template #summary>
        <span class="ab-text" :title="t('分离选项：{opts}', { opts: optionsSummary })"><b>{{ t('选项') }}</b> <span class="ab-ell" :title="barOptionsSummary">{{ barOptionsSummary }}</span></span>
        <span class="ab-dot" aria-hidden="true">·</span>
        <span class="ab-text" :title="t('已有 {n} 条分轨；仅保留最终片段，中间文件已自动清理', { n: stems.length })"><b>{{ t('已有') }}</b> <span class="ab-ell">{{ t('{n} 条分轨', { n: stems.length }) }}</span></span>
        <span class="ab-dot" aria-hidden="true">·</span>
        <span class="ab-text" :title="t('当前项目 正式项目{extra}；仅保留最终片段，中间文件已自动清理', { extra: convertedCount ? t(' · {n} 条转换轨', { n: convertedCount }) : '' })"><span class="ab-ell">{{ t('正式项目') }}</span></span>
        <template v-if="startBlockReason">
          <span class="ab-dot" aria-hidden="true">·</span>
          <span class="ab-chip warn" :title="startBlockReason"><AppIcon name="alert" :size="12" /> <b>{{ startBlockReason }}</b></span>
        </template>
      </template>

    </BottomActionBar>
  </div>
</template>

<style scoped>

.sep-stage {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-width: 0;
}

.options {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-width: 0;
}

.options .page-section-head {
  margin-bottom: 0;
}

.options .eyebrow {
  margin-bottom: 3px;
}

.start-note {
  display: flex;
  align-items: flex-start;
  gap: 5px;
  font-size: 11.5px;
  color: var(--faint);
  line-height: 1.55;
}

.start-note svg {
  flex: none;
  margin-top: 2px;
}

.ss-info-grid {
  align-items: stretch;
}

.ss-info-grid > * {
  min-width: 0;
  height: 100%;
}

.ss-next {
  align-items: flex-start;
}

.next-actions {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  margin-top: 8px;
}

.guidance {
  display: flex;
  flex-direction: column;
  gap: 9px;
}

.guidance-art {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 3px;
  height: 60px;
  border-radius: 8px;
  background: #2f3034;
  border: 1px solid var(--border);
  overflow: hidden;
  padding: 0 10px;
}

.ga-bar {
  width: 4px;
  border-radius: 99px;
  background: #2a2a2d;
  opacity: 0.6;
  flex: none;
}

.guidance-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 12.5px;
  color: var(--text-2);
}

.guidance-list li {
  display: flex;
  align-items: center;
  gap: 7px;
  line-height: 1.5;
}

.kind-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  flex: none;
}

.guidance-note {
  font-size: 11px;
  color: var(--faint);
  line-height: 1.6;
  padding-top: 8px;
  border-top: 1px dashed var(--border);
}

.env-card {
  display: flex;
  flex-direction: column;
  gap: 7px;
}

.env-line {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 12px;
  color: var(--text-2);
}

.env-line .dot {
  width: 7px;
  height: 7px;
}

.env-state {
  margin-left: auto;
  font-size: 11px;
  font-weight: 700;
}

.env-facts {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 4px 10px;
  margin-top: 2px;
  padding-top: 7px;
  border-top: 1px dashed var(--border);
  font-size: 11px;
  color: var(--muted);
  font-variant-numeric: tabular-nums;
}

.env-facts > span {
  display: inline-flex;
  align-items: center;
  gap: 3px;
}

.row-wrap {
  display: flex;
  align-items: center;
  gap: 7px;
  flex-wrap: wrap;
}

.stems-card {
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-width: 0;
}

.stems-card .page-section-head {
  margin-bottom: 0;
}

.stems-card .eyebrow {
  margin-bottom: 3px;
}

.result-hint {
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
  gap: 11px;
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

@media (max-width: 1024px) {
  .ss-info-grid {
    grid-template-columns: minmax(0, 1fr);
  }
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
