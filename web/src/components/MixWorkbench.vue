<script setup lang="ts">
/**
 * Logic-style multi-track mixer (v0.2.2): sub-tabs `混音 | 导出`, full-width channel strips,
 * fixed bottom action bar (transport + export), per-track 透亮度 (brightness_db) & 干湿度 (wet).
 *
 * - project mode: tracks from project stems (`audio`), export via `export_mix.tracks`
 * - files mode:   tracks from workspace files (`audio_file`), export via `export_mix.files`
 * - Channel waveform / transport progress support real pointer scrubbing (v0.2.2): while playing the
 *   transport keeps playing and resumes from the drop point; while paused only the pointer moves.
 * - Export payload is written to `window.__mcLastExport` right before submit for QA/diagnostics; it is
 *   the exact `export_mix` payload (`tracks[]`/`files[]` include `brightness_db` and `wet` 0..1).
 */
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import AppIcon from './AppIcon.vue'
import BottomActionBar from './BottomActionBar.vue'
import JobProgress from './JobProgress.vue'
import SubTabs from './SubTabs.vue'
import Waveform from './Waveform.vue'
import { call } from '@/lib/bridge'
import { confirmDialog } from '@/lib/confirm'
import { buildFileTrackInputs, buildProjectTrackInputs } from '@/lib/mix-inputs'
import { useMixerEngine, type MixerTrack } from '@/lib/mixer-engine'
import { clamp, formatDb, formatDuration, formatPan, formatTime, isMacPlatform, kindMeta } from '@/lib/format'
import { app, markExported, refreshState, state } from '@/lib/store'
import { t, tm } from '@/lib/i18n'
import { toast } from '@/lib/toast'
import { useTaskRunner } from '@/lib/use-task-runner'
import type { Job, Project, ToolMixerFile } from '@/lib/types'

const props = withDefaults(
  defineProps<{
    mode: 'project' | 'files'
    contextKey: string
    project?: Project | null
    projectId?: string
    files?: ToolMixerFile[]
  }>(),
  { project: null, projectId: '', files: () => [] },
)

const emit = defineEmits<{
  (e: 'remove-file', id: string): void
  (e: 'exported', result: { path: string; rel: string; duration: number; format: string }): void
}>()

const isProject = computed(() => props.mode === 'project')
const engine = useMixerEngine()
const {
  tracks,
  playing,
  position,
  duration,
  masterGainDb,
  loadingSlow,
  loadingAny,
  loadingCount,
  errorCount,
  playableCount,
  audibleCount,
  exportCount,
  auditionId,
  soloActive,
  isEffectivelyMuted,
  effectiveGain,
  loadInputs,
  addInputs,
  play,
  pause,
  stop,
  togglePlay,
  seekTo,
  seekRatio,
  setGainDb,
  setPan,
  setBrightnessDb,
  setWet,
  setEqBand,
  setEqBands,
  resetEqBands,
  toggleMute,
  toggleSolo,
  toggleTrackPlay,
  resetTrack,
  setMasterGainDb,
  retryTrack,
  removeTrack,
  exportTracks,
} = engine

/* ------------------------------------------------------------ tabs & layout state */

const tab = ref<'mix' | 'export'>('mix')
const tabs = computed(() => [
  { key: 'mix', label: t('混音'), count: tracks.value.length ? tracks.value.length : undefined, icon: 'sliders' },
  { key: 'export', label: t('导出'), badge: exportResult.value ? t('新') : undefined, badgeClass: 'badge-ok' },
])

const format = ref<'wav' | 'mp3'>('wav')
const exportResult = ref<{ path: string; rel: string; duration: number; format: string } | null>(null)
const revealing = ref(false)
let loadToken = 0
const tpBar = ref<HTMLDivElement | null>(null)

/* ------------------------------------------------------------ scrubbing state */

/** Pointer scrub state: transport progress or a channel waveform. While set, the time/pointer uses `ratio`. */
const scrub = ref<{ source: string; ratio: number } | null>(null)
let scrubEndTimer = 0

const seekDisplay = computed(() => {
  if (scrub.value && duration.value > 0) return clamp(scrub.value.ratio, 0, 1) * duration.value
  return position.value
})
const seekPct = computed(() => (duration.value > 0 ? clamp(seekDisplay.value / duration.value, 0, 1) * 100 : 0))
const seekAriaText = computed(() => `${formatTime(seekDisplay.value, true)} / ${formatTime(duration.value, true)}`)

function clearScrubTimer(): void {
  if (scrubEndTimer) {
    window.clearTimeout(scrubEndTimer)
    scrubEndTimer = 0
  }
}

function beginScrub(source: string, ratio: number): void {
  clearScrubTimer()
  scrub.value = { source, ratio: clamp(ratio, 0, 1) }
}
function updateScrub(source: string, ratio: number): void {
  if (!scrub.value || scrub.value.source !== source) beginScrub(source, ratio)
  else scrub.value = { source, ratio: clamp(ratio, 0, 1) }
}
function cancelScrub(): void {
  clearScrubTimer()
  scrub.value = null
}

/** Finish a scrub: seek to the drop point; playing state is preserved (play continues from there). */
async function endScrub(source: string, ratio: number): Promise<void> {
  const r = clamp(ratio, 0, 1)
  const total = duration.value
  if (!total) {
    cancelScrub()
    return
  }
  clearScrubTimer()
  scrub.value = { source, ratio: r }
  try {
    await seekTo(r * total)
  } catch {
    /* seekTo already toasts */
  }
  scrubEndTimer = window.setTimeout(() => {
    scrubEndTimer = 0
    if (scrub.value && scrub.value.source === source) scrub.value = null
  }, 140)
}

function channelScrubStart(t: MixerTrack, r: number): void {
  beginScrub(t.id, r)
}
function channelScrub(t: MixerTrack, r: number): void {
  updateScrub(t.id, r)
}
function channelScrubEnd(t: MixerTrack, r: number): void {
  void endScrub(t.id, r)
}
/** Keyboard seek on a channel waveform: playing → seek & keep playing; paused → move pointer only. */
function channelSeek(t: MixerTrack, r: number): void {
  if (playing.value) void seekRatio(r)
  else void seekTo(clamp(r, 0, 1) * duration.value)
}

/* ------------------------------------------------------------ transport bar */

function ratioFromEl(el: HTMLElement | null, clientX: number): number {
  if (!el) return 0
  const rect = el.getBoundingClientRect()
  if (rect.width <= 0) return 0
  return clamp((clientX - rect.left) / rect.width, 0, 1)
}

function onTpPointerDown(e: PointerEvent): void {
  if (playDisabled.value || e.button > 0) return
  e.preventDefault()
  try {
    tpBar.value?.setPointerCapture(e.pointerId)
  } catch {
    /* ignore */
  }
  beginScrub('transport', ratioFromEl(tpBar.value, e.clientX))
}
function onTpPointerMove(e: PointerEvent): void {
  if (!scrub.value || scrub.value.source !== 'transport') return
  e.preventDefault()
  updateScrub('transport', ratioFromEl(tpBar.value, e.clientX))
}
function onTpPointerUp(e: PointerEvent): void {
  if (!scrub.value || scrub.value.source !== 'transport') return
  try {
    tpBar.value?.releasePointerCapture(e.pointerId)
  } catch {
    /* ignore */
  }
  void endScrub('transport', ratioFromEl(tpBar.value, e.clientX))
}
function onTpPointerCancel(): void {
  if (scrub.value && scrub.value.source === 'transport') cancelScrub()
}
function onTpLostCapture(): void {
  if (scrub.value && scrub.value.source === 'transport') cancelScrub()
}
function onTpKeydown(e: KeyboardEvent): void {
  if (playDisabled.value || !duration.value) return
  const cur = clamp(seekDisplay.value / duration.value, 0, 1)
  let next: number | null = null
  if (e.key === 'ArrowLeft' || e.key === 'ArrowDown') next = clamp(cur - 0.02, 0, 1)
  else if (e.key === 'ArrowRight' || e.key === 'ArrowUp') next = clamp(cur + 0.02, 0, 1)
  else if (e.key === 'PageDown') next = clamp(cur - 0.1, 0, 1)
  else if (e.key === 'PageUp') next = clamp(cur + 0.1, 0, 1)
  else if (e.key === 'Home') next = 0
  else if (e.key === 'End') next = 1
  if (next == null) return
  e.preventDefault()
  // Playing: seek in place (stays playing); paused: only move the pointer.
  if (playing.value) void seekRatio(next)
  else void seekTo(next * duration.value)
}

/* ------------------------------------------------------------ export */

const exportRunner = useTaskRunner({
  task: 'export_mix',
  onDone(job) {
    handleExportDone(job)
  },
})
const exportJob = computed(() => exportRunner.job.value)
const exportBusy = computed(() => exportRunner.isBusy.value)
const soloCount = computed(() => tracks.value.filter((t) => t.solo).length)
const playDisabled = computed(() => loadingAny.value || playableCount.value === 0)
const playDisabledReason = computed(() => {
  if (loadingAny.value) {
    return t('正在加载音频（{done} / {total}），请稍候', { done: tracks.value.length - loadingCount.value, total: tracks.value.length })
  }
  if (errorCount.value > 0 && playableCount.value === 0) return t('所有音轨加载失败，请重试或重新分离')
  if (playableCount.value === 0) return t('没有可播放的音轨')
  return ''
})

const hasConverted = computed(() => tracks.value.some((t) => t.kind === 'converted'))
const mutedSourceNames = computed(() => tracks.value.filter((t) => t.defaultMuted && t.kind !== 'converted').map((t) => t.label))
const mutedOlderConverted = computed(() => tracks.value.filter((t) => t.defaultMuted && t.kind === 'converted').map((t) => t.label))
/** Overlap notice body (v0.2.6 i18n): "{src}" / "{older}" are pre-formatted name lists. */
const convNoticeSrc = computed(() => (mutedSourceNames.value.length ? t('（{names}）', { names: mutedSourceNames.value.join(t('、')) }) : ''))
const convNoticeOlder = computed(() => (mutedOlderConverted.value.length ? t('及较早的转换版本（{names}）', { names: mutedOlderConverted.value.join(t('、')) }) : ''))
const convNoticeBody = computed(() =>
  t('已默认保留最新的转换轨，并静音源人声{src}{older}，避免原声与转换声同时叠加。', { src: convNoticeSrc.value, older: convNoticeOlder.value }),
)

const exportBlockReason = computed(() => {
  if (!tracks.value.length) return t('还没有可混合的音轨')
  if (loadingAny.value) {
    return t('正在加载音频（{done} / {total}），请稍候', { done: tracks.value.length - loadingCount.value, total: tracks.value.length })
  }
  if (exportBusy.value) return t('正在导出，请稍候…')
  if (exportCount.value === 0) return t('所有音轨都处于静音状态（或独奏模式下没有可导出音轨），请先取消静音')
  if (!isProject.value && !props.files.length) return t('还没有添加音频文件')
  return ''
})
const canExport = computed(() => !exportBlockReason.value)
const exportButtonLabel = computed(() => t('导出混音（{fmt}）', { fmt: format.value.toUpperCase() }))
const exportButtonTitle = computed(() => (canExport.value ? exportButtonLabel.value : exportBlockReason.value || exportButtonLabel.value))
const revealLabel = computed(() => (isMacPlatform(app.platform || state.value.platform) ? t('在 Finder 显示') : t('在文件夹中显示')))
const actionsLocked = computed(() => exportBusy.value || loadingAny.value)

/* v0.2.2b: second summary row — audible count / master / format / save location / per-track tone summary. */
const toneTracks = computed(() => tracks.value.filter((t) => Math.abs(t.brightnessDb) > 0.001 || t.wet > 0.0005))
const toneActive = computed(() => toneTracks.value.length > 0)
const toneSummary = computed(() => {
  if (!toneTracks.value.length) return t('透亮度/干湿度 0（与旧输出一致）')
  return toneTracks.value
    .map((tr) => t('{label} 透亮 {b} / 干湿 {w}', { label: tr.label, b: brightnessLabel(tr.brightnessDb), w: wetLabel(tr.wet) }))
    .join(t('、'))
})
const toneSummaryTitle = computed(() => {
  if (!toneTracks.value.length) return t('全部音轨 透亮度 0 dB / 干湿度 0%：不启用高架与混响，与旧输出一致')
  const list = toneTracks.value
    .map((tr) => t('{label} 透亮 {b} / 干湿 {w}', { label: tr.label, b: brightnessLabel(tr.brightnessDb), w: wetLabel(tr.wet) }))
    .join(t('；'))
  return t('已启用音色处理的音轨（{n}）：{list}', { n: toneTracks.value.length, list })
})
const saveLocation = computed(() => (isProject.value ? t('项目 exports') : t('工作区 exports')))
/** v0.2.6: master row 4th line — zh keeps the exact old wording; en is compact so it fits the 192/197px column. */
const masterSummaryLine1 = computed(() =>
  t('导出格式 {fmt}·参与导出 {n} / {total} 条', { fmt: format.value.toUpperCase(), n: exportCount.value, total: tracks.value.length }),
)
const masterSummaryLine2 = computed(() => t('保存至 {loc}', { loc: saveLocation.value }))

