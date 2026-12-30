<script setup lang="ts">
/**
 * RVC voice conversion workbench shared by:
 * - Project detail "音色" stage (`mode="project"`): sources = project vocal stems → `convert` task
 * - Standalone 音色转换 tool (`mode="file"`): uploaded vocal file → `convert_file` task
 * Both get the full model library with checkpoint audition / generate preview / set active / import.
 */
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import AppIcon from './AppIcon.vue'
import DropZone from './DropZone.vue'
import BottomActionBar from './BottomActionBar.vue'
import JobProgress from './JobProgress.vue'
import ModelLibrary, { type ModelSelection } from './ModelLibrary.vue'
import SubTabs from './SubTabs.vue'
import Waveform from './Waveform.vue'
import {
  auditionProgress,
  fileAuditionKey,
  isAuditionLoading,
  isAuditionPaused,
  isAuditionPlaying,
  pauseAudition,
  playStemFrom,
  stemAuditionKey,
  stopAudition,
  toggleFileAudition,
  toggleStemAudition,
} from '@/lib/audition'
import { call } from '@/lib/bridge'
import { t, tm } from '@/lib/i18n'
import { routePath } from '@/lib/router'
import { confirmDialog } from '@/lib/confirm'
import {
  activeCheckpoint,
  convertedCheckpointName,
  convertedStems as convertedOfProject,
  convertedSourceIds,
  convertedToneName,
  findCheckpoint,
  findModel,
  findStem,
  f0Ready,
  F0_OPTIONS,
  rvcStatus,
  vocalStems as vocalStemsOf,
} from '@/lib/derived'
import {
  baseNameOf,
  clamp,
  fileNameOf,
  formatDuration,
  formatTime,
  formatTimeAgo,
  kindMeta,
  sortStems,
} from '@/lib/format'
import {
  app,
  hasBackend,
  markExported,
  navigateTo,
  refreshState,
  scrollMainToTop,
  state,
} from '@/lib/store'
import { toast } from '@/lib/toast'
import { loadVoiceResults, saveVoiceResults } from '@/lib/tool-session'
import { useFileIntake } from '@/lib/uploader'
import { useStemPayloads } from '@/lib/use-stem-payloads'
import { useTaskRunner } from '@/lib/use-task-runner'
import { useMixerEngine } from '@/lib/mixer-engine'
import { buildProjectTrackInputs } from '@/lib/mix-inputs'
import type { ConvertFileResult, Project, Stem } from '@/lib/types'

const props = withDefaults(defineProps<{ mode: 'project' | 'file'; project?: Project | null }>(), {
  project: null,
})

const isProject = computed(() => props.mode === 'project')
const pid = computed(() => (isProject.value ? props.project?.id || null : null))

/* ------------------------------------------------------------ params & selection */

const params = reactive({
  pitch: 0,
  index_rate: 0.75,
  protect: 0.33,
  f0_method: 'rmvpe',
})
const selection = ref<ModelSelection | null>(null)
const selectedModel = computed(() => findModel(state.value, selection.value?.modelId))
const selectedCheckpoint = computed(() => findCheckpoint(selectedModel.value, selection.value?.checkpointId))
const hasUsableModels = computed(() => (state.value.models || []).some((m) => m.checkpoints.length > 0))
const indexAvailable = computed(() => !!selectedModel.value?.index_rel)
const preferredModelId = ref(typeof app.route.query.model === 'string' ? app.route.query.model : '')

/* v0.2.2: the model library now lives in its own `模型库` tab (v-if), so auto-select a sensible
   default (preferred model / first model → its active checkpoint) when models load or the current
   selection becomes invalid. Keeps file mode / project mode one-click convert without opening the
   library first. */
function pickDefaultSelection(): ModelSelection | null {
  const models = (state.value.models || []).filter((m) => (m.checkpoints || []).length > 0)
  if (!models.length) return null
  const pref = preferredModelId.value ? findModel(state.value, preferredModelId.value) : null
  const m = pref && pref.checkpoints.length ? pref : models[0]
  const cp = activeCheckpoint(m) || m.checkpoints[0]
  return cp ? { modelId: m.id, checkpointId: cp.id } : null
}
watch(
  () =>
    [
      (state.value.models || [])
        .map((m) => `${m.id}:${m.active_checkpoint_id || ''}:${(m.checkpoints || []).map((c) => c.id).join(',')}`)
        .join('|'),
      pid.value || '',
    ].join('#'),
  () => {
    const cur = selection.value
    const stillValid = cur && (findModel(state.value, cur.modelId)?.checkpoints || []).some((c) => c.id === cur.checkpointId)
    if (stillValid) return
    const next = pickDefaultSelection()
    if (next) selection.value = next
  },
  { immediate: true },
)

// Staying on this page while only `?model=` changes (e.g. "用它去转换" from another view): switch selection.
watch(
  () => app.route.query.model,
  (mid) => {
    if (typeof mid !== 'string' || !mid) return
    preferredModelId.value = mid
    const m = findModel(state.value, mid)
    if (!m || !m.checkpoints.length) return
    const cp = activeCheckpoint(m) || m.checkpoints[0]
    if (cp) selection.value = { modelId: m.id, checkpointId: cp.id }
  },
)

const rvcReadiness = computed(() => rvcStatus(state.value, { purpose: 'convert', f0: params.f0_method }))
const blockers = computed(() => rvcReadiness.value.blockers)

watch(
  () => f0Ready(state.value, params.f0_method),
  (ok) => {
    if (ok) return
    const first = F0_OPTIONS.find((o) => f0Ready(state.value, o.value))
    if (first && params.f0_method !== first.value) params.f0_method = first.value
  },
  { immediate: true },
)

/* v0.2.1 de-electric (docs/DE_ELECTRIC.md): default ON; pass `de_electric` to convert / convert_file.
   v0.2.3 de_muffle (docs/DE_FAKE.md): 「清晰人声（去闷/提亮，实验性）」 default ON; pass `de_muffle`. */
const deElectric = ref(true)
const deMuffle = ref(true)
interface DeResultInfo {
  enabled: boolean
  segments: number
  error: string
  /** v0.2.3 清晰人声（去闷/提亮） */
  muffle: boolean
  muffleError: string
  muffleReported: boolean
  mode: 'project' | 'file'
  modelName: string
}
const deResult = ref<DeResultInfo | null>(null)
let pendingFileMeta = { source: '', model: '', cp: '', muffle: true }

/** 「自然（少电音）」preset: protect 0.33 · index_rate 0.5 · rmvpe · 原调 · 去电音开 · 清晰人声关.
 *  RVC protect semantics: 0.5 = protection OFF; lower = stronger protection of original consonants. */
const naturalActive = computed(
  () =>
    deElectric.value &&
    !deMuffle.value &&
    params.f0_method === 'rmvpe' &&
    Math.abs(params.index_rate - 0.5) < 0.005 &&
    Math.abs(params.protect - 0.33) < 0.005 &&
    Math.round(params.pitch) === 0,
)

/** 「清晰（去闷）」preset: protect 0.33 · index_rate 0.6 · rmvpe · 原调 · 去电音开 · 清晰人声开. */
const clarityActive = computed(
  () =>
    deElectric.value &&
    deMuffle.value &&
    params.f0_method === 'rmvpe' &&
    Math.abs(params.index_rate - 0.6) < 0.005 &&
    Math.abs(params.protect - 0.33) < 0.005 &&
    Math.round(params.pitch) === 0,
)

function applyNaturalPreset(): void {
  if (busy.value) return
  params.pitch = 0
  params.index_rate = 0.5
  params.protect = 0.33
  params.f0_method = 'rmvpe'
  deElectric.value = true
  deMuffle.value = false
  toast.success(
    t('已应用「自然（少电音）」预设'),
    t('protect 0.33（默认；0.5=关闭保护、越低保护越强）· index_rate 0.5 · rmvpe · 原调 · 去电音开 · 清晰人声关；可继续手动微调'),
  )
}

function applyClarityPreset(): void {
  if (busy.value) return
  params.pitch = 0
  params.index_rate = 0.6
  params.protect = 0.33
  params.f0_method = 'rmvpe'
  deElectric.value = true
  deMuffle.value = true
  toast.success(
    t('已应用「清晰（去闷）」预设'),
    t('protect 0.33（0.5=关闭保护、越低保护越强）· index_rate 0.6 · rmvpe · 原调 · 去电音开 · 清晰人声开；可继续手动微调'),
  )
}

function resetParams(): void {
  params.pitch = 0
  params.index_rate = 0.75
  params.protect = 0.33
  params.f0_method = 'rmvpe'
  deElectric.value = true
  deMuffle.value = true
}

/** Parse de-electric + de-muffle result fields (new backend; old backend omits them → reported=false). */
function parseDeResult(res: Record<string, unknown>): {
  enabled: boolean
  segments: number
  error: string
  muffle: boolean
  muffleError: string
  muffleReported: boolean
} {
  const err = typeof res.de_electric_error === 'string' ? res.de_electric_error.trim() : ''
  const enabled = res.de_electric === true
  const segs = Number(res.de_electric_segments)
  const mErr = typeof res.de_muffle_error === 'string' ? res.de_muffle_error.trim() : ''
  const mReported = res.de_muffle === true || res.de_muffle === false || !!mErr
  return {
    enabled,
    segments: Number.isFinite(segs) ? Math.max(0, Math.round(segs)) : 0,
    error: err,
    muffle: res.de_muffle === true,
    muffleError: mErr,
    muffleReported: mReported,
  }
}

function muffleDetailText(info: { muffle: boolean; muffleError: string; muffleReported: boolean }): string {
  if (info.muffleError) return t('清晰人声（去闷/提亮）失败，已保留转换结果：{error}', { error: tm(info.muffleError) })
  if (!info.muffleReported) return ''
  if (info.muffle) return t('清晰人声（去闷/提亮）：已应用（70Hz 高通 → 250Hz 去浑浊 -2.5dB → 3.5kHz 临场 +3.0dB → 9kHz 空气感 +2.5dB）')
  return t('清晰人声（去闷/提亮）：已关闭（A/B 对比）')
}

function deDetailText(info: { enabled: boolean; segments: number; error: string; muffle?: boolean; muffleError?: string; muffleReported?: boolean }): string {
  let text: string
  if (info.error) text = t('去电音修复失败，已保留转换结果：{error}', { error: tm(info.error) })
  else if (!info.enabled) text = t('去电音修复已关闭（A/B 对比）')
  else if (info.segments > 0) text = t('去电音修复：已修复 {n} 个 S/SH 电音片段', { n: info.segments })
  else text = t('去电音修复：未检测到长 S/SH 片段（模型与素材质量仍是第一因素）')
  const mu = muffleDetailText({
    muffle: !!info.muffle,
    muffleError: info.muffleError || '',
    muffleReported: info.muffleReported !== false && (info.muffle !== undefined || !!info.muffleError),
  })
  return mu ? `${text}; ${mu}` : text
}

/** Display title for convert_file results: backend label is the tone name; old "源 → 音色" labels are stripped. */
function resultTitle(r: { label?: string; model_label?: string } | null | undefined): string {
  if (!r) return t('转换结果')
  return convertedToneName({ kind: 'converted', label: r.label || '', model_label: r.model_label || '' }) || t('转换结果')
}

