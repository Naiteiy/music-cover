<script setup lang="ts">
/**
 * v0.2.8 — forced update prompt (cannot be dismissed; upgrade or quit).
 * Shows the release notes (rendered markdown), download progress and error/retry states.
 */
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import AppIcon from './AppIcon.vue'
import { renderMarkdown } from '@/lib/markdown'
import { t } from '@/lib/i18n'
import { checkForUpdate, fmtBytes, openReleasePage, quitApp, startUpgrade, updateState } from '@/lib/updater'

const primaryBtn = ref<HTMLButtonElement | null>(null)
const secondaryBtn = ref<HTMLButtonElement | null>(null)

const info = computed(() => updateState.info)
const notesHtml = computed(() => renderMarkdown(info.value?.notes || ''))
const busy = computed(() => ['downloading', 'verifying', 'extracting', 'installing'].includes(updateState.phase))
const isInstalling = computed(() => updateState.phase === 'installing')
const hasError = computed(() => updateState.phase === 'error')
const assetMissing = computed(() => Boolean(info.value && info.value.hasUpdate && info.value.assetMissing))
const progressPercent = computed(() => Math.round(updateState.progress.percent || 0))
const downloading = computed(() => updateState.phase === 'downloading')

const dateText = computed(() => {
  const raw = info.value?.publishedAt || ''
  if (!raw) return ''
  const d = new Date(raw)
  if (Number.isNaN(d.getTime())) return raw.slice(0, 10)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
})

const phaseLabel = computed(() => {
  switch (updateState.phase) {
    case 'downloading':
      return t('正在下载更新包…')
    case 'verifying':
      return t('正在校验更新包…')
    case 'extracting':
      return t('正在解压更新包…')
    case 'installing':
      return t('正在安装更新并重启应用…')
    default:
      return t('正在准备升级…')
  }
})

const primaryLabel = computed(() => {
  if (busy.value) return phaseLabel.value
  if (hasError.value) return t('重试')
  if (assetMissing.value) return t('打开发布页')
  return t('立即升级')
})

const primaryIcon = computed(() => {
  if (hasError.value) return 'refresh'
  if (assetMissing.value) return 'external'
  return 'download'
})

async function onPrimary(): Promise<void> {
  if (busy.value) return
  if (assetMissing.value && !hasError.value) {
    openReleasePage()
    return
  }
  if (hasError.value) {
    await startUpgrade()
    return
  }
  await startUpgrade()
}

async function onRecheck(): Promise<void> {
  if (busy.value) return
  await checkForUpdate({ manual: true })
}

function onQuit(): void {
  if (isInstalling.value) return
  quitApp()
}

function onKeydown(e: KeyboardEvent): void {
  if (!updateState.modalOpen) return
  if (e.key === 'Escape') {
    // Forced update: Escape must not dismiss the modal.
    e.preventDefault()
    e.stopPropagation()
    return
  }
  if (e.key === 'Tab') {
    const a = primaryBtn.value
    const b = secondaryBtn.value
    if (!a || !b) return
    const active = document.activeElement
    if (e.shiftKey && active === a) {
      e.preventDefault()
      b.focus()
    } else if (!e.shiftKey && active === b) {
      e.preventDefault()
      a.focus()
    }
  }
}

watch(
  () => updateState.modalOpen,
  async (open) => {
    if (typeof document === 'undefined') return
    document.body.style.overflow = open ? 'hidden' : ''
    if (open) {
      await nextTick()
      primaryBtn.value?.focus()
    }
  },
)

onMounted(() => window.addEventListener('keydown', onKeydown, true))
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown, true)
  if (typeof document !== 'undefined' && document.body.style.overflow === 'hidden') document.body.style.overflow = ''
})
</script>