/* v0.2.3b 10-band graphic EQ (CONTRACT_V2 §9.3): fixed centre frequencies, ±12 dB step 0.5, peaking Q1.41.
   The EQ panel is a Teleported dialog opened from the row's compact `EQ` button (never rendered by default). */
const EQ_FREQS = [32, 64, 125, 250, 500, 1000, 2000, 4000, 8000, 16000] as const
const EQ_FREQ_LABELS = ['32Hz', '64Hz', '125Hz', '250Hz', '500Hz', '1kHz', '2kHz', '4kHz', '8kHz', '16kHz'] as const
const EQ_FREQ_ARIA = ['32 Hz', '64 Hz', '125 Hz', '250 Hz', '500 Hz', '1 kHz', '2 kHz', '4 kHz', '8 kHz', '16 kHz'] as const
/** 「清晰去闷」10-band preset: 32→16k = [0, 0, -1.0, -2.0, -1.5, -0.5, +1.0, +3.0, +2.5, +2.0] dB + 透亮 +1.5 dB + 干湿 12%. */
const EQ_PRESET_BANDS = [0, 0, -1.0, -2.0, -1.5, -0.5, 1.0, 3.0, 2.5, 2.0] as const
const EQ_PRESET_BRIGHTNESS = 1.5
const EQ_PRESET_WET = 0.12

/* v0.2.2b horizontal track rows: per-track FX dropdown (closed by default; only one open at a time).
   `mixer-pan` / `mixer-tone-brightness` / `mixer-tone-wet` exist in the DOM only while that track's
   panel is open (v-if). */
const fxOpenId = ref<string | null>(null)
/* v0.2.3b: floating 10-band EQ panel — Teleported to body, only one at a time, closed by Esc / overlay /
   完成 / 切换页签 / 切轨 / 删轨 / 整轨重置. Default: not rendered at all. */
const eqPanelId = ref<string | null>(null)
const eqTrack = computed<MixerTrack | null>(() => (eqPanelId.value ? tracks.value.find((t) => t.id === eqPanelId.value) || null : null))
function closeEq(): void {
  eqPanelId.value = null
}
function onEqKeydown(e: KeyboardEvent): void {
  if (e.key === 'Escape') {
    e.preventDefault()
    closeEq()
  }
}
function toggleEq(id: string): void {
  if (eqPanelId.value === id) {
    closeEq()
    return
  }
  fxOpenId.value = null
  eqPanelId.value = id
}
watch(eqPanelId, (id) => {
  if (id) window.addEventListener('keydown', onEqKeydown)
  else window.removeEventListener('keydown', onEqKeydown)
})
function toggleFx(id: string): void {
  if (eqPanelId.value) closeEq()
  fxOpenId.value = fxOpenId.value === id ? null : id
}
function closeFx(): void {
  fxOpenId.value = null
}
function eqBandsOf(t: MixerTrack): number[] {
  const arr = Array.isArray(t.eqBands) ? t.eqBands : []
  return Array.from({ length: 10 }, (_, i) => Number(arr[i]) || 0)
}
function eqActive(t: MixerTrack): boolean {
  return eqBandsOf(t).some((v) => Math.abs(v) > 0.0005)
}
function eqDbText(db: number): string {
  const n = Math.round((Number(db) || 0) * 10) / 10
  return `${n >= 0 ? '+' : ''}${n.toFixed(1)}`
}
/** Non-zero bands summary, e.g. `EQ 10段 125Hz -1.0/4kHz +3.0 dB` (only non-zero bands listed). */
function eqSummary(tr: MixerTrack): string {
  const bands = eqBandsOf(tr)
  const parts: string[] = []
  bands.forEach((v, i) => {
    if (Math.abs(v) > 0.0005) parts.push(`${EQ_FREQ_LABELS[i]} ${eqDbText(v)}`)
  })
  return t('EQ 10段 {parts} dB', { parts: parts.join('/') })
}
function eqTitle(tr: MixerTrack): string {
  return eqActive(tr)
    ? t('均衡器 {label}：{summary}（点击打开 10 段图示 EQ 面板）', { label: tr.label, summary: eqSummary(tr) })
    : t('均衡器 {label}（10 段图示 EQ · 全 0 dB；点击打开面板）', { label: tr.label })
}
function eqAria(tr: MixerTrack): string {
  return eqActive(tr)
    ? t('均衡器 {label}（{summary}）', { label: tr.label, summary: eqSummary(tr) })
    : t('均衡器 {label}（10 段图示 EQ，全 0 dB）', { label: tr.label })
}
function eqBandFill(db: number): string {
  return `${Math.max(0, Math.min(100, ((Math.max(-12, Math.min(12, Number(db) || 0)) + 12) / 24) * 100))}%`
}
function eqBandLabel(db: number): string {
  return brightnessLabel(db)
}
function hasFx(t: MixerTrack): boolean {
  return Math.abs(Number(t.pan) || 0) > 0.0001 || Math.abs(Number(t.brightnessDb) || 0) > 0.0005 || (Number(t.wet) || 0) > 0.0005 || eqActive(t)
}
function fxParts(tr: MixerTrack): string[] {
  const parts: string[] = []
  if (Math.abs(Number(tr.pan) || 0) > 0.0001) parts.push(t('声像 {pan}', { pan: formatPan(tr.pan) }))
  if (Math.abs(Number(tr.brightnessDb) || 0) > 0.0005) parts.push(t('透亮 {b}', { b: brightnessLabel(tr.brightnessDb) }))
  if ((Number(tr.wet) || 0) > 0.0005) parts.push(t('干湿 {w}', { w: wetLabel(tr.wet) }))
  if (eqActive(tr)) parts.push(eqSummary(tr))
  return parts
}
function fxText(tr: MixerTrack): string {
  const parts = fxParts(tr)
  return parts.length ? t('特效 · {parts}', { parts: parts.join(' · ') }) : t('特效')
}
function fxAria(tr: MixerTrack): string {
  const parts = fxParts(tr)
  return parts.length
    ? t('特效 {label}（{parts}）', { label: tr.label, parts: parts.join(t('，')) })
    : t('特效 {label}（默认关闭）', { label: tr.label })
}
watch(
  () => [tracks.value.map((t) => t.id).join('|'), tab.value, props.contextKey].join('#'),
  () => {
    if (eqPanelId.value && (tab.value !== 'mix' || !tracks.value.some((t) => t.id === eqPanelId.value))) closeEq()
    if (!fxOpenId.value) return
    if (tab.value !== 'mix' || !tracks.value.some((t) => t.id === fxOpenId.value)) fxOpenId.value = null
  },
)

/* ------------------------------------------------------------ input loading / syncing */

async function syncFiles(): Promise<void> {
  const seq = loadToken
  const files = props.files || []
  const currentIds = tracks.value.map((t) => t.id)
  const nextIds = files.map((f) => f.id)
  const removed = currentIds.filter((id) => !nextIds.includes(id))
  const added = files.filter((f) => !currentIds.includes(f.id))
  if (!nextIds.length) {
    stop()
    exportResult.value = null
    cancelScrub()
    await loadInputs([])
    return
  }
  if (removed.length) {
    for (const id of removed) await removeTrack(id)
  }
  if (added.length && seq === loadToken) {
    await addInputs(buildFileTrackInputs(added))
  }
}

watch(
  [() => props.contextKey, () => props.project?.stems?.map((s) => s.id).join('|')],
  ([key], [old]) => {
    loadToken++
    exportResult.value = null
    cancelScrub()
    if (old && key !== old) {
      fxOpenId.value = null
      closeEq()
      tab.value = 'mix'
    }
    if (isProject.value) {
      const inputs = props.project ? buildProjectTrackInputs(props.project, state.value) : []
      void loadInputs(inputs, key === old)
    }
  },
  { immediate: true },
)

watch(
  () => (isProject.value ? '' : (props.files || []).map((f) => f.id).join('|')),
  () => {
    if (!isProject.value) void syncFiles()
  },
)

/* ------------------------------------------------------------ transport actions */

function trackProgress(t: MixerTrack): number {
  const total = t.buffer?.duration || t.duration || duration.value || 0
  if (total <= 0) return 0
  return clamp(position.value / total, 0, 1)
}
function onStop(): void {
  cancelScrub()
  stop()
}
async function onPlayPause(): Promise<void> {
  if (playDisabled.value) {
    if (playDisabledReason.value) toast.warning(playDisabledReason.value)
    return
  }
  await togglePlay()
}

function onGainInput(t: MixerTrack, e: Event): void {
  setGainDb(t.id, Number((e.target as HTMLInputElement).value))
}
function onPanInput(t: MixerTrack, e: Event): void {
  setPan(t.id, Number((e.target as HTMLInputElement).value))
}
function onBrightnessInput(t: MixerTrack, e: Event): void {
  setBrightnessDb(t.id, Number((e.target as HTMLInputElement).value))
}
/** UI slider is 0..100 %; engine/export store 0..1. */
function onWetInput(t: MixerTrack, e: Event): void {
  setWet(t.id, Number((e.target as HTMLInputElement).value) / 100)
}
function onMasterInput(e: Event): void {
  setMasterGainDb(Number((e.target as HTMLInputElement).value))
}
/** v0.2.5 bipolar fader fill: 0 dB sits at 50%; positive fills 50→right, negative fills left→50. */
function gainFillLo(db: number): string {
  const pct = clamp(((Number(db) || 0) + 24) / 48 * 100, 0, 100)
  return `${Math.min(50, pct)}%`
}
function gainFillHi(db: number): string {
  const pct = clamp(((Number(db) || 0) + 24) / 48 * 100, 0, 100)
  return `${Math.max(50, pct)}%`
}
/** True when any audible track or the master fader is pushed above +12 dB → show a soft clipping hint. */
const clipRisk = computed(() => {
  if (Number(masterGainDb.value) > 12) return true
  return tracks.value.some((t) => !isEffectivelyMuted(t) && Number(t.gainDb) > 12)
})
function panFill(pan: number): string {
  return `${clamp(((pan + 1) / 2) * 100, 0, 100)}%`
}
function brightnessFill(db: number): string {
  return `${clamp(((db + 12) / 24) * 100, 0, 100)}%`
}
function brightnessLabel(db: number): string {
  const n = Math.round((Number(db) || 0) * 10) / 10
  return `${n > 0 ? '+' : ''}${n.toFixed(1)} dB`
}
function wetPct(wet: number): number {
  return Math.round(clamp(Number(wet) || 0, 0, 1) * 100)
}
function wetFill(wet: number): string {
  return `${wetPct(wet)}%`
}
function wetLabel(wet: number): string {
  return `${wetPct(wet)}%`
}
function onEqBandInput(t: MixerTrack, index: number, e: Event): void {
  setEqBand(t.id, index, Number((e.target as HTMLInputElement).value))
}
/** v0.2.3b 「清晰去闷」10-band preset: bands [0,0,-1,-2,-1.5,-0.5,+1,+3,+2.5,+2] dB + 透亮 +1.5 dB + 干湿 12%
    (声像/响度不变; can keep tweaking manually). */
