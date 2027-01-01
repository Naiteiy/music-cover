/**
 * v0.2.6 — UI language (简体中文 default / English option).
 *
 * Source strings in the app remain Chinese; English dictionaries map exact Chinese source strings
 * to English (`t('中文源串', { vars })`). Backend-originated messages are translated through `tm()`
 * using exact entries + regex rules from `locales/en/backend.ts` (unknown messages fall back to the
 * original text, so a missing translation never breaks the UI).
 *
 * Source of truth: backend `settings.language` (`workspace/settings.json`) — persisted via
 * `save_settings`. `localStorage` (`mc.uiLang`) is only a cache so the first paint after a language
 * switch/reload already uses the chosen language. Switching language saves the setting and reloads
 * the renderer; module-level `t()` labels are then rebuilt in the new language.
 */
import { ref } from 'vue'
import { en as enCommon } from './locales/en/common'
import { en as enProjects } from './locales/en/projects'
import { en as enVoice } from './locales/en/voice'
import { en as enMixer } from './locales/en/mixer'
import { en as enTools } from './locales/en/tools'
import { en as enUpdate } from './locales/en/update'
import { en as enBackend, rules as backendRules } from './locales/en/backend'

export type UiLang = 'zh' | 'en'

export const UI_LANG_KEY = 'mc.uiLang'

/** Language options for the Settings selector (native names, never translated). */
export const LANG_OPTIONS: Array<{ value: UiLang; label: string }> = [
  { value: 'zh', label: '简体中文' },
  { value: 'en', label: 'English' },
]

export function normalizeUiLang(v: unknown): UiLang {
  return v === 'en' ? 'en' : 'zh'
}

function readStored(): UiLang {
  try {
    return normalizeUiLang(localStorage.getItem(UI_LANG_KEY))
  } catch {
    return 'zh'
  }
}

/** Current UI language (reactive; read by t()/tm()). Initialised from the localStorage cache. */
export const uiLang = ref<UiLang>(readStored())

export function isEn(): boolean {
  return uiLang.value === 'en'
}

/** Persist the renderer-side language cache and keep <html lang> in sync (does not touch backend). */
export function setUiLang(lang: UiLang): void {
  uiLang.value = normalizeUiLang(lang)
  try {
    localStorage.setItem(UI_LANG_KEY, uiLang.value)
  } catch {
    /* ignore quota/private-mode errors */
  }
  if (typeof document !== 'undefined') {
    document.documentElement.lang = uiLang.value === 'en' ? 'en' : 'zh-CN'
  }
}

// Keep <html lang> correct on the very first paint too (index.html defaults to zh-CN).
if (typeof document !== 'undefined') {
  document.documentElement.lang = uiLang.value === 'en' ? 'en' : 'zh-CN'
}

/**
 * UI dictionary (t()): common → projects → voice → mixer → tools (later areas may override for
 * context-specific labels). Backend messages live in a separate map (tm()) so that, e.g., backend
 * stage names ("Importing audio") never override UI labels ("Import audio") or vice versa.
 */
const UI_EN: Record<string, string> = { ...enCommon, ...enProjects, ...enVoice, ...enMixer, ...enTools, ...enUpdate }
const BACKEND_EN: Record<string, string> = { ...enBackend }

function interpolate(text: string, vars?: Record<string, string | number>): string {
  if (!vars) return text
  return text.replace(/\{(\w+)\}/g, (m, k: string) => (k in vars ? String(vars[k]) : m))
}

/**
 * Translate a UI source string.
 *   t('开始分离')                      → Start separation / 开始分离
 *   t('已选择 {n} 条音轨', { n: 3 })   → Selected 3 tracks / 已选择 3 条音轨
 * Missing English entries fall back to the Chinese source (caught by the i18n coverage checks).
 */
export function t(zh: string, vars?: Record<string, string | number>): string {
  if (!zh) return zh
  const src = uiLang.value === 'en' ? UI_EN[zh] ?? zh : zh
  return interpolate(src, vars)
}

/**
 * Translate a backend-originated message (job stage/message/error, engine status, setup output).
 * Exact map first, then regex rules; strings with no match pass through unchanged.
 */
export function tm(raw: string, vars?: Record<string, string | number>): string {
  if (!raw) return raw
  if (uiLang.value !== 'en') return interpolate(raw, vars)
  let out = BACKEND_EN[raw] ?? UI_EN[raw] ?? raw
  if (out === raw) {
    for (const [re, rep] of backendRules) {
      if (re.test(out)) {
        out = out.replace(re, rep)
        if (!/[\u4e00-\u9fff]/.test(out)) break
      }
    }
  }
  return interpolate(out, vars)
}

/** True when the text still contains CJK characters (used by coverage/E2E checks). */
export function hasCjk(text: string): boolean {
  return /[\u4e00-\u9fff]/.test(String(text || ''))
}

/**
 * Reconcile the localStorage cache with backend `settings.language` after `get_state`.
 * Returns true when a one-shot reload was triggered so module-level labels rebuild in the new
 * language (guarded by sessionStorage to avoid loops).
 */
export function syncLanguageFromSettings(settings: { language?: unknown } | null | undefined): boolean {
  const backend = normalizeUiLang(settings?.language)
  const stored = readStored()
  if (backend !== stored) {
    setUiLang(backend)
    try {
      if (sessionStorage.getItem('mc.langSync') !== '1') {
        sessionStorage.setItem('mc.langSync', '1')
        if (typeof location !== 'undefined') location.reload()
        return true
      }
    } catch {
      /* ignore */
    }
  } else {
    try {
      sessionStorage.removeItem('mc.langSync')
    } catch {
      /* ignore */
    }
  }
  return false
}