<template>
  <Teleport to="body">
    <div v-if="updateState.modalOpen && info" class="upd-backdrop" data-testid="update-modal" role="presentation">
      <div
        class="upd-modal"
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="upd-title"
        aria-describedby="upd-force-note"
      >
        <div class="upd-head">
          <div class="upd-ic"><AppIcon name="download" :size="22" /></div>
          <div class="upd-head-main">
            <div id="upd-title" class="upd-title">{{ t('发现新版本 v{version}', { version: info.latest }) }}</div>
            <div class="upd-sub">
              {{ t('当前版本 v{current} → 新版本 v{latest}', { current: info.current, latest: info.latest }) }}
              <template v-if="dateText"> · {{ t('发布：{date}', { date: dateText }) }}</template>
            </div>
          </div>
          <span class="upd-badge">{{ t('强制升级') }}</span>
        </div>

        <div id="upd-force-note" class="upd-force">
          <AppIcon name="alert" :size="14" />
          <span>{{ t('本次更新为强制升级：完成升级后才能继续使用应用。') }}</span>
        </div>

        <div v-if="info.asset || assetMissing" class="upd-meta">
          <span v-if="info.asset">
            <AppIcon name="download" :size="13" />
            {{ t('更新包：{name}（{size}）', { name: info.asset.name, size: fmtBytes(info.asset.size) }) }}
          </span>
          <span v-if="info.asset && info.asset.sha256" class="mono">SHA-256 {{ info.asset.sha256.slice(0, 16) }}…</span>
        </div>

        <div class="upd-notes-wrap">
          <div class="upd-section-title">
            <AppIcon name="sparkles" :size="14" />
            <span>{{ t('更新日志') }}</span>
          </div>
          <!-- eslint-disable-next-line vue/no-v-html -->
          <div v-if="notesHtml" class="upd-notes" data-testid="update-notes" v-html="notesHtml"></div>
          <div v-else class="upd-notes-empty">{{ t('暂无更新日志，可前往 Release 页面查看详情。') }}</div>
        </div>

        <div v-if="busy || hasError" class="upd-progress-wrap">
          <template v-if="busy">
            <div class="upd-progress-head">
              <span class="upd-phase">{{ phaseLabel }}</span>
              <span v-if="downloading" class="mono upd-pct">{{ progressPercent }}%</span>
            </div>
            <div class="upd-bar" role="progressbar" :aria-valuenow="downloading ? progressPercent : 100" aria-valuemin="0" aria-valuemax="100">
              <div class="upd-bar-fill" :style="{ width: (downloading ? progressPercent : 100) + '%' }" />
            </div>
            <div v-if="downloading" class="upd-progress-meta">
              <span>
                {{ t('正在下载更新包（{received} / {total}）', {
                  received: fmtBytes(updateState.progress.received),
                  total: fmtBytes(updateState.progress.total || info.asset?.size || 0),
                }) }}
              </span>
            </div>
          </template>
          <div v-else-if="hasError" class="upd-error" data-testid="update-error">
            <AppIcon name="alert" :size="15" />
            <span>{{ updateState.error || t('更新失败，请重试或前往 Release 页面手动下载。') }}</span>
          </div>
        </div>

        <div class="upd-actions">
          <button ref="secondaryBtn" type="button" class="btn" :disabled="isInstalling" @click="onQuit">
            {{ t('退出应用') }}
          </button>
          <button v-if="assetMissing || hasError" type="button" class="btn" :disabled="busy" @click="onRecheck">
            <AppIcon name="refresh" :size="14" />
            {{ t('重新检查') }}
          </button>
          <button
            ref="primaryBtn"
            type="button"
            class="btn btn-primary upd-primary"
            data-testid="update-primary"
            :disabled="busy"
            @click="onPrimary"
          >
            <span v-if="busy" class="spinner" />
            <AppIcon v-else :name="primaryIcon" :size="15" />
            {{ primaryLabel }}
          </button>
        </div>

        <div class="upd-foot">{{ t('升级完成后应用会自动重启；安装过程中请勿关闭窗口或断电。') }}</div>
      </div>
    </div>
  </Teleport>
</template>