function applyEqPreset(t: MixerTrack): void {
  setEqBands(t.id, [...EQ_PRESET_BANDS])
  setBrightnessDb(t.id, EQ_PRESET_BRIGHTNESS)
  setWet(t.id, EQ_PRESET_WET)
}
/** Only the 10 EQ bands back to 0 (keeps pan / brightness / wet / volume). */
function resetEq(t: MixerTrack): void {
  resetEqBands(t.id)
}
/** Whole-track reset: clears 响度/声像/透亮度/干湿度/10 段 EQ and closes the EQ panel if it is this track. */
function onChannelReset(t: MixerTrack): void {
  resetTrack(t.id)
  if (eqPanelId.value === t.id) closeEq()
}
function isChannelDefault(t: MixerTrack): boolean {
  return (
    t.gainDb === 0 &&
    t.pan === 0 &&
    t.brightnessDb === 0 &&
    t.wet === 0 &&
    eqBandsOf(t).every((v) => Math.abs(v) < 0.0005)
  )
}
function trackPlayingAlone(t: MixerTrack): boolean {
  return playing.value && auditionId.value === t.id
}
function trackChip(tr: MixerTrack): { text: string; cls: string } | null {
  if (tr.error) return { text: t('加载失败'), cls: 'badge-danger' }
  if (tr.loading) return { text: t('加载中'), cls: 'badge-info' }
  if (auditionId.value) return auditionId.value === tr.id
    ? { text: t('独奏中'), cls: 'badge-accent' }
    : { text: t('被独奏静音'), cls: 'badge-neutral' }
  if (tr.solo) return { text: t('独奏中'), cls: 'badge-accent' }
  if (tr.muted) return { text: t('已静音'), cls: 'badge-neutral' }
  if (soloActive.value && !tr.solo) return { text: t('被独奏静音'), cls: 'badge-neutral' }
  return null
}
function kindStyle(t: MixerTrack) {
  const m = kindMeta(t.kind)
  return { color: m.color, background: `${m.color}1f`, borderColor: `${m.color}45` }
}
function meterOn(t: MixerTrack, seg: number): boolean {
  if (isEffectivelyMuted(t)) return false
  const eff = effectiveGain(t)
  const base = clamp((eff + 24) / 48, 0, 1)
  const lift = playing.value ? 0.22 : 0.08
  return seg / 12 <= clamp(base * 0.78 + lift, 0, 1)
}
function masterMeterOn(seg: number): boolean {
  const base = clamp((masterGainDb.value + 24) / 48, 0, 1)
  const lift = playing.value ? 0.22 : 0.08
  return seg / 12 <= clamp(base * 0.78 + lift, 0, 1)
}

/* ------------------------------------------------------------ remove track */

async function onDeleteTrack(tr: MixerTrack): Promise<void> {
  if (actionsLocked.value) {
    toast.warning(exportBusy.value ? t('正在导出，暂不能删除音轨') : t('音频加载中，暂不能删除音轨'))
    return
  }
  if (isProject.value) {
    if (!props.projectId) return
    const ok = await confirmDialog({
      title: t('删除音轨「{label}」？', { label: tr.label }),
      message:
        tr.kind === 'converted'
          ? t('该转换版本会从项目中移除，且无法恢复；源人声不受影响。')
          : t('音频文件会从项目与磁盘移除，且无法恢复；由它转换出的版本也会一并删除。'),
      confirmText: t('删除音轨'),
      danger: true,
    })
    if (!ok) return
    try {
      const pid = props.projectId
      const removed = await call<boolean>('delete_stem', pid, tr.id)
      if (removed && props.project?.id === pid) {
        // 即使随后的工作区刷新失败，也不能把已级联删除的转换轨发给导出任务。
        const stems = props.project.stems.filter((s) => s.id !== tr.id && s.source_stem_id !== tr.id)
        await loadInputs(buildProjectTrackInputs({ ...props.project, stems }, state.value), true)
      }
      await refreshState({ silent: true, force: true })
      if (!removed) return
      if (!tracks.value.length) onStop()
      toast.success(t('已删除音轨「{label}」', { label: tr.label }))
    } catch {
      /* call() already toasted */
    }
  } else {
    if (fxOpenId.value === tr.id) fxOpenId.value = null
    if (eqPanelId.value === tr.id) closeEq()
    emit('remove-file', tr.id)
    toast.success(t('已移除音轨「{label}」', { label: tr.label }))
  }
}

/* ------------------------------------------------------------ export */

function fileNameOf(path: string): string {
  return (path || '').split(/[\\/]/).pop() || path
}
function formatFromPath(path: string): 'wav' | 'mp3' {
  return /\.mp3$/i.test(path || '') ? 'mp3' : 'wav'
}

function handleExportDone(job: Job): void {
  const res = (job.result || {}) as { rel?: string; path?: string; duration?: number; format?: string }
  const path = typeof res.path === 'string' ? res.path : ''
  const rel = typeof res.rel === 'string' ? res.rel : ''
  if (!path && !rel) {
    toast.info(t('导出任务已完成，但未返回文件路径'), t('请到任务中心展开日志，或在工作区 exports 目录查看'))
    return
  }
  const fmt = res.format === 'mp3' ? 'mp3' : formatFromPath(path || rel)
  exportResult.value = { path: path || rel, rel, duration: Number(res.duration) || 0, format: fmt }
  if (isProject.value && props.projectId) markExported(props.projectId)
  emit('exported', exportResult.value!)
  toast.success(t('混音导出完成'), path || rel)
  tab.value = 'export'
  void nextTick(() => document.getElementById(`export-result-${props.contextKey}`)?.scrollIntoView({ behavior: 'smooth', block: 'nearest' }))
}

async function onExport(): Promise<void> {
  if (exportBlockReason.value) {
    toast.warning(exportBlockReason.value)
    return
  }
  exportResult.value = null
  const payloadTracks = exportTracks()
  const master = Math.round(masterGainDb.value * 10) / 10
  let payload: Record<string, unknown>
  if (isProject.value) {
    if (!props.projectId) return
    payload = {
      project_id: props.projectId,
      tracks: payloadTracks.map((t) => ({
        stem_id: t.id,
        gain_db: t.gain_db,
        pan: t.pan,
        muted: t.muted,
        brightness_db: t.brightness_db,
        wet: t.wet,
        eq_bands_db: t.eq_bands_db,
      })),
      format: format.value,
      master_gain_db: master,
    }
  } else {
    const pathById = new Map((props.files || []).map((f) => [f.id, f.path]))
    const files = payloadTracks
      .map((t) => ({
        path: pathById.get(t.id) || '',
        gain_db: t.gain_db,
        pan: t.pan,
        muted: t.muted,
        brightness_db: t.brightness_db,
        wet: t.wet,
        eq_bands_db: t.eq_bands_db,
      }))
      .filter((f) => !!f.path)
    if (!files.length) {
      toast.warning(t('没有可导出的音频文件'))
      return
    }
    payload = { files, format: format.value, master_gain_db: master }
  }
  // QA/diagnostics: exact export_mix payload (window.musicCover.api is frozen, so expose it here).
  try {
    ;(window as unknown as { __mcLastExport?: unknown }).__mcLastExport = {
      mode: props.mode,
      payload,
      at: new Date().toISOString(),
    }
  } catch {
    /* ignore */
  }
  tab.value = 'export'
  await exportRunner.submit(payload)
  void nextTick(() => document.getElementById(`export-result-${props.contextKey}`)?.scrollIntoView({ behavior: 'smooth', block: 'nearest' }))
}

async function onReveal(): Promise<void> {
  const target = exportResult.value?.path || exportResult.value?.rel
  if (!target || revealing.value) return
  revealing.value = true
  try {
    const ok = await call<boolean>('reveal', target)
    if (ok === false) toast.warning(t('无法在文件夹中显示'), t('文件可能已被移动或清理：{path}', { path: target }))
    else toast.success(t('已在文件夹中显示'), target)
  } catch {
    /* call() already toasted */
  } finally {
    revealing.value = false
  }
}

async function copyPath(): Promise<void> {
  const target = exportResult.value?.path || exportResult.value?.rel || ''
  if (!target) return
  try {
    await navigator.clipboard.writeText(target)
    toast.success(t('已复制路径'))
  } catch {
    toast.warning(t('复制失败，请手动选择路径文本复制'))
  }
}

onMounted(() => {
  if (!isProject.value) void syncFiles()
})

onBeforeUnmount(() => {
  loadToken++
  cancelScrub()
  window.removeEventListener('keydown', onEqKeydown)
  exportResult.value = null
})
</script>