function resultDeText(r: ConvertFileResult | null | undefined): string {
  if (!r) return ''
  if (r.de_electric_error) return t('去电音修复失败，已保留转换结果：{error}', { error: tm(r.de_electric_error) })
  if (r.de_electric === false) return t('去电音修复：已关闭（A/B 对比）')
  if (r.de_electric === true) {
    return (r.de_electric_segments || 0) > 0
      ? t('去电音修复：已修复 {n} 个 S/SH 电音片段', { n: r.de_electric_segments || 0 })
      : t('去电音修复：未检测到长 S/SH 片段（模型/素材仍是第一因素）')
  }
  return ''
}

function resultMuffleText(r: ConvertFileResult | null | undefined): string {
  if (!r) return ''
  if (r.de_muffle_error) return t('清晰人声失败，已保留转换结果：{error}', { error: tm(r.de_muffle_error) })
  if (r.de_muffle === true) return t('清晰人声（去闷/提亮）：已应用（70Hz 高通 → 250Hz 去浑浊 -2.5dB → 3.5kHz 临场 +3.0dB → 9kHz 空气感 +2.5dB）')
  if (r.de_muffle === false) return t('清晰人声（去闷/提亮）：已关闭（A/B 对比）')
  return ''
}

function resultSourceText(r: ConvertFileResult | null | undefined): string {
  if (!r) return ''
  const src = r.source_name || sourceName.value || t('上传人声')
  const parts = [tm(r.checkpoint_label || '')].filter(Boolean)
  return t('由「{name}」转换', { name: src }) + (parts.length ? ' · ' + parts.join(' · ') : '')
}

/* ------------------------------------------------------------ project mode: sources */

const vocals = computed<Stem[]>(() => sortStems(vocalStemsOf(props.project)))
const converted = computed<Stem[]>(() => sortStems(convertedOfProject(props.project)))
const tracked = computed<Stem[]>(() => sortStems([...vocals.value, ...converted.value]))
const { entries, retry } = useStemPayloads(pid, tracked)
const selectedStems = ref<string[]>([])
const selectedSet = computed(() => new Set(selectedStems.value))
const highlightIds = ref<string[]>([])
const resultsRef = ref<HTMLElement | null>(null)

function resetSelection(): void {
  const ids = vocals.value.map((s) => s.id)
  const kept = selectedStems.value.filter((id) => ids.includes(id))
  if (kept.length) {
    selectedStems.value = kept
    return
  }
  const defaults = vocals.value.filter((s) => s.kind !== 'chorus').map((s) => s.id)
  selectedStems.value = defaults.length ? defaults : ids
}

watch(
  () => [pid.value, vocals.value.map((s) => s.id).join('|')].join('#'),
  () => resetSelection(),
  { immediate: true },
)

watch(pid, (id, old) => {
  if (old && id !== old) {
    stopAudition()
    highlightIds.value = []
    deResult.value = null
    selection.value = pickDefaultSelection()
  }
})

const selectedSources = computed(() => vocals.value.filter((s) => selectedSet.value.has(s.id)))

function toggleSource(stem: Stem): void {
  if (busy.value) return
  if (selectedSet.value.has(stem.id)) selectedStems.value = selectedStems.value.filter((id) => id !== stem.id)
  else selectedStems.value = [...selectedStems.value, stem.id]
}
function selectAllSources(): void {
  if (!busy.value) selectedStems.value = vocals.value.map((s) => s.id)
}
function clearSources(): void {
  if (!busy.value) selectedStems.value = []
}

function convertedFromSource(stem: Stem): Stem[] {
  return (props.project?.stems || []).filter((s) => s.kind === 'converted' && s.source_stem_id === stem.id)
}

function convertedWithSelection(stem: Stem): Stem | null {
  const sel = selection.value
  if (!sel) return null
  return convertedFromSource(stem).find((c) => c.model_id === sel.modelId && c.checkpoint_id === sel.checkpointId) || null
}

function relationOf(stem: Stem): string {
  const src = findStem(props.project, stem.source_stem_id)
  const cp = convertedCheckpointName(stem, state.value)
  return t('由「{name}」转换', { name: src?.label || t('源人声已删除') }) + (cp ? ' · ' + cp : '')
}

function sourceKey(stem: Stem): string {
  return pid.value ? stemAuditionKey(pid.value, stem.id) : ''
}
function playStem(stem: Stem): void {
  if (!pid.value || entries[stem.id]?.status !== 'ok') return
  void toggleStemAudition(pid.value, stem.id, stem.label)
}
function stemPlaying(stem: Stem): boolean {
  return isAuditionPlaying(sourceKey(stem))
}
function stemLoading(stem: Stem): boolean {
  return isAuditionLoading(sourceKey(stem))
}
function stemPaused(stem: Stem): boolean {
  return isAuditionPaused(sourceKey(stem))
}
function stemProgress(stem: Stem): number {
  return auditionProgress(sourceKey(stem))
}
function stemKeyOf(stem: Stem): string {
  return sourceKey(stem)
}

/* v0.2.2 waveform scrubbing (source + converted cards): pause on press → pointer follows →
   release plays from the drop position. Pending ratios keep the time/wave pointer at the drop
   point until audition progress catches up. */
const pendingRatios = reactive<Record<string, number>>({})
const pendingTimers = new Map<string, number>()
function setPendingRatio(id: string, r: number | null, holdMs = 1700): void {
  const t = pendingTimers.get(id)
  if (t) {
    window.clearTimeout(t)
    pendingTimers.delete(id)
  }
  if (r == null) {
    delete pendingRatios[id]
    return
  }
  pendingRatios[id] = r
  pendingTimers.set(id, window.setTimeout(() => {
    pendingTimers.delete(id)
    delete pendingRatios[id]
  }, holdMs))
}
function clearAllPending(): void {
  for (const t of pendingTimers.values()) window.clearTimeout(t)
  pendingTimers.clear()
  for (const k of Object.keys(pendingRatios)) delete pendingRatios[k]
}
onBeforeUnmount(clearAllPending)

function stemShownProgress(stem: Stem): number {
  const p = pendingRatios[stem.id]
  if (p == null) return stemProgress(stem)
  if (stemPlaying(stem) && Math.abs(stemProgress(stem) - p) < 0.14) {
    setPendingRatio(stem.id, null)
    return stemProgress(stem)
  }
  return p
}
function stemDisplayNameFor(stem: Stem): string {
  return stem.kind === 'converted' ? convertedToneName(stem) : stem.label
}
function onStemScrubStart(stem: Stem, r: number): void {
  if (stemPlaying(stem) || isAuditionPlaying(fileSourceKey.value)) pauseAudition()
  setPendingRatio(stem.id, r)
}
function onStemScrub(stem: Stem, r: number): void {
  setPendingRatio(stem.id, r)
}
function onStemScrubEnd(stem: Stem, r: number): void {
  setPendingRatio(stem.id, r, 1900)
  if (!pid.value || entries[stem.id]?.status !== 'ok') return
  void playStemFrom(pid.value, stem.id, r, stemDisplayNameFor(stem))
}
function onStemScrubCancel(stem: Stem): void {
  setPendingRatio(stem.id, null)
}
function onStemSeek(stem: Stem, r: number): void {
  // End (≈1.0): park the pointer at the end (no zero-length playback that would reset to 0).
  if (r >= 0.995) {
    if (stemPlaying(stem)) pauseAudition()
    setPendingRatio(stem.id, r, 5000)
    return
  }
  setPendingRatio(stem.id, r, 1900)
  if (!pid.value || entries[stem.id]?.status !== 'ok') return
  void playStemFrom(pid.value, stem.id, r, stemDisplayNameFor(stem))
}

/* ------------------------------------------------------------ file mode: upload */

const intake = useFileIntake({ multiple: false })
const sourcePath = ref('')
const sourceName = ref('')
const sourceUrl = ref('')
const results = ref<ConvertFileResult[]>(loadVoiceResults())
const currentResult = ref<ConvertFileResult | null>(null)
const highlightFile = ref('')
const fileSourceKey = computed(() => (sourcePath.value ? fileAuditionKey(sourcePath.value) : ''))
const audioInput = ref<HTMLInputElement | null>(null)

function setSource(path: string): void {
  if (!path) return
  sourcePath.value = path
  sourceName.value = baseNameOf(path) || fileNameOf(path) || t('人声文件')
  currentResult.value = null
  highlightFile.value = ''
  deResult.value = null
  stopAudition()
}

async function onPickSource(): Promise<void> {
  if (busy.value || intake.uploading.value) return
  const paths = await intake.pickPaths()
  if (paths.length) setSource(paths[0])
}

async function onDropSource(files: File[]): Promise<void> {
  if (busy.value || intake.uploading.value) return
  const paths = await intake.uploadFiles(files)
  if (paths.length) setSource(paths[0])
}

function clearSource(): void {
  if (busy.value) return
  clearAllPending()
  stopAudition()
  sourcePath.value = ''
  sourceName.value = ''
  sourceUrl.value = ''
  deResult.value = null
}

function playSourceFile(): void {
  if (!sourcePath.value) return
  void toggleFileAudition(sourcePath.value, sourceName.value || t('原人声'))
}

const sourceFilePlaying = computed(() => isAuditionPlaying(fileSourceKey.value))
const sourceFileLoading = computed(() => isAuditionLoading(fileSourceKey.value))
const sourceFilePaused = computed(() => isAuditionPaused(fileSourceKey.value))

/* ------------------------------------------------------------ v0.2.2 sub-tabs + bottom action bar */

const activeTab = ref<'convert' | 'models' | 'results'>('convert')
const resultsCount = computed(() => (isProject.value ? converted.value.length : results.value.length))
const tabs = computed(() => [
  { key: 'convert', label: t('转换'), icon: 'wand' },
  { key: 'models', label: t('模型库'), count: state.value.models.length, icon: 'disc' },
  { key: 'results', label: t('转换结果'), count: resultsCount.value, icon: 'waveform' },
])
const sourceSummary = computed(() => {
  if (isProject.value) {
    const names = selectedSources.value.map((s) => s.label)
    return names.length ? names.join(', ') : t('未选择')
  }
  return sourceName.value || t('未选择')
})
/* v0.2.3 slim summary (≤3 key items): 源 N 条 / 音色 model · 保存点 / 去电音 开 · 清晰人声 开 */
const sourceSummaryShort = computed(() => {
  if (isProject.value) return t('{n} 条', { n: selectedSources.value.length })
  return sourceName.value || t('未选择')
})
const modelChip = computed(() => {
  const m = selectedModel.value?.name || t('未选择')
  const cp = selectedCheckpoint.value?.label || ''
  return cp ? `${m} · ${cp}` : m
})

