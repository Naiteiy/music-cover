/**
 * Audio payload + Web Audio decoding helpers.
 *
 * `audio(pid, sid)` / `checkpoint_audio(mid, cid)` return base64 audio + waveform peaks.
 * - Compressed payloads are cached in a small LRU (max 16) so navigating pages does not re-fetch.
 * - Decoded AudioBuffers are NOT cached globally: the mixer owns its buffers and releases them on
 *   unmount / project switch; the audition player holds at most the currently playing buffer.
 */
import { callSilent } from './bridge'
import { t } from './i18n'
import type { AudioPayload } from './types'

const MAX_PAYLOAD_ENTRIES = 16

const payloads = new Map<string, AudioPayload>()
const pendingStems = new Map<string, Promise<AudioPayload>>()
let audioCtx: AudioContext | null = null

export function getAudioContext(): AudioContext {
  if (!audioCtx) {
    const Ctor = window.AudioContext || (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext
    if (!Ctor) throw new Error(t('当前环境不支持 Web Audio API，无法试听或混音预览'))
    audioCtx = new Ctor()
  }
  return audioCtx
}

export async function ensureAudioContextRunning(): Promise<AudioContext> {
  const ctx = getAudioContext()
  if (ctx.state === 'suspended') {
    try {
      await ctx.resume()
    } catch {
      /* The user gesture requirement may still reject; play() will surface the error. */
    }
  }
  return ctx
}

function stemKey(pid: string, sid: string): string {
  return `stem:${pid}:${sid}`
}

function ckKey(mid: string, cid: string): string {
  return `ck:${mid}:${cid}`
}

function fileKey(path: string): string {
  return `file:${path}`
}

function remember(key: string, payload: AudioPayload): void {
  payloads.delete(key)
  payloads.set(key, payload)
  while (payloads.size > MAX_PAYLOAD_ENTRIES) {
    const oldest = payloads.keys().next().value
    if (oldest === undefined) break
    payloads.delete(oldest)
  }
}

function peek(key: string): AudioPayload | undefined {
  const hit = payloads.get(key)
  if (hit) {
    payloads.delete(key)
    payloads.set(key, hit)
  }
  return hit
}

function normalizePeaks(raw: unknown): number[] {
  if (!Array.isArray(raw)) return []
  const out: number[] = []
  for (const v of raw) {
    const n = Number(v)
    if (Number.isFinite(n)) out.push(Math.min(1, Math.max(0, n)))
  }
  return out
}

export function normalizePayload(raw: unknown): AudioPayload {
  if (!raw || typeof raw !== 'object') {
    throw new Error(t('后端返回的音频数据为空'))
  }
  const obj = raw as Record<string, unknown>
  const b64raw = typeof obj.b64 === 'string' ? obj.b64 : ''
  const b64 = b64raw.includes(',') ? b64raw.slice(b64raw.indexOf(',') + 1) : b64raw
  if (!b64) throw new Error(t('后端返回的音频数据缺少音频内容'))
  const duration = Number(obj.duration)
  return {
    b64,
    peaks: normalizePeaks(obj.peaks),
    duration: Number.isFinite(duration) && duration > 0 ? duration : 0,
    format: typeof obj.format === 'string' ? obj.format : 'mp3',
  }
}

/** Fetch (or reuse) the audio payload for a project stem. */
export async function loadStemPayload(pid: string, sid: string, opts: { force?: boolean } = {}): Promise<AudioPayload> {
  const key = stemKey(pid, sid)
  if (!opts.force) {
    const hit = peek(key)
    if (hit) return hit
    const pending = pendingStems.get(key)
    if (pending) return pending
  }
  const pending = callSilent<unknown>('audio', [pid, sid], { timeoutMs: 120_000 }).then((raw) => {
    if (!raw) throw new Error(t('音频数据为空，文件可能已丢失'))
    return normalizePayload(raw)
  })
  pendingStems.set(key, pending)
  try {
    const payload = await pending
    if (pendingStems.get(key) === pending) remember(key, payload)
    return payload
  } finally {
    if (pendingStems.get(key) === pending) pendingStems.delete(key)
  }
}

/** Fetch (or reuse) a checkpoint preview. Resolves null when the checkpoint has no preview. */
export async function loadCheckpointPayload(mid: string, cid: string, opts: { force?: boolean } = {}): Promise<AudioPayload | null> {
  const key = ckKey(mid, cid)
  if (!opts.force) {
    const hit = peek(key)
    if (hit) return hit
  }
  let raw: unknown
  try {
    raw = await callSilent<unknown>('checkpoint_audio', [mid, cid], { timeoutMs: 120_000 })
  } catch (err) {
    throw new Error(err instanceof Error ? err.message : t('试听音频加载失败'))
  }
  if (raw == null) return null
  const payload = normalizePayload(raw)
  remember(key, payload)
  return payload
}

export function dropPayload(key: string): void {
  payloads.delete(key)
}

export function dropStemPayload(pid: string, sid: string): void {
  pendingStems.delete(stemKey(pid, sid))
  payloads.delete(stemKey(pid, sid))
}

export function dropCheckpointPayload(mid: string, cid: string): void {
  payloads.delete(ckKey(mid, cid))
}

/**
 * Fetch (or reuse) a workspace audio file payload via `audio_file(path)` (v0.2; workspace-only).
 * Rejects with a readable message when the path is outside the workspace or the file is gone.
 */
export async function loadFilePayload(path: string, opts: { force?: boolean } = {}): Promise<AudioPayload> {
  if (!path) throw new Error(t('缺少音频文件路径'))
  const key = fileKey(path)
  if (!opts.force) {
    const hit = peek(key)
    if (hit) return hit
  }
  let raw: unknown
  try {
    raw = await callSilent<unknown>('audio_file', [path], { timeoutMs: 120_000 })
  } catch (err) {
    throw new Error(err instanceof Error ? err.message : t('音频加载失败'))
  }
  if (!raw) throw new Error(t('音频文件不存在或已被清理，请重新选择'))
  const payload = normalizePayload(raw)
  remember(key, payload)
  return payload
}

export function dropFilePayload(path: string): void {
  payloads.delete(fileKey(path))
}

export function dropToolAudio(): void {
  for (const key of Array.from(payloads.keys())) {
    if (key.startsWith('file:') || key.startsWith('ck:')) payloads.delete(key)
  }
}

/** Release compressed payloads for one project (used when leaving the mixer / switching projects). */
export function clearProjectAudio(pid: string | null | undefined): void {
  if (!pid) return
  const prefix = `stem:${pid}:`
  for (const key of pendingStems.keys()) {
    if (key.startsWith(prefix)) pendingStems.delete(key)
  }
  for (const key of Array.from(payloads.keys())) {
    if (key.startsWith(prefix)) payloads.delete(key)
  }
}

export function clearCheckpointAudio(): void {
  for (const key of Array.from(payloads.keys())) {
    if (key.startsWith('ck:')) payloads.delete(key)
  }
}

export function clearAllAudio(): void {
  pendingStems.clear()
  payloads.clear()
}

export function payloadCacheSize(): number {
  return payloads.size
}

function base64ToArrayBuffer(b64: string): ArrayBuffer {
  let bin: string
  try {
    bin = atob(b64)
  } catch {
    throw new Error(t('音频数据损坏（base64 解码失败）'))
  }
  const bytes = new Uint8Array(bin.length)
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i)
  return bytes.buffer
}