<template>
  <div class="mix-wb">
    <!-- project mutex notice (full width, above tabs) -->
    <div v-if="isProject && hasConverted" class="callout accent conv-notice">
      <AppIcon name="info" :size="15" class="callout-icon" />
      <div class="callout-body">
        <div class="callout-title">{{ t('转换轨与源人声内容重叠，已默认静音源人声') }}</div>
        <div>
          {{ convNoticeBody }}
          {{ t('可随时取消静音或使用「S 独奏」对比；导出按当前静音 / 独奏状态计算。') }}
        </div>
      </div>
    </div>

    <!-- loading / errors -->
    <div v-if="loadingAny" class="loading-strip card">
      <div class="row" style="flex: 1; min-width: 0">
        <span class="spinner" />
        <span class="ls-text">{{ t('正在加载音频 {done} / {total} · 首次加载需轻量转码与解码', { done: tracks.length - loadingCount, total: tracks.length }) }}</span>
        <span v-if="loadingSlow" class="ls-hint"><AppIcon name="info" :size="12" /> {{ t('音频较长时可能需要十几秒，请稍候…') }}</span>
      </div>
      <div class="progress thin ls-progress">
        <div class="progress-bar running" :style="{ width: `${tracks.length ? Math.max(4, ((tracks.length - loadingCount) / tracks.length) * 100) : 0}%` }" />
      </div>
    </div>
    <div v-else-if="errorCount > 0" class="callout warn">
      <AppIcon name="alert" :size="15" class="callout-icon" />
      <div class="callout-body">
        {{ t('{n} 条音轨预览加载失败（已跳过播放，仍按当前参数参与导出）；其余音轨可正常播放。可在对应通道条上点击「重试」。', { n: errorCount }) }}
      </div>
    </div>

    <template v-if="tracks.length">
      <!-- sub tabs: 混音 | 导出 -->
      <SubTabs v-model="tab" :tabs="tabs" testid-prefix="mixer" :aria-label="t('混音子页签')" />

      <!-- ============================== MIX PANEL ============================== -->
      <section v-if="tab === 'mix'" id="subtab-panel-mix" class="subtab-panel" role="tabpanel" aria-labelledby="subtab-mix" data-testid="subtab-panel-mix">
        <div v-if="clipRisk" class="callout warn clip-warn" role="status" data-testid="mixer-clip-hint">
          <AppIcon name="alert" :size="15" class="callout-icon" />
          <div class="callout-body">
            <b>{{ t('响度 / 主音量已大幅提升（> +12 dB），可能削波') }}</b>{{ t('：导出时后端会硬限幅 ±1 并在日志告警；建议先试听，必要时降低推子或主音量。范围 -24…+24 dB（0 dB 居中；+24 dB ≈ 15.85×，-24 dB ≈ 0.063×）。') }}
          </div>
        </div>

        <div class="channels track-list" role="group" :aria-label="t('混音轨道')">
          <!-- Master output row (horizontal; no tone/FX/M/S) -->
          <article class="track-row master-row" data-testid="master-row" data-kind="master" :aria-label="t('主输出 Master')">
            <div class="tr-main" data-testid="channel-master">
              <div class="tr-left">
                <div class="tr-head">
                  <span class="ch-color master-dot" aria-hidden="true" />
                  <span class="ch-name">Master</span>
                  <span class="ch-tags">
                    <span class="badge badge-neutral">OUT</span>
                    <span class="badge badge-neutral">L / R</span>
                  </span>
                </div>
                <div class="tr-meta">
                  <span class="ch-sub">{{ t('主输出 · 立体声 · 导出按当前推子与 M/S 状态计算') }}</span>
                </div>
                <div class="tr-vol-row">
                  <span class="ch-mini-label master-vol-label">{{ t('主音量') }}</span>
                  <div class="vol-slider">
                    <input
                      class="range tr-vol-range vol-range"
                      type="range"
                      min="-24"
                      max="24"
                      step="0.5"
                      :value="masterGainDb"
                      :style="{ '--fill-lo': gainFillLo(masterGainDb), '--fill-hi': gainFillHi(masterGainDb) }"
                      :aria-label="t('主音量（-24…+24 dB，0 dB 居中）')"
                      :title="t('-24…+24 dB（0 dB 居中）；大幅提升可能削波（导出时硬限幅 ±1 保护）')"
                      data-testid="master-volume"
                      :data-min="-24"
                      :data-max="24"
                      :data-step="0.5"
                      :data-value="masterGainDb"
                      @input="onMasterInput"
                    />
                    <span class="vol-zero-tick" data-testid="vol-zero-tick" aria-hidden="true" />
                    <span class="vol-end vol-end-lo" aria-hidden="true">-24</span>
                    <span class="vol-end vol-end-hi" aria-hidden="true">+24</span>
                  </div>
                  <span class="ch-val num" data-testid="master-volume-value">{{ formatDb(masterGainDb) }}</span>
                </div>
                <div class="tr-ops-row master-ops-row">
                  <div class="master-summary">
                    <span>{{ masterSummaryLine1 }}</span>
                    <span>{{ masterSummaryLine2 }}</span>
                  </div>
                </div>
              </div>
              <div class="tr-right master-right">
                <div class="master-line faint">
                  <AppIcon name="info" :size="12" />
                  {{ t('响度/主音量范围 -24…+24 dB（0 dB 居中，默认 0 dB）；声像/透亮度/干湿度在「特效」、10 段 EQ 在行内「EQ」按钮展开；大幅提升可能削波；试听与导出使用同一配方（0 dB / 0% 与旧输出一致）。') }}
                </div>
              </div>
            </div>
          </article>

          <article
            v-for="tr in tracks"
            :key="tr.id"
            class="track-row channel-strip"
            :class="{
              'is-muted': isEffectivelyMuted(tr),
              'is-solo': tr.solo,
              'is-error': !!tr.error,
              'is-loading': tr.loading,
              'is-fx-open': fxOpenId === tr.id,
              'is-conv': tr.kind === 'converted',
            }"
            :aria-label="t('轨道 {label}', { label: tr.label })"
            data-testid="channel"
            :data-track-id="tr.id"
            :data-kind="tr.kind"
            :data-fx-open="fxOpenId === tr.id ? 'true' : 'false'"
            :data-playing="playing && !isEffectivelyMuted(tr) ? 'true' : 'false'"
          >
            <div class="tr-main">
              <div class="tr-left">
                <div class="tr-head">
                  <span class="ch-color" :style="{ background: kindMeta(tr.kind).color }" aria-hidden="true" />
                  <span class="ch-name" :title="tr.label">{{ tr.label }}</span>
                  <button
                    type="button"
                    class="ms-btn ms-m"
                    :class="{ active: tr.muted }"
                    :aria-pressed="tr.muted"
                    :aria-label="tr.muted ? t('取消静音 {label}', { label: tr.label }) : t('静音 {label}', { label: tr.label })"
                    :title="tr.muted ? t('取消静音 (M)') : t('静音 (M)')"
                    @click="toggleMute(tr.id)"
                  >
                    M
                  </button>
                  <button
                    type="button"
                    class="ms-btn ms-s"
                    :class="{ active: tr.solo }"
                    :aria-pressed="tr.solo"
                    :aria-label="tr.solo ? t('取消独奏 {label}', { label: tr.label }) : t('独奏 {label}', { label: tr.label })"
                    :title="tr.solo ? t('取消独奏 (S)') : t('独奏 (S)')"
                    @click="toggleSolo(tr.id)"
                  >
                    S
                  </button>
                  <button
                    type="button"
                    class="ms-btn ms-play"
                    :class="{ active: trackPlayingAlone(tr) }"
                    :disabled="playDisabled || tr.loading || !!tr.error"
                    :aria-label="trackPlayingAlone(tr) ? t('暂停 {label}', { label: tr.label }) : t('独奏试听 {label}', { label: tr.label })"
                    :title="playDisabled ? playDisabledReason : t('独奏试听此轨')"
                    @click="toggleTrackPlay(tr.id)"
                  >
                    <AppIcon :name="trackPlayingAlone(tr) ? 'pause' : 'play'" :size="11" />
                  </button>
                  <button
                    type="button"
                    class="ch-del"
                    :disabled="actionsLocked"
                    :aria-label="isProject ? t('删除音轨 {label}', { label: tr.label }) : t('移除音轨 {label}', { label: tr.label })"
                    :title="actionsLocked ? t('任务运行中，暂不能移除') : isProject ? t('从项目中删除此音轨') : t('从混音移除（文件仍保留在工作区）')"
                    @click="onDeleteTrack(tr)"
                  >
                    <AppIcon name="trash" :size="12" />
                  </button>
                </div>
                <div class="tr-meta">
                  <span class="ch-sub" :title="tr.subtitle || kindMeta(tr.kind).desc">{{ tr.subtitle || kindMeta(tr.kind).desc }}</span>
                  <span class="ch-tags">
                    <span class="kind-badge" :style="kindStyle(tr)"><span class="kd-dot" />{{ kindMeta(tr.kind).label }}</span>
                    <span v-if="trackChip(tr)" class="badge" :class="trackChip(tr)?.cls">{{ trackChip(tr)?.text }}</span>
                    <span v-if="tr.defaultMuted && !tr.muted" class="badge badge-warn" :title="t('源人声已开启，与转换版本叠加')">{{ t('叠加') }}</span>
                  </span>
                </div>
                <div class="tr-vol-row">
                  <span class="ch-mini-label">{{ t('响度') }}</span>
                  <div class="vol-slider">
                    <input
                      class="range tr-vol-range vol-range"
                      type="range"
                      min="-24"
                      max="24"
                      step="0.5"
                      :value="tr.gainDb"
                      :style="{ '--fill-lo': gainFillLo(tr.gainDb), '--fill-hi': gainFillHi(tr.gainDb) }"
                      :disabled="tr.loading"
                      :aria-label="t('{label} 响度（-24…+24 dB，0 dB 居中）', { label: tr.label })"
                      :title="t('-24…+24 dB（0 dB 居中）；大幅提升可能削波（导出时硬限幅 ±1 保护）')"
                      data-testid="mixer-volume"
                      :data-track-id="tr.id"
                      :data-min="-24"
                      :data-max="24"
                      :data-step="0.5"
                      :data-value="tr.gainDb"
                      @input="onGainInput(tr, $event)"
                    />
                    <span class="vol-zero-tick" data-testid="vol-zero-tick" aria-hidden="true" />
                    <span class="vol-end vol-end-lo" aria-hidden="true">-24</span>
                    <span class="vol-end vol-end-hi" aria-hidden="true">+24</span>
                  </div>
                  <span class="ch-val num" data-testid="mixer-volume-value" :data-track-id="tr.id">{{ formatDb(tr.gainDb) }}</span>
                </div>
                <div class="tr-ops-row">
                  <button
                    type="button"
                    class="fx-btn"
                    :class="{ open: fxOpenId === tr.id, 'has-fx': hasFx(tr) }"
                    :aria-expanded="fxOpenId === tr.id ? 'true' : 'false'"
                    :aria-controls="`fx-panel-${tr.id}`"
                    :aria-label="fxAria(tr)"
                    :title="t('{summary} —— 声像 / 透亮度 / 干湿度（默认折叠；点击展开）', { summary: fxText(tr) })"
                    data-testid="mixer-fx-toggle"
                    :data-track-id="tr.id"
                    @click="toggleFx(tr.id)"
                  >
                    <span v-if="hasFx(tr)" class="fx-dot" aria-hidden="true" />
                    <AppIcon name="sliders" :size="11" />
                    <span class="fx-btn-label">{{ t('特效') }}</span>
                    <AppIcon name="chevronDown" :size="10" :class="['fx-caret', { open: fxOpenId === tr.id }]" />
                  </button>
                  <button
                    type="button"
                    class="eq-btn"
                    :class="{ open: eqPanelId === tr.id, 'has-eq': eqActive(tr) }"
                    :aria-expanded="eqPanelId === tr.id ? 'true' : 'false'"
                    aria-controls="eq-panel"
                    :aria-label="eqAria(tr)"
                    :title="eqTitle(tr)"
                    data-testid="mixer-eq-toggle"
                    :data-track-id="tr.id"
                    @click="toggleEq(tr.id)"
                  >
                    <span v-if="eqActive(tr)" class="eq-dot" aria-hidden="true" />
                    <span class="eq-btn-label">EQ</span>
                  </button>
                  <button
                    type="button"
                    class="ch-reset"
                    data-testid="channel-reset"
                    :disabled="tr.loading || isChannelDefault(tr)"
                    :aria-label="t('重置 {label} 音量、声像、透亮度、干湿度与 EQ', { label: tr.label })"
                    :title="t('重置 {label}：响度 0 dB / 声像居中 / 透亮度 0 dB / 干湿度 0% / EQ 10 段全 0 dB', { label: tr.label })"
                    @click="onChannelReset(tr)"
                  >
                    {{ t('重置') }}
                  </button>
                </div>
              </div>
              <div class="tr-right">
                <div class="ch-wave">
                  <template v-if="tr.loading">
                    <div class="skeleton" style="height: 40px; width: 100%" />
                  </template>
                  <template v-else-if="tr.error">
                    <div class="ch-err">
                      <AppIcon name="alert" :size="13" />
                      <span class="ch-err-text" :title="tm(tr.error)">{{ t('加载失败') }}</span>
                      <button type="button" class="ch-retry" @click="retryTrack(tr.id)">{{ t('重试') }}</button>
                    </div>
                  </template>
                  <Waveform
                    v-else
                    :peaks="tr.peaks"
                    :progress="trackProgress(tr)"
                    :height="52"
                    :interactive="true"
                    :playing="playing && !isEffectivelyMuted(tr)"
                    :duration="tr.buffer?.duration || tr.duration || duration"
                    :accent="kindMeta(tr.kind).color === '#98989d' ? '#6ab4ff' : kindMeta(tr.kind).color"
                    :accent2="kindMeta(tr.kind).color"
                    :dim="isEffectivelyMuted(tr)"
                    :track-id="tr.id"
                    :kind="tr.kind"
                    :aria-label="t('{label} 波形（可拖动定位）', { label: tr.label })"
                    @scrub-start="(r: number) => channelScrubStart(tr, r)"
                    @scrub="(r: number) => channelScrub(tr, r)"
                    @scrub-end="(r: number) => channelScrubEnd(tr, r)"
                    @scrub-cancel="cancelScrub"
                    @seek="(r: number) => channelSeek(tr, r)"
                  />
                </div>
              </div>
            </div>

            <!-- FX dropdown: only rendered for the currently open track (closed by default). -->
            <div
              v-if="fxOpenId === tr.id"
              :id="`fx-panel-${tr.id}`"
              class="fx-panel"
              data-testid="mixer-fx-panel"
              role="region"
              :aria-label="t('{label} 特效', { label: tr.label })"
            >
              <div class="fx-panel-head">
                <span class="eyebrow">{{ t('FX · 特效') }}</span>
                <span class="fx-panel-note">{{ t('实时生效，不重启播放；默认值（居中 / 0 dB / 0%）不改变原声；EQ 请用行内「EQ」按钮打开 10 段面板；导出使用相同参数') }}</span>
                <button type="button" class="icon-btn fx-close" :aria-label="t('收起特效')" :title="t('收起特效')" @click="closeFx">
                  <AppIcon name="x" :size="12" />
                </button>
              </div>
              <div class="fx-grid">
                <div class="fx-item">
                  <div class="fx-item-head">
                    <span class="fx-name">{{ t('声像 Pan') }}</span>
                    <span class="fx-val num" data-testid="mixer-pan-value" :data-track-id="tr.id">{{ formatPan(tr.pan) }}</span>
                  </div>
                  <input
                    class="range ch-pan-range fx-range"
                    type="range"
                    min="-1"
                    max="1"
                    step="0.05"
                    :value="tr.pan"
                    :style="{ '--fill': panFill(tr.pan) }"
                    :disabled="tr.loading"
                    :aria-label="t('声像（左 -1 到右 +1）')"
                    data-testid="mixer-pan"
                    :data-track-id="tr.id"
                    :data-value="tr.pan"
                    @input="onPanInput(tr, $event)"
                  />
                  <div class="fx-hint"><span>{{ t('左 -1') }}</span><span>{{ t('居中 0') }}</span><span>{{ t('右 +1') }}</span></div>
                </div>
                <div class="fx-item">
                  <div class="fx-item-head">
                    <span class="fx-name">{{ t('透亮度') }}</span>
                    <span class="fx-val num" data-testid="mixer-tone-brightness-value" :data-track-id="tr.id">{{ brightnessLabel(tr.brightnessDb) }}</span>
                  </div>
                  <input
                    class="range fx-range"
                    type="range"
                    min="-12"
                    max="12"
                    step="0.5"
                    :value="tr.brightnessDb"
                    :style="{ '--fill': brightnessFill(tr.brightnessDb) }"
                    :disabled="tr.loading"
                    :aria-label="t('透亮度（dB）')"
                    data-testid="mixer-tone-brightness"
                    :data-track-id="tr.id"
                    :data-value="tr.brightnessDb"
                    @input="onBrightnessInput(tr, $event)"
                  />
                  <div class="fx-hint"><span>{{ t('-12 更闷') }}</span><span>{{ t('0 原声') }}</span><span>{{ t('+12 更透亮') }}</span></div>
                </div>
                <div class="fx-item">
                  <div class="fx-item-head">
                    <span class="fx-name">{{ t('干湿度') }}</span>
                    <span class="fx-val num" data-testid="mixer-tone-wet-value" :data-track-id="tr.id">{{ wetLabel(tr.wet) }}</span>
                  </div>
                  <input
                    class="range fx-range"
                    type="range"
                    min="0"
                    max="100"
                    step="1"
                    :value="wetPct(tr.wet)"
                    :style="{ '--fill': wetFill(tr.wet) }"
                    :disabled="tr.loading"
                    :aria-label="t('干湿度（%）')"
                    data-testid="mixer-tone-wet"
                    :data-track-id="tr.id"
                    :data-value="wetPct(tr.wet)"
                    @input="onWetInput(tr, $event)"
                  />
                  <div class="fx-hint"><span>{{ t('0% 干声') }}</span><span>{{ t('50% 平衡') }}</span><span>{{ t('100% 强混响') }}</span></div>
                </div>
              </div>

            </div>
          </article>

        </div>

        <div class="mixer-hint">
          <AppIcon name="info" :size="12" />
          {{ t('每轨一行：左侧调节「响度」（-24…+24 dB，0 dB 居中；默认 0 dB），M 静音 / S 独奏 / 试听；声像、透亮度、干湿度收在「特效」下拉里（默认折叠）；「EQ」按钮打开 10 段图示均衡器面板（默认不展示）；右侧长波形可点击或拖动跳转播放位置；「重置」一键还原响度 / 声像 / 透亮度 / 干湿度 / 10 段 EQ。大幅提升响度/主音量（> +12 dB）可能削波，导出时后端硬限幅 ±1 并告警。独奏时仅独奏轨参与导出（所见即所得）。') }}
        </div>
      </section>

      <!-- ============================== EXPORT PANEL ============================== -->
      <section v-else id="subtab-panel-export" class="subtab-panel export-panel" role="tabpanel" aria-labelledby="subtab-export" data-testid="subtab-panel-export">
        <div class="equal-grid cols-2 export-grid">
          <!-- export settings -->
          <section class="card card-pad export-card">
            <div class="eyebrow">{{ t('EXPORT · 导出设置') }}</div>
            <div class="page-section-title"><AppIcon name="download" :size="15" /> {{ t('导出格式与范围') }}</div>
            <div class="panel-sub">
              {{ isProject ? t('由本地引擎用原始音轨做硬性混音，保存在当前项目的 exports 目录。') : t('由本地引擎把工作区音频文件做硬性混音，保存在工作区 exports 目录。') }}
              {{ t('按当前音量 / 声像 / 透亮度 / 干湿度 / 静音 / 独奏 / 主音量计算，与试听一致（每轨响度与主音量范围 -24…+24 dB，0 dB 居中；+24 dB ≈ 15.85×，-24 dB ≈ 0.063×；大幅提升可能削波，导出硬限幅 ±1）。') }}
            </div>

            <div class="format-row" role="radiogroup" :aria-label="t('导出格式')">
              <label class="format-opt" :class="{ selected: format === 'wav' }">
                <input v-model="format" class="sr-only" type="radio" name="export-format" value="wav" />
                <span class="fo-radio" aria-hidden="true" />
                <span class="fo-body">
                  <span class="fo-title">WAV <span class="fo-tag">{{ t('无损') }}</span></span>
                  <span class="fo-desc">{{ t('16-bit PCM，音质最好，体积较大') }}</span>
                </span>
              </label>
              <label class="format-opt" :class="{ selected: format === 'mp3' }">
                <input v-model="format" class="sr-only" type="radio" name="export-format" value="mp3" />
                <span class="fo-radio" aria-hidden="true" />
                <span class="fo-body">
                  <span class="fo-title">MP3 <span class="fo-tag">{{ t('体积小') }}</span></span>
                  <span class="fo-desc">{{ t('便于分享，需本机 FFmpeg 可用') }}</span>
                </span>
              </label>
            </div>

            <div class="export-stats">
              <div class="es-row"><span>{{ t('参与导出') }}</span><span class="num">{{ t('{n} / {total} 条音轨', { n: exportCount, total: tracks.length }) }}</span></div>
              <div class="es-row"><span>{{ t('主音量') }}</span><span class="num">{{ formatDb(masterGainDb) }}</span></div>
              <div class="es-row"><span>{{ t('导出时长') }}</span><span class="num">{{ formatDuration(duration) }}</span></div>
              <div class="es-row"><span>{{ t('保存位置') }}</span><span>{{ isProject ? t('项目内 exports 目录') : t('工作区 exports 目录') }}</span></div>
            </div>

            <div v-if="soloActive" class="callout warn">
              <AppIcon name="headphones" :size="14" class="callout-icon" />
              <div class="callout-body">{{ t('当前处于独奏模式：未独奏的音轨会按静音导出（所见即所得）。如需导出全部音轨，请先取消独奏。') }}</div>
            </div>
            <div v-else-if="errorCount > 0 && playableCount > 0" class="callout warn">
              <AppIcon name="alert" :size="14" class="callout-icon" />
              <div class="callout-body">{{ t('{n} 条音轨未能加载预览，仍会按当前参数参与导出；若导出失败请重试或重新分离。', { n: errorCount }) }}</div>
            </div>
            <div v-if="isProject && mutedSourceNames.length" class="export-note">
              <AppIcon name="info" :size="12" /> {{ t('默认静音的轨道（{names}）不会参与导出。', { names: [...mutedSourceNames, ...mutedOlderConverted].join(t('、')) }) }}
            </div>
            <div class="export-tone-note">
              <AppIcon name="sliders" :size="12" />
              <span>{{ t('透亮度（高架滤波 3200 Hz，±12 dB）与干湿度（确定性卷积混响，0–100%）在「特效」中调节；10 段图示 EQ 在每轨「EQ」按钮面板中调节（导出 `eq_bands_db`）；全 0 时与旧输出一致。') }}</span>
            </div>

            <JobProgress v-if="exportJob" :job="exportJob" :title="t('导出混音')" compact />

            <div class="export-block-hint" :class="{ ok: canExport }">
              <AppIcon :name="canExport ? 'info' : 'alert'" :size="12" />
              {{ canExport ? t('点击右下角「导出混音」开始；每次导出都会生成新文件，不会覆盖旧导出') : exportBlockReason }}
            </div>
          </section>

          <!-- export result -->
          <section class="card card-pad export-result-card">
            <div class="eyebrow">{{ t('RESULT · 导出结果') }}</div>
            <div class="page-section-title">
              <AppIcon name="check" :size="15" /> {{ t('导出文件') }}
              <span v-if="exportResult" class="badge badge-ok">{{ t('已导出') }}</span>
            </div>

            <div v-if="exportResult" :id="`export-result-${contextKey}`" class="export-result">
              <div class="er-head">
                <div class="er-icon"><AppIcon name="check" :size="14" :stroke-width="2.4" /></div>
                <div class="er-title-wrap">
                  <div class="er-title">{{ t('导出完成') }}</div>
                  <div class="er-sub">{{ t('时长 {dur} · {fmt}', { dur: formatDuration(exportResult.duration), fmt: exportResult.format.toUpperCase() }) }}</div>
                </div>
              </div>
              <div class="er-file mono" :title="exportResult.path">{{ fileNameOf(exportResult.path) }}</div>
              <div class="path-box">
                <div class="path-text">{{ exportResult.path || exportResult.rel }}</div>
                <button type="button" class="icon-btn btn-sm" :aria-label="t('复制导出路径')" :title="t('复制完整路径')" @click="copyPath">
                  <AppIcon name="copy" :size="12" />
                </button>
              </div>
              <div v-if="exportResult.rel" class="er-rel">{{ isProject ? t('相对项目：') : t('相对工作区：') }}<span class="mono break">{{ exportResult.rel }}</span></div>
              <div class="er-actions">
                <button type="button" class="btn btn-primary btn-sm" :disabled="revealing" @click="onReveal">
                  <span v-if="revealing" class="spinner on-solid" />
                  <AppIcon v-else name="folderOpen" :size="12" /> {{ revealLabel }}
                </button>
                <button type="button" class="btn btn-sm" @click="exportResult = null">{{ t('继续调整') }}</button>
                <button type="button" class="btn btn-sm btn-ghost" @click="tab = 'mix'">
                  <AppIcon name="mixer" :size="12" /> {{ t('返回混音') }}
                </button>
              </div>
            </div>
            <div v-else class="export-empty">
              <div class="export-empty-icon"><AppIcon name="download" :size="24" /></div>
              <div class="empty-title">{{ t('还没有导出文件') }}</div>
              <div class="empty-desc">
                {{ t('在「混音」页调好各轨音量、声像、透亮度与干湿度后，点击右下角「{btn}」生成混音文件；导出完成后会显示在这里，可复制路径、在文件夹中显示。', { btn: exportButtonLabel }) }}
              </div>
              <div class="empty-actions">
                <button type="button" class="btn" @click="tab = 'mix'">
                  <AppIcon name="mixer" :size="14" /> {{ t('返回混音调整') }}
                </button>
              </div>
            </div>

            <ul class="tips-list">
              <li v-if="isProject"><b>{{ t('互斥') }}</b>{{ t('：转换轨与原人声内容重叠，默认静音源人声；对比时可用「S」独奏。') }}</li>
              <li v-else><b>{{ t('文件模式') }}</b>{{ t('：音轨来自你添加的音频文件；移除音轨不会删除工作区原文件。') }}</li>
              <li><b>{{ t('所见即所得') }}</b>{{ t('：独奏时只有独奏轨参与导出；静音轨会被跳过；透亮度/干湿度与试听使用同一配方。') }}</li>
              <li><b>{{ t('防削波') }}</b>{{ t('：响度/主音量范围 -24…+24 dB（0 dB 居中）；大幅提升（> +12 dB）可能削波，导出时后端硬限幅 ±1 并在日志告警；多轨叠加过响时适当降低轨道或 Master 推子。') }}</li>
              <li><b>{{ t('内存') }}</b>{{ t('：切换页面或项目时会停止播放并释放已解码音频。') }}</li>
            </ul>
          </section>
        </div>
      </section>

      <!-- ============================== FIXED BOTTOM ACTION BAR ============================== -->
      <BottomActionBar
        :primary-label="exportButtonLabel"
        :primary-loading="exportBusy"
        :primary-loading-label="t('正在导出…')"
        :primary-disabled="!canExport"
        :primary-title="exportButtonTitle"
        primary-icon="download"
        @primary="onExport"
      >
        <template #summary>
          <div class="tp-bar" data-testid="transport" :data-playing="playing ? 'true' : 'false'">
            <button
              type="button"
              class="tp-btn tp-play"
              data-testid="transport-play"
              :class="{ playing }"
              :disabled="playDisabled"
              :aria-label="playing ? t('暂停') : t('播放')"
              :title="playDisabled ? playDisabledReason : playing ? t('暂停播放') : t('播放混音预览')"
              @click="onPlayPause"
            >
              <AppIcon :name="playing ? 'pause' : 'play'" :size="15" />
            </button>
            <button
              type="button"
              class="tp-btn"
              data-testid="transport-stop"
              :disabled="!playing && position === 0"
              :aria-label="t('停止并回到开头')"
              :title="t('停止并回到开头')"
              @click="onStop"
            >
              <AppIcon name="stop" :size="12" />
            </button>
            <div class="tp-time">
              <span class="tp-now num" data-testid="transport-time">{{ formatTime(seekDisplay, true) }}</span>
              <span class="tp-sep">/</span>
              <span class="tp-total num" data-testid="transport-total">{{ formatTime(duration, true) }}</span>
            </div>
            <div
              ref="tpBar"
              class="tp-seek"
              data-testid="transport-progress"
              role="slider"
              tabindex="0"
              :aria-label="t('播放位置（秒）')"
              aria-valuemin="0"
              :aria-valuemax="Number(duration.toFixed(2))"
              :aria-valuenow="Number(seekDisplay.toFixed(2))"
              :aria-valuetext="seekAriaText"
              :data-progress="duration > 0 ? (seekDisplay / duration).toFixed(3) : '0.000'"
              :data-dragging="scrub && scrub.source === 'transport' ? 'true' : 'false'"
              :data-playing="playing ? 'true' : 'false'"
              @pointerdown="onTpPointerDown"
              @pointermove="onTpPointerMove"
              @pointerup="onTpPointerUp"
              @pointercancel="onTpPointerCancel"
              @lostpointercapture="onTpLostCapture"
              @keydown="onTpKeydown"
            >
              <div class="tp-track">
                <div class="tp-fill" :style="{ width: `${seekPct}%` }" />
                <div class="tp-knob" :style="{ left: `${seekPct}%` }" />
              </div>
            </div>
            <span v-if="playing" class="tp-playing" data-testid="transport-playing"><span class="eq"><i /><i /><i /></span></span>
          </div>
          <span class="ab-dot" aria-hidden="true">·</span>
          <span class="ab-text" :title="t('发声音轨数 / 总音轨数（导出仅包含发声轨）')"><b>{{ t('发声') }}</b> {{ audibleCount }}/{{ tracks.length }}</span>
          <span class="ab-dot" aria-hidden="true">·</span>
          <span class="ab-text" :title="t('主音量（Master 推子）')"><b>{{ t('主音量') }}</b> {{ formatDb(masterGainDb) }}</span>
          <span class="ab-dot" aria-hidden="true">·</span>
          <span class="ab-text" :title="t('导出格式（可在「导出」页签切换 WAV / MP3）')"><b>{{ t('格式') }}</b> {{ format.toUpperCase() }}</span>
          <template v-if="soloActive">
            <span class="ab-dot" aria-hidden="true">·</span>
            <span class="ab-text warn-text" :title="t('独奏模式：仅 {n} 条独奏轨参与导出（所见即所得）', { n: soloCount })"><b>{{ t('独奏') }}</b> {{ t('{n} 轨', { n: soloCount }) }}</span>
          </template>
          <span v-if="exportBlockReason && !exportBusy" class="ab-chip warn" :title="exportBlockReason"><b>{{ t('提示') }}</b> <span class="ab-ell">{{ exportBlockReason }}</span></span>
        </template>
        <template #actions>
          <button type="button" class="btn btn-sm btn-ghost tp-switch" :title="tab === 'mix' ? t('查看导出设置与结果') : t('返回混音通道')" @click="tab = tab === 'mix' ? 'export' : 'mix'">
            <AppIcon :name="tab === 'mix' ? 'download' : 'mixer'" :size="13" /> {{ tab === 'mix' ? t('导出面板') : t('混音面板') }}
          </button>
        </template>
      </BottomActionBar>
    </template>

    <!-- empty (project stems all removed while mounted) -->
    <div v-else class="card card-pad">
      <div class="empty">
        <div class="empty-icon"><AppIcon name="mixer" :size="24" /></div>
        <div class="empty-title">{{ t('还没有可混合的音轨') }}</div>
        <div class="empty-desc">{{ t('请先完成分离，或在混音台工具中添加音频文件。') }}</div>
      </div>
    </div>

    <!-- ============================== 10-BAND GRAPHIC EQ DIALOG (Teleported to body; not rendered by default) ============================== -->
    <Teleport to="body">
      <div v-if="eqTrack" class="eq-overlay" data-testid="mixer-eq-overlay" @click.self="closeEq">
        <section
          id="eq-panel"
          class="eq-panel"
          role="dialog"
          aria-modal="true"
          aria-labelledby="eq-panel-title"
          data-testid="mixer-eq-panel"
          :data-track-id="eqTrack.id"
          :aria-label="t('均衡器 · {label}', { label: eqTrack.label })"
        >
          <header class="eq-head">
            <div class="eq-head-main">
              <div class="eq-title-row">
                <span class="eq-icon"><AppIcon name="sliders" :size="15" /></span>
                <h2 id="eq-panel-title" class="eq-title">{{ t('均衡器 · {label}', { label: eqTrack.label }) }}</h2>
                <span v-if="eqActive(eqTrack)" class="badge badge-accent">{{ t('EQ 已调整') }}</span>
                <span v-else class="badge badge-neutral">{{ t('全 0 dB') }}</span>
              </div>
              <div class="eq-sub">{{ t('10 段图示 EQ · 32 Hz–16 kHz · 每段 ±12 dB（步 0.5）· RBJ peaking Q 1.41 · 实时生效不重启播放；试听与导出同配方（0 dB 段跳过）') }}</div>
            </div>
            <button type="button" class="icon-btn eq-x" :aria-label="t('关闭均衡器')" :title="t('关闭（Esc）')" @click="closeEq">
              <AppIcon name="x" :size="15" />
            </button>
          </header>

          <div class="eq-body">
            <div class="eq-ruler" aria-hidden="true">
              <span class="eq-tick" style="top: 2px">+12</span>
              <span class="eq-tick" style="top: 25%">+6</span>
              <span class="eq-tick eq-zero" style="top: 50%">0</span>
              <span class="eq-tick" style="top: 75%">-6</span>
              <span class="eq-tick" style="bottom: 2px">-12</span>
            </div>
            <div class="eq-bands" role="group" :aria-label="t('{label} 10 段均衡器', { label: eqTrack.label })">
              <div v-for="(freq, i) in EQ_FREQS" :key="freq" class="eq-band-col">
                <span class="eq-band-val num" :class="{ on: Math.abs(eqBandsOf(eqTrack)[i]) > 0.0005 }" :data-testid="`mixer-eq-band-${i}-value`" :data-track-id="eqTrack.id">{{ eqBandLabel(eqBandsOf(eqTrack)[i]) }}</span>
                <div class="eq-band-slider">
                  <input
                    class="eq-band-range"
                    type="range"
                    min="-12"
                    max="12"
                    step="0.5"
                    :value="eqBandsOf(eqTrack)[i]"
                    :style="{ '--fill': eqBandFill(eqBandsOf(eqTrack)[i]) }"
                    :aria-label="t('{freq} 频段（dB）', { freq: EQ_FREQ_ARIA[i] })"
                    :data-testid="`mixer-eq-band-${i}`"
                    :data-track-id="eqTrack.id"
                    :data-band-index="i"
                    :data-freq="freq"
                    :data-value="eqBandsOf(eqTrack)[i]"
                    @input="onEqBandInput(eqTrack, i, $event)"
                  />
                  <span class="eq-zero-line" aria-hidden="true" />
                </div>
                <span class="eq-band-freq num">{{ EQ_FREQ_LABELS[i] }}</span>
              </div>
            </div>
          </div>

          <footer class="eq-foot">
            <div class="eq-foot-note">
              <AppIcon name="info" :size="12" />
              <span>{{ t('先素材/模型，再预设；「清晰去闷」= 125 Hz −1.0 / 250 Hz −2.0 / 500 Hz −1.5 / 1 kHz −0.5 / 2 kHz +1.0 / 4 kHz +3.0 / 8 kHz +2.5 / 16 kHz +2.0 dB，并设 透亮度 +1.5 dB、干湿度 12%（声像/响度不变）；过度提亮可能刺耳（见 docs/DE_FAKE.md）。') }}</span>
            </div>
            <div class="eq-actions">
              <button type="button" class="btn btn-sm eq-preset-btn" data-testid="mixer-eq-preset" :data-track-id="eqTrack.id" :title="t('一键「清晰去闷」：10 段 EQ + 透亮度 +1.5 dB + 干湿度 12%（可继续手调；声像/响度不变）')" @click="applyEqPreset(eqTrack)">
                <AppIcon name="sparkles" :size="12" /> {{ t('清晰去闷') }}
              </button>
              <button type="button" class="btn btn-sm" data-testid="mixer-eq-reset" :data-track-id="eqTrack.id" :disabled="!eqActive(eqTrack)" :title="t('仅将 10 段 EQ 归零（不影响响度/声像/透亮度/干湿度）')" @click="resetEq(eqTrack)">
                {{ t('重置 EQ') }}
              </button>
              <button type="button" class="btn btn-sm btn-primary" data-testid="mixer-eq-close" :title="t('完成并关闭（Esc）')" @click="closeEq">
                <AppIcon name="check" :size="12" /> {{ t('完成') }}
              </button>
            </div>
          </footer>
        </section>
      </div>
    </Teleport>
  </div>