/* v0.2.2b: second summary row — params + result count + output location + de-electric hint. */
const pitchSummary = computed(() => {
  const p = Number(params.pitch) || 0
  return p > 0 ? t('+{n} 半音', { n: p }) : t('{n} 半音', { n: p })
})
const pitchShort = computed(() => {
  const p = Number(params.pitch) || 0
  return p > 0 ? `+${p}` : String(p)
})
const indexSummary = computed(() => Number(params.index_rate).toFixed(2))
const protectSummary = computed(() => Number(params.protect).toFixed(2))
const resultCountLabel = computed(() => (isProject.value ? t('{n} 条', { n: converted.value.length }) : t('{n} 个文件', { n: results.value.length })))
const outputSummary = computed(() => (isProject.value ? t('当前项目') : 'tools/convert/'))
const deHint = computed(() => {
  if (!deElectric.value) return t('A/B 关闭（不修复）')
  const dr = deResult.value
  if (dr) {
    if (dr.error) return t('失败已回退（保留原转换）')
    if (!dr.enabled) return t('A/B 关闭（不修复）')
    if (dr.segments > 0) return t('已修复 {n} 段 S/SH', { n: dr.segments })
    return t('未检出长 S/SH 片段')
  }
  return t('只修长 S/SH 高频（模型/素材第一）')
})
const deHintTitle = computed(() => {
  const base = t('去电音修复（S/SH 电音，实验性）：只修复长 S/SH 擦音的高频电音；模型与训练素材质量仍是第一因素（docs/DE_ELECTRIC.md）')
  return deResult.value && deResult.value.error
    ? t('{base}；本次修复失败：{error}', { base, error: tm(deResult.value.error) })
    : base
})
watch(activeTab, () => {
  scrollMainToTop()
})

/* ------------------------------------------------------------ runners & submit */

const convertRunner = useTaskRunner({
  task: 'convert',
  projectId: () => pid.value,
  onDone(job) {
    const res = (job.result || {}) as Record<string, unknown> & { converted_stem_ids?: string[] }
    const ids = Array.isArray(res.converted_stem_ids) ? res.converted_stem_ids : []
    const de = parseDeResult(res)
    highlightIds.value = ids
    deResult.value = { ...de, mode: 'project', modelName: selectedModel.value?.name || '' }
    activeTab.value = 'results'
    const n = ids.length || selectedStems.value.length
    const deWarn = de.error || de.muffleError
    if (deWarn) {
      toast.warning(
        t('转换完成，已生成 {n} 个转换版本，但后处理未能全部完成', { n }),
        t('已保留原始转换结果：{error}', { error: tm(deWarn) }),
      )
    } else {
      const parts: string[] = []
      if (de.muffleReported) parts.push(de.muffle ? t('清晰人声已应用') : t('清晰人声已关闭'))
      if (de.error) parts.push(t('去电音失败：{error}', { error: tm(de.error) }))
      else if (!de.enabled) parts.push(t('去电音已关闭'))
      else if (de.segments > 0) parts.push(t('去电音已修复 {n} 段', { n: de.segments }))
      else parts.push(t('去电音未检出长 S/SH'))
      toast.success(
        t('转换完成，已生成 {n} 个转换版本', { n }),
        t('{parts}；可试听或去混音台导出', { parts: parts.join(' · ') }),
      )
    }
    void nextTick(() => resultsRef.value?.scrollIntoView({ behavior: 'smooth', block: 'nearest' }))
  },
})

const fileRunner = useTaskRunner({
  task: 'convert_file',
  onDone(job) {
    const res = (job.result || {}) as Record<string, unknown> & { path?: string; rel?: string; duration?: number; label?: string }
    if (!res.path) {
      toast.info(t('转换任务完成，但未返回结果路径'), t('请展开任务中心日志查看'))
      return
    }
    const de = parseDeResult(res)
    const modelName = pendingFileMeta.model || selectedModel.value?.name || ''
    const cpLabel = pendingFileMeta.cp || selectedCheckpoint.value?.label || ''
    const sourceNameSnap = pendingFileMeta.source || sourceName.value || ''
    const rawLabel = typeof res.label === 'string' && res.label ? res.label : modelName || t('转换结果')
    const item: ConvertFileResult = {
      path: res.path,
      rel: res.rel,
      duration: Number(res.duration) || 0,
      label: rawLabel,
      source_name: sourceNameSnap || undefined,
      model_label: modelName || undefined,
      checkpoint_label: cpLabel || undefined,
      de_electric: de.enabled,
      de_electric_segments: de.segments,
      de_electric_error: de.error || undefined,
      de_muffle: de.muffleReported ? de.muffle : undefined,
      de_muffle_error: de.muffleError || undefined,
    }
    currentResult.value = item
    highlightFile.value = item.path
    deResult.value = { ...de, mode: 'file', modelName }
    activeTab.value = 'results'
    // Move to front / dedupe by path.
    results.value = [item, ...results.value.filter((r) => r.path !== item.path)].slice(0, 10)
    saveVoiceResults(results.value)
    if (de.error || de.muffleError)
      toast.warning(
        t('音色转换完成，但后处理未能全部完成'),
        t('已保留原始转换结果：{error}', { error: tm(de.error || de.muffleError) }),
      )
    else toast.success(t('音色转换完成：{name}', { name: resultTitle(item) }), deDetailText(de))
    void nextTick(() => resultsRef.value?.scrollIntoView({ behavior: 'smooth', block: 'nearest' }))
  },
})

const activeRunner = computed(() => (isProject.value ? convertRunner : fileRunner))
const job = computed(() => (isProject.value ? convertRunner.job.value : fileRunner.job.value))
const busy = computed(() => activeRunner.value.isBusy.value)
const hasBackendOk = computed(() => hasBackend.value)

const blockReason = computed(() => {
  if (!hasBackendOk.value) return t('本地后端未就绪，请先到设置页安装/修复运行环境')
  if (isProject.value) {
    if (!props.project) return t('项目不存在')
    if (!vocals.value.length) return t('当前项目还没有可转换的人声，请先完成分离')
  } else if (!sourcePath.value) {
    return t('请先上传或选择一段人声文件')
  }
  if (!hasUsableModels.value) return t('还没有可用的 RVC 音色模型，请先训练或导入模型')
  if (busy.value) return t('音色转换任务进行中…')
  if (blockers.value.length) return blockers.value[0]
  if (!selection.value) return t('请选择模型与保存点')
  if (isProject.value && !selectedStems.value.length) return t('请至少选择一条源人声')
  return ''
})
const canConvert = computed(() => !blockReason.value)
const convertLabel = computed(() => {
  if (busy.value) return t('正在转换…')
  if (isProject.value) {
    const n = selectedStems.value.length
    return n ? t('转换为所选音色（{n} 条）', { n }) : t('转换为所选音色')
  }
  return t('转换为新文件')
})

async function onSubmit(): Promise<void> {
  if (blockReason.value) {
    toast.warning(blockReason.value, blockers.value.length ? t('可在设置页一键下载缺失资源') : undefined)
    return
  }
  stopAudition()
  deResult.value = null
  if (isProject.value) {
    if (!props.project || !selection.value) return
    highlightIds.value = []
    await convertRunner.submit({
      project_id: props.project.id,
      stem_ids: selectedSources.value.map((s) => s.id),
      model_id: selection.value.modelId,
      checkpoint_id: selection.value.checkpointId,
      pitch: Math.round(params.pitch),
      index_rate: Number(params.index_rate.toFixed(2)),
      protect: Number(params.protect.toFixed(2)),
      f0_method: params.f0_method,
      de_electric: deElectric.value,
      de_muffle: deMuffle.value,
    })
  } else {
    if (!selection.value) return
    highlightFile.value = ''
    pendingFileMeta = {
      source: sourceName.value,
      model: selectedModel.value?.name || '',
      cp: selectedCheckpoint.value?.label || '',
      muffle: deMuffle.value,
    }
    await fileRunner.submit({
      path: sourcePath.value,
      model_id: selection.value.modelId,
      checkpoint_id: selection.value.checkpointId,
      pitch: Math.round(params.pitch),
      index_rate: Number(params.index_rate.toFixed(2)),
      protect: Number(params.protect.toFixed(2)),
      f0_method: params.f0_method,
      de_electric: deElectric.value,
      de_muffle: deMuffle.value,
    })
  }
}

/* ------------------------------------------------------------ results actions */

async function deleteConverted(stem: Stem): Promise<void> {
  if (!props.project || busy.value) {
    toast.warning(t('任务运行中，暂不能删除转换版本'))
    return
  }
  const titleName = convertedToneName(stem)
  const ok = await confirmDialog({
    title: t('删除转换版本「{name}」？', { name: titleName }),
    message: t('该转换版本会从项目中移除，且无法恢复；源人声不受影响。'),
    confirmText: t('删除版本'),
    danger: true,
  })
  if (!ok) return
  stopAudition()
  try {
    await call('delete_stem', props.project.id, stem.id)
    await refreshState({ silent: true, force: true })
    highlightIds.value = highlightIds.value.filter((id) => id !== stem.id)
    toast.success(t('已删除「{name}」', { name: titleName }))
  } catch {
    /* call() already toasted */
  }
}

function playConverted(stem: Stem): void {
  if (!pid.value) return
  void toggleStemAudition(pid.value, stem.id, convertedToneName(stem))
}

function goMixer(): void {
  if (props.project) navigateTo('project-detail', { id: props.project.id, stage: 'mixer' })
}

/* file result helpers */

function fileKey(path: string): string {
  return fileAuditionKey(path)
}
function playFileResult(path: string, label?: string): void {
  void toggleFileAudition(path, label || fileNameOf(path))
}
function filePlaying(path: string): boolean {
  return isAuditionPlaying(fileKey(path))
}
function fileLoading(path: string): boolean {
  return isAuditionLoading(fileKey(path))
}
function filePaused(path: string): boolean {
  return isAuditionPaused(fileKey(path))
}
function fileProgress(path: string): number {
  return auditionProgress(fileKey(path))
}

async function revealPath(path: string): Promise<void> {
  if (!path) return
  try {
    const ok = await call<boolean>('reveal', path)
    if (ok === false) toast.warning(t('无法在文件夹中显示'), t('文件可能已被移动或清理，路径：{path}', { path }))
    else toast.success(t('已在文件夹中显示'), path)
  } catch {
    /* call() already toasted */
  }
}

async function copyResultPath(path: string): Promise<void> {
  try {
    await navigator.clipboard.writeText(path)
    toast.success(t('已复制路径'))
  } catch {
    toast.warning(t('复制失败，请手动选择路径文本复制'))
  }
}

function removeResult(path: string): void {
  if (currentResult.value?.path === path) currentResult.value = null
  results.value = results.value.filter((r) => r.path !== path)
  saveVoiceResults(results.value)
}

function clearResults(): void {
  results.value = []
  currentResult.value = null
  highlightFile.value = ''
  saveVoiceResults([])
  toast.success(t('已清空转换结果列表'), t('工作区 tools/convert 中的历史文件仍保留，可在设置中打开工作区查看'))
}

/* ------------------------------------------------------------ display helpers */

function pitchLabel(v: number): string {
  const n = Math.round(v)
  return n > 0 ? t('+{n} 半音', { n }) : t('{n} 半音', { n })
}
function rangeFill(value: number, min: number, max: number): string {
  const pct = max > min ? ((value - min) / (max - min)) * 100 : 0
  return `${clamp(pct, 0, 100)}%`
}
function f0Label(v: string): string {
  const o = F0_OPTIONS.find((x) => x.value === v)
  return o ? `${o.label} · ${o.desc}` : v
}

