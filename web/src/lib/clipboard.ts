/**
 * Clipboard helper for the desktop renderer.
 *
 * In the packaged Electron app `navigator.clipboard.writeText()` can be rejected
 * (document not focused / permission policy), which surfaced as "复制路径失败".
 * Prefer the native Electron clipboard (preload `copy_text` → main process
 * `clipboard.writeText`), then fall back to the Web Clipboard API and finally to
 * a hidden-textarea `execCommand('copy')` so browser/mock mode still works.
 */
type NativeClipboardApi = {
  copy_text?: (text: string) => Promise<boolean> | boolean
}

function nativeClipboard(): NativeClipboardApi | null {
  try {
    const api = (window as unknown as { musicCover?: { api?: NativeClipboardApi } }).musicCover?.api
    return api && typeof api.copy_text === 'function' ? api : null
  } catch (_err) {
    return null
  }
}

export async function copyTextToClipboard(text: string): Promise<boolean> {
  const value = String(text == null ? '' : text)
  if (!value) return false
  const native = nativeClipboard()
  if (native && native.copy_text) {
    try {
      const ok = await native.copy_text(value)
      if (ok !== false) return true
    } catch (_err) {
      /* fall through to Web APIs */
    }
  }
  try {
    if (typeof navigator !== 'undefined' && navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      await navigator.clipboard.writeText(value)
      return true
    }
  } catch (_err) {
    /* fall through to execCommand */
  }
  try {
    if (typeof document === 'undefined') return false
    const ta = document.createElement('textarea')
    ta.value = value
    ta.setAttribute('readonly', '')
    ta.style.cssText = 'position:fixed;left:-9999px;top:0;opacity:0'
    document.body.appendChild(ta)
    ta.focus()
    ta.select()
    const ok = document.execCommand('copy')
    ta.remove()
    return ok
  } catch (_err) {
    return false
  }
}