</template>

<style scoped>
.mix-wb {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

.loading-strip {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 9px 12px;
  flex-wrap: wrap;
  border-color: rgba(77, 163, 255, 0.32);
}

.ls-text {
  font-size: 12.5px;
  font-weight: 500;
  color: var(--text);
}

.ls-hint {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11.5px;
  color: var(--warn);
}

.ls-progress {
  width: 170px;
  flex: none;
}

/* ------------------------------------------------------------ horizontal track rows (v0.2.2b) */

.channels {
  display: flex;
  flex-direction: column;
  gap: 8px;
  width: 100%;
  min-width: 0;
}

.track-row {
  background: #232326;
  border: 1px solid #3a3a3d;
  border-radius: 9px;
  padding: 8px 10px;
  display: flex;
  flex-direction: column;
  min-width: 0;
  transition: background 0.14s ease, border-color 0.14s ease;
}

.track-row:hover {
  background: #26262a;
}

.track-row.is-conv {
  background: #242629;
}

.track-row.is-solo {
  background: #262a2f;
  border-color: rgba(77, 163, 255, 0.45);
}

.track-row.is-fx-open {
  background: #25282c;
  border-color: rgba(77, 163, 255, 0.5);
}

.track-row.is-muted .ch-name {
  color: var(--text-2);
}

.track-row.is-muted .ch-wave {
  opacity: 0.62;
}

.track-row.is-error {
  background: #2a2425;
  border-color: rgba(255, 69, 58, 0.4);
}

.tr-main {
  display: grid;
  /* v0.2.5: narrower left control column → longer waveform on the right.
     1280: row inner ≈998 → left 192, waveform ≈786; 1440: inner ≈1158 → left ≈197, waveform ≈941. */
  grid-template-columns: clamp(192px, 17%, 212px) minmax(0, 1fr);
  gap: 10px;
  align-items: center;
  min-width: 0;
}

.tr-left {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
  /* v0.2.5: 4px inset keeps the 特效/EQ/重置 buttons ≥4px from both column edges inside the 192px column. */
  padding: 0 4px;
}

.tr-head {
  display: flex;
  align-items: center;
  gap: 3px;
  height: 24px;
  min-width: 0;
}

.ch-color {
  width: 8px;
  height: 8px;
  border-radius: 2px;
  flex: none;
}

.ch-color.master-dot {
  background: var(--text-2);
}

.ch-name {
  flex: 1 1 auto;
  min-width: 0;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--text);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  line-height: 1.35;
}