const previewRef = computed(() => {
  if (isProject.value) {
    const stem = selectedSources.value[0] || vocals.value[0]
    return stem && props.project ? { project_id: props.project.id, stem_id: stem.id } : null
  }
  return sourcePath.value ? { path: sourcePath.value } : null
})

const trainLink = computed(() => {
  if (isProject.value && props.project) {
    const stems = (selectedStems.value.length ? selectedStems.value : vocals.value.map((s) => s.id)).join(',')
    return routePath('tool-train', { query: { from: props.project.id, stems } })
  }
  return routePath('tool-train')
})

function goTrain(): void {
  navigateTo('tool-train', { query: isProject.value && props.project ? { from: props.project.id, stems: (selectedStems.value.length ? selectedStems.value : vocals.value.map((s) => s.id)).join(',') } : {} })
}

/* ------------------------------------------------------------ lifecycle */

onMounted(() => {
  if (isProject.value) void convertRunner.resume()
  else void fileRunner.resume()
})
</script>

<template>
  <div class="voice-wb">
    <JobProgress v-if="job" :job="job" :title="t('音色转换任务')" />

    <SubTabs v-model="activeTab" :tabs="tabs" testid-prefix="voice" :aria-label="t('音色子页签')" />

    <!-- ============================== CONVERT PANEL ============================== -->
    <section v-if="activeTab === 'convert'" id="subtab-panel-convert" class="subtab-panel" role="tabpanel" aria-labelledby="subtab-convert" data-testid="subtab-panel-convert">
      <div class="voice-convert-col">
        <!-- project mode sources -->
        <section v-if="isProject" class="card card-pad">
          <div class="page-section-head">
            <div>
              <div class="eyebrow">{{ t('STEP 1 · 源人声') }}</div>
              <div class="page-section-title"><AppIcon name="waveform" :size="16" /> {{ t('选择本次要转换的人声') }}</div>
            </div>
            <div class="row-wrap">
              <button type="button" class="btn btn-sm btn-ghost" :disabled="busy" @click="selectAllSources">{{ t('全选') }}</button>
              <button type="button" class="btn btn-sm btn-ghost" :disabled="busy" @click="clearSources">{{ t('清空') }}</button>
            </div>
          </div>

          <div v-if="!vocals.length" class="callout warn" style="margin-bottom: 8px">
            <AppIcon name="alert" :size="15" class="callout-icon" />
            <div class="callout-body">
              {{ t('当前项目还没有可转换的人声轨道。请先到「分离」阶段完成人声与伴奏分离。') }}
              <div style="margin-top: 6px">
                <button type="button" class="btn btn-sm btn-primary" @click="goMixer">
                  <AppIcon name="separate" :size="13" /> {{ t('去分离') }}
                </button>
              </div>
            </div>
          </div>

          <div v-if="vocals.length" class="source-list">
            <div
              v-for="s in vocals"
              :key="s.id"
              class="source-card"
              :class="{ selected: selectedSet.has(s.id), busy }"
              :data-playing="stemPlaying(s) ? 'true' : 'false'"
              :data-paused="stemPaused(s) ? 'true' : 'false'"
              :data-stem-id="s.id"
              :data-kind="s.kind"
              @click="toggleSource(s)"
            >
              <div class="src-head">
                <input
                  type="checkbox"
                  class="src-check"
                  :checked="selectedSet.has(s.id)"
                  :disabled="busy"
                  :aria-label="t('选择 {label}', { label: s.label })"
                  @click.stop
                  @change="toggleSource(s)"
                />
                <span
                  class="kind-badge"
                  :style="{
                    color: kindMeta(s.kind).color,
                    background: `${kindMeta(s.kind).color}1f`,
                    borderColor: `${kindMeta(s.kind).color}45`,
                  }"
                >
                  <span class="kd-dot" />{{ kindMeta(s.kind).label }}
                </span>
                <span class="src-label" :title="s.label">{{ s.label }}</span>
                <span class="src-dur num" data-testid="audition-time" :title="t('当前播放位置 / 总时长（可拖动波形定位）')"><AppIcon name="clock" :size="11" /> {{ formatTime(stemShownProgress(s) * (s.duration || 0)) }} / {{ formatDuration(s.duration) }}</span>
                <button
                  type="button"
                  class="icon-btn btn-sm play-btn"
                  :class="{ accent: stemPlaying(s) || stemPaused(s) }"
                  :disabled="entries[s.id]?.status !== 'ok'"
                  :aria-label="t('{action} {label}', { action: stemPlaying(s) ? t('暂停') : t('试听'), label: s.label })"
                  :title="t('试听源人声')"
                  @click.stop="playStem(s)"
                >
                  <span v-if="stemLoading(s)" class="spinner" style="width: 11px; height: 11px" />
                  <AppIcon v-else :name="stemPlaying(s) ? 'pause' : 'play'" :size="12" />
                </button>
              </div>
              <div class="src-wave">
                <Waveform
                  v-if="entries[s.id]?.status === 'ok'"
                  :peaks="entries[s.id]?.peaks || []"
                  :progress="stemShownProgress(s)"
                  :height="34"
                  :accent="kindMeta(s.kind).color"
                  :accent2="kindMeta(s.kind).color2"
                  :interactive="true"
                  :playing="stemPlaying(s)"
                  :duration="s.duration || 0"
                  :stem-id="s.id"
                  :kind="s.kind"
                  :aria-label="t('{name} 波形（可拖动定位）', { name: s.label })"
                  @scrub-start="(r: number) => onStemScrubStart(s, r)"
                  @scrub="(r: number) => onStemScrub(s, r)"
                  @scrub-end="(r: number) => onStemScrubEnd(s, r)"
                  @scrub-cancel="onStemScrubCancel(s)"
                  @seek="(r: number) => onStemSeek(s, r)"
                />
                <div v-else-if="entries[s.id]?.status === 'error'" class="src-wave-err">
                  <AppIcon name="alert" :size="13" /> {{ t('波形/试听加载失败') }}
                  <button type="button" class="link-text" @click.stop="retry(s)">{{ t('重试') }}</button>
                </div>
                <div v-else class="skeleton" style="height: 30px; width: 100%" />
              </div>
              <div v-if="convertedFromSource(s).length" class="src-converted">
                <AppIcon name="sparkles" :size="12" />
                <span>{{ t('已转换：') }}</span>
                <span v-for="c in convertedFromSource(s)" :key="c.id" class="conv-chip" :title="convertedToneName(c)">→ {{ convertedToneName(c) }}</span>
                <span v-if="convertedWithSelection(s)" class="badge badge-warn">{{ t('当前选择已转换，重复转换将替换') }}</span>
              </div>
            </div>
          </div>
          <div v-if="vocals.length" class="wb-foot-note">
            <AppIcon name="info" :size="12" /> {{ t('已选 {n} / {total} 条；', { n: selectedStems.length, total: vocals.length }) }}
            {{ t('同一源人声 + 同一模型重复转换会替换旧版本，不同模型的结果可并存。') }}
          </div>
        </section>

        <!-- file mode upload -->
        <section v-else class="card card-pad">
          <div class="page-section-head">
            <div>
              <div class="eyebrow">{{ t('STEP 1 · 人声文件') }}</div>
              <div class="page-section-title"><AppIcon name="fileAudio" :size="16" /> {{ t('上传一段要换声的人声') }}</div>
            </div>
          </div>

          <DropZone
            v-if="!sourcePath"
            :title="t('把人声文件拖到这里，或点击选择')"
            :desc="t('建议使用干净、无伴奏的人声（可由分离台得到，或直接选择人声文件）。文件会复制到工作区，不会修改原文件。')"
            :hint="t('支持 .wav / .mp3 / .flac / .m4a / .aac / .ogg 等；大文件请耐心等待上传')"
            :button-text="t('选择人声文件')"
            :busy="intake.uploading.value"
            :progress-text="t('正在上传 {done} / {total} · {name}', { done: intake.upload.done + 1, total: intake.upload.total, name: intake.upload.current })"
            :progress-pct="intake.upload.total ? Math.round((intake.upload.done / intake.upload.total) * 100) : -1"
            :formats="['WAV', 'MP3', 'FLAC', 'M4A', 'AAC', 'OGG']"
            @pick="onPickSource"
            @drop="onDropSource"
          />

          <div v-else class="picked-file card-inner">
            <div class="pf-icon"><AppIcon name="fileAudio" :size="20" /></div>
            <div class="pf-body">
              <div class="pf-name" :title="sourceName">{{ sourceName }}</div>
              <div class="pf-path mono" :title="sourcePath">{{ sourcePath }}</div>
            </div>
            <div class="pf-actions">
              <button
                type="button"
                class="btn btn-sm"
                :class="{ 'btn-primary': sourceFilePlaying }"
                :disabled="busy"
                :aria-label="t('{action}原人声', { action: sourceFilePlaying ? t('暂停') : t('试听') })"
                @click="playSourceFile"
              >
                <span v-if="sourceFileLoading" class="spinner" />
                <AppIcon v-else :name="sourceFilePlaying ? 'pause' : 'play'" :size="12" />
                {{ sourceFileLoading ? t('加载中') : sourceFilePlaying ? t('暂停') : sourceFilePaused ? t('继续') : t('试听原声') }}
              </button>
              <button type="button" class="icon-btn danger btn-sm" :disabled="busy" :aria-label="t('移除已选人声')" :title="t('移除')" @click="clearSource">
                <AppIcon name="trash" :size="14" />
              </button>
            </div>
          </div>
          <div class="wb-foot-note">
            <AppIcon name="info" :size="12" /> {{ t('转换只改变音色，不改歌词、旋律与时长；结果保存为工作区') }} <code class="inline-code">tools/convert/</code>{{ t('下的新 WAV 文件，不会进入项目列表。') }}
          </div>
        </section>

        <!-- params + convert -->
        <section class="card card-pad">
          <div class="page-section-head">
            <div>
              <div class="eyebrow">{{ t('STEP 3 · 参数与转换') }}</div>
              <div class="page-section-title"><AppIcon name="sliders" :size="16" /> {{ t('调整参数并转换') }}</div>
            </div>
            <div class="row-wrap" style="gap: 5px">
              <button
                type="button"
                class="btn btn-sm"
                :class="{ 'btn-primary': naturalActive }"
                :disabled="busy"
                :title="t('自然（少电音）预设：protect 0.33（0.5=关闭保护、越低保护越强）· index_rate 0.5 · rmvpe · 原调 · 去电音开 · 清晰人声关（应用后仍可手动微调）')"
                @click="applyNaturalPreset"
              >
                <AppIcon name="leaf" :size="13" /> {{ t('自然（少电音）') }}
              </button>
              <button
                type="button"
                class="btn btn-sm"
                :class="{ 'btn-primary': clarityActive }"
                :disabled="busy"
                :title="t('清晰（去闷）预设：protect 0.33（0.5=关闭保护、越低保护越强）· index_rate 0.6 · rmvpe · 原调 · 去电音开 · 清晰人声开（应用后仍可手动微调）')"
                @click="applyClarityPreset"
              >
                <AppIcon name="sparkles" :size="13" /> {{ t('清晰（去闷）') }}
              </button>
              <button type="button" class="btn btn-sm btn-ghost" :disabled="busy" @click="resetParams">
                <AppIcon name="refresh" :size="12" /> {{ t('恢复默认') }}
              </button>
            </div>
          </div>

          <div v-if="naturalActive" class="preset-note">
            <AppIcon name="leaf" :size="13" />
            <span>{{ t('已应用「自然（少电音）」预设：') }}<b>{{ t('protect 0.33（默认；0.5=关闭保护、越低保护越强）· index_rate 0.5 · rmvpe · 原调 · 去电音开 · 清晰人声关') }}</b>{{ t('。可继续手动微调；若仍觉金属感，可关闭下方去电音修复做 A/B 对比，或降低 index_rate / 把 protect 降到 0.3–0.45（0.5=关闭保护，越低越保原声清辅音）做 A/B（见 docs/DE_ELECTRIC.md、docs/DE_FAKE.md）；若人声发闷可用「清晰（去闷）」预设。') }}</span>
          </div>
          <div v-else-if="clarityActive" class="preset-note clarity">
            <AppIcon name="sparkles" :size="13" />
            <span>{{ t('已应用「清晰（去闷）」预设：') }}<b>{{ t('protect 0.33（0.5=关闭保护、越低保护越强）· index_rate 0.6 · rmvpe · 原调 · 去电音开 · 清晰人声开') }}</b>{{ t('。可继续手动微调；若人声仍发闷，可再配合混音台「清晰去闷」EQ；模型与素材仍是第一因素（见 docs/DE_FAKE.md）。') }}</span>
          </div>

          <div class="params-grid">
            <div class="param-row">
              <div class="param-head">
                <label class="field-label" for="vw-pitch">{{ t('变调') }} <span class="opt">± Semitones</span></label>
                <span class="param-value num">{{ pitchLabel(params.pitch) }}</span>
              </div>
              <input
                id="vw-pitch"
                v-model.number="params.pitch"
                class="range"
                type="range"
                min="-24"
                max="24"
                step="1"
                :style="{ '--fill': rangeFill(params.pitch, -24, 24) }"
                :disabled="busy"
              />
              <div class="param-quick">
                <button type="button" class="chip-btn" :disabled="busy" @click="params.pitch = -12">{{ t('-12 女→男') }}</button>
                <button type="button" class="chip-btn" :disabled="busy" @click="params.pitch = 0">{{ t('0 原调') }}</button>
                <button type="button" class="chip-btn" :disabled="busy" @click="params.pitch = 12">{{ t('+12 男→女') }}</button>
              </div>
              <div class="field-hint">{{ t('默认 0；男声转女声可试 +12，女声转男声可试 -12，调整过大可能失真。') }}</div>
            </div>

            <div class="param-row">
              <div class="param-head">
                <label class="field-label" for="vw-index">{{ t('索引相似度') }} <span class="opt">0–1</span></label>
                <span class="param-value num">{{ params.index_rate.toFixed(2) }}</span>
              </div>
              <input
                id="vw-index"
                v-model.number="params.index_rate"
                class="range"
                type="range"
                min="0"
                max="1"
                step="0.01"
                :style="{ '--fill': rangeFill(params.index_rate, 0, 1) }"
                :disabled="busy || !indexAvailable"
              />
              <div class="field-hint">
                <template v-if="selectedModel && !indexAvailable">{{ t('当前模型没有索引文件，索引相似度不会生效（保持默认即可）。') }}</template>
                <template v-else>{{ t('越高越接近目标音色，过高可能带杂音或咬字不清；默认 0.75。') }}</template>
              </div>
            </div>

            <div class="param-row">
              <div class="param-head">
                <label class="field-label" for="vw-protect">{{ t('清辅音保护') }} <span class="opt">0–0.5</span></label>
                <span class="param-value num">{{ params.protect.toFixed(2) }}</span>
              </div>
              <input
                id="vw-protect"
                v-model.number="params.protect"
                class="range"
                type="range"
                min="0"
                max="0.5"
                step="0.01"
                :style="{ '--fill': rangeFill(params.protect, 0, 0.5) }"
                :disabled="busy"
              />
              <div class="field-hint">{{ t('0.5 = 关闭保护；越低越保留原声的呼吸/齿音等清辅音（默认 0.33，可试 0.3–0.45）；过低可能不够像目标音色。若仍觉金属感可配合去电音 A/B。') }}</div>
            </div>

            <div class="param-row">
              <div class="param-head">
                <label class="field-label" for="vw-f0">{{ t('音高提取算法') }} <span class="opt">F0 method</span></label>
              </div>
              <select id="vw-f0" v-model="params.f0_method" class="select" :disabled="busy">
                <option v-for="o in F0_OPTIONS" :key="o.value" :value="o.value" :disabled="!f0Ready(state, o.value)">
                  {{ f0Label(o.value) }}{{ f0Ready(state, o.value) ? '' : t('（未下载）') }}
                </option>
              </select>
              <div class="field-hint">{{ t('rmvpe 最稳、推荐；fcpe 更快、占用低。当前版本仅支持 rmvpe / fcpe。') }}</div>
            </div>
          </div>

          <label class="de-toggle" :class="{ disabled: busy }">
            <input
              type="checkbox"
              :checked="deElectric"
              :disabled="busy"
              :aria-label="t('去电音修复（S/SH 电音，实验性）')"
              @change="deElectric = ($event.target as HTMLInputElement).checked"
            />
            <span class="de-body">
              <span class="de-title-row">
                <span class="de-title"><AppIcon name="sparkles" :size="13" /> {{ t('去电音修复') }} <span class="de-sub">{{ t('S/SH 电音 · 实验性') }}</span></span>
                <span class="badge" :class="deElectric ? 'badge-accent' : 'badge-neutral'">{{ deElectric ? t('已开启 · 默认') : t('已关闭（A/B 对比）') }}</span>
              </span>
              <span class="de-desc">
                {{ t('只修复长') }} <b>S/SH</b> {{ t('擦音的高频“电音”：在这些片段用') }}<strong>{{ t('原始输入的真实气声') }}</strong>{{ t('替换转换输出的高频，其余保持 RVC 输出、时长不变。') }}
                {{ t('模型与训练素材质量仍是第一因素（详见') }} <code class="inline-code">docs/DE_ELECTRIC.md</code>{{ t('）；可取消勾选做 A/B 对比；失败时会保留转换结果并提示。') }}
              </span>
            </span>
          </label>

          <label class="de-toggle de-muffle" :class="{ disabled: busy }">
            <input
              type="checkbox"
              :checked="deMuffle"
              :disabled="busy"
              :aria-label="t('清晰人声（去闷/提亮，实验性）')"
              @change="deMuffle = ($event.target as HTMLInputElement).checked"
            />
            <span class="de-body">
              <span class="de-title-row">
                <span class="de-title"><AppIcon name="sliders" :size="13" /> {{ t('清晰人声') }} <span class="de-sub">{{ t('去闷 / 提亮 · 实验性') }}</span></span>
                <span class="badge" :class="deMuffle ? 'badge-accent' : 'badge-neutral'">{{ deMuffle ? t('已开启 · 默认') : t('已关闭（A/B 对比）') }}</span>
              </span>
              <span class="de-desc">
                {{ t('只对转换后的') }}<b>{{ t('干声') }}</b>{{ t('做确定性 EQ 后处理：') }}<b>{{ t('70 Hz 高通') }}</b> → <b>{{ t('250 Hz 去浑浊 -2.5 dB') }}</b> → <b>{{ t('3.5 kHz 临场感 +3.0 dB') }}</b> → <b>{{ t('9 kHz 空气感 +2.5 dB') }}</b>{{ t('；不改语速 / 音高 / 时长（时长、采样率、声道保持）。') }}
                {{ t('与去电音可独立开关；模型与素材仍是第一因素，不改变音色身份、不是 AI 音质修复（详见') }} <code class="inline-code">docs/DE_FAKE.md</code>{{ t('）；失败时保留转换结果并提示。') }}
              </span>
            </span>
          </label>

          <div v-if="selection && selectedModel && selectedCheckpoint" class="wb-selection">
            <AppIcon name="check" :size="13" />
            <span>{{ t('本次使用：') }}<b>{{ selectedModel.name }}</b> · {{ selectedCheckpoint.label }}</span>
            <span v-if="selectedCheckpoint.id === selectedModel.active_checkpoint_id" class="badge badge-accent">{{ t('当前保存点') }}</span>
            <span class="faint">· {{ t('可在右侧切换模型 / 保存点并试听') }}</span>
          </div>
          <div v-else-if="hasUsableModels" class="wb-selection warn">
            <AppIcon name="info" :size="13" /> {{ t('请在右侧「模型库」中选择要使用的模型与保存点。') }}
          </div>

          <div v-if="blockers.length" class="callout warn">
            <AppIcon name="alert" :size="16" class="callout-icon" />
            <div class="callout-body">
              <div class="callout-title">{{ t('RVC 运行环境未就绪，暂时无法转换') }}</div>
              <div v-for="b in blockers" :key="b" class="blocker-line">· {{ b }}</div>
              <div class="blocker-actions">
                <button type="button" class="btn btn-sm" @click="navigateTo('settings')">
                  <AppIcon name="download" :size="13" /> {{ t('前往设置下载') }}
                </button>
              </div>
            </div>
          </div>

          <div class="start-area">
            <div class="start-hint">
              <template v-if="busy">
                <span class="spinner" style="width: 11px; height: 11px" /> {{ t('正在转换，可切换页面，任务会在后台继续') }}
              </template>
              <template v-else-if="blockReason">
                <AppIcon name="alert" :size="12" /> {{ blockReason }}
              </template>
              <template v-else>
                <AppIcon name="info" :size="12" /> {{ t('转换只改音色，不改歌词、旋律与时长') }}
              </template>
            </div>
          </div>
        </section>
      </div>
    </section>

      <!-- ============================== MODELS PANEL ============================== -->
      <section v-else-if="activeTab === 'models'" id="subtab-panel-models" class="subtab-panel" role="tabpanel" aria-labelledby="subtab-models" data-testid="subtab-panel-models">
        <section class="card card-pad voice-models-panel">
          <div class="page-section-head">
            <div>
              <div class="eyebrow">{{ t('STEP 2 · 音色与保存点') }}</div>
              <div class="page-section-title"><AppIcon name="disc" :size="16" /> {{ t('选择目标音色与保存点') }}</div>
            </div>
            <button type="button" class="btn btn-sm btn-ghost" :title="t('去人声训练')" @click="goTrain">
              <AppIcon name="train" :size="13" /> {{ t('训练新音色') }}
            </button>
          </div>

          <ModelLibrary
            v-model="selection"
            :prefer-model-id="preferredModelId"
            :preview-ref="previewRef"
            :busy="busy"
            allow-import
            :allow-delete="true"
            :title="t('模型与保存点')"
            :show-toolbar="true"
          >
            <template #empty="{ openImport }">
              <div class="ml-empty-icon"><AppIcon name="rvc" :size="22" /></div>
              <div class="ml-empty-title">{{ hasUsableModels ? t('还没有可用的保存点') : t('还没有可用的 RVC 音色模型') }}</div>
              <div class="ml-empty-desc">
                {{ t('RVC 音色需要先用干净人声训练（约 10–30 分钟），或导入你已有的 RVC 模型（.pth）。训练/导入完成后，每个保存点都可以在这里试听并设为当前。') }}
              </div>
              <div class="ml-empty-actions">
                <button type="button" class="btn btn-primary" @click="goTrain">
                  <AppIcon name="train" :size="15" /> {{ t('去人声训练') }}
                </button>
                <button type="button" class="btn" @click="openImport">
                  <AppIcon name="upload" :size="14" /> {{ t('导入已有模型') }}
                </button>
                <button type="button" class="btn btn-ghost" @click="navigateTo('settings')">
                  <AppIcon name="folderOpen" :size="14" /> {{ t('查看模型目录') }}
                </button>
              </div>
            </template>
          </ModelLibrary>
        </section>
      </section>

      <!-- ============================== RESULTS PANEL ============================== -->
      <section v-else id="subtab-panel-results" class="subtab-panel" role="tabpanel" aria-labelledby="subtab-results" data-testid="subtab-panel-results">
        <!-- results: project mode -->
        <section v-if="isProject && converted.length" ref="resultsRef" class="results-section results-block">
      <div class="page-section-head">
        <div class="page-section-title">
          <AppIcon name="wand" :size="17" /> {{ t('转换结果') }}
          <span class="badge badge-neutral">{{ t('{n} 条', { n: converted.length }) }}</span>
        </div>
        <div class="row-wrap">
          <span class="page-section-sub"><AppIcon name="info" :size="12" /> {{ t('转换轨已加入当前项目，混音时默认静音对应源人声') }}</span>
          <button type="button" class="btn btn-sm btn-primary" @click="goMixer">
            <AppIcon name="mixer" :size="13" /> {{ t('去混音台试听 / 导出') }}
          </button>
        </div>
      </div>
      <div v-if="deResult && deResult.mode === 'project'" class="de-result" :class="{ warn: !!(deResult.error || deResult.muffleError), off: !deResult.enabled && !deResult.muffle }">
        <AppIcon :name="deResult.error || deResult.muffleError ? 'alert' : deResult.enabled || deResult.muffle ? 'sparkles' : 'info'" :size="14" />
        <div class="de-result-body">
          <b>{{ t('本次去电音修复') }}</b>
          <template v-if="deResult.error">{{ t('：未能完成，已保留原始转换结果（{error}）', { error: tm(deResult.error) }) }}</template>
          <template v-else-if="!deResult.enabled">{{ t('：已关闭（A/B 对比）') }}</template>
          <template v-else-if="deResult.segments > 0">{{ t('：已修复 {n} 个 S/SH 电音片段', { n: deResult.segments }) }}</template>
          <template v-else>{{ t('：未检测到需要修复的长 S/SH 片段（模型与素材质量仍是第一因素）') }}</template>
          <span class="faint"> · {{ t('仅修复 S/SH 高频电音；模型/素材仍是第一因素') }}</span>
          <div v-if="deResult.muffleReported || deResult.muffleError" class="mu-result-line" :class="{ warn: !!deResult.muffleError, off: deResult.muffleReported && !deResult.muffle && !deResult.muffleError }" data-testid="muffle-result">
            <b>{{ t('清晰人声（去闷/提亮）') }}</b>
            <template v-if="deResult.muffleError">{{ t('：未能完成，已保留原始转换结果（{error}）', { error: tm(deResult.muffleError) }) }}</template>
            <template v-else-if="!deResult.muffle">{{ t('：已关闭（A/B 对比）') }}</template>
            <template v-else>{{ t('：已应用（70Hz 高通 → 250Hz 去浑浊 -2.5dB → 3.5kHz 临场 +3.0dB → 9kHz 空气感 +2.5dB）') }}</template>
            <span class="faint"> · {{ t('不改语速/音高/时长；模型与素材仍是第一因素') }}</span>
          </div>
        </div>
      </div>
      <div class="conv-grid">
        <article
          v-for="c in [...converted].reverse()"
          :key="c.id"
          class="conv-card card"
          :class="{ highlighted: highlightIds.includes(c.id) }"
          :data-playing="stemPlaying(c) ? 'true' : 'false'"
          :data-paused="stemPaused(c) ? 'true' : 'false'"
          :data-stem-id="c.id"
          :data-kind="c.kind"
        >
          <div class="conv-head">
            <div class="conv-title-wrap">
              <span
                class="kind-badge"
                :style="{ color: kindMeta('converted').color, background: `${kindMeta('converted').color}1f`, borderColor: `${kindMeta('converted').color}45` }"
              >
                <span class="kd-dot" />{{ t('转换轨') }}
              </span>
              <span v-if="highlightIds.includes(c.id)" class="badge badge-ok"><AppIcon name="sparkles" :size="11" /> {{ t('本次生成') }}</span>
            </div>
            <div class="row" style="gap: 5px">
              <button
                type="button"
                class="btn btn-sm"
                :class="{ 'btn-primary': stemPlaying(c) }"
                :aria-label="t('{action} {name}', { action: stemPlaying(c) ? t('暂停') : t('试听'), name: convertedToneName(c) })"
                @click="playConverted(c)"
              >
                <span v-if="stemLoading(c)" class="spinner" />
                <AppIcon v-else :name="stemPlaying(c) ? 'pause' : 'play'" :size="12" />
                {{ stemLoading(c) ? t('加载中') : stemPlaying(c) ? t('暂停') : stemPaused(c) ? t('继续') : t('试听') }}
              </button>
              <button type="button" class="icon-btn danger btn-sm" :disabled="busy" :aria-label="t('删除 {name}', { name: convertedToneName(c) })" :title="t('删除此转换版本')" @click="deleteConverted(c)">
                <AppIcon name="trash" :size="14" />
              </button>
            </div>
          </div>
          <div class="conv-label" :title="convertedToneName(c)">{{ convertedToneName(c) }}</div>
          <Waveform
            :peaks="entries[c.id]?.peaks || []"
            :progress="stemShownProgress(c)"
            :height="40"
            :accent="kindMeta('converted').color"
            :accent2="kindMeta('converted').color2"
            :loading="!entries[c.id] || entries[c.id]?.status === 'loading'"
            :interactive="entries[c.id]?.status === 'ok'"
            :disabled="entries[c.id]?.status !== 'ok'"
            :playing="stemPlaying(c)"
            :duration="c.duration || 0"
            :stem-id="c.id"
            :kind="c.kind"
            :aria-label="t('{name} 波形（可拖动定位）', { name: convertedToneName(c) })"
            @scrub-start="(r: number) => onStemScrubStart(c, r)"
            @scrub="(r: number) => onStemScrub(c, r)"
            @scrub-end="(r: number) => onStemScrubEnd(c, r)"
            @scrub-cancel="onStemScrubCancel(c)"
            @seek="(r: number) => onStemSeek(c, r)"
          />
          <div class="conv-meta">
            <span class="conv-rel"><AppIcon name="link" :size="12" /> {{ relationOf(c) }}</span>
            <span class="conv-dur num" data-testid="audition-time" :title="t('当前播放位置 / 总时长（可拖动波形定位）')"><AppIcon name="clock" :size="12" /> {{ formatTime(stemShownProgress(c) * (c.duration || 0)) }} / {{ formatDuration(c.duration) }}</span>
          </div>
        </article>
      </div>
    </section>

        <div v-if="isProject && !converted.length" class="card results-empty">
          <div class="empty">
            <div class="empty-icon"><AppIcon name="wand" :size="24" /></div>
            <div class="empty-title">{{ t('还没有转换结果') }}</div>
            <div class="empty-desc">{{ t('在「转换」页签选择源人声、模型与保存点，然后点击底部「转换为所选音色」；生成的结果会显示在这里，可试听、去混音或删除。') }}</div>
            <div class="empty-actions">
              <button type="button" class="btn btn-primary" @click="activeTab = 'convert'"><AppIcon name="wand" :size="14" /> {{ t('去转换') }}</button>
            </div>
          </div>
        </div>

        <!-- results: file mode -->
        <section v-if="!isProject" ref="resultsRef" class="results-section">
      <div class="page-section-head">
        <div class="page-section-title">
          <AppIcon name="wand" :size="17" /> {{ t('转换结果') }}
          <span v-if="results.length" class="badge badge-neutral">{{ t('{n} 个文件', { n: results.length }) }}</span>
        </div>
        <div v-if="results.length" class="row-wrap">
          <button type="button" class="btn btn-sm btn-ghost" @click="clearResults">
            <AppIcon name="eraser" :size="13" /> {{ t('清空结果列表') }}
          </button>
        </div>
      </div>

      <div v-if="currentResult" class="card card-pad result-card current">
        <div class="rc-head">
          <div class="rc-icon"><AppIcon name="check" :size="17" :stroke-width="2.4" /></div>
          <div class="rc-info">
            <div class="rc-title-row">
              <span class="rc-title">{{ t('本次转换完成') }}</span>
              <span class="badge badge-ok">{{ t('新文件') }}</span>
              <span v-if="currentResult.duration" class="badge badge-neutral">{{ formatDuration(currentResult.duration) }}</span>
            </div>
            <div class="rc-label" :title="resultTitle(currentResult)">{{ resultTitle(currentResult) }}</div>
            <div class="rc-source">
              <AppIcon name="link" :size="11" /> {{ resultSourceText(currentResult) }}
              <span v-if="currentResult.model_label" class="rc-model">{{ t('· 模型 {name}', { name: currentResult.model_label }) }}</span>
            </div>
          </div>
          <div class="rc-actions">
            <button
              type="button"
              class="btn btn-sm"
              :class="{ 'btn-primary': filePlaying(currentResult.path) }"
              :aria-label="t('{action}转换结果', { action: filePlaying(currentResult.path) ? t('暂停') : t('试听') })"
              @click="playFileResult(currentResult.path, currentResult.label)"
            >
              <span v-if="fileLoading(currentResult.path)" class="spinner" />
              <AppIcon v-else :name="filePlaying(currentResult.path) ? 'pause' : 'play'" :size="12" />
              {{ fileLoading(currentResult.path) ? t('加载中') : filePlaying(currentResult.path) ? t('暂停') : filePaused(currentResult.path) ? t('继续') : t('试听') }}
            </button>
            <button type="button" class="btn btn-sm btn-primary" @click="revealPath(currentResult.path)">
              <AppIcon name="folderOpen" :size="13" /> {{ t('在 Finder 显示') }}
            </button>
          </div>
        </div>
        <div v-if="resultDeText(currentResult)" class="de-line" :class="{ warn: !!currentResult.de_electric_error, off: currentResult.de_electric === false && !currentResult.de_electric_error }">
          <AppIcon :name="currentResult.de_electric_error ? 'alert' : currentResult.de_electric ? 'sparkles' : 'info'" :size="13" />
          <span>{{ resultDeText(currentResult) }}<span v-if="currentResult.de_electric && !currentResult.de_electric_error" class="faint"> · {{ t('仅修复 S/SH 高频电音；模型/素材仍是第一因素') }}</span></span>
        </div>
        <div v-if="resultMuffleText(currentResult)" class="de-line mu-line" :class="{ warn: !!currentResult.de_muffle_error, off: currentResult.de_muffle === false && !currentResult.de_muffle_error }" data-testid="muffle-line">
          <AppIcon :name="currentResult.de_muffle_error ? 'alert' : currentResult.de_muffle ? 'sparkles' : 'info'" :size="13" />
          <span>{{ resultMuffleText(currentResult) }}<span v-if="currentResult.de_muffle && !currentResult.de_muffle_error" class="faint"> · {{ t('不改语速/音高/时长；模型与素材仍是第一因素') }}</span></span>
        </div>
        <div class="path-box">
          <div class="path-text">{{ currentResult.path }}</div>
          <button type="button" class="icon-btn btn-sm" :aria-label="t('复制结果路径')" :title="t('复制路径')" @click="copyResultPath(currentResult.path)">
            <AppIcon name="copy" :size="12" />
          </button>
        </div>
        <div class="rc-actions" style="margin-top: 6px">
          <button type="button" class="btn btn-sm" @click="onSubmit">
            <AppIcon name="refresh" :size="12" /> {{ t('再转换一份（覆盖同路径）') }}
          </button>
          <button type="button" class="btn btn-sm btn-ghost" @click="currentResult = null">{{ t('收起') }}</button>
        </div>
      </div>

      <div v-if="results.length" class="card card-pad">
        <div class="rc-list">
          <div v-for="r in results" :key="r.path" class="rc-row" :class="{ active: currentResult?.path === r.path }">
            <div class="rc-row-icon"><AppIcon name="fileAudio" :size="15" /></div>
            <div class="rc-row-main">
              <div class="rc-row-title">
                <span class="rc-row-name" :title="resultTitle(r)">{{ resultTitle(r) }}</span>
                <span v-if="r.duration" class="badge badge-neutral">{{ formatDuration(r.duration) }}</span>
                <span v-if="r.de_electric_error" class="badge badge-warn">{{ t('去电音失败 · 已回退') }}</span>
                <span v-else-if="r.de_electric === true && (r.de_electric_segments || 0) > 0" class="badge badge-accent">{{ t('去电音 {n} 段', { n: r.de_electric_segments ?? 0 }) }}</span>
                <span v-else-if="r.de_electric === false" class="badge badge-neutral">{{ t('去电音关') }}</span>
                <span v-if="r.de_muffle_error" class="badge badge-warn">{{ t('清晰人声失败 · 已回退') }}</span>
                <span v-else-if="r.de_muffle === true" class="badge badge-accent">{{ t('清晰人声') }}</span>
                <span v-else-if="r.de_muffle === false" class="badge badge-neutral">{{ t('清晰人声关') }}</span>
                <span v-if="currentResult?.path === r.path" class="badge badge-ok">{{ t('最新') }}</span>
              </div>
              <div class="rc-row-sub">
                <span v-if="r.source_name || r.checkpoint_label">{{ resultSourceText(r) }}</span>
                <span v-if="r.de_electric_error" class="warn-text"><AppIcon name="alert" :size="11" /> {{ r.de_electric_error }}</span>
                <span v-if="r.de_muffle_error" class="warn-text"><AppIcon name="alert" :size="11" /> {{ r.de_muffle_error }}</span>
              </div>
              <div class="rc-row-path mono" :title="r.path">{{ r.path }}</div>
            </div>
            <div class="rc-row-actions">
              <button
                type="button"
                class="icon-btn btn-sm"
                :class="{ accent: filePlaying(r.path) }"
                :aria-label="t('{action} {name}', { action: filePlaying(r.path) ? t('暂停') : t('试听'), name: resultTitle(r) })"
                :title="filePlaying(r.path) ? t('暂停') : t('试听')"
                @click="playFileResult(r.path, resultTitle(r))"
              >
                <span v-if="fileLoading(r.path)" class="spinner" style="width: 11px; height: 11px" />
                <AppIcon v-else :name="filePlaying(r.path) ? 'pause' : 'play'" :size="12" />
              </button>
              <button type="button" class="icon-btn btn-sm" :aria-label="t('在 Finder 显示')" :title="t('在 Finder 显示')" @click="revealPath(r.path)">
                <AppIcon name="folderOpen" :size="13" />
              </button>
              <button type="button" class="icon-btn danger btn-sm" :aria-label="t('从列表移除')" :title="t('从列表移除（不删除文件）')" @click="removeResult(r.path)">
                <AppIcon name="x" :size="12" />
              </button>
            </div>
          </div>
        </div>
      </div>
      <div v-else-if="!currentResult" class="card">
        <div class="empty">
          <div class="empty-icon"><AppIcon name="wand" :size="24" /></div>
          <div class="empty-title">{{ t('转换结果会出现在这里') }}</div>
          <div class="empty-desc">
            {{ t('上传人声、选择模型与保存点后点击「转换为新文件」，结果会保存为新的 WAV 文件，可在此试听、在 Finder 显示。') }}
            {{ t('历史结果保存在本机，切换页面后返回仍可看到。') }}
          </div>
        </div>
      </div>
      <div v-if="results.length" class="wb-foot-note">
        <AppIcon name="info" :size="12" /> {{ t('结果文件位于工作区') }} <code class="inline-code">tools/convert/</code>{{ t('；清理请到设置页打开工作区手动管理（不会自动删除）。') }}
      </div>
    </section>
      </section>

      <BottomActionBar
        :primary-label="convertLabel"
        :primary-loading="busy"
        :primary-loading-label="t('正在转换…')"
        :primary-disabled="!canConvert"
        :primary-title="blockReason || convertLabel"
        primary-icon="wand"
        @primary="onSubmit"
      >
        <template #summary>
          <span class="ab-text" :title="t('当前源人声')"><b>{{ t('源') }}</b> <span class="ab-ell">{{ sourceSummaryShort }}</span></span>
          <span class="ab-dot" aria-hidden="true">·</span>
          <span class="ab-text" :title="t('目标音色与保存点')"><b>{{ t('音色') }}</b> <span class="ab-ell">{{ modelChip }}</span></span>
          <span class="ab-dot" aria-hidden="true">·</span>
          <span class="ab-text" :title="t('去电音修复（S/SH 电音，实验性）/ 清晰人声（去闷/提亮，实验性）状态')"><b>{{ t('去电音') }}</b> <span class="ab-ell">{{ deElectric ? t('开') : t('关') }}</span> · <b>{{ t('清晰人声') }}</b> <span class="ab-ell">{{ deMuffle ? t('开') : t('关') }}</span></span>
          <span v-if="blockReason" class="ab-chip warn" :title="blockReason"><b>{{ t('提示') }}</b> <span class="ab-ell">{{ blockReason }}</span></span>
        </template>
        <template #actions>
          <button type="button" class="btn btn-sm btn-ghost" :title="t('查看转换结果')" @click="activeTab = 'results'">
            <AppIcon name="waveform" :size="13" /> {{ t('结果') }}
            <span v-if="resultsCount" class="badge badge-neutral" style="margin-left: 2px">{{ resultsCount }}</span>
          </button>
        </template>
      </BottomActionBar>
  </div>
