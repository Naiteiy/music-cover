/**
 * Browser mock bridge for MusicCover Studio v0.2 (dev / mock build / E2E only).
 *
 * Installs a `window.musicCover` object shaped exactly like the Electron preload bridge
 * (`isElectron`, `platform`, `versions`, `api`) plus `window.__MUSICCOVER_MOCK__ = true`.
 * It NEVER runs in the production build (only dev.html / dev-main.ts imports this module, and
 * `__MOCK_MODE__` is false in `vite build`).
 *
 * Scenarios (`/dev.html?scenario=...`):
 *   demo     (default) — 3 real projects + 1 ephemeral tool project, 2 models (some checkpoints without previews)
 *   firstrun           — Electron without Python: runtime_info.python_found=false → run_setup simulates install
 *   deps               — engines missing optional models (denoise / swift) → download_deps fixes them
 *   ?rvcpre=missing    — issue #1 simulation: RVC pretraineds (contentvec/rmvpe/fcpe/f0G40k/f0D40k) missing
 *                        + matching deps (~782 MB) → warning callout one-click download / run_setup warning
 *   ?cover=1|fail      — v0.2.4 album cover simulation: demo project p_demo_wind has `source.cover` and
 *                        `project_cover` returns a PNG data URL (`?cover=fail` → null so the UI hides it)
 *   nomodel            — no RVC models yet
 *   empty              — no projects / models
 * Query: `?platform=win32|linux` overrides platform (for window-chrome tests).
 *
 * All data is in-memory; audio is lightweight deterministic synth WAV so waveforms/playback work.
 */
import type {
  AppSettings,
  AppState,
  AudioPayload,
  Checkpoint,
  ConvertFileResult,
  DepItem,
  Job,
  JobStatus,
  JobSummary,
  Model,
  Project,
  RuntimeInfo,
  SeparationOptions,
  SetupStatus,
  SourceInfo,
  Stem,
  StemKind,
} from './src/lib/types'

export interface MockOptions {
  scenario?: string
}

const WORKSPACE = '/Users/demo/music-cover/workspace'
const ENGINES_DIR = '/Users/demo/music-cover/engines'
const APP_DIR = '/Users/demo/music-cover'
const ALL_TASKS = ['convert', 'convert_file', 'download_deps', 'export_mix', 'import', 'import_model', 'preview_checkpoints', 'separate', 'train']

/* ========================================================================== helpers */

const sleep = (ms: number): Promise<void> => new Promise((r) => setTimeout(r, ms))
const nowIso = (): string => new Date().toISOString()
const clone = <T>(v: T): T => JSON.parse(JSON.stringify(v)) as T
const clamp = (v: number, a: number, b: number): number => Math.min(b, Math.max(a, v))
const randHex = (len = 8): string => {
  let out = ''
  for (let i = 0; i < len; i++) out += Math.floor(Math.random() * 16).toString(16)
  return out
}
const newPid = (): string => `p_${randHex(8)}`
const newSid = (): string => `s_${randHex(8)}`
const newCid = (): string => `c_${randHex(8)}`
const nowTs = (): string => `${Date.now()}`
const ago = (minutes: number): string => new Date(Date.now() - minutes * 60000).toISOString()

function hashStr(s: string): number {
  let h = 2166136261
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i)
    h = Math.imul(h, 16777619)
  }
  return h >>> 0
}