.track-row.is-conv .ch-name {
  color: #ffffff;
}

.track-row.is-conv .ch-color {
  box-shadow: 0 0 0 1px rgba(76, 217, 100, 0.35);
}

.ms-btn {
  height: 22px;
  min-width: 22px;
  width: 22px;
  padding: 0;
  border-radius: 4px;
  border: 1px solid #4a4a4e;
  background: #303034;
  color: var(--text-2);
  font-family: inherit;
  font-size: 11px;
  font-weight: 700;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: none;
  transition: background 0.13s ease, color 0.13s ease, border-color 0.13s ease;
}

.ms-btn:hover:not(:disabled) {
  background: #3a3a3e;
  color: var(--text);
}

.ms-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.ms-btn.ms-m.active {
  background: var(--warn);
  border-color: var(--warn);
  color: #1c1c1e;
}

.ms-btn.ms-s.active {
  background: var(--accent);
  border-color: var(--accent);
  color: #0b0f14;
}

.ms-btn.ms-play.active {
  background: #e5e5e7;
  border-color: #e5e5e7;
  color: #1c1c1e;
}

.ch-del {
  width: 20px;
  height: 22px;
  display: grid;
  place-items: center;
  border: none;
  border-radius: 4px;
  background: transparent;
  color: var(--faint);
  cursor: pointer;
  flex: none;
}

.ch-del:hover:not(:disabled) {
  background: var(--danger-soft);
  color: #ff7a72;
}

.ch-del:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}

.tr-meta {
  display: flex;
  align-items: center;
  gap: 4px;
  height: 16px;
  min-width: 0;
  overflow: hidden;
}