<style scoped>
.upd-backdrop {
  position: fixed;
  inset: 0;
  z-index: 520;
  background: rgba(0, 0, 0, 0.68);
  display: grid;
  place-items: center;
  padding: 24px;
  overflow-y: auto;
}
.upd-modal {
  width: min(720px, 100%);
  max-height: min(88vh, 820px);
  background: #262629;
  border: 1px solid #4a4a4e;
  border-radius: 12px;
  padding: 20px 20px 16px;
  box-shadow: 0 24px 70px rgba(0, 0, 0, 0.6);
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.upd-head {
  display: flex;
  align-items: flex-start;
  gap: 12px;
}
.upd-ic {
  width: 42px;
  height: 42px;
  border-radius: 10px;
  display: grid;
  place-items: center;
  flex: none;
  background: var(--accent-soft);
  border: 1px solid rgba(77, 163, 255, 0.36);
  color: var(--accent);
}
.upd-head-main {
  flex: 1;
  min-width: 0;
}
.upd-title {
  font-size: 17px;
  font-weight: 650;
  color: var(--text);
  line-height: 1.35;
}
.upd-sub {
  margin-top: 4px;
  font-size: 12px;
  color: var(--muted);
  line-height: 1.5;
}
.upd-badge {
  flex: none;
  font-size: 11px;
  font-weight: 600;
  color: #ffcf70;
  background: var(--warn-soft);
  border: 1px solid rgba(255, 179, 0, 0.38);
  border-radius: 999px;
  padding: 2px 9px;
  white-space: nowrap;
}
.upd-force {
  display: flex;
  align-items: flex-start;
  gap: 7px;
  font-size: 12.5px;
  line-height: 1.55;
  color: #ffd58a;
  background: rgba(255, 179, 0, 0.09);
  border: 1px solid rgba(255, 179, 0, 0.28);
  border-radius: 8px;
  padding: 8px 10px;
}
.upd-force svg {
  flex: none;
  margin-top: 1px;
}
.upd-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px 14px;
  font-size: 11.5px;
  color: var(--muted);
}
.upd-meta > span {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}
.upd-notes-wrap {
  display: flex;
  flex-direction: column;
  gap: 7px;
  min-height: 0;
}
.upd-section-title {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 11px;
  font-weight: 650;
  letter-spacing: 0.06em;
  color: var(--muted);
  text-transform: uppercase;
}
.upd-notes {
  min-height: 90px;
  max-height: 38vh;
  overflow-y: auto;
  background: #1e1e20;
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 12px 14px;
  font-size: 12.5px;
  line-height: 1.68;
  color: var(--text-2);
  word-break: break-word;
}
.upd-notes :deep(h2),
.upd-notes :deep(h3),
.upd-notes :deep(h4) {
  margin: 12px 0 6px;
  color: var(--text);
  font-weight: 650;
  line-height: 1.4;
}
.upd-notes :deep(h2:first-child),
.upd-notes :deep(h3:first-child),
.upd-notes :deep(h4:first-child) {
  margin-top: 0;
}
.upd-notes :deep(h3) { font-size: 14px; }
.upd-notes :deep(h4) { font-size: 13px; }
.upd-notes :deep(p) { margin: 6px 0; }
.upd-notes :deep(ul),
.upd-notes :deep(ol) { margin: 6px 0; padding-left: 20px; }
.upd-notes :deep(li) { margin: 3px 0; }
.upd-notes :deep(code) {
  font-family: var(--mono);
  font-size: 11.5px;
  background: #2c2c30;
  border: 1px solid var(--border);
  border-radius: 4px;
  padding: 1px 4px;
  color: var(--text);
}
.upd-notes :deep(pre) {
  margin: 8px 0;
  background: #17171a;
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 9px 11px;
  overflow-x: auto;
}
.upd-notes :deep(pre code) {
  background: transparent;
  border: 0;
  padding: 0;
}
.upd-notes :deep(a) { color: var(--accent); text-decoration: underline; text-underline-offset: 2px; }
.upd-notes :deep(.md-table-wrap) {
  margin: 8px 0;
  overflow-x: auto;
  border-radius: 6px;
}
.upd-notes :deep(table) {
  border-collapse: collapse;
  width: 100%;
  min-width: 520px;
  margin: 0;
  font-size: 11.5px;
}
.upd-notes :deep(th),
.upd-notes :deep(td) {
  border: 1px solid var(--border);
  padding: 5px 8px;
  text-align: left;
  vertical-align: top;
  word-break: break-all;
}
.upd-notes :deep(th) { background: #2a2a2e; color: var(--text); font-weight: 600; }
.upd-notes :deep(blockquote) {
  margin: 8px 0;
  padding: 4px 10px;
  border-left: 3px solid var(--border-strong);
  color: var(--muted);
}
.upd-notes :deep(hr) { border: 0; border-top: 1px solid var(--border); margin: 10px 0; }
.upd-notes-empty {
  font-size: 12.5px;
  color: var(--muted);
  background: #1e1e20;
  border: 1px dashed var(--border);
  border-radius: 8px;
  padding: 16px;
  text-align: center;
}
.upd-progress-wrap {
  display: flex;
  flex-direction: column;
  gap: 7px;
}
.upd-progress-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  font-size: 12px;
  color: var(--text-2);
}
.upd-pct { color: var(--accent); font-weight: 600; }
.upd-bar {
  height: 8px;
  border-radius: 999px;
  background: #3a3a3e;
  overflow: hidden;
}
.upd-bar-fill {
  height: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, var(--accent), var(--accent-2));
  transition: width 0.18s linear;
}
.upd-progress-meta {
  font-size: 11.5px;
  color: var(--muted);
  font-variant-numeric: tabular-nums;
}
.upd-error {
  display: flex;
  align-items: flex-start;
  gap: 7px;
  font-size: 12.5px;
  line-height: 1.55;
  color: #ff9a92;
  background: var(--danger-soft);
  border: 1px solid rgba(255, 69, 58, 0.34);
  border-radius: 8px;
  padding: 8px 10px;
  word-break: break-word;
}
.upd-error svg { flex: none; margin-top: 1px; }
.upd-actions {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 2px;
}
.upd-primary { min-width: 132px; justify-content: center; }
.upd-foot {
  font-size: 11px;
  color: var(--faint);
  line-height: 1.5;
}
</style>