function mulberry32(seed: number): () => number {
  let a = seed >>> 0
  return () => {
    a |= 0
    a = (a + 0x6d2b79f5) | 0
    let t = Math.imul(a ^ (a >>> 15), 1 | a)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

function baseName(path: string): string {
  return String(path || '').split(/[\\/]/).pop() || ''
}
function stripExt(name: string): string {
  return name.replace(/\.[a-z0-9]{1,6}$/i, '')
}
function extOf(name: string): string {
  const m = /\.([a-z0-9]{1,6})$/i.exec(name || '')
  return m ? m[1].toLowerCase() : ''
}
/** Clean display/source name for uploaded mock files: strip `uploads/` timestamp prefix and `picked_*` dir. */
function cleanUploadName(path: string): string {
  let name = baseName(path)
  name = name.replace(/^\d{10,}_[0-9a-f]{2,10}_/i, '').replace(/^\d{10,}_/, '')
  return name
}
function safeFilePart(name: string): string {
  return String(name || 'file').replace(/[\\/:*?"<>|\s]+/g, '_').slice(0, 80) || 'file'
}
const AUDIO_EXT = new Set(['wav', 'mp3', 'flac', 'm4a', 'aac', 'ogg', 'opus', 'wma', 'aiff', 'aif', 'ape', 'ncm', 'mp4', 'mkv', 'mov', 'webm'])
const MODEL_ILLEGAL = /[\\/:*?"<>|]/

/* ========================================================================== audio synthesis */

const SR = 16000

function synthSamples(kind: string, duration: number, seed: number): Float32Array {
  const n = Math.max(1, Math.floor(duration * SR))
  const out = new Float32Array(n)
  const rng = mulberry32(seed || 1)
  const TAU = Math.PI * 2

  if (kind === 'instrumental') {
    const roots = [220, 174.61, 261.63, 196]
    const intervals = [1, 1.25, 1.5, 2]
    const beat = 0.5
    for (let b = 0; b * beat < duration; b++) {
      const root = roots[b % roots.length]
      for (let k = 0; k < intervals.length; k++) {
        const f = root * intervals[k]
        const start = Math.floor((b * beat + k * 0.065) * SR)
        const len = Math.floor(0.44 * SR)
        for (let i = 0; i < len; i++) {
          const idx = start + i
          if (idx >= n) break
          const t = i / SR
          const env = Math.min(1, t / 0.02) * Math.exp(-t * 4.4)
          out[idx] += Math.sin(TAU * f * t) * env * 0.17
        }
      }
      const start = Math.floor(b * beat * SR)
      const len = Math.min(n - start, Math.floor(beat * SR))
      for (let i = 0; i < len; i++) {
        const t = i / SR
        const env = Math.min(1, t / 0.03) * Math.exp(-t * 2.4)
        out[start + i] += Math.sin(TAU * (root / 2) * t) * env * 0.2
      }
    }
  } else {
    const isSpeaker = kind === 'speaker'
    const base = isSpeaker ? (seed % 2 === 0 ? 174.61 : 220) : kind === 'converted' ? 329.63 : 261.63
    const scale = [0, 2, 4, 7, 9, 12, 9, 7, 4, 2, 0, 5]
    let tGlobal = 0.05
    let noteIdx = 0
    while (tGlobal < duration) {
      const len = 0.3 + rng() * 0.26
      const semis = scale[(noteIdx * 3 + (seed % 5)) % scale.length]
      const f = base * Math.pow(2, semis / 12)
      const start = Math.floor(tGlobal * SR)
      const count = Math.min(n - start, Math.floor(len * SR))
      for (let i = 0; i < count; i++) {
        const t = i / SR
        const env = Math.min(1, t / 0.035) * Math.max(0, Math.min(1, (len - t) / 0.09))
        const vib = 1 + 0.009 * Math.sin(TAU * 5.2 * t + seed)
        const phase = TAU * f * vib * t
        let s = 0.6 * Math.sin(phase) + 0.26 * Math.sin(2 * phase) + 0.1 * Math.sin(3 * phase)
        if (kind === 'converted') s += 0.16 * Math.sin(4 * phase) + 0.08 * Math.sin(5 * phase)
        if (kind === 'chorus') {
          const p2 = TAU * f * 1.26 * vib * t
          s = s * 0.62 + 0.72 * (0.55 * Math.sin(p2) + 0.22 * Math.sin(2 * p2))
        }
        out[start + i] += s * env * (kind === 'chorus' ? 0.24 : 0.3)
      }
      tGlobal += len
      noteIdx++
    }
  }

  let peak = 0
  for (let i = 0; i < n; i++) {
    const a = Math.abs(out[i])
    if (a > peak) peak = a
  }
  const norm = peak > 0 ? 0.82 / peak : 1
  const fade = Math.floor(0.03 * SR)
  for (let i = 0; i < n; i++) {
    let g = 1
    if (i < fade) g = i / fade
    else if (i > n - fade) g = (n - i) / fade
    out[i] = Math.tanh(out[i] * norm * g * 1.04)
  }
  return out
}

function computePeaks(samples: Float32Array, bins = 256): number[] {
  const out: number[] = []
  const size = Math.max(1, Math.floor(samples.length / bins))
  let max = 0
  for (let b = 0; b < bins; b++) {
    let m = 0
    const start = b * size
    const end = Math.min(samples.length, start + size)
    for (let i = start; i < end; i++) {
      const a = Math.abs(samples[i])
      if (a > m) m = a
    }
    out.push(m)
    if (m > max) max = m
  }
  return out.map((v) => clamp(max > 0 ? v / max : 0.04, 0.04, 1))
}

function encodeWav(samples: Float32Array, sampleRate: number): Uint8Array {
  const dataLen = samples.length * 2
  const buf = new ArrayBuffer(44 + dataLen)
  const view = new DataView(buf)
  const writeStr = (off: number, s: string): void => {
    for (let i = 0; i < s.length; i++) view.setUint8(off + i, s.charCodeAt(i))
  }
  writeStr(0, 'RIFF')
  view.setUint32(4, 36 + dataLen, true)
  writeStr(8, 'WAVE')
  writeStr(12, 'fmt ')
  view.setUint32(16, 16, true)
  view.setUint16(20, 1, true)
  view.setUint16(22, 1, true)
  view.setUint32(24, sampleRate, true)
  view.setUint32(28, sampleRate * 2, true)
  view.setUint16(32, 2, true)
  view.setUint16(34, 16, true)
  writeStr(36, 'data')
  view.setUint32(40, dataLen, true)
  let off = 44
  for (let i = 0; i < samples.length; i++) {
    const s = clamp(samples[i], -1, 1)
    view.setInt16(off, s < 0 ? s * 0x8000 : s * 0x7fff, true)
    off += 2
  }
  return new Uint8Array(buf)
}

function bytesToBase64(bytes: Uint8Array): string {
  let binary = ''
  const chunk = 0x8000
  for (let i = 0; i < bytes.length; i += chunk) {
    const sub = bytes.subarray(i, i + chunk)
    binary += String.fromCharCode.apply(null, sub as unknown as number[])
  }
  return btoa(binary)
}

function audioDur(d: unknown): number {
  return clamp(Math.round(Number(d) || 12), 10, 14)
}

const audioCache = new Map<string, AudioPayload>()

function makeAudio(kind: string, duration: number, seed: number): AudioPayload {
  const dur = clamp(Number(duration) || 12, 8, 14)
  const key = `${kind}:${dur}:${seed}`
  const hit = audioCache.get(key)
  if (hit) return hit
  const samples = synthSamples(kind, dur, seed)
  const wav = encodeWav(samples, SR)
  const payload: AudioPayload = { b64: bytesToBase64(wav), peaks: computePeaks(samples), duration: dur, format: 'wav' }
  audioCache.set(key, payload)
  return payload
}

/* ========================================================================== seed data */

interface AudioEntry {
  kind: string
  duration: number
  seed: number
}

function stem(
  id: string,
  kind: StemKind,
  label: string,
  duration: number,
  extra: Partial<Stem> = {},
): Stem {
  return {
    id,
    kind,
    label,
    rel: `stems/${id}.wav`,
    duration,
    sample_rate: 44100,
    channels: 2,
    source_stem_id: null,
    model_id: null,
    checkpoint_id: null,
    model_label: null,
    created_at: ago(30),
    ...extra,
  }
}

function sourceInfo(filename: string, duration: number, format: string, sizeMB: number): SourceInfo {
  return {
    filename,
    rel: `source/${filename}`,
    duration,
    sample_rate: 44100,
    channels: 2,
    format,
    size: Math.round(sizeMB * 1024 * 1024),
  }
}

function cp(id: string, epoch: number, step: number, preview: boolean, filename?: string): Checkpoint {
  return {
    id,
    label: `第 ${epoch} 轮 · step ${step}`,
    epoch,
    step,
    filename: filename || `model_${epoch}e_${step}s.pth`,
    rel: `checkpoints/${filename || `model_${epoch}e_${step}s.pth`}`,
    preview_rel: preview ? `previews/${id}.wav` : null,
    preview_duration: preview ? 12 : null,
  }
}

function demoProjects(): Project[] {
  const XING = { id: 'xingye', name: '星野 · 温柔女声' }
  const WAN = { id: 'wanfeng', name: '晚风男声' }
  const windDur = 186
  const sunnyDur = 164
  const nightDur = 204
  const tempDur = 138

  const windStems: Stem[] = [
    stem('s_wind_inst', 'instrumental', '伴奏', windDur, { created_at: ago(42) }),
    stem('s_wind_vocal', 'vocals', '人声', windDur, { created_at: ago(42) }),
    // v0.2.1: converted stems are named after the tone/model (source + checkpoint live in subtitles).
    stem('s_wind_conv1', 'converted', '星野 · 温柔女声', windDur, {
      source_stem_id: 's_wind_vocal',
      model_id: XING.id,
      checkpoint_id: 'c_xing_60',
      model_label: '星野 · 温柔女声',
      created_at: ago(28),
    }),
    stem('s_wind_conv2', 'converted', '晚风男声', windDur, {
      source_stem_id: 's_wind_vocal',
      model_id: WAN.id,
      checkpoint_id: 'c_wan_40',
      model_label: '晚风男声',
      created_at: ago(19),
    }),
  ]

  const sunnyStems: Stem[] = [
    stem('s_sunny_inst', 'instrumental', '伴奏', sunnyDur, { created_at: ago(150) }),
    stem('s_sunny_a', 'speaker', '人声 A', sunnyDur, { created_at: ago(150) }),
    stem('s_sunny_b', 'speaker', '人声 B', sunnyDur, { created_at: ago(150) }),
    stem('s_sunny_chorus', 'chorus', '合唱/重叠', sunnyDur, { created_at: ago(150) }),
  ]

  return [
    {
      id: 'p_demo_wind',
      name: '晚风 Live Cover',
      state: 'separated',
      created_at: ago(55),
      updated_at: ago(19),
      source: sourceInfo('晚风 (Live).flac', windDur, 'flac', 31.4),
      options: { vocal_model: 'hq3', dereverb: true, denoise: true, multi_singer: false },
      stems: windStems,
    },
    {
      id: 'p_demo_sunny',
      name: '晴天 对唱版',
      state: 'separated',
      created_at: ago(160),
      updated_at: ago(150),
      source: sourceInfo('晴天（对唱版）.mp3', sunnyDur, 'mp3', 7.8),
      options: { vocal_model: 'hq3', dereverb: true, denoise: true, multi_singer: true },
      stems: sunnyStems,
    },
    {
      id: 'p_demo_night',
      name: '夜曲 (待分离)',
      state: 'imported',
      created_at: ago(7),
      updated_at: ago(7),
      source: sourceInfo('夜曲.ncm', nightDur, 'ncm', 8.6),
      options: { vocal_model: 'hq3', dereverb: true, denoise: true, multi_singer: false },
      stems: [],
    },
    {
      id: 'p_demo_temp',
      name: '临时 · 测试临时歌曲',
      state: 'separated',
      ephemeral: true,
      created_at: ago(11),
      updated_at: ago(11),
      source: sourceInfo('测试临时歌曲.ncm', tempDur, 'ncm', 9.2),
      options: { vocal_model: 'hq3', dereverb: true, denoise: true, multi_singer: false },
      stems: [
        stem('s_temp_inst', 'instrumental', '伴奏', tempDur, { created_at: ago(11) }),
        stem('s_temp_voc', 'vocals', '人声', tempDur, { created_at: ago(11) }),
      ],
    },
  ]
}

function demoModels(): Model[] {
  return [
    {
      id: 'xingye',
      name: '星野 · 温柔女声',
      source: 'trained',
      created_at: ago(900),
      index_rel: 'added_IVF512_Flat_xingye.index',
      active_checkpoint_id: 'c_xing_60',
      params: { sample_rate: 40000, f0_method: 'rmvpe', epochs: 80, batch_size: 4 },
      checkpoints: [
        cp('c_xing_40', 40, 800, true, 'xingye_40e_800s.pth'),
        cp('c_xing_60', 60, 1200, true, 'xingye_60e_1200s.pth'),
        cp('c_xing_80', 80, 1600, false, 'xingye_80e_1600s.pth'),
      ],
    },
    {
      id: 'wanfeng',
      name: '晚风男声',
      source: 'trained',
      created_at: ago(2100),
      index_rel: null,
      active_checkpoint_id: 'c_wan_40',
      params: { sample_rate: 40000, f0_method: 'rmvpe', epochs: 40, batch_size: 4 },
      checkpoints: [cp('c_wan_40', 40, 800, true, 'wanfeng_40e_800s.pth'), cp('c_wan_60', 60, 1200, false, 'wanfeng_60e_1200s.pth')],
    },
  ]
}

function fullEngines(): AppState['engines'] {
  return {
    uvr: {
      ok: true,
      python: '/Users/demo/envs/uvr/bin/python',
      models: { hq3: true, kim: true, karaoke: true, dereverb: true, denoise: true },
      aux: true,
    },
    rvc: {
      ok: true,
      dir: '/Users/demo/rvc/Applio',
      python: '/Users/demo/rvc/Applio/.venv/bin/python',
      pretraineds: { contentvec: true, rmvpe: true, fcpe: true, swift: true, f0G40k: true, f0D40k: true },
    },
    diarization: { ok: true, num_speakers: 2 },
  }
}

/** deps scenario: only optional/missing model resources (denoise / swift) are absent; engines themselves OK. */
function depsEngines(): AppState['engines'] {
  return {
    uvr: {
      ok: true,
      python: '/Users/demo/envs/uvr/bin/python',
      models: { hq3: true, kim: true, karaoke: true, dereverb: true, denoise: false },
      aux: true,
    },
    rvc: {
      ok: true,
      dir: '/Users/demo/rvc/Applio',
      python: '/Users/demo/rvc/Applio/.venv/bin/python',
      pretraineds: { contentvec: true, rmvpe: true, fcpe: true, swift: false, f0G40k: true, f0D40k: true },
    },
    diarization: { ok: true, num_speakers: 2 },
  }
}

function partialEngines(): AppState['engines'] {
  return {
    uvr: {
      ok: true,
      python: '/Users/demo/envs/uvr/bin/python',
      models: { hq3: true, kim: true, karaoke: false, dereverb: true, denoise: false },
      aux: true,
    },
    rvc: {
      ok: true,
      dir: '/Users/demo/rvc/Applio',
      python: '/Users/demo/rvc/Applio/.venv/bin/python',
      pretraineds: { contentvec: true, rmvpe: true, fcpe: true, swift: false, f0G40k: true, f0D40k: true },
    },
    diarization: { ok: false, message: '未安装 sherpa-onnx 或缺少离线多人声模型' },
  }
}

const DEMO_SETTINGS: AppSettings = {
  uvr_python: '/Users/demo/envs/uvr/bin/python',
  rvc_dir: '/Users/demo/rvc/Applio',
  rvc_python: '/Users/demo/rvc/Applio/.venv/bin/python',
  uvr_models_dir: '/Users/demo/models/uvr',
  rvc_models_dir: `${WORKSPACE}/models/rvc`,
  ffmpeg: '/opt/homebrew/bin/ffmpeg',
  language: 'zh',
}

const DEPS_DEMO: DepItem[] = []
const DEPS_MISSING: DepItem[] = [
  { id: 'uvr.denoise', label: '降噪模型（UVR-DeNoise）', module: 'uvr', size_mb: 62, filename: 'UVR-DeNoise.pth' },
  { id: 'rvc.swift', label: 'Swift 预训练（可选）', module: 'rvc', size_mb: 180, filename: 'swift.pth' },
]
const DEPS_FIRSTRUN: DepItem[] = [
  { id: 'uvr.karaoke', label: 'HP-Karaoke 人声模型', module: 'uvr', size_mb: 56, filename: 'HP-Karaoke.pth' },
  { id: 'uvr.denoise', label: '降噪模型（UVR-DeNoise）', module: 'uvr', size_mb: 62, filename: 'UVR-DeNoise.pth' },
  { id: 'diarization.models', label: '多人声离线模型（sherpa-onnx）', module: 'diarization', size_mb: 94, filename: 'diarization-models.tar' },
]
/** issue #1 mock: RVC pretrained resources missing (5 required items, ~782 MB ≈ 780 MB). */
// v0.2.4 mock album cover (96×96 PNG, generated offline; only returned by `project_cover`, never in get_state).
const COVER_B64 = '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'
const COVER_DATA_URL = 'data:image/png;base64,' + COVER_B64
const COVER_BYTES = Math.floor((COVER_B64.length * 3) / 4)

const DEPS_RVCPRE: DepItem[] = [
  { id: 'rvc.contentvec', label: 'ContentVec 编码器', module: 'rvc', size_mb: 378, filename: 'pytorch_model.bin' },
  { id: 'rvc.rmvpe', label: 'rmvpe 音高提取', module: 'rvc', size_mb: 180, filename: 'rmvpe.pt' },
  { id: 'rvc.fcpe', label: 'fcpe 音高提取（备用）', module: 'rvc', size_mb: 80, filename: 'fcpe_c_v001.pt' },
  { id: 'rvc.f0G40k', label: 'f0G40k 训练预训练', module: 'rvc', size_mb: 72, filename: 'f0G40k.pth' },
  { id: 'rvc.f0D40k', label: 'f0D40k 训练预训练', module: 'rvc', size_mb: 72, filename: 'f0D40k.pth' },
]

interface Seed {
  scenario: string
  runtimeFound: boolean
  engines: AppState['engines']
  deps: DepItem[]
  projects: Project[]
  models: Model[]
  settings: AppSettings
  activeId: string | null
  seedJobs: Job[]
}

function buildSeed(scenario: string): Seed {
  const sc = ['demo', 'firstrun', 'deps', 'nomodel', 'empty'].includes(scenario) ? scenario : 'demo'
  const baseJobs: Job[] = []
  if (sc === 'firstrun') {
    return {
      scenario: sc,
      runtimeFound: false,
      engines: partialEngines(),
      deps: clone(DEPS_FIRSTRUN),
      projects: [],
      models: [],
      settings: clone(DEMO_SETTINGS),
      activeId: null,
      seedJobs: [],
    }
  }
  if (sc === 'deps') {
    return {
      scenario: sc,
      runtimeFound: true,
      engines: depsEngines(),
      deps: clone(DEPS_MISSING),
      projects: demoProjects(),
      models: demoModels(),
      settings: clone(DEMO_SETTINGS),
      activeId: 'p_demo_wind',
      seedJobs: [],
    }
  }
  if (sc === 'nomodel') {
    return {
      scenario: sc,
      runtimeFound: true,
      engines: fullEngines(),
      deps: [],
      projects: demoProjects(),
      models: [],
      settings: clone(DEMO_SETTINGS),
      activeId: 'p_demo_wind',
      seedJobs: [],
    }
  }
  if (sc === 'empty') {
    return {
      scenario: sc,
      runtimeFound: true,
      engines: fullEngines(),
      deps: [],
      projects: [],
      models: [],
      settings: clone(DEMO_SETTINGS),
      activeId: null,
      seedJobs: [],
    }
  }
  // demo
  const seedJob = (id: string, task: string, status: JobStatus, minutesAgo: number, result: Record<string, unknown> | null, err: string | null, stage: string, message: string): Job => ({
    id,
    task,
    status,
    progress: 100,
    stage,
    message,
    error: err,
    created_at: ago(minutesAgo),
    updated_at: ago(minutesAgo),
    log: [
      `[${ago(minutesAgo)}] 任务 ${task} 开始`,
      `[${ago(minutesAgo)}] ${stage || '执行'}`,
      status === 'error' ? `ERROR ${err}` : '完成',
    ],
    result,
  })
  baseJobs.push(
    seedJob('j_seed_sep', 'separate', 'done', 42, { stem_ids: ['s_wind_inst', 's_wind_vocal'] }, null, '分离人声与伴奏', '完成 2 个分轨'),
    seedJob('j_seed_conv', 'convert', 'done', 28, { converted_stem_ids: ['s_wind_conv1'] }, null, 'RVC 推理', '转换完成 1 条'),
    seedJob('j_seed_train', 'train', 'done', 900, { model_id: 'xingye', name: '星野 · 温柔女声' }, null, '训练完成', '模型已保存：星野 · 温柔女声'),
    seedJob('j_seed_export_err', 'export_mix', 'error', 70, null, '导出失败：磁盘空间不足，请清理后重试', '混音导出', '导出失败'),
  )
  return {
    scenario: sc,
    runtimeFound: true,
    engines: fullEngines(),
    deps: [],
    projects: demoProjects(),
    models: demoModels(),
    settings: clone(DEMO_SETTINGS),
    activeId: 'p_demo_wind',
    seedJobs: baseJobs,
  }
}

/* ========================================================================== bridge */

export function installMockBridge(options: MockOptions = {}): void {
  const params = new URLSearchParams(window.location.search)
  const scenario = options.scenario || params.get('scenario') || 'demo'
  const seed = buildSeed(scenario)
  const platform = params.get('platform') === 'win32' ? 'win32' : params.get('platform') === 'linux' ? 'linux' : 'darwin'
  // v0.2.1 mock hooks: `?delectric=fail|none|ok` simulates de-electric outcomes; `?legacy=1` seeds old "源 → 音色" labels.
  const deMode: 'ok' | 'none' | 'fail' = (() => {
    const m = (params.get('delectric') || 'ok').toLowerCase()
    return m === 'fail' || m === 'none' ? m : 'ok'
  })()
  // v0.2.3 mock hook: `?demuffle=fail` simulates 清晰人声（去闷/提亮） failure fallback (default ok).
  const muffleMode: 'ok' | 'fail' = (params.get('demuffle') || 'ok').toLowerCase() === 'fail' ? 'fail' : 'ok'
  // v0.2.3 issue #1 mock hook: `?rvcpre=missing` makes RVC pretrained resources missing (with ~782 MB deps).
  const rvcPreMissing = params.get('rvcpre') === 'missing'
  // v0.2.4 mock hook: `?cover=1` demo project with embedded cover; `?cover=fail` → RPC returns null (UI hides).
  const coverMode = (params.get('cover') || '').toLowerCase()
  const coverDemo = coverMode === '1' || coverMode === 'true' || coverMode === 'fail'
  // v0.2.4 mock hook: `?longname=1` gives p_demo_wind a very long name (header layout stress test).
  const longNameMode = params.get('longname') === '1'
  const legacyMode = params.get('legacy') === '1'

  let runtimeFound = seed.runtimeFound
  let engines: AppState['engines'] = seed.engines
  let deps: DepItem[] = seed.deps
  if (rvcPreMissing) {
    engines = {
      ...engines,
      rvc: {
        ...(engines.rvc || { ok: true }),
        ok: true,
        pretraineds: { contentvec: false, rmvpe: false, fcpe: false, f0G40k: false, f0D40k: false, swift: false },
      },
    }
    deps = clone(DEPS_RVCPRE)
  }
  let projects: Project[] = seed.projects
  if (coverDemo) {
    const p0 = projects.find((x) => x.id === 'p_demo_wind') || projects[0]
    if (p0?.source) p0.source = { ...p0.source, cover: 'cover.jpg' }
  }
  if (longNameMode) {
    const p0 = projects.find((x) => x.id === 'p_demo_wind') || projects[0]
    if (p0) p0.name = '晚风 Live Cover（2026 跨年特别纪念版 · 超长项目名称布局压力测试 Remix Deluxe Edition）'
  }
  if (legacyMode) {
    for (const p of projects) {
      for (const st of p.stems) {
        if (st.kind !== 'converted') continue
        const tone = st.model_label || st.label
        st.label = `人声（已去混响/降噪） → ${tone}`
        // One legacy track has no model_label (must fall back to stripping the old label); the other has a clean model_label.
        if (tone.includes('星野')) st.model_label = null
      }
    }
  }
  let models: Model[] = seed.models
  let settings: AppSettings = { ...seed.settings, language: readMockLanguage(seed.settings?.language) }
  function readMockLanguage(fallback: unknown): 'zh' | 'en' {
    try {
      const v = localStorage.getItem('mc.uiLang')
      if (v === 'en' || v === 'zh') return v
    } catch {
      /* ignore */
    }
    return fallback === 'en' ? 'en' : 'zh'
  }
  let activeId: string | null = seed.activeId
  let setupDone = false

  const audioRegistry = new Map<string, AudioEntry>()
  const jobs: Job[] = seed.seedJobs.map((j) => clone(j))
  const jobParams = new Map<string, Record<string, unknown>>()
  let setupState: SetupStatus = { state: 'idle', tail: '' }
  let setupTimer: number | null = null
  let maximized = false
  const exportedSeq = { n: 0 }

  const sleepMs = (ms: number): Promise<void> => sleep(ms)
  const now = (): string => nowIso()

  /* ------------------------------------------------------------ state helpers */

  function findProject(pid: string): Project | undefined {
    return projects.find((p) => p.id === pid)
  }
  function findModel(mid: string): Model | undefined {
    return models.find((m) => m.id === mid)
  }
  function findStem(pid: string, sid: string): { project: Project; stem: Stem } | null {
    const project = findProject(pid)
    if (!project) return null
    const stem = project.stems.find((s) => s.id === sid)
    return stem ? { project, stem } : null
  }
  function projDir(pid: string): string {
    return `${WORKSPACE}/projects/${pid}`
  }
  function projSourceAbs(p: Project): string {
    return `${projDir(p.id)}/${p.source?.rel || ''}`
  }
  function stemAbs(p: Project, s: Stem): string {
    return `${projDir(p.id)}/${s.rel}`
  }
  function ensureActive(): void {
    if (activeId && findProject(activeId) && !findProject(activeId)?.ephemeral) return
    const firstReal = projects.find((p) => !p.ephemeral)
    activeId = firstReal ? firstReal.id : null
  }
  function registerAudio(path: string, kind: string, duration = 12): void {
    audioRegistry.set(path, { kind, duration, seed: hashStr(path) })
  }
  function hasRunningForProject(pid: string): boolean {
    return jobs.some((j) => (j.status === 'running' || j.status === 'queued') && jobParams.get(j.id)?.project_id === pid)
  }
  function hasRunningJob(): boolean {
    return jobs.some((j) => j.status === 'running' || j.status === 'queued')
  }

  function enginesDto(): AppState['engines'] {
    return clone(engines)
  }

  function stateDto(): AppState {
    ensureActive()
    return {
      version: '0.2.5',
      platform,
      workspace: WORKSPACE,
      engines: enginesDto(),
      deps: clone(deps),
      models: clone(models),
      projects: clone(projects),
      active_project_id: activeId,
      settings: clone(settings),
      recent_jobs: jobs.slice(0, 12).map(summary),
      task_errors: {},
      tasks: [...ALL_TASKS],
    }
  }

  /* ------------------------------------------------------------ job engine */

  function summary(j: Job): JobSummary {
    return {
      id: j.id,
      task: j.task,
      project_id: j.project_id,
      model_id: j.model_id,
      ephemeral: j.ephemeral,
      status: j.status,
      progress: j.progress,
      stage: j.stage,
      message: j.message,
      error: j.error,
      created_at: j.created_at,
      updated_at: j.updated_at,
    }
  }

  function touch(j: Job): void {
    j.updated_at = now()
  }

  function logLine(j: Job, line: string): void {
    const ts = new Date().toLocaleTimeString('zh-CN', { hour12: false })
    j.log.push(`[${ts}] ${line}`)
    touch(j)
  }

  function report(j: Job, patch: { progress?: number; stage?: string; message?: string }): void {
    if (patch.progress != null) j.progress = clamp(Math.round(patch.progress), 0, 100)
    if (patch.stage != null) j.stage = patch.stage
    if (patch.message != null) j.message = patch.message
    touch(j)
  }

  function startJob(task: string, params: Record<string, unknown>, runner: (j: Job, p: Record<string, unknown>) => Promise<Record<string, unknown>>): { id: string } {
    const id = `j_${randHex(10)}`
    const j: Job = {
      id,
      task,
      project_id: typeof params.project_id === 'string' ? params.project_id : null,
      model_id: typeof params.model_id === 'string' ? params.model_id : null,
      ephemeral: !!params.ephemeral,
      status: 'queued',
      progress: 0,
      stage: '排队中',
      message: '',
      error: null,
      created_at: now(),
      updated_at: now(),
      log: [],
      result: null,
    }
    jobs.unshift(j)
    jobParams.set(id, params)
    void (async () => {
      await sleepMs(80)
      j.status = 'running'
      j.stage = '开始'
      touch(j)
      logLine(j, `任务开始：${task}`)
      try {
        const result = await runner(j, params)
        j.result = result || {}
        j.status = 'done'
        j.progress = 100
        j.stage = '完成'
        j.message = j.message || '完成'
        j.error = null
        logLine(j, `任务完成：${task}`)
      } catch (err) {
        const msg = err instanceof Error ? err.message : String(err)
        j.status = 'error'
        j.error = msg
        j.stage = '失败'
        j.message = msg
        logLine(j, `ERROR ${msg}`)
      }
      touch(j)
    })()
    return { id }
  }

  /* ------------------------------------------------------------ task: import */

  const NCM_META: Record<string, string> = {
    '新歌.ncm': '新歌 · 测试歌手',
    '测试临时歌曲.ncm': '测试临时歌曲',
    '夜曲.ncm': '夜曲',
  }

  async function runImport(j: Job, p: Record<string, unknown>): Promise<Record<string, unknown>> {
    const paths = Array.isArray(p.paths) ? p.paths.filter((x): x is string => typeof x === 'string' && !!x) : []
    if (!paths.length) throw new Error('导入失败：未提供原曲文件路径')
    report(j, { progress: 8, stage: '读取原曲', message: '正在读取音频信息…' })
    await sleepMs(380)
    const firstPath = paths[0]
    const rawName = cleanUploadName(firstPath)
    const ext = extOf(rawName) || 'mp3'
    const base = stripExt(rawName)
    const ephemeral = !!p.ephemeral
    const ncmTitle = ext === 'ncm' ? NCM_META[rawName] || null : null
    const customName = typeof p.name === 'string' ? p.name.trim() : ''
    let name: string
    if (customName) name = customName
    else if (ncmTitle) name = ncmTitle
    else name = base
    if (ephemeral) {
      const tempBase = customName || (ncmTitle ? ncmTitle.split(' · ')[0] : base)
      name = `临时 · ${tempBase}`
    }
    const id = newPid()
    const dur = 150 + (hashStr(rawName) % 70)
    const source: SourceInfo = {
      filename: rawName,
      rel: `source/${rawName}`,
      duration: dur,
      sample_rate: 44100,
      channels: 2,
      format: ext,
      size: 4_000_000 + (hashStr(rawName) % 20_000_000),
    }
    report(j, { progress: 35, stage: '复制到工作区', message: '保留原曲，供后续重新分离…' })
    await sleepMs(360)
    logLine(j, `原曲：${rawName}（${ext.toUpperCase()}）`)
    if (ext === 'ncm') logLine(j, '已识别网易云 .ncm 加密文件，正在解密为 mp3…')
    registerAudio(`${projDir(id)}/${source.rel}`, 'instrumental', audioDur(dur))
    report(j, { progress: 70, stage: '创建项目', message: ephemeral ? '创建临时项目（不进入项目列表）…' : '创建项目并读取元数据…' })
    await sleepMs(300)
    const proj: Project = {
      id,
      name,
      state: 'imported',
      ephemeral: ephemeral || undefined,
      created_at: now(),
      updated_at: now(),
      source,
      options: { vocal_model: 'hq3', dereverb: true, denoise: true, multi_singer: false },
      stems: [],
    }
    projects.unshift(proj)
    if (!ephemeral) activeId = id
    logLine(j, `项目已创建：${name}${ephemeral ? '（临时）' : ''}`)
    report(j, { progress: 100, stage: '完成', message: ephemeral ? `临时项目已创建：${name}` : `项目已创建：${name}` })
    return { project_ids: [id], active_project_id: activeId }
  }

  /* ------------------------------------------------------------ task: separate */

  function buildSeparationStems(project: Project, opts: SeparationOptions): Stem[] {
    const dur = project.source?.duration || 180
    const created = now()
    const out: Stem[] = [stem(newSid(), 'instrumental', '伴奏', dur, { created_at: created })]
    if (opts.multi_singer) {
      out.push(stem(newSid(), 'speaker', '人声 A', dur, { created_at: created }))
      out.push(stem(newSid(), 'speaker', '人声 B', dur, { created_at: created }))
      out.push(stem(newSid(), 'chorus', '合唱/重叠', dur, { created_at: created }))
    } else {
      out.push(stem(newSid(), 'vocals', '人声', dur, { created_at: created }))
    }
    return out
  }

  async function runSeparate(j: Job, p: Record<string, unknown>): Promise<Record<string, unknown>> {
    const pid = String(p.project_id || '')
    const project = findProject(pid)
    if (!project) throw new Error('分离失败：项目不存在或已被删除')
    const rawOpts = (p.options || project.options || {}) as Partial<SeparationOptions>
    const opts: SeparationOptions = {
      vocal_model: rawOpts.vocal_model || 'hq3',
      dereverb: rawOpts.dereverb !== false,
      denoise: rawOpts.denoise !== false,
      multi_singer: !!rawOpts.multi_singer,
    }
    if (!engines.uvr?.ok) throw new Error(`UVR 引擎未就绪${engines.uvr?.message ? '：' + engines.uvr.message : ''}`)
    const flags = engines.uvr.models || {}
    if (!flags[opts.vocal_model]) throw new Error(`缺少人声/伴奏模型：${opts.vocal_model}，请先在设置页下载缺失依赖`)
    if (opts.dereverb && flags.dereverb === false) throw new Error('缺少去混响模型（UVR-DeEcho-DeReverb），请先在设置页下载')
    if (opts.denoise && flags.denoise === false) throw new Error('缺少降噪模型（UVR-DeNoise），请先在设置页下载，或关闭降噪选项')
    if (opts.multi_singer) {
      if (!engines.diarization?.ok || deps.some((d) => d.module === 'diarization')) throw new Error('多人声分轨模型未就绪，请先在设置页下载缺失依赖，或关闭多人声分轨')
    }

    report(j, { progress: 6, stage: '准备分离', message: '加载原曲并校验模型…' })
    logLine(j, `选项：${opts.vocal_model} · 去混响=${opts.dereverb ? '开' : '关'} · 降噪=${opts.denoise ? '开' : '关'} · 多人声=${opts.multi_singer ? '开' : '关'}`)
    await sleepMs(520)
    report(j, { progress: 22, stage: '人声/伴奏分离', message: 'UVR 正在分离人声与伴奏…' })
    await sleepMs(640)
    if (opts.dereverb) {
      report(j, { progress: 40, stage: '去混响', message: '去除人声中的混响与回声…' })
      logLine(j, '去混响：UVR-DeEcho-DeReverb')
      await sleepMs(420)
    }
    if (opts.denoise) {
      report(j, { progress: 54, stage: '降噪', message: '压低人声底噪与电流声…' })
      logLine(j, '降噪：UVR-DeNoise')
      await sleepMs(380)
    }
    if (opts.multi_singer) {
      report(j, { progress: 68, stage: '多人声分轨', message: '说话人分离与重叠段检测…' })
      logLine(j, '多人声分轨：sherpa-onnx 离线说话人分离')
      await sleepMs(520)
    }
    report(j, { progress: 84, stage: '写入结果', message: '写入最终分轨并清理中间文件…' })
    await sleepMs(360)
    const newStems = buildSeparationStems(project, opts)
    project.stems = newStems
    project.state = 'separated'
    project.options = { ...opts }
    project.updated_at = now()
    logLine(j, `生成 ${newStems.length} 个分轨：${newStems.map((s) => s.label).join('、')}`)
    logLine(j, '已清理 UVR 中间文件（原始人声、去混响/降噪中间产物）')
    report(j, { progress: 100, stage: '完成', message: `完成 ${newStems.length} 个分轨` })
    return { stem_ids: newStems.map((s) => s.id), stem_count: newStems.length }
  }

  /* ------------------------------------------------------------ task: convert (project) */

  /** v0.2.1 de-electric simulation: ok → segments repaired; none → 0 segments; fail → conversion kept + warning. */
  function deOutcome(j: Job, requested: boolean, segments: number): { de_electric: boolean; de_electric_segments: number; de_electric_error?: string } {
    if (!requested) {
      logLine(j, '去电音修复：关闭（A/B 对比）')
      return { de_electric: false, de_electric_segments: 0 }
    }
    if (deMode === 'fail') {
      const err = '模拟：S/SH 电音修复失败（原始转换输出已保留）'
      logLine(j, `WARNING 去电音修复失败，已保留转换结果：${err}`)
      return { de_electric: false, de_electric_segments: 0, de_electric_error: err }
    }
    if (deMode === 'none') {
      logLine(j, '去电音修复：未检测到长 S/SH 片段（0 段；仅修复长擦音高频电音）')
      return { de_electric: true, de_electric_segments: 0 }
    }
    const n = Math.max(1, Math.round(segments))
    logLine(j, `去电音修复：已修复 ${n} 个 S/SH 电音片段（sibilant transplant，实验性）`)
    return { de_electric: true, de_electric_segments: n }
  }

  /** v0.2.3 清晰人声（去闷/提亮）simulation: ok → applied; fail → conversion kept + de_muffle=false + error. */
  function muffleOutcome(j: Job, requested: boolean): { de_muffle: boolean; de_muffle_error?: string } {
    if (!requested) {
      logLine(j, '清晰人声（去闷/提亮）：关闭（A/B 对比）')
      return { de_muffle: false }
    }
    if (muffleMode === 'fail') {
      const err = '模拟：清晰人声（去闷/提亮）处理失败（原始转换输出已保留）'
      logLine(j, `WARNING 清晰人声（去闷/提亮）失败，已保留转换结果：${err}`)
      return { de_muffle: false, de_muffle_error: err }
    }
    logLine(
      j,
      '清晰人声（去闷/提亮）：已应用（70Hz 高通 → 250Hz 去浑浊 -2.5dB → 3.5kHz 临场 +3.0dB → 9kHz 空气感 +2.5dB；实验性，不改语速/音高/时长）',
    )
    return { de_muffle: true }
  }

  function checkpointLabelOf(m: Model, cpId: string | null | undefined): string {
    const c = m.checkpoints.find((x) => x.id === cpId)
    return c ? c.label : ''
  }

  async function runConvert(j: Job, p: Record<string, unknown>): Promise<Record<string, unknown>> {
    const pid = String(p.project_id || '')
    const project = findProject(pid)
    if (!project) throw new Error('转换失败：项目不存在或已被删除')
    const model = findModel(String(p.model_id || ''))
    if (!model) throw new Error('转换失败：所选模型不存在，可能已被删除')
    const cpId = String(p.checkpoint_id || '')
    if (!model.checkpoints.some((c) => c.id === cpId)) throw new Error('转换失败：所选保存点不存在，请重新选择')
    if (!engines.rvc?.ok) throw new Error(`RVC 引擎未就绪${engines.rvc?.message ? '：' + engines.rvc.message : ''}`)
    const pre = engines.rvc.pretraineds || {}
    if (pre.contentvec === false) throw new Error('缺少 ContentVec 编码器，请先在设置页下载缺失依赖')
    const stemIds = Array.isArray(p.stem_ids) ? p.stem_ids.filter((x): x is string => typeof x === 'string') : []
    if (!stemIds.length) throw new Error('转换失败：未选择源人声')
    const sources = stemIds.map((sid) => project.stems.find((s) => s.id === sid)).filter((s): s is Stem => !!s)
    if (sources.length !== stemIds.length) throw new Error('转换失败：部分源人声不存在，可能已被删除')
    const pitch = Number(p.pitch) || 0
    const cp = model.checkpoints.find((c) => c.id === cpId) as Checkpoint
    logLine(j, `模型：${model.name} · ${cp.label}；变调 ${pitch > 0 ? '+' : ''}${pitch}；F0 ${p.f0_method || 'rmvpe'}`)
    report(j, { progress: 8, stage: '加载模型', message: `加载 ${model.name}（${cp.label}）…` })
    await sleepMs(520)
    const created: Stem[] = []
    const total = sources.length
    let totalSegs = 0
    for (let i = 0; i < total; i++) {
      const src = sources[i]
      report(j, {
        progress: 15 + Math.round((i / total) * 70),
        stage: 'RVC 推理',
        message: `正在转换 ${src.label}（${i + 1}/${total}）…`,
      })
      await sleepMs(650)
      // Same source + same model replaces the previous converted version.
      project.stems = project.stems.filter((s) => !(s.kind === 'converted' && s.source_stem_id === src.id && s.model_id === model.id))
      // v0.2.1: label = tone/model name only; source + checkpoint are resolved from source_stem_id/model_id/checkpoint_id.
      const label = model.name
      const c = stem(newSid(), 'converted', label, src.duration || project.source?.duration || 180, {
        source_stem_id: src.id,
        model_id: model.id,
        checkpoint_id: cp.id,
        model_label: model.name,
        created_at: now(),
      })
      registerAudio(stemAbs(project, c), 'converted', audioDur(c.duration))
      project.stems.push(c)
      created.push(c)
      logLine(j, `已生成转换轨：${label}（源：${src.label} · ${cp.label}）`)
      totalSegs += 1 + (hashStr(`${src.id}:${model.id}`) % 3)
    }
    project.updated_at = now()
    const de = deOutcome(j, p.de_electric === true, totalSegs)
    const mu = muffleOutcome(j, p.de_muffle === true)
    report(j, { progress: 100, stage: '完成', message: `完成 ${created.length} 条转换` })
    return {
      converted_stem_ids: created.map((c) => c.id),
      stem_ids: created.map((c) => c.id),
      model_id: model.id,
      checkpoint_id: cp.id,
      // mock-only echo of applied params (real backend does not return this; UI ignores it) — handy for E2E.
      applied_params: {
        pitch,
        index_rate: Number(p.index_rate),
        protect: Number(p.protect),
        f0_method: String(p.f0_method || 'rmvpe'),
        de_electric: p.de_electric === true,
        de_muffle: p.de_muffle === true,
      },
      ...de,
      ...mu,
    }
  }

  /* ------------------------------------------------------------ task: convert_file */

  async function runConvertFile(j: Job, p: Record<string, unknown>): Promise<Record<string, unknown>> {
    const path = typeof p.path === 'string' ? p.path : ''
    if (!isWorkspacePath(path)) throw new Error('转换失败：人声文件路径无效（仅支持工作区内的文件）')
    const model = findModel(String(p.model_id || ''))
    if (!model) throw new Error('转换失败：所选模型不存在，可能已被删除')
    const cpId = String(p.checkpoint_id || '')
    const cp = model.checkpoints.find((c) => c.id === cpId)
    if (!cp) throw new Error('转换失败：所选保存点不存在，请重新选择')
    if (!engines.rvc?.ok) throw new Error(`RVC 引擎未就绪${engines.rvc?.message ? '：' + engines.rvc.message : ''}`)
    const pre = engines.rvc.pretraineds || {}
    if (pre.contentvec === false) throw new Error('缺少 ContentVec 编码器，请先在设置页下载缺失依赖')
    const f0 = String(p.f0_method || 'rmvpe')
    if (pre[f0] === false) throw new Error(`缺少 F0 提取模型：${f0}，请先在设置页下载缺失依赖`)

    report(j, { progress: 8, stage: '读取人声', message: '读取上传的人声文件…' })
    await sleepMs(420)
    logLine(j, `模型：${model.name} · ${cp.label}；变调 ${Number(p.pitch) || 0}；F0 ${f0}`)
    report(j, { progress: 25, stage: 'RVC 推理', message: `正在转换为「${model.name}」…` })
    await sleepMs(620)
    report(j, { progress: 75, stage: '写入结果', message: '写入 WAV 并计算波形…' })
    await sleepMs(380)
    exportedSeq.n++
    const ts = Date.now()
    const slug = safeFilePart(model.name)
    const rel = `tools/convert/convert_${ts}_${slug}.wav`
    const abs = `${WORKSPACE}/${rel}`
    const dur = audioDur(12)
    registerAudio(abs, 'converted', dur)
    // v0.2.1: result label = tone name (source file / checkpoint are returned separately for the UI subtitle).
    const label = model.name
    const sourceName = stripExt(cleanUploadName(path))
    logLine(j, `源人声：${sourceName}；输出音色：${model.name}（${cp.label}）`)
    const de = deOutcome(j, p.de_electric === true, 1 + (hashStr(path) % 3))
    const mu = muffleOutcome(j, p.de_muffle === true)
    logLine(j, `已输出：${rel}`)
    report(j, { progress: 100, stage: '完成', message: '转换完成' })
    return {
      path: abs,
      rel,
      duration: dur,
      label,
      source_name: sourceName,
      model_label: model.name,
      checkpoint_label: cp.label,
      applied_params: {
        pitch: Number(p.pitch) || 0,
        index_rate: Number(p.index_rate),
        protect: Number(p.protect),
        f0_method: f0,
        de_electric: p.de_electric === true,
        de_muffle: p.de_muffle === true,
      },
      ...de,
      ...mu,
    }
  }

  /* ------------------------------------------------------------ task: train */

  async function runTrain(j: Job, p: Record<string, unknown>): Promise<Record<string, unknown>> {
    const name = String(p.name || '').trim()
    if (!name) throw new Error('训练失败：请填写模型名称')
    if (MODEL_ILLEGAL.test(name)) throw new Error('训练失败：模型名称不能包含 / \\ : * ? " < > | 等字符')
    if (models.some((m) => m.id === name || m.name === name)) throw new Error(`训练失败：已存在同名模型「${name}」，请换一个名称或先删除旧模型`)
    const epochs = Number(p.epochs)
    const batch = Number(p.batch_size)
    const saveEvery = Number(p.save_every_epoch)
    if (!Number.isInteger(epochs) || epochs < 1 || epochs > 10000) throw new Error('训练失败：训练轮数需为 1–10000 的整数')
    if (!Number.isInteger(batch) || batch < 1 || batch > 50) throw new Error('训练失败：批大小需为 1–50 的整数')
    if (!Number.isInteger(saveEvery) || saveEvery < 1 || saveEvery > 100) throw new Error('训练失败：保存间隔需为 1–100 的整数')
    if (saveEvery > epochs) throw new Error('训练失败：保存间隔不能大于训练轮数')
    if (Number(p.sample_rate) !== 40000) throw new Error('训练失败：当前仅支持 40000 Hz 采样率')
    const f0 = String(p.f0_method || 'rmvpe')
    if (!['rmvpe', 'fcpe'].includes(f0)) throw new Error('训练失败：音高提取仅支持 rmvpe / fcpe')
    const arrSources = Array.isArray(p.sources) ? p.sources : []
    const arrFiles = Array.isArray(p.files) ? p.files.filter((x): x is string => typeof x === 'string' && !!x) : []
    if (!arrSources.length && !arrFiles.length) throw new Error('训练失败：请至少提供一个训练素材（上传文件或项目人声）')
    if (!engines.rvc?.ok) throw new Error(`RVC 引擎未就绪${engines.rvc?.message ? '：' + engines.rvc.message : ''}`)
    const pre = engines.rvc.pretraineds || {}
    if (pre.contentvec === false) throw new Error('缺少 ContentVec 编码器，请先在设置页下载缺失依赖')
    if (pre[f0] === false) throw new Error(`缺少 F0 提取模型：${f0}，请先在设置页下载缺失依赖`)
    if (pre.f0G40k === false || pre.f0D40k === false) throw new Error('缺少训练用预训练模型（f0G40k / f0D40k），请先在设置页下载缺失依赖')

    logLine(j, `模型：${name} · ${epochs} 轮 · batch ${batch} · 每 ${saveEvery} 轮保存 · F0 ${f0}`)
    logLine(j, `素材：项目人声 ${arrSources.length} 条 + 上传文件 ${arrFiles.length} 个`)
    report(j, { progress: 5, stage: '预处理', message: '切片与响度归一化…' })
    await sleepMs(520)
    report(j, { progress: 18, stage: '特征提取', message: '提取 ContentVec 特征与 F0…' })
    await sleepMs(560)
    const totalSteps = 4
    for (let s = 1; s <= totalSteps; s++) {
      report(j, { progress: 22 + s * 16, stage: `训练中（${s}/${totalSteps}）`, message: `训练进度 ${Math.round((s / totalSteps) * epochs)} / ${epochs} 轮` })
      logLine(j, `epoch ${Math.round((s / totalSteps) * epochs)} / ${epochs} · loss ${(0.42 / (1 + s * 0.35)).toFixed(3)}`)
      await sleepMs(480)
    }
    report(j, { progress: 88, stage: '构建索引', message: '构建 FAISS 索引…' })
    await sleepMs(360)
    report(j, { progress: 93, stage: '生成试听', message: '为保存点生成 12 秒试听…' })
    await sleepMs(480)

    // Determine preview reference availability: explicit preview, else first source stem.
    let previewAvail = false
    const prev = p.preview as { project_id?: string; stem_id?: string } | undefined
    if (prev && prev.project_id && prev.stem_id) previewAvail = !!findStem(prev.project_id, prev.stem_id)
    if (!previewAvail && arrSources.length) {
      const first = arrSources[0] as { project_id?: string; stem_id?: string }
      if (first && first.project_id && first.stem_id && findStem(first.project_id, first.stem_id)) previewAvail = true
    }

    const epochsList: number[] = []
    for (let e = saveEvery; e < epochs; e += saveEvery) epochsList.push(e)
    epochsList.push(epochs)
    const cps: Checkpoint[] = epochsList.map((ep) => {
      const step = ep * 20
      const c = cp(newCid(), ep, step, previewAvail, `${safeFilePart(name)}_${ep}e_${step}s.pth`)
      if (c.preview_rel) {
        registerAudio(`${WORKSPACE}/models/rvc/${name}/${c.preview_rel}`, 'converted', 12)
      }
      return c
    })
    const indexRel = `added_IVF512_Flat_${safeFilePart(name)}.index`
    const model: Model = {
      id: name,
      name,
      source: 'trained',
      created_at: now(),
      index_rel: indexRel,
      active_checkpoint_id: cps[cps.length - 1]?.id || null,
      params: { sample_rate: 40000, f0_method: f0, epochs, batch_size: batch },
      checkpoints: cps,
    }
    models.unshift(model)
    logLine(j, `保存 ${cps.length} 个保存点：${cps.map((c) => c.label).join('、')}`)
    logLine(j, `索引：${indexRel}`)
    report(j, { progress: 100, stage: '完成', message: `训练完成，模型「${name}」已保存` })
    return { model_id: model.id, name: model.name, checkpoints: cps.map((c) => ({ id: c.id, label: c.label, filename: c.filename })) }
  }

  /* ------------------------------------------------------------ task: preview_checkpoints */

  async function runPreview(j: Job, p: Record<string, unknown>): Promise<Record<string, unknown>> {
    const model = findModel(String(p.model_id || ''))
    if (!model) throw new Error('生成试听失败：模型不存在或已被删除')
    const refPath = typeof p.path === 'string' && p.path ? p.path : ''
    const refPid = typeof p.project_id === 'string' ? p.project_id : ''
    const refSid = typeof p.stem_id === 'string' ? p.stem_id : ''
    if (!refPath && !(refPid && refSid)) throw new Error('生成试听失败：请选择参考人声（项目人声或上传的参考音频）')
    if (refPath && !isWorkspacePath(refPath)) throw new Error('生成试听失败：参考音频路径无效（仅支持工作区内的文件）')
    if (refPid && refSid && !findStem(refPid, refSid)) throw new Error('生成试听失败：参考人声不存在，可能已被删除')
    const missing = model.checkpoints.filter((c) => !c.preview_rel)
    if (!missing.length) {
      report(j, { progress: 100, stage: '完成', message: '所有保存点已有试听' })
      logLine(j, `模型「${model.name}」的 ${model.checkpoints.length} 个保存点均已有试听，无需重复生成`)
      return { previews: [], model_id: model.id, skipped: true }
    }
    logLine(j, `参考音频：${refPath || `${refPid}/${refSid}`}`)
    report(j, { progress: 10, stage: '生成试听', message: `为 ${missing.length} 个保存点生成 12 秒试听…` })
    const out: Array<{ checkpoint_id: string; preview_rel: string }> = []
    for (let i = 0; i < missing.length; i++) {
      const c = missing[i]
      report(j, { progress: 12 + Math.round(((i + 1) / missing.length) * 80), stage: '生成试听', message: `试听 ${i + 1}/${missing.length}：${c.label}…` })
      await sleepMs(450)
      c.preview_rel = `previews/${c.id}.wav`
      c.preview_duration = 12
      registerAudio(`${WORKSPACE}/models/rvc/${model.id}/${c.preview_rel}`, 'converted', 12)
      out.push({ checkpoint_id: c.id, preview_rel: c.preview_rel })
      logLine(j, `已生成试听：${c.label}`)
    }
    report(j, { progress: 100, stage: '完成', message: `已生成 ${out.length} 个保存点试听` })
    return { previews: out, model_id: model.id }
  }

  /* ------------------------------------------------------------ task: export_mix */

  async function runExport(j: Job, p: Record<string, unknown>): Promise<Record<string, unknown>> {
    const format = p.format === 'mp3' ? 'mp3' : 'wav'
    // v0.2.5: UI faders are -24…+24 dB (0 dB center); backend GAIN_LIMIT_DB=(-80, 24) is mirrored here.
    const gainLimit = (v: unknown): number => clamp(Number(v) || 0, -80, 24)
    const master = gainLimit(p.master_gain_db)
    const tracks = Array.isArray(p.tracks)
      ? (p.tracks as Array<{ stem_id?: string; gain_db?: number; pan?: number; muted?: boolean; brightness_db?: unknown; wet?: unknown; eq_bands_db?: unknown }>)
      : []
    const files = Array.isArray(p.files)
      ? (p.files as Array<{ path?: string; gain_db?: number; pan?: number; muted?: boolean; brightness_db?: unknown; wet?: unknown; eq_bands_db?: unknown }>)
      : []
    const isProjectMode = tracks.length > 0 || (typeof p.project_id === 'string' && !!p.project_id && files.length === 0)
    // v0.2.2 tone params: optional brightness_db (clamp -12..12, default 0) / wet (clamp 0..1, default 0).
    const toneNum = (v: unknown, kind: 'brightness' | 'wet', label: string): number => {
      if (v === undefined || v === null || v === '') return 0
      const n = Number(v)
      if (!Number.isFinite(n)) {
        throw new Error(
          kind === 'brightness'
            ? `导出失败：音轨 ${label} 的 brightness_db 无效（需为 -12…12 的数字）`
            : `导出失败：音轨 ${label} 的 wet 无效（需为 0…1 的数字）`,
        )
      }
      return kind === 'brightness' ? clamp(n, -12, 12) : clamp(n, 0, 1)
    }
    // v0.2.3b 10-band graphic EQ: optional eq_bands_db (must be a 10-number array; missing/null → all 0; clamp -12..12).
    const EQ_FREQ_LABELS = ['32Hz', '64Hz', '125Hz', '250Hz', '500Hz', '1kHz', '2kHz', '4kHz', '8kHz', '16kHz'] as const
    const eqBands = (v: unknown, label: string): number[] => {
      if (v === undefined || v === null) return new Array<number>(10).fill(0)
      if (!Array.isArray(v) || v.length !== 10) throw new Error(`导出失败：音轨 ${label} 的 eq_bands_db 无效（需为长度 10 的数值数组）`)
      return v.map((x, i) => {
        const bad = typeof x === 'boolean' || x === null || x === '' || typeof x === 'object' || (typeof x === 'string' && x.trim() === '')
        const n = bad ? NaN : typeof x === 'number' ? x : Number(x)
        if (!Number.isFinite(n)) throw new Error(`导出失败：音轨 ${label} 的 eq_bands_db[${i}] 无效（需为 -12…12 的数字）`)
        return clamp(n, -12, 12)
      })
    }
    const eqText = (bands: number[]): string => {
      const parts: string[] = []
      bands.forEach((v, i) => {
        if (Math.abs(v) > 0.0005) {
          const n = Math.round(v * 10) / 10
          parts.push(`${EQ_FREQ_LABELS[i]} ${n >= 0 ? '+' : ''}${n.toFixed(1)}`)
        }
      })
      return `EQ 10段 ${parts.join('/')} dB`
    }
    let project: Project | undefined
    let duration = 14
    let audible = 0
    const appliedTracks: Array<Record<string, unknown>> = []
    const appliedFiles: Array<Record<string, unknown>> = []
    let toneCount = 0
    if (isProjectMode) {
      project = findProject(String(p.project_id || ''))
      if (!project) throw new Error('导出失败：项目不存在或已被删除')
      if (!tracks.length) throw new Error('导出失败：没有可混合的音轨')
      for (const t of tracks) {
        const stem = project.stems.find((s) => s.id === t.stem_id)
        if (!stem) throw new Error('导出失败：部分音轨已不存在，请刷新后重试')
        const b = toneNum(t.brightness_db, 'brightness', stem.label)
        const w = toneNum(t.wet, 'wet', stem.label)
        const eB = eqBands(t.eq_bands_db, stem.label)
        const eqOn = eB.some((v) => Math.abs(v) > 0.0005)
        const g = gainLimit(t.gain_db)
        appliedTracks.push({
          stem_id: t.stem_id,
          gain_db: g,
          pan: Number(t.pan) || 0,
          muted: !!t.muted,
          brightness_db: b,
          wet: w,
          eq_bands_db: eB,
        })
        if (b !== 0 || w > 0 || eqOn) toneCount++
        if (!t.muted) {
          audible++
          duration = Math.max(duration, project.source?.duration || 0)
          const eqPart = eqOn ? `，${eqText(eB)}` : ''
          logLine(j, `音轨「${stem.label}」：增益 ${g >= 0 ? '+' : ''}${g.toFixed(1)} dB，透亮度 ${b >= 0 ? '+' : ''}${b.toFixed(1)} dB，干湿度 ${Math.round(w * 100)}%${eqPart}`)
        }
      }
      if (!audible) throw new Error('导出失败：所有音轨都处于静音状态（或独奏模式下没有可导出音轨）')
      logLine(j, `项目：${project.name} · ${tracks.length} 条音轨（${audible} 条发声）· 主增益 ${master >= 0 ? '+' : ''}${master.toFixed(1)} dB · 硬限幅 ±1`)
    } else {
      if (!files.length) throw new Error('导出失败：没有可混合的音频文件')
      for (const f of files) {
        if (!f.path || !isWorkspacePath(f.path)) throw new Error('导出失败：音频文件路径无效（仅支持工作区内的文件）')
        const label = cleanUploadName(f.path)
        const b = toneNum(f.brightness_db, 'brightness', label)
        const w = toneNum(f.wet, 'wet', label)
        const eB = eqBands(f.eq_bands_db, label)
        const eqOn = eB.some((v) => Math.abs(v) > 0.0005)
        const g = gainLimit(f.gain_db)
        appliedFiles.push({
          path: f.path,
          gain_db: g,
          pan: Number(f.pan) || 0,
          muted: !!f.muted,
          brightness_db: b,
          wet: w,
          eq_bands_db: eB,
        })
        if (b !== 0 || w > 0 || eqOn) toneCount++
        if (!f.muted) {
          audible++
          const eqPart = eqOn ? `，${eqText(eB)}` : ''
          logLine(j, `音轨「${label}」：增益 ${g >= 0 ? '+' : ''}${g.toFixed(1)} dB，透亮度 ${b >= 0 ? '+' : ''}${b.toFixed(1)} dB，干湿度 ${Math.round(w * 100)}%${eqPart}`)
        }
      }
      if (!audible) throw new Error('导出失败：所有音轨都处于静音状态（或独奏模式下没有可导出音轨）')
      logLine(j, `文件模式：${files.length} 条音轨（${audible} 条发声）· 主增益 ${master >= 0 ? '+' : ''}${master.toFixed(1)} dB · 硬限幅 ±1`)
    }
    if (toneCount > 0) {
      logLine(j, `音色处理：${toneCount} 轨启用 EQ 10段/透亮度/干湿度（10 段 peaking 32Hz–16kHz Q1.41 → 高架 3200 Hz → 确定性卷积混响 1.2s；干湿线性混合）`)
    } else {
      logLine(j, '音色处理：全部轨 EQ 全 0 dB / 透亮度 0 dB / 干湿度 0%（与旧输出一致，跳过处理）')
    }
    report(j, { progress: 10, stage: '准备导出', message: `按当前音量/声像/透亮度/干湿度/静音/独奏状态混音（${format.toUpperCase()}）…` })
    await sleepMs(520)
    logLine(j, '应用高架/干湿、增益、声像与主音量，并进行峰值保护')
    report(j, { progress: 45, stage: '混音渲染', message: '渲染立体声音频…' })
    await sleepMs(560)
    report(j, { progress: 78, stage: '编码写入', message: format === 'mp3' ? '调用 FFmpeg 编码 MP3…' : '写入 16-bit WAV…' })
    if (format === 'mp3' && engines && (engines as unknown as { ffmpeg?: { ok?: boolean } }).ffmpeg?.ok === false) {
      throw new Error('导出失败：未找到 FFmpeg，无法编码 MP3；可改用 WAV 导出')
    }
    await sleepMs(420)
    const ts = Date.now()
    const ext = format
    let rel: string
    let abs: string
    if (isProjectMode && project) {
      rel = `exports/mix_${ts}.${ext}`
      abs = `${projDir(project.id)}/${rel}`
      project.updated_at = now()
    } else {
      rel = `exports/mix_${ts}.${ext}`
      abs = `${WORKSPACE}/${rel}`
    }
    const dur = isProjectMode ? Math.round(duration) : 14
    registerAudio(abs, 'instrumental', audioDur(dur))
    logLine(j, `已输出：${rel}（${format.toUpperCase()}，${Math.round(dur)} 秒）`)
    report(j, { progress: 100, stage: '完成', message: '导出完成' })
    return {
      rel,
      path: abs,
      duration: dur,
      format,
      // mock-only echo of applied per-track params (real backend logs the same values; extra fields are harmless).
      ...(isProjectMode ? { applied_tracks: appliedTracks } : { applied_files: appliedFiles }),
    }
  }

  /* ------------------------------------------------------------ task: download_deps */

  async function runDownload(j: Job): Promise<Record<string, unknown>> {
    if (!deps.length) throw new Error('没有缺失依赖需要下载')
    const pending = [...deps]
    const doneIds: string[] = []
    for (let i = 0; i < pending.length; i++) {
      const d = pending[i]
      report(j, { progress: Math.round(((i + 0.3) / pending.length) * 100), stage: '下载依赖', message: `下载 ${d.label || d.filename || d.id}（${i + 1}/${pending.length}）…` })
      logLine(j, `开始下载：${d.label || d.filename || d.id}（${d.size_mb || '?'} MB）`)
      await sleepMs(420)
      logLine(j, `下载完成：${d.filename || d.id}`)
      // Apply the downloaded resource to the simulated engines.
      if (d.module === 'uvr') {
        const key = d.id.replace(/^uvr\./, '')
        if (engines.uvr) {
          engines.uvr.models = { ...(engines.uvr.models || {}), [key]: true }
          if (key === 'aux') engines.uvr.aux = true
        }
      } else if (d.module === 'rvc') {
        const key = d.id.replace(/^rvc\./, '')
        if (engines.rvc) engines.rvc.pretraineds = { ...(engines.rvc.pretraineds || {}), [key]: true }
      } else if (d.module === 'diarization') {
        engines.diarization = { ok: true, num_speakers: 2 }
      }
      deps = deps.filter((x) => x.id !== d.id)
      doneIds.push(d.id)
      report(j, { progress: Math.round(((i + 1) / pending.length) * 100), stage: '下载依赖', message: `完成 ${i + 1}/${pending.length}` })
    }
    logLine(j, '全部依赖下载完成，已重新检测引擎状态')
    report(j, { progress: 100, stage: '完成', message: `完成 ${doneIds.length}/${pending.length}` })
    return { downloaded: doneIds }
  }

  /* ------------------------------------------------------------ task: import_model */

  async function runImportModel(j: Job, p: Record<string, unknown>): Promise<Record<string, unknown>> {
    const paths = Array.isArray(p.paths) ? p.paths.filter((x): x is string => typeof x === 'string' && !!x) : []
    if (!paths.length) throw new Error('导入失败：请至少选择一个 .pth 模型文件')
    for (const raw of paths) {
      if (!isWorkspacePath(raw)) throw new Error('导入失败：模型文件路径无效（仅支持工作区内的文件）')
      if (extOf(raw) !== 'pth') throw new Error(`导入失败：文件不是 .pth 模型文件：${baseName(raw)}`)
      if (/^[GD]_/i.test(baseName(raw))) throw new Error(`导入失败：${baseName(raw)} 是 G_/D_ 续训断点，不是可推理模型；请选择普通权重或 *_e_*s.pth 保存点`)
      const lower = baseName(raw).toLowerCase()
      if (lower.includes('bad') || lower.includes('invalid') || baseName(raw).includes('损坏')) {
        throw new Error(`导入失败：不是有效的 RVC 模型文件：${baseName(raw)}（缺少模型结构或权重损坏）`)
      }
    }
    const indexRaw = typeof p.index_path === 'string' ? p.index_path : ''
    if (indexRaw) {
      if (!isWorkspacePath(indexRaw)) throw new Error('导入失败：索引文件路径无效（仅支持工作区内的文件）')
      if (extOf(indexRaw) !== 'index') throw new Error('导入失败：索引文件必须是 .index')
    }
    const refRaw = typeof p.reference_path === 'string' ? p.reference_path : ''
    if (refRaw) {
      if (!isWorkspacePath(refRaw)) throw new Error('导入失败：参考音频路径无效（仅支持工作区内的文件）')
      if (!AUDIO_EXT.has(extOf(refRaw)) || extOf(refRaw) === 'pth') throw new Error('导入失败：参考音频不是支持的音频格式')
    }
    const firstPth = baseName(paths[0])
    const autoName = stripExt(firstPth).replace(/_\d+e_\d+s$/i, '').trim()
    const rawName = (typeof p.name === 'string' ? p.name.trim() : '') || autoName
    if (!rawName) throw new Error('导入失败：无法确定模型名称，请填写模型名')
    if (MODEL_ILLEGAL.test(rawName) || rawName.length > 60) throw new Error('导入失败：模型名称非法（不能包含 / \\ : * ? " < > |，最多 60 字符）')
    if (models.some((m) => m.id === rawName || m.name === rawName)) {
      throw new Error(`模型已存在：${rawName}（模型库中已有同名模型，请改名或先删除旧模型）`)
    }

    logLine(j, `模型名称：${rawName}`)
    logLine(j, `权重文件：${paths.map((x) => baseName(x)).join('、')}`)
    if (indexRaw) logLine(j, `索引文件：${baseName(indexRaw)}`)
    if (refRaw) logLine(j, `参考音频：${baseName(refRaw)}（用于自动生成保存点试听）`)
    report(j, { progress: 12, stage: '校验模型', message: '校验 .pth 文件与模型结构…' })
    await sleepMs(520)
    report(j, { progress: 38, stage: '复制到模型库', message: '复制权重、索引与参考音频…' })
    await sleepMs(360)

    const autoPreview = p.auto_preview === false ? false : !!refRaw
    const modelId = rawName
    const cps: Checkpoint[] = paths.map((raw) => {
      const filename = baseName(raw)
      const stemName = stripExt(filename)
      const m = /_(\d+)e_(\d+)s$/i.exec(stemName)
      let label: string
      let epoch: number | null = null
      let step: number | null = null
      if (m) {
        epoch = Number(m[1])
        step = Number(m[2])
        label = `第 ${epoch} 轮 · step ${step}`
      } else {
        label = stemName
      }
      const c: Checkpoint = {
        id: newCid(),
        label,
        epoch,
        step,
        filename,
        rel: `checkpoints/${filename}`,
        preview_rel: null,
        preview_duration: null,
      }
      return c
    })
    if (autoPreview) {
      report(j, { progress: 62, stage: '生成试听', message: `用参考音频为 ${cps.length} 个保存点生成试听…` })
      await sleepMs(480)
      for (const c of cps) {
        c.preview_rel = `previews/${c.id}.wav`
        c.preview_duration = 12
        registerAudio(`${WORKSPACE}/models/rvc/${modelId}/${c.preview_rel}`, 'converted', 12)
        logLine(j, `已生成保存点试听：${c.label}`)
      }
      report(j, { progress: 86, stage: '生成试听', message: `已生成 ${cps.length} 个保存点试听` })
      await sleepMs(260)
    }
    const model: Model = {
      id: modelId,
      name: rawName,
      source: 'imported',
      created_at: now(),
      index_rel: indexRaw ? baseName(indexRaw) : null,
      active_checkpoint_id: cps[0]?.id || null,
      params: { sample_rate: 40000, f0_method: 'rmvpe', imported: true },
      checkpoints: cps,
      ...(refRaw ? { reference_rel: 'reference.wav' } : {}),
    } as Model & { reference_rel?: string }
    models.unshift(model)
    logLine(j, `模型已导入：${rawName}（${cps.length} 个保存点${indexRaw ? '，含索引' : ''}${refRaw ? '，含参考音频' : ''}）`)
    report(j, { progress: 100, stage: '完成', message: `模型「${rawName}」已导入` })
    return { model_id: model.id, name: model.name, checkpoints: cps.map((c) => ({ id: c.id, label: c.label, filename: c.filename })) }
  }

  /* ------------------------------------------------------------ audio endpoints */

  function isWorkspacePath(path: string): boolean {
    if (typeof path !== 'string' || !path) return false
    if (path.includes('..')) return false
    return path === WORKSPACE || path.startsWith(`${WORKSPACE}/`)
  }

  function resolveAudioFile(path: string): AudioPayload {
    if (typeof path !== 'string' || !path) throw new Error('音频文件路径无效')
    if (!isWorkspacePath(path)) throw new Error('路径无效：仅支持工作区内的文件')
    const reg = audioRegistry.get(path)
    if (reg) return makeAudio(reg.kind, reg.duration, reg.seed)
    if (path.startsWith(`${WORKSPACE}/projects/`)) {
      const rest = path.slice(`${WORKSPACE}/projects/`.length)
      const slash = rest.indexOf('/')
      const pid = slash >= 0 ? rest.slice(0, slash) : rest
      const rel = slash >= 0 ? rest.slice(slash + 1) : ''
      const p = findProject(pid)
      if (p) {
        if (p.source && rel === p.source.rel) return makeAudio('instrumental', audioDur(p.source.duration), hashStr(`${p.id}:source`))
        const s = p.stems.find((x) => x.rel === rel)
        if (s) return makeAudio(s.kind, audioDur(s.duration), hashStr(s.id))
      }
    }
    if (AUDIO_EXT.has(extOf(path))) {
      const entry: AudioEntry = { kind: 'vocals', duration: 12 + (hashStr(path) % 3), seed: hashStr(path) }
      audioRegistry.set(path, entry)
      return makeAudio(entry.kind, entry.duration, entry.seed)
    }
    throw new Error(`音频文件不存在或已被清理：${baseName(path) || path}`)
  }

  /* ------------------------------------------------------------ mock API */

  const api = {
    /* -------- backend (17) -------- */
    async ping(): Promise<Record<string, unknown>> {
      if (!runtimeFound) throw new Error('未找到 Python 运行环境：请先在设置页安装 / 修复运行环境')
      return { ok: true, version: '0.2.5' }
    },
    async get_state(): Promise<AppState> {
      if (!runtimeFound) throw new Error('未找到 Python 运行环境：请先在设置页安装 / 修复运行环境')
      return stateDto()
    },
    async submit(task: string, params: Record<string, unknown> = {}): Promise<{ id: string }> {
      if (!runtimeFound) throw new Error('未找到 Python 运行环境：请先在设置页安装 / 修复运行环境')
      if (!ALL_TASKS.includes(task)) throw new Error(`未知任务类型：${task}`)
      const p = params && typeof params === 'object' ? params : {}
      const pid = typeof p.project_id === 'string' ? p.project_id : ''
      if (pid && ['separate', 'convert', 'export_mix', 'preview_checkpoints'].includes(task) && hasRunningForProject(pid)) {
        throw new Error('该项目有任务正在运行，请等待完成后再试')
      }
      if (task === 'export_mix' && pid && !findProject(pid)) throw new Error('导出失败：项目不存在或已被删除')
      if (task === 'separate' && pid && !findProject(pid)) throw new Error('分离失败：项目不存在或已被删除')
      switch (task) {
        case 'import':
          return startJob('import', p, runImport)
        case 'separate':
          return startJob('separate', p, runSeparate)
        case 'convert':
          return startJob('convert', p, runConvert)
        case 'convert_file':
          return startJob('convert_file', p, runConvertFile)
        case 'train':
          return startJob('train', p, runTrain)
        case 'preview_checkpoints':
          return startJob('preview_checkpoints', p, runPreview)
        case 'export_mix':
          return startJob('export_mix', p, runExport)
        case 'download_deps':
          return startJob('download_deps', p, (j) => runDownload(j))
        case 'import_model':
          return startJob('import_model', p, runImportModel)
        default:
          throw new Error(`未知任务类型：${task}`)
      }
    },
    async job(id: string): Promise<Job> {
      const j = jobs.find((x) => x.id === id)
      if (!j) throw new Error('任务记录不存在或已过期（应用可能已重启）')
      return clone(j)
    },
    async jobs(limit = 30, activeOnly = false): Promise<JobSummary[]> {
      if (activeOnly) return jobs.filter((j) => j.status === 'queued' || j.status === 'running').map(summary)
      return jobs.slice(0, Math.max(1, Number(limit) || 30)).map(summary)
    },
    async audio(pid: string, sid: string): Promise<AudioPayload> {
      const found = findStem(pid, sid)
      if (!found) throw new Error('音频片段不存在或已被删除，请刷新项目')
      return makeAudio(found.stem.kind, audioDur(found.stem.duration), hashStr(found.stem.id))
    },
    async checkpoint_audio(mid: string, cid: string): Promise<AudioPayload> {
      const model = findModel(mid)
      if (!model) throw new Error('模型不存在或已被删除')
      const c = model.checkpoints.find((x) => x.id === cid)
      if (!c) throw new Error('保存点不存在，可能已被删除')
      if (!c.preview_rel) throw new Error('该保存点还没有试听，请先点击「生成试听」')
      return makeAudio('converted', audioDur(c.preview_duration || 12), hashStr(`${mid}:${cid}`))
    },
    async save_upload(filename: string, b64: string): Promise<{ path: string }> {
      if (typeof filename !== 'string' || !filename.trim()) throw new Error('上传失败：文件名无效')
      if (typeof b64 !== 'string' || !b64) throw new Error('上传失败：文件内容为空')
      if (b64.length > 80_000_000) throw new Error('上传失败：文件过大（Mock 仅演示，建议 < 50 MB）')
      const raw = cleanUploadName(filename)
      const safe = safeFilePart(raw)
      const path = `${WORKSPACE}/uploads/${Date.now()}_${randHex(4)}_${safe}`
      registerAudio(path, 'vocals', 12 + (hashStr(path) % 3))
      const ext = extOf(raw)
      if (ext === 'ncm') {
        // keep name recognition for import metadata
      }
      return { path }
    },
    async delete_project(pid: string, pendingOnly = false): Promise<{ ok: boolean; deleted: string }> {
      if (pendingOnly) return { ok: true, deleted: pid }
      const p = findProject(pid)
      if (!p) throw new Error('项目不存在或已被删除')
      if (hasRunningForProject(pid)) throw new Error('该项目有任务正在运行，请等待完成后再试')
      projects = projects.filter((x) => x.id !== pid)
      ensureActive()
      return { ok: true, deleted: pid }
    },
    async delete_stem(pid: string, sid: string): Promise<{ ok: boolean; deleted: string[] }> {
      const p = findProject(pid)
      if (!p) throw new Error('项目不存在或已被删除')
      if (hasRunningForProject(pid)) throw new Error('该项目有任务正在运行，请等待完成后再试')
      const target = p.stems.find((s) => s.id === sid)
      if (!target) throw new Error('音频片段不存在或已被删除')
      const ids = new Set<string>([sid, ...p.stems.filter((s) => s.source_stem_id === sid).map((s) => s.id)])
      p.stems = p.stems.filter((s) => !ids.has(s.id))
      if (!p.stems.length) p.state = 'imported'
      p.updated_at = now()
      return { ok: true, deleted: [...ids] }
    },
    async set_active_project(pid: string | null): Promise<{ ok: boolean; active_project_id: string | null }> {
      if (pid == null || pid === '') {
        activeId = null
        return { ok: true, active_project_id: null }
      }
      const p = findProject(pid)
      if (!p) throw new Error('项目不存在或已被删除')
      if (p.ephemeral) throw new Error('临时工具项目不能设为当前项目')
      activeId = pid
      return { ok: true, active_project_id: activeId }
    },
    async set_active_checkpoint(mid: string, cid: string): Promise<{ ok: boolean; model_id: string; checkpoint_id: string }> {
      const model = findModel(mid)
      if (!model) throw new Error('模型不存在或已被删除')
      if (!model.checkpoints.some((c) => c.id === cid)) throw new Error('保存点不存在，可能已被删除')
      model.active_checkpoint_id = cid
      return { ok: true, model_id: mid, checkpoint_id: cid }
    },
    async delete_model(mid: string): Promise<{ ok: boolean; deleted: string }> {
      const model = findModel(mid)
      if (!model) throw new Error('模型不存在或已被删除')
      if (jobs.some((j) => (j.status === 'running' || j.status === 'queued') && ['train', 'convert', 'convert_file', 'preview_checkpoints', 'import_model'].includes(j.task))) {
        throw new Error('有模型相关任务正在运行，请等待完成后再删除模型')
      }
      models = models.filter((m) => m.id !== mid)
      return { ok: true, deleted: mid }
    },
    async save_settings(patch: AppSettings): Promise<{ ok: boolean; settings: AppSettings }> {
      if (!patch || typeof patch !== 'object') throw new Error('保存设置失败：参数无效')
      settings = { ...settings, ...patch }
      if (patch && (patch.language === 'zh' || patch.language === 'en')) {
        try {
          localStorage.setItem('mc.uiLang', patch.language)
        } catch {
          /* ignore */
        }
      }
      // Simulate re-detection so advanced path edits visibly affect engine readiness:
      // empty path = auto-detect; paths containing 'bad' / 'invalid' / '不存在' fail detection.
      const looksBad = (v: string): boolean => /(bad|invalid|不存在|wrong)/i.test(v)
      if (typeof patch.uvr_python === 'string') {
        const v = patch.uvr_python.trim()
        const on = !v || !looksBad(v)
        engines.uvr = {
          ...engines.uvr,
          ok: on,
          python: v || '/Users/demo/envs/uvr/bin/python',
          message: on ? '' : '未找到 UVR Python：' + v + '（请检查路径或留空自动探测）',
        }
      }
      if (typeof patch.rvc_dir === 'string' || typeof patch.rvc_python === 'string') {
        const dv = typeof patch.rvc_dir === 'string' ? patch.rvc_dir.trim() : (settings.rvc_dir || '').trim()
        const pv = typeof patch.rvc_python === 'string' ? patch.rvc_python.trim() : (settings.rvc_python || '').trim()
        const on = (!dv || !looksBad(dv)) && (!pv || !looksBad(pv))
        engines.rvc = { ...engines.rvc, ok: on, message: on ? '' : '未找到 Applio (RVC) 目录或 Python：请检查路径或留空自动探测' }
      }
      return { ok: true, settings: clone(settings) }
    },
    async audio_file(path: string): Promise<AudioPayload> {
      return resolveAudioFile(path)
    },
    async get_project(pid: string): Promise<Project | null> {
      const p = findProject(pid)
      return p ? clone(p) : null
    },
    async project_cover(pid: string): Promise<{ data_url: string | null; mime: string; size: number }> {
      const p = findProject(pid)
      if (!p || !p.source?.cover || coverMode === 'fail') return { data_url: null, mime: '', size: 0 }
      if (coverMode !== '1' && coverMode !== 'true') return { data_url: null, mime: '', size: 0 }
      return { data_url: COVER_DATA_URL, mime: 'image/png', size: COVER_BYTES }
    },
    async cleanup_tool_projects(): Promise<{ deleted: number }> {
      const before = projects.length
      const removable = projects.filter((p) => p.ephemeral && !hasRunningForProject(p.id))
      const ids = new Set(removable.map((p) => p.id))
      projects = projects.filter((p) => !ids.has(p.id))
      ensureActive()
      return { deleted: before - projects.length }
    },

    /* -------- native (11) -------- */
    async pick_files(kind = 'audio'): Promise<string[]> {
      const k = typeof kind === 'string' && kind ? kind : 'audio'
      if (!['audio', 'model', 'any'].includes(k)) throw new Error(`pick_files 不支持的类型：${k}`)
      const dir = `${WORKSPACE}/uploads/picked_${Date.now()}_${randHex(4)}`
      if (k === 'model') {
        const p1 = `${dir}/我的音色_10e_60s.pth`
        const p2 = `${dir}/我的音色_20e_120s.pth`
        const idx = `${dir}/我的音色.index`
        const ref = `${dir}/reference.wav`
        registerAudio(ref, 'vocals', 12)
        return [p1, p2, idx, ref]
      }
      if (k === 'any') {
        return [`${dir}/新歌.ncm`, `${dir}/海阔天空.flac`, `${dir}/参考模型.pth`, `${dir}/参考音频.wav`]
      }
      const a1 = `${dir}/新歌.ncm`
      const a2 = `${dir}/海阔天空.flac`
      registerAudio(a1, 'instrumental', 12)
      registerAudio(a2, 'instrumental', 12)
      return [a1, a2]
    },
    async pick_folder(): Promise<string | null> {
      return WORKSPACE
    },
    async reveal(path: string): Promise<boolean> {
      if (typeof path !== 'string' || !path) return false
      return isWorkspacePath(path)
    },
    async open_workspace(): Promise<boolean> {
      return true
    },
    async window_minimize(): Promise<boolean> {
      return true
    },
    async window_toggle_maximize(): Promise<boolean> {
      maximized = !maximized
      return maximized
    },
    async window_is_maximized(): Promise<boolean> {
      return maximized
    },
    async window_close(): Promise<boolean> {
      return true
    },
    async runtime_info(): Promise<RuntimeInfo> {
      return {
        python_found: runtimeFound,
        python: runtimeFound ? '/Users/demo/envs/uvr/bin/python' : '',
        app_dir: APP_DIR,
        data_dir: WORKSPACE,
        engines_dir: ENGINES_DIR,
        setup_script: platform === 'win32' ? `${APP_DIR}\\scripts\\setup_windows.ps1` : `${APP_DIR}/scripts/setup_macos.sh`,
        platform,
      }
    },
    async run_setup(): Promise<{ started: boolean; message?: string }> {
      if (setupState.state === 'running') return { started: false, message: '安装脚本已在运行中' }
      setupState = { state: 'running', tail: '$ bash scripts/setup_macos.sh\n[1/5] 检查 Python 与 uv…\n' }
      setupDone = false
      const lines = [
        '[2/5] 创建 UVR 虚拟环境并安装 audio-separator…',
        '[3/5] 安装 Applio (RVC) 与 PyTorch…',
        '[4/5] 安装 ncmdump / sherpa-onnx / FFmpeg 依赖…',
        '[5/5] 写入引擎配置并验证 Python 环境…',
        '✓ 运行环境安装完成：Python / UVR / Applio / FFmpeg',
      ]
      if (setupTimer) window.clearTimeout(setupTimer)
      let i = 0
      const tick = (): void => {
        if (i >= lines.length) {
          setupDone = true
          runtimeFound = true
          setupState = { state: 'done', tail: `${setupState.tail}${lines.join('\n')}` }
          // firstrun: apply post-install engine state (partial: still needs model downloads)
          if (seed.scenario === 'firstrun') {
            engines = partialEngines()
            deps = clone(DEPS_FIRSTRUN)
          } else if (seed.scenario === 'deps') {
            engines = partialEngines()
            deps = clone(DEPS_MISSING)
          }
          return
        }
        setupState = { state: 'running', tail: `${setupState.tail}${lines[i]}\n` }
        i++
        setupTimer = window.setTimeout(tick, 620)
      }
      setupTimer = window.setTimeout(tick, 500)
      return { started: true }
    },
    async setup_status(): Promise<SetupStatus> {
      return { state: setupState.state, tail: setupState.tail }
    },
  }

  const root = {
    isElectron: true,
    platform,
    versions: { app: '0.2.5', electron: '45.8.2', chrome: '156.0.8078.159', node: '24.24.0' },
    api,
  }
  try {
    Object.freeze(api)
    Object.freeze(root.versions)
    Object.freeze(root)
  } catch {
    /* ignore */
  }
  ;(window as unknown as { musicCover?: typeof root }).musicCover = root
  window.__MUSICCOVER_MOCK__ = true
  console.info(`[MusicCover mock] bridge installed · scenario=${seed.scenario} · platform=${platform}`)
  void setupDone
  void hasRunningJob
  void cp
  void checkpointLabelOf
  void exportedSeq
  void projSourceAbs
}