.ch-sub {
  flex: 1 1 auto;
  min-width: 0;
  font-size: 10.5px;
  color: var(--muted);
  line-height: 1.35;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.ch-tags {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  flex: none;
}

.ch-tags .kind-badge,
.ch-tags .badge {
  height: 17px;
  font-size: 10px;
  padding: 0 4px;
  gap: 3px;
}

/* v0.2.4: row 3 = 响度 + full-width slider + dB value (no buttons). */
.tr-vol-row {
  display: flex;
  align-items: center;
  gap: 5px;
  height: 26px;
  min-width: 0;
  flex-wrap: nowrap;
  overflow: hidden;
}

.tr-vol-row .ch-mini-label {
  font-size: 10.5px;
  color: var(--muted);
  flex: none;
  width: auto;
  min-width: 24px;
  white-space: nowrap;
}

.tr-vol-row .ch-mini-label.master-vol-label {
  width: auto;
  min-width: 32px;
}

/* v0.2.6 EN: longer words ("Volume" / "Master volume") — slightly smaller label + flexible slider keep the
   192/197px column overflow-free (zh layout unchanged: 响度 24px / 主音量 32px minimum). */
:global(html[lang='en']) .tr-vol-row .ch-mini-label {
  font-size: 9.5px;
  letter-spacing: -0.01em;
  min-width: 0;
}

/* v0.2.5: volume row = 响度 + bipolar slider (with 0 dB center tick / ±24 ends) + dB value. */
.tr-vol-row .vol-slider {
  position: relative;
  flex: 1 1 44px;
  min-width: 44px;
  height: 26px;
  display: flex;
  align-items: center;
}

.tr-vol-row .vol-slider .tr-vol-range {
  position: relative;
  z-index: 2;
  flex: 1 1 auto;
  width: 100%;
  min-width: 0;
  height: 18px;
}

/* 0 dB center tick: sits behind the thumb (covered when centered, visible after moving). */
.vol-zero-tick {
  position: absolute;
  left: 50%;
  top: 50%;
  width: 1px;
  height: 11px;
  transform: translate(-50%, -50%);
  background: rgba(255, 255, 255, 0.36);
  border-radius: 1px;
  pointer-events: none;
  z-index: 1;
}

.vol-end {
  position: absolute;
  top: 0;
  font-family: var(--mono);
  font-size: 7.5px;
  line-height: 8px;
  color: var(--faint);
  pointer-events: none;
  z-index: 1;
  user-select: none;
}

.vol-end-lo {
  left: 0;
}

.vol-end-hi {
  right: 0;
}

/* Bipolar fill: grey track, accent segment from 0 dB center (50%) to the thumb. */
.vol-range::-webkit-slider-runnable-track {
  height: 4px;
  border-radius: 2px;
  background: linear-gradient(
    to right,
    #3a3a3d 0%,
    #3a3a3d var(--fill-lo, 50%),
    var(--accent) var(--fill-lo, 50%),
    var(--accent) var(--fill-hi, 50%),
    #3a3a3d var(--fill-hi, 50%),
    #3a3a3d 100%
  );
}

.vol-range::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  width: 12px;
  height: 12px;
  margin-top: -4px;
  border-radius: 50%;
  background: #f5f5f6;
  border: 1px solid #1c1c1e;
  box-shadow: 0 0 0 2px rgba(77, 163, 255, 0.22);
}

.vol-range:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
  border-radius: 4px;
}

/* v0.2.6 EN: master summary compact lines must fit the narrow left column (184/189px inner). */
:global(html[lang='en']) .master-summary {
  font-size: 10px;
  letter-spacing: -0.01em;
}

:global(html[lang='en']) .master-summary > span {
  text-overflow: ellipsis;
}

.tr-vol-row .ch-val {
  font-family: var(--mono);
  font-size: 10.5px;
  font-weight: 500;
  color: var(--text-2);
  flex: none;
  min-width: 44px;
  text-align: right;
  white-space: nowrap;
}

/* v0.2.4: row 4 = 特效 / EQ / 重置 (reset pushed to the right edge); 26px high, 11px font, 7px gaps. */
.tr-ops-row {
  display: flex;
  align-items: center;
  gap: 7px;
  height: 26px;
  min-width: 0;
  flex-wrap: nowrap;
  overflow: hidden;
}

.fx-btn {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  height: 26px;
  padding: 0 8px;
  border-radius: 6px;
  border: 1px solid #4a4a4e;
  background: #303034;
  color: var(--text-2);
  font-family: inherit;
  font-size: 11px;
  font-weight: 500;
  cursor: pointer;
  flex: none;
  white-space: nowrap;
  transition: background 0.13s ease, border-color 0.13s ease, color 0.13s ease;
}

.fx-btn:hover {
  background: #3a3a3e;
  color: var(--text);
}

.fx-btn:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 1px;
}

.fx-btn.open {
  background: rgba(77, 163, 255, 0.14);
  border-color: rgba(77, 163, 255, 0.6);
  color: #cfe6ff;
}

.fx-btn.has-fx:not(.open) {
  border-color: rgba(77, 163, 255, 0.5);
  color: #cfe6ff;
}

.fx-btn-label {
  line-height: 1;
}

.fx-dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--accent);
  flex: none;
  margin-right: -1px;
}

.fx-btn svg {
  flex: none;
}

.fx-caret {
  transition: transform 0.14s ease;
  color: var(--muted);
}

.fx-caret.open {
  transform: rotate(180deg);
  color: #cfe6ff;
}

.ch-reset {
  height: 26px;
  padding: 0 8px;
  margin-left: auto;
  border-radius: 6px;
  border: 1px solid #3a3a3d;
  background: transparent;
  color: var(--text-2);
  font-family: inherit;
  font-size: 11px;
  cursor: pointer;
  flex: none;
  transition: background 0.13s ease, color 0.13s ease;
}

.ch-reset:hover:not(:disabled) {
  background: #303034;
  color: var(--text);
}

.ch-reset:disabled {
  opacity: 0.38;
  cursor: not-allowed;
}

.tr-right {
  min-width: 0;
  display: flex;
  align-items: center;
}

.ch-wave {
  width: 100%;
  height: 56px;
  border-radius: 6px;
  border: 1px solid #303034;
  background: #1f1f21;
  padding: 2px 4px;
  overflow: hidden;
  display: flex;
  align-items: center;
  transition: opacity 0.14s ease;
}

.ch-err {
  display: flex;
  align-items: center;
  gap: 5px;
  width: 100%;
  color: #ff7a72;
  font-size: 11px;
  padding: 0 4px;
}

.ch-err-text {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.ch-retry {
  border: 1px solid rgba(255, 69, 58, 0.4);
  background: transparent;
  color: #ff9b95;
  border-radius: 4px;
  font-size: 11px;
  padding: 1px 5px;
  cursor: pointer;
  flex: none;
}

/* FX dropdown panel (rendered only for the open track) */
.fx-panel {
  margin-top: 7px;
  padding: 7px 9px 8px;
  border-top: 1px solid #3a3a3d;
  background: #1f1f21;
  border-radius: 0 0 7px 7px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  animation: fx-in 0.14s ease both;
}

@keyframes fx-in {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}

.fx-panel-head {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.fx-panel-head .eyebrow {
  margin: 0;
  flex: none;
}

.fx-panel-note {
  flex: 1 1 auto;
  min-width: 0;
  font-size: 11px;
  color: var(--muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.fx-close {
  width: 22px;
  height: 22px;
  flex: none;
}

.fx-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
}

.fx-item {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
}

.fx-item-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 6px;
}

.fx-name {
  font-size: 11.5px;
  color: var(--text-2);
  font-weight: 500;
}

.fx-val {
  font-family: var(--mono);
  font-size: 11.5px;
  font-weight: 600;
  color: var(--text);
  white-space: nowrap;
}

.fx-range {
  width: 100%;
  height: 18px;
  margin: 0;
}

.fx-hint {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 10.5px;
  color: var(--faint);
  line-height: 1.2;
}

/* v0.2.3b: compact EQ button + Teleported 10-band graphic EQ dialog */
.fx-eq-hint {
  display: flex;
  align-items: center;
  gap: 5px;
  margin-top: 2px;
  padding-top: 7px;
  border-top: 1px dashed var(--border);
  font-size: 10.5px;
  color: var(--muted);
  line-height: 1.45;
}

.fx-eq-hint svg {
  flex: none;
}

.eq-btn {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  height: 26px;
  padding: 0 8px;
  border-radius: 6px;
  border: 1px solid #4a4a4e;
  background: #303034;
  color: var(--text-2);
  font-family: inherit;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.01em;
  cursor: pointer;
  flex: none;
  white-space: nowrap;
  transition: background 0.13s ease, border-color 0.13s ease, color 0.13s ease;
}

.eq-btn:hover {
  background: #3a3a3e;
  color: var(--text);
}

.eq-btn:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 1px;
}

.eq-btn.open {
  background: rgba(77, 163, 255, 0.14);
  border-color: rgba(77, 163, 255, 0.6);
  color: #cfe6ff;
}

.eq-btn.has-eq:not(.open) {
  border-color: rgba(77, 163, 255, 0.5);
  color: #cfe6ff;
}

.eq-dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--accent);
  flex: none;
  margin-right: 1px;
}

.eq-btn-label {
  line-height: 1;
}

/* ---- floating 10-band EQ dialog (Teleported to body) ---- */
.eq-overlay {
  position: fixed;
  inset: 0;
  z-index: 320;
  background: rgba(0, 0, 0, 0.58);
  display: grid;
  place-items: center;
  padding: 20px;
  overflow: auto;
  animation: eq-fade 0.13s ease both;
}

@keyframes eq-fade {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}

.eq-panel {
  width: min(880px, calc(100vw - 40px));
  max-height: calc(100vh - 40px);
  overflow: auto;
  background: #27272a;
  border: 1px solid #48484e;
  border-radius: 12px;
  box-shadow: 0 22px 64px rgba(0, 0, 0, 0.55);
  padding: 13px 16px 12px;
  display: flex;
  flex-direction: column;
  gap: 9px;
  color: var(--text);
}

.eq-head {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  min-width: 0;
}