</template>

<style scoped>
.voice-wb {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.voice-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.02fr) minmax(0, 0.98fr);
  gap: 14px;
  align-items: start;
}

.voice-left,
.voice-right {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-width: 0;
}

.voice-left .card,
.voice-right .card {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.voice-left .page-section-head,
.voice-right .page-section-head,
.results-section .page-section-head {
  margin-bottom: 0;
}

.voice-left .eyebrow,
.voice-right .eyebrow,
.results-section .eyebrow {
  margin-bottom: 3px;
}

.row-wrap {
  display: flex;
  align-items: center;
  gap: 7px;
  flex-wrap: wrap;
}

.wb-foot-note {
  display: flex;
  align-items: flex-start;
  gap: 5px;
  font-size: 11px;
  color: var(--faint);
  line-height: 1.55;
}

.wb-foot-note svg {
  flex: none;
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

/* sources */
.source-list {
  display: flex;
  flex-direction: column;
  gap: 7px;
}

.source-card {
  border-radius: 8px;
  border: 1px solid var(--border);
  background: #1c1c1e;
  padding: 9px 11px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  cursor: pointer;
  transition: border-color 0.16s ease, background 0.16s ease, box-shadow 0.16s ease;
}

.source-card:hover {
  border-color: var(--border-strong);
}

.source-card.selected {
  border-color: rgba(77, 163, 255, 0.52);
  background: #2f3034;
  box-shadow: none;
}

.source-card.busy {
  cursor: default;
}

.src-head {
  display: flex;
  align-items: center;
  gap: 7px;
  min-width: 0;
}

.src-check {
  accent-color: #4da3ff;
  width: 15px;
  height: 15px;
  flex: none;
  cursor: pointer;
  margin: 0;
}

.src-label {
  font-size: 13px;
  font-weight: 700;
  color: var(--text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  min-width: 0;
  flex: 1;
}

.source-card.selected .src-label {
  color: #fff;
}

.src-dur {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  font-size: 11px;
  color: var(--muted);
  font-variant-numeric: tabular-nums;
  flex: none;
}

.play-btn {
  color: #6ab4ff;
  border-color: rgba(77, 163, 255, 0.32);
  background: var(--accent-soft);
  width: 28px;
  height: 28px;
}

.src-wave {
  padding-left: 22px;
  min-height: 30px;
  display: flex;
  align-items: center;
}

.src-wave-err {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 11px;
  color: #ff7a72;
}

.src-converted {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 5px;
  padding-left: 22px;
  font-size: 11px;
  color: #6ab4ff;
}

.conv-chip {
  display: inline-flex;
  align-items: center;
  height: 20px;
  padding: 0 7px;
  border-radius: 6px;
  background: rgba(77, 163, 255, 0.1);
  border: 1px solid rgba(77, 163, 255, 0.28);
  color: var(--accent);
  font-weight: 600;
  font-size: 11px;
}

/* file upload */
.picked-file {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 11px;
  border-radius: 8px;
  border: 1px solid rgba(77, 163, 255, 0.36);
  background: #2f3034;
  flex-wrap: wrap;
}

.card-inner {
  background: #1c1c1e;
}

.pf-icon {
  width: 38px;
  height: 38px;
  border-radius: 8px;
  display: grid;
  place-items: center;
  flex: none;
  background: var(--accent-soft);
  border: 1px solid rgba(77, 163, 255, 0.32);
  color: #9ecbff;
}

.pf-body {
  flex: 1;
  min-width: 160px;
}

.pf-name {
  font-size: 13px;
  font-weight: 700;
  color: #fff;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.pf-path {
  font-size: 11px;
  color: var(--faint);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  margin-top: 1px;
}

.pf-actions {
  display: flex;
  align-items: center;
  gap: 5px;
  flex: none;
}

/* params */
.params-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 11px 14px;
}

.param-row {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}

.param-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.param-value {
  font-family: var(--mono);
  font-size: 12px;
  font-weight: 700;
  color: #9ecbff;
}

.param-quick {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-wrap: wrap;
  margin-top: 2px;
}

.chip-btn {
  height: 24px;
  padding: 0 8px;
  border-radius: 7px;
  border: 1px solid var(--border);
  background: var(--surface-2);
  color: var(--muted);
  font-size: 11px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.15s ease, color 0.15s ease, border-color 0.15s ease;
}

.chip-btn:hover:not(:disabled) {
  background: var(--accent-soft);
  border-color: rgba(77, 163, 255, 0.4);
  color: #9ecbff;
}

.chip-btn:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}

.wb-selection {
  display: flex;
  align-items: center;
  gap: 5px;
  flex-wrap: wrap;
  padding: 7px 9px;
  border-radius: 10px;
  border: 1px solid rgba(76, 217, 100, 0.28);
  background: rgba(76, 217, 100, 0.07);
  font-size: 11.5px;
  color: #8bea95;
  line-height: 1.5;
}

.wb-selection b {
  color: #fff;
  font-weight: 700;
}

.wb-selection.warn {
  border-color: rgba(77, 163, 255, 0.32);
  background: rgba(77, 163, 255, 0.08);
  color: #9ecbff;
}

.blocker-line {
  font-size: 12px;
  line-height: 1.65;
}

.blocker-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 8px;
}