function decodeWithCallback(ctx: AudioContext, data: ArrayBuffer): Promise<AudioBuffer> {
  return new Promise<AudioBuffer>((resolve, reject) => {
    let settled = false
    const ok = (buf: AudioBuffer) => {
      if (settled) return
      settled = true
      resolve(buf)
    }
    const fail = (err: unknown) => {
      if (settled) return
      settled = true
      reject(err)
    }
    try {
      // Modern browsers return a Promise; older WebKit only calls the callbacks.
      const maybe = ctx.decodeAudioData(data, ok, fail) as unknown
      if (maybe && typeof (maybe as Promise<AudioBuffer>).then === 'function') {
        ;(maybe as Promise<AudioBuffer>).then(ok, fail)
      }
    } catch (err) {
      fail(err)
    }
  })
}

/** Decode a base64 audio payload into an AudioBuffer (mp3/wav — whatever the bridge returned). */
export async function decodePayload(payload: AudioPayload): Promise<AudioBuffer> {
  const ctx = getAudioContext()
  const data = base64ToArrayBuffer(payload.b64)
  let buffer: AudioBuffer
  try {
    buffer = await decodeWithCallback(ctx, data)
  } catch {
    throw new Error(t('音频解码失败，文件可能已损坏或格式不受支持'))
  }
  if (!buffer || !Number.isFinite(buffer.duration) || buffer.duration <= 0) {
    throw new Error(t('音频内容为空或时长无效'))
  }
  return buffer
}

export async function decodeStem(pid: string, sid: string): Promise<AudioBuffer> {
  const payload = await loadStemPayload(pid, sid)
  return decodePayload(payload)
}