.eq-head-main {
  flex: 1 1 auto;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.eq-title-row {
  display: flex;
  align-items: center;
  gap: 7px;
  min-width: 0;
  flex-wrap: wrap;
}

.eq-icon {
  width: 28px;
  height: 28px;
  border-radius: 7px;
  display: grid;
  place-items: center;
  background: var(--accent-soft);
  border: 1px solid rgba(77, 163, 255, 0.35);
  color: #9ecbff;
  flex: none;
}

.eq-title {
  margin: 0;
  font-size: 15px;
  font-weight: 650;
  color: #fff;
  line-height: 1.35;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 520px;
}

.eq-sub {
  font-size: 11px;
  color: var(--muted);
  line-height: 1.5;
}

.eq-x {
  width: 28px;
  height: 28px;
  flex: none;
}

.eq-body {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 4px 2px 2px;
  min-width: 0;
}

.eq-ruler {
  position: relative;
  width: 28px;
  height: 170px;
  margin-top: 22px;
  flex: none;
}

.eq-tick {
  position: absolute;
  right: 2px;
  transform: translateY(-50%);
  font-family: var(--mono);
  font-size: 10px;
  color: var(--faint);
  line-height: 1;
}

.eq-tick.eq-zero {
  color: var(--text-2);
  font-weight: 600;
}

.eq-bands {
  flex: 1 1 auto;
  min-width: 0;
  display: grid;
  grid-template-columns: repeat(10, minmax(0, 1fr));
  gap: 6px;
}

.eq-band-col {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  min-width: 0;
}

.eq-band-val {
  font-family: var(--mono);
  font-size: 10.5px;
  font-weight: 500;
  color: var(--muted);
  height: 18px;
  line-height: 18px;
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}

.eq-band-val.on {
  color: #bfe0ff;
  font-weight: 600;
}

.eq-band-slider {
  position: relative;
  width: 100%;
  height: 170px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.eq-zero-line {
  position: absolute;
  left: 2px;
  right: 2px;
  top: 50%;
  height: 1px;
  background: rgba(255, 255, 255, 0.09);
  pointer-events: none;
}

.eq-band-range {
  position: relative;
  z-index: 1;
  -webkit-appearance: none;
  appearance: none;
  writing-mode: vertical-lr;
  direction: rtl;
  width: 28px;
  height: 170px;
  margin: 0;
  background: transparent;
  cursor: ns-resize;
  --fill: 50%;
}

.eq-band-range::-webkit-slider-runnable-track {
  width: 4px;
  height: 100%;
  border-radius: 2px;
  background: linear-gradient(to top, var(--accent) 0%, var(--accent) var(--fill, 50%), #3f3f45 var(--fill, 50%), #3f3f45 100%);
}

.eq-band-range::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  width: 22px;
  height: 11px;
  border-radius: 3px;
  border: 1px solid #141416;
  background: #e9e9eb;
  margin-left: -9px;
  margin-top: 0;
}

.eq-band-range:hover::-webkit-slider-thumb {
  background: #ffffff;
  box-shadow: 0 0 0 3px rgba(77, 163, 255, 0.28);
}

.eq-band-range:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
  border-radius: 5px;
}

.eq-band-freq {
  font-family: var(--mono);
  font-size: 10.5px;
  color: var(--text-2);
  height: 16px;
  line-height: 16px;
  white-space: nowrap;
}

.eq-foot {
  display: flex;
  flex-direction: column;
  gap: 7px;
  border-top: 1px dashed var(--border);
  padding-top: 8px;
}

.eq-foot-note {
  display: flex;
  align-items: flex-start;
  gap: 5px;
  font-size: 10.5px;
  color: var(--muted);
  line-height: 1.55;
}

.eq-foot-note svg {
  flex: none;
  margin-top: 2px;
}

.eq-actions {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 7px;
  flex-wrap: wrap;
}

.eq-preset-btn {
  color: #cfe6ff;
  border-color: rgba(77, 163, 255, 0.45);
  background: rgba(77, 163, 255, 0.1);
  gap: 4px;
}

.eq-preset-btn:hover:not(:disabled) {
  background: rgba(77, 163, 255, 0.18);
  color: #fff;
}

.eq-actions .btn {
  height: 30px;
  padding: 0 11px;
  font-size: 12px;
  border-radius: 6px;
}

/* v0.2.5 soft-clip hint above channels (only when a fader is pushed above +12 dB) */
.clip-warn {
  margin-bottom: 2px;
  font-size: 11.5px;
  line-height: 1.55;
}

.clip-warn b {
  color: #ffd166;
}

/* Master output row *//* Master output row */
.track-row.master-row {
  background: #2c2c30;
  border-color: #4a4a4f;
  padding: 8px 10px;
  border-radius: 9px;
}

.track-row.master-row:hover {
  background: #2f2f34;
}

.track-row.master-row .tr-main {
  align-items: center;
}

.master-row .ch-name {
  flex: 0 1 auto;
  color: var(--text);
}

.master-row .ch-tags {
  margin-left: 2px;
}

/* v0.2.4: Master row matches the track rows (4 lines); row 4 = export summary in the left column. */
.master-ops-row {
  display: flex;
  align-items: center;
  height: 26px;
  min-width: 0;
  overflow: hidden;
}

.master-summary {
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 0;
  width: 100%;
  min-width: 0;
  font-size: 10.5px;
  line-height: 1.25;
  color: var(--text-2);
  font-variant-numeric: tabular-nums;
}

.master-summary > span {
  display: block;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.master-summary b {
  color: var(--text);
  font-weight: 600;
}

.master-summary .ms-dot {
  color: var(--faint);
  margin: 0 5px;
}

.master-right {
  flex-direction: row;
  align-items: center;
  justify-content: flex-start;
  min-width: 0;
}

.master-line.faint {
  display: flex;
  align-items: center;
  color: var(--muted);
  font-size: 11px;
  gap: 5px;
  flex-wrap: nowrap;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  width: 100%;
  min-width: 0;
}

.master-line.faint svg {
  flex: none;
}

/* ------------------------------------------------------------ transport inside the bottom bar */

.tp-bar {
  display: flex;
  align-items: center;
  gap: 7px;
  flex: 1 1 250px;
  min-width: 190px;
  max-width: 520px;
  height: 28px;
}

.tp-buttons {
  display: flex;
  align-items: center;
  gap: 4px;
  flex: none;
}

.tp-btn {
  width: 30px;
  height: 28px;
  display: grid;
  place-items: center;
  border-radius: 6px;
  border: 1px solid #4a4a4e;
  background: #343438;
  color: var(--text-2);
  cursor: pointer;
  flex: none;
  transition: background 0.14s ease, color 0.14s ease, border-color 0.14s ease;
}

.tp-btn:hover:not(:disabled) {
  background: #3f3f44;
  color: var(--text);
}

.tp-btn:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}

.tp-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.tp-btn.tp-play {
  background: var(--accent);
  border-color: var(--accent);
  color: #0b0f14;
}

.tp-btn.tp-play:hover:not(:disabled) {
  background: var(--accent-2);
  border-color: var(--accent-2);
  color: #0b0f14;
}

.tp-btn.tp-play.playing {
  background: #e5e5e7;
  border-color: #e5e5e7;
  color: #1c1c1e;
}

.tp-time {
  display: flex;
  align-items: baseline;
  gap: 3px;
  flex: none;
  padding: 0 1px;
}

.tp-now {
  font-family: var(--mono);
  font-size: 13px;
  font-weight: 600;
  color: var(--text);
  letter-spacing: -0.01em;
  min-width: 46px;
  text-align: right;
}

.tp-sep {
  color: var(--faint);
  font-size: 11px;
}

.tp-total {
  font-family: var(--mono);
  font-size: 11px;
  color: var(--muted);
  min-width: 38px;
}

.tp-seek {
  flex: 1;
  min-width: 110px;
  height: 28px;
  display: flex;
  align-items: center;
  cursor: pointer;
  touch-action: none;
  user-select: none;
  -webkit-user-select: none;
  border-radius: 6px;
}

.tp-seek:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}

.tp-track {
  position: relative;
  width: 100%;
  height: 4px;
  border-radius: 2px;
  background: #3a3a3d;
}

.tp-fill {
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  border-radius: 2px;
  background: var(--accent);
}

.tp-knob {
  position: absolute;
  top: 50%;
  width: 10px;
  height: 10px;
  margin-left: -5px;
  margin-top: -5px;
  border-radius: 50%;
  background: #e5e5e7;
  border: 1px solid #161618;
  box-sizing: border-box;
  pointer-events: none;
}

.tp-seek:hover .tp-knob,
.tp-seek[data-dragging='true'] .tp-knob {
  background: #ffffff;
  box-shadow: 0 0 0 3px rgba(77, 163, 255, 0.28);
}

.tp-seek[data-dragging='true'] .tp-fill {
  background: var(--accent-2);
}

.tp-playing {
  display: inline-flex;
  align-items: center;
  flex: none;
}

.eq {
  display: inline-flex;
  align-items: flex-end;
  gap: 2px;
  height: 11px;
}

.eq i {
  width: 2px;
  background: var(--ok);
  border-radius: 1px;
  animation: eq-bounce 0.8s ease-in-out infinite;
}

.eq i:nth-child(1) {
  height: 5px;
}

.eq i:nth-child(2) {
  height: 10px;
  animation-delay: 0.18s;
}

.eq i:nth-child(3) {
  height: 7px;
  animation-delay: 0.34s;
}

@keyframes eq-bounce {
  0%,
  100% {
    transform: scaleY(0.45);
  }
  50% {
    transform: scaleY(1);
  }
}

.tp-chip {
  flex: none;
}

.tp-count {
  color: var(--muted);
  font-size: 11px;
  white-space: nowrap;
  flex: none;
}

.tp-switch {
  flex: none;
}

/* ------------------------------------------------------------ export panel */

.export-grid {
  align-items: stretch;
}

.export-card,
.export-result-card {
  display: flex;
  flex-direction: column;
  gap: 8px;
  height: 100%;
}

.export-card .eyebrow,
.export-result-card .eyebrow {
  margin-bottom: -3px;
}

.format-row {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.format-opt {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 7px 8px;
  border-radius: 6px;
  border: 1px solid var(--border);
  background: #1f1f21;
  cursor: pointer;
  transition: border-color 0.14s ease, background 0.14s ease;
}

.format-opt:hover {
  border-color: var(--border-strong);
}

.format-opt:focus-within {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}

.format-opt.selected {
  border-color: rgba(77, 163, 255, 0.6);
  background: #24272b;
}

.fo-radio {
  width: 14px;
  height: 14px;
  border-radius: 50%;
  border: 1.5px solid var(--border-strong);
  flex: none;
  margin-top: 2px;
  position: relative;
}

.format-opt.selected .fo-radio {
  border-color: var(--accent);
}

.format-opt.selected .fo-radio::after {
  content: '';
  position: absolute;
  inset: 2px;
  border-radius: 50%;
  background: var(--accent);
}

.fo-body {
  display: flex;
  flex-direction: column;
  gap: 1px;
  min-width: 0;
}

.fo-title {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--text);
}

.fo-tag {
  font-size: 11px;
  font-weight: 400;
  color: var(--muted);
  background: var(--surface-3);
  border: 1px solid var(--border);
  border-radius: 4px;
  padding: 0 5px;
  line-height: 16px;
}

.fo-desc {
  font-size: 11px;
  color: var(--muted);
  line-height: 1.45;
}

.export-stats {
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: 7px 9px;
  border-radius: 6px;
  background: #1f1f21;
  border: 1px solid var(--border);
}

.es-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  font-size: 11.5px;
  color: var(--muted);
}

.es-row .num {
  color: var(--text-2);
  font-weight: 500;
}

.export-note,
.export-tone-note {
  display: flex;
  align-items: flex-start;
  gap: 5px;
  font-size: 11px;
  color: var(--muted);
  line-height: 1.5;
}

.export-note svg,
.export-tone-note svg {
  flex: none;
  margin-top: 2px;
}

.export-block-hint {
  display: flex;
  align-items: flex-start;
  gap: 5px;
  font-size: 11.5px;
  color: #ffc94d;
  line-height: 1.5;
  margin-top: auto;
  padding-top: 4px;
}

.export-block-hint.ok {
  color: var(--muted);
}

.export-result {
  padding: 10px;
  border-radius: 8px;
  border: 1px solid rgba(76, 217, 100, 0.4);
  background: #23282a;
  display: flex;
  flex-direction: column;
  gap: 6px;
  animation: fadeUp 0.14s ease both;
}

.er-head {
  display: flex;
  align-items: center;
  gap: 7px;
}

.er-icon {
  width: 26px;
  height: 26px;
  border-radius: 6px;
  display: grid;
  place-items: center;
  background: var(--ok-soft);
  color: var(--ok);
  flex: none;
}

.er-title {
  font-size: 12.5px;
  font-weight: 600;
  color: var(--text);
  line-height: 1.35;
}

.er-sub {
  font-size: 11px;
  color: var(--muted);
  line-height: 1.4;
}

.er-file {
  font-size: 11px;
  color: #8bea95;
  word-break: break-all;
  line-height: 1.5;
}

.er-rel {
  font-size: 11px;
  color: var(--muted);
  line-height: 1.5;
  word-break: break-all;
}

.er-actions {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  margin-top: 1px;
}

.export-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 7px;
  padding: 20px 14px;
  border-radius: 8px;
  border: 1px dashed var(--border);
  background: #1f1f21;
  flex: 1;
  justify-content: center;
}

.export-empty-icon {
  width: 46px;
  height: 46px;
  border-radius: 10px;
  display: grid;
  place-items: center;
  background: var(--surface-2);
  border: 1px solid var(--border);
  color: var(--muted);
  margin-bottom: 2px;
}

.tips-list {
  list-style: none;
  margin: 4px 0 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 11.5px;
  color: var(--muted);
  line-height: 1.55;
}

.tips-list li {
  position: relative;
  padding-left: 10px;
}

.tips-list li::before {
  content: '';
  position: absolute;
  left: 1px;
  top: 6px;
  width: 3px;
  height: 3px;
  border-radius: 50%;
  background: var(--faint);
}

.tips-list b {
  color: var(--text-2);
  font-weight: 600;
}

/* ------------------------------------------------------------ responsive */

@media (max-width: 1120px) {
  .export-grid {
    grid-template-columns: minmax(0, 1fr);
  }
  .tp-count {
    display: none;
  }
}

@media (max-width: 980px) {
  .tp-switch {
    display: none;
  }
}

@media (max-width: 860px) {
  .channel {
    flex-basis: 140px;
    min-width: 140px;
  }
  .tp-time .tp-total {
    display: none;
  }
  .tp-sep {
    display: none;
  }
  .tp-chip {
    display: none;
  }
}

@media (max-width: 640px) {
  .tp-seek {
    min-width: 70px;
  }
  .export-card,
  .export-result-card {
    padding: 11px;
  }
}


/* ------------------------------------------------------------ horizontal rows responsive */

@media (max-width: 1120px) {
  .tr-main {
    grid-template-columns: clamp(184px, 22%, 204px) minmax(0, 1fr);
    gap: 8px;
  }
}

@media (max-width: 900px) {
  .tr-main {
    grid-template-columns: minmax(0, 1fr);
    gap: 8px;
  }
  .ch-wave {
    height: 48px;
  }
  .fx-grid {
    grid-template-columns: minmax(0, 1fr);
    gap: 10px;
  }
  .fx-panel-note,
  .fx-eq-hint {
    display: none;
  }
  .eq-overlay {
    padding: 10px;
  }
  .eq-panel {
    width: calc(100vw - 20px);
    max-height: calc(100vh - 20px);
    padding: 10px 10px 9px;
  }
  .eq-bands {
    gap: 3px;
  }
  .eq-band-freq,
  .eq-band-val {
    font-size: 9.5px;
  }
  .eq-band-range,
  .eq-band-slider,
  .eq-ruler {
    height: 150px;
  }
  .eq-title {
    max-width: 60vw;
    font-size: 13.5px;
  }
}

</style>