.start-area {
  display: flex;
  flex-direction: column;
  gap: 7px;
  padding-top: 2px;
}

.start-hint {
  display: flex;
  align-items: center;
  gap: 5px;
  justify-content: center;
  font-size: 11.5px;
  color: var(--faint);
  line-height: 1.5;
  text-align: center;
}

/* results */
.results-section .page-section-head {
  margin-bottom: 10px;
}

.conv-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 11px;
}

.conv-card {
  padding: 12px 13px;
  display: flex;
  flex-direction: column;
  gap: 7px;
  transition: border-color 0.18s ease, box-shadow 0.18s ease;
}

.conv-card.highlighted {
  border-color: rgba(76, 217, 100, 0.5);
  box-shadow: none;
}

.conv-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.conv-title-wrap {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.conv-label {
  font-size: 13px;
  font-weight: 700;
  color: #fff;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.conv-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
  font-size: 11px;
  color: var(--muted);
}

.conv-rel {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: #6ab4ff;
  line-height: 1.5;
  word-break: break-word;
}

.conv-dur {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-variant-numeric: tabular-nums;
  flex: none;
}

.result-card.current {
  border-color: rgba(76, 217, 100, 0.42);
  background: rgba(76, 217, 100, 0.08);
  margin-bottom: 10px;
}

.rc-head {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  flex-wrap: wrap;
}

.rc-icon {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  display: grid;
  place-items: center;
  flex: none;
  background: var(--ok-soft);
  color: #7be387;
}

.rc-info {
  flex: 1;
  min-width: 160px;
}

.rc-title-row {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.rc-title {
  font-size: 13.5px;
  font-weight: 700;
  color: #fff;
}

.rc-label {
  font-size: 12px;
  color: var(--muted);
  margin-top: 2px;
  word-break: break-word;
}

.rc-actions {
  display: flex;
  align-items: center;
  gap: 5px;
  flex-wrap: wrap;
}

.rc-list {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.rc-row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 7px 9px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: #1c1c1e;
  transition: border-color 0.15s ease;
}

.rc-row:hover {
  border-color: var(--border-strong);
}

.rc-row.active {
  border-color: rgba(76, 217, 100, 0.36);
}

.rc-row-icon {
  width: 28px;
  height: 28px;
  border-radius: 8px;
  display: grid;
  place-items: center;
  flex: none;
  background: var(--accent-soft);
  color: #9ecbff;
}

.rc-row-main {
  flex: 1;
  min-width: 0;
}

.rc-row-title {
  display: flex;
  align-items: center;
  gap: 5px;
  flex-wrap: wrap;
}

.rc-row-name {
  font-size: 12.5px;
  font-weight: 700;
  color: var(--text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 100%;
}

.rc-row-path {
  font-size: 11px;
  color: var(--faint);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  margin-top: 1px;
}

.rc-row-actions {
  display: flex;
  align-items: center;
  gap: 4px;
  flex: none;
}

.ml-empty-icon {
  width: 50px;
  height: 50px;
  border-radius: 8px;
  display: grid;
  place-items: center;
  color: #9ecbff;
  background: #2f3237;
  border: 1px solid rgba(77, 163, 255, 0.28);
  margin-bottom: 4px;
}

.ml-empty-title {
  font-size: 14px;
  font-weight: 700;
  color: #fff;
}

.ml-empty-desc {
  font-size: 12px;
  color: var(--muted);
  line-height: 1.65;
  max-width: 400px;
}

.ml-empty-actions {
  display: flex;
  align-items: center;
  gap: 7px;
  flex-wrap: wrap;
  justify-content: center;
  margin-top: 6px;
}

@media (max-width: 1120px) {
  .voice-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 640px) {
  .params-grid {
    grid-template-columns: minmax(0, 1fr);
  }
  .conv-grid {
    grid-template-columns: minmax(0, 1fr);
  }
  .src-wave,
  .src-converted {
    padding-left: 0;
  }
}

/* ------------------------------------------------------------ v0.2.1: preset + de-electric */

.preset-note {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  padding: 7px 9px;
  border-radius: 8px;
  border: 1px solid rgba(77, 163, 255, 0.34);
  background: rgba(77, 163, 255, 0.07);
  font-size: 11.5px;
  color: #9ecbff;
  line-height: 1.55;
}

.preset-note svg {
  flex: none;
  margin-top: 2px;
  color: var(--accent);
}

.preset-note b {
  color: #d6e9ff;
  font-weight: 600;
}

.de-toggle {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  padding: 9px 10px;
  border-radius: 8px;
  border: 1px solid #3a3a3d;
  background: #1f1f21;
  cursor: pointer;
  transition: border-color 0.14s ease, background 0.14s ease;
}

.de-toggle:hover:not(.disabled) {
  border-color: #4a4a4e;
  background: #212124;
}

.de-toggle:focus-within {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}

.de-toggle.disabled {
  opacity: 0.7;
  cursor: not-allowed;
}

.de-toggle input {
  accent-color: var(--accent);
  width: 15px;
  height: 15px;
  margin: 2px 0 0;
  flex: none;
  cursor: pointer;
}

.de-toggle input:disabled {
  cursor: not-allowed;
}

.de-body {
  min-width: 0;
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.de-title-row {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.de-title {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--text);
  line-height: 1.4;
}

.de-title svg {
  color: var(--accent);
}

.de-sub {
  font-size: 11px;
  font-weight: 400;
  color: var(--muted);
}

.de-desc {
  display: block;
  font-size: 11.5px;
  color: var(--muted);
  line-height: 1.55;
}

.de-desc b,
.de-desc strong {
  color: var(--text-2);
  font-weight: 600;
}

.de-result {
  display: flex;
  align-items: flex-start;
  gap: 7px;
  padding: 8px 10px;
  border-radius: 8px;
  border: 1px solid rgba(77, 163, 255, 0.34);
  background: rgba(77, 163, 255, 0.07);
  font-size: 12px;
  color: #9ecbff;
  line-height: 1.55;
  margin-bottom: 9px;
}

.de-result > svg {
  flex: none;
  margin-top: 2px;
  color: var(--accent);
}

.de-result-body {
  min-width: 0;
}

.de-result-body b {
  color: #d6e9ff;
  font-weight: 600;
}

.de-result.off {
  border-color: #3a3a3d;
  background: #2a2a2d;
  color: var(--text-2);
}

.de-result.off > svg {
  color: var(--muted);
}

.de-result.warn {
  border-color: rgba(255, 179, 0, 0.42);
  background: rgba(255, 179, 0, 0.08);
  color: #ffd166;
}

.de-result.warn > svg {
  color: var(--warn);
}

.de-line {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  padding: 6px 8px;
  border-radius: 7px;
  border: 1px solid rgba(77, 163, 255, 0.32);
  background: rgba(77, 163, 255, 0.06);
  font-size: 11.5px;
  color: #9ecbff;
  line-height: 1.5;
}

.de-line > svg {
  flex: none;
  margin-top: 2px;
  color: var(--accent);
}

.de-line.off {
  border-color: #3a3a3d;
  background: #1f1f21;
  color: var(--muted);
}

.de-line.off > svg {
  color: var(--muted);
}

.de-line.warn {
  border-color: rgba(255, 179, 0, 0.42);
  background: rgba(255, 179, 0, 0.08);
  color: #ffd166;
}

.de-line.warn > svg {
  color: var(--warn);
}

.rc-source {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-wrap: wrap;
  margin-top: 3px;
  font-size: 11.5px;
  color: var(--muted);
  line-height: 1.5;
}

.rc-source svg {
  color: var(--faint);
  flex: none;
}

.rc-model {
  color: var(--faint);
}

.rc-row-sub {
  display: flex;
  align-items: center;
  gap: 7px;
  flex-wrap: wrap;
  margin-top: 2px;
  font-size: 11px;
  color: var(--muted);
  line-height: 1.5;
}

.warn-text {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  color: #ffd166;
}

.rc-label {
  font-size: 14px;
  font-weight: 600;
  color: var(--text);
  line-height: 1.35;
  word-break: break-word;
}

.conv-label {
  white-space: normal;
  word-break: break-word;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  line-height: 1.35;
}



/* ------------------------------------------------------------ v0.2.2 sub-tabs + action bar layout */

.voice-convert-col {
  display: flex;
  flex-direction: column;
  gap: var(--card-gap, 12px);
  min-width: 0;
}

.voice-models-panel {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.results-block {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.results-empty {
  padding: 8px;
}

.voice-wb .subtab-panel .page-section-head {
  margin-bottom: 0;
}

.voice-wb .subtab-panel .eyebrow {
  margin-bottom: 3px;
}

.voice-wb .subtab-panel > .card {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

@media (max-width: 720px) {
  .voice-convert-col {
    gap: 10px;
  }
}



/* ------------------------------------------------------------ v0.2.3: 清晰人声（去闷/提亮）+ 精简底栏 */

.de-toggle.de-muffle {
  margin-top: 7px;
}

.mu-line {
  border-color: rgba(77, 163, 255, 0.28);
  background: rgba(77, 163, 255, 0.06);
}

.mu-result-line {
  margin-top: 4px;
  padding-top: 4px;
  border-top: 1px dashed rgba(255, 255, 255, 0.08);
  font-size: 12px;
  line-height: 1.55;
  color: var(--text-2);
}

.mu-result-line b {
  color: var(--text);
}

.mu-result-line.warn {
  color: #ffd166;
}

.mu-result-line.off {
  color: var(--muted);
}

.preset-note.clarity {
  border-color: rgba(77, 163, 255, 0.32);
}

.de-result:has(.mu-result-line) {
  align-items: flex-start;
}

</style>
