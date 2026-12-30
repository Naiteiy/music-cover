<script setup lang="ts">
/**
 * Runtime / Python environment onboarding + setup (Electron native `run_setup` / `setup_status`).
 * Used on the Home page when the Python runtime is missing (onboarding) and in Settings (full).
 */
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import AppIcon from './AppIcon.vue'
import { t, tm } from '@/lib/i18n'
import { runningJobCount } from '@/lib/job-center'
import {
  app,
  loadRuntime,
  needsSetup,
  reloadBackend,
  runSetup,
  setup,
  setupManualCommand,
} from '@/lib/store'
import { toast } from '@/lib/toast'
import { formatTimeAgo } from '@/lib/format'

const props = withDefaults(defineProps<{ variant?: 'onboarding' | 'settings' }>(), { variant: 'settings' })

const rt = computed(() => app.runtime)
const runtimeLoading = computed(() => app.runtimeLoading)
const pythonOk = computed(() => rt.value?.python_found === true)
const checking = ref(false)
const copied = ref(false)
const tail = computed(() => setup.tail || '')
const logEl = ref<HTMLPreElement | null>(null)

const stateText = computed(() => {
  switch (setup.state) {
    case 'running':
      return t('正在安装…')
    case 'done':
      return t('安装完成')
    case 'error':
      return t('安装失败')
    default:
      return setup.active ? t('准备中…') : t('未开始')
  }
})
const stateClass = computed(() => {
  if (setup.state === 'done') return 'badge-ok'
  if (setup.state === 'error') return 'badge-danger'
  if (setup.state === 'running' || setup.active) return 'badge-info'
  return 'badge-neutral'
})

const setupFacts = computed(() => {
  const r = rt.value
  if (!r) return []
  return [
    { label: t('Python 解释器'), value: r.python || '', empty: t('未检测到可用的 Python 环境') },
    { label: t('应用目录'), value: r.app_dir || '', empty: '—' },
    { label: t('数据目录（workspace）'), value: r.data_dir || app.state?.workspace || '', empty: '—' },
    { label: t('引擎目录（engines）'), value: r.engines_dir || '', empty: '—' },
    { label: t('安装脚本'), value: r.setup_script || '', empty: '—' },
  ]
})

async function onRecheck(): Promise<void> {
  if (checking.value || runtimeLoading.value) return
  checking.value = true
  try {
    const ok = await reloadBackend({ silent: true })
    if (ok) toast.success(t('已检测到运行环境与本地后端'))
    else toast.info(t('仍未检测到可用的运行环境'), t('可运行安装/修复，或按手动命令在终端执行'))
  } finally {
    checking.value = false
  }
}

async function copyPath(text: string): Promise<void> {
  try {
    await navigator.clipboard.writeText(text)
    toast.success(t('已复制路径'))
  } catch {
    toast.warning(t('复制失败，请手动选择路径文本复制'))
  }
}

async function onCopy(): Promise<void> {
  try {
    await navigator.clipboard.writeText(setupManualCommand.value)
    copied.value = true
    toast.success(t('已复制安装命令'))
    window.setTimeout(() => (copied.value = false), 1800)
  } catch {
    toast.warning(t('复制失败，请手动选择命令文本复制'))
  }
}

function onRun(): void {
  if (setup.active || runningJobCount()) return
  void runSetup()
}

watch(
  () => setup.tail,
  async () => {
    await nextTick()
    if (logEl.value) logEl.value.scrollTop = logEl.value.scrollHeight
  },
)

onMounted(() => {
  // Refresh runtime info when opening settings (best effort; silent).
  if (props.variant === 'settings') void loadRuntime()
})
</script>

<template>
  <section class="rt-card card" :class="[variant, { danger: needsSetup }]">
    <div class="rt-head">
      <div class="rt-icon" :class="{ ok: pythonOk }">
        <span v-if="runtimeLoading || checking" class="spinner" />
        <AppIcon v-else :name="pythonOk ? 'check' : 'terminal'" :size="19" :stroke-width="2.2" />
      </div>
      <div class="rt-head-main">
        <div class="eyebrow">{{ variant === 'onboarding' ? t('FIRST RUN · 首次启动') : t('RUNTIME · 运行环境') }}</div>
        <h2 class="rt-title">{{ pythonOk ? t('本地运行环境已就绪') : t('安装 / 修复本地运行环境') }}</h2>
        <p class="rt-desc">
          <template v-if="pythonOk">
            {{ t('Python 与引擎环境已检测到；若模型仍缺失，点下方「缺失依赖」的「一键下载」补齐（安装脚本也会自动下载缺失模型）。') }}
          </template>
          <template v-else>
            {{ t('MusicCover Studio 的分离、音色转换、训练与导出依赖本机 Python、UVR、Applio 与 FFmpeg。') }}
            {{ t('点击「安装 / 修复运行环境」会调用安装脚本（需要网络），自动安装上述运行环境') }}<b>{{ t('并下载缺失模型（约 1.5 GB；RVC 预训练约 780 MB）') }}</b>{{ t('，首次较久，完成后自动重新检测。') }}
            {{ t('模型下载失败不影响运行环境，可在设置页「缺失依赖」重试；也可以按下方命令在终端手动执行。') }}
          </template>
        </p>
      </div>
      <div class="rt-badges">
        <span class="badge" :class="pythonOk ? 'badge-ok' : 'badge-danger'">
          <span class="dot" :class="pythonOk ? 'dot-ok' : 'dot-danger'" />
          {{ pythonOk ? t('Python 已就绪') : t('未检测到 Python') }}
        </span>
        <span v-if="!pythonOk || setup.state !== 'idle'" class="badge" :class="stateClass">
          <span v-if="setup.active" class="spinner" style="width: 10px; height: 10px" />
          {{ stateText }}
        </span>
      </div>
    </div>

    <div v-if="needsSetup && variant === 'onboarding'" class="rt-steps">
      <div class="rt-step">
        <span class="rts-num">1</span>
        <div><b>{{ t('安装运行环境并下载模型') }}</b><span>{{ t('Python + UVR 人声分离 + Applio (RVC) + FFmpeg + 自动下载缺失模型（约 1.5 GB；RVC 预训练约 780 MB），由安装脚本自动完成；模型下载失败不影响运行环境完成。') }}</span></div>
      </div>
      <div class="rt-step">
        <span class="rts-num">2</span>
        <div><b>{{ t('补齐模型资源（如仍有缺失）') }}</b><span>{{ t('安装脚本会自动下载；若仍有缺失或网络中断，可在「设置 → 缺失依赖」或提示框内「一键下载」补齐（支持重试与断点续传）。') }}</span></div>
      </div>
      <div class="rt-step">
        <span class="rts-num">3</span>
        <div><b>{{ t('开始制作') }}</b><span>{{ t('新建项目上传原唱，即可分离 → 换声 → 混音导出。') }}</span></div>
      </div>
    </div>

    <div v-if="rt" class="rt-facts">
      <div v-for="f in setupFacts" :key="f.label" class="rt-fact">
        <div class="rt-fact-label">{{ f.label }}</div>
        <div class="path-box">
          <div class="path-text" :class="{ empty: !f.value }">{{ f.value || f.empty }}</div>
          <button
            v-if="f.value"
            type="button"
            class="icon-btn btn-sm"
            :aria-label="t('复制 {label}', { label: f.label })"
            :title="t('复制路径')"
            @click="copyPath(f.value)"
          >
            <AppIcon name="copy" :size="12" />
          </button>
        </div>
      </div>
    </div>
    <div v-else-if="app.runtimeError" class="callout warn" style="margin-top: 4px">
      <AppIcon name="alert" :size="15" class="callout-icon" />
      <div class="callout-body">{{ t('读取运行环境信息失败：{err}。可重试检测，或按手动命令检查安装。', { err: tm(app.runtimeError) }) }}</div>
    </div>

    <div class="rt-actions">
      <button type="button" class="btn btn-primary" :disabled="setup.active || runtimeLoading || checking || runningJobCount() > 0" :title="runningJobCount() ? t('有后台任务正在运行或排队，请等待完成后再安装。') : t('安装 Python / UVR / Applio / FFmpeg 并自动下载缺失模型（约 1.5 GB；RVC 预训练约 780 MB）')" data-testid="runtime-setup-run" @click="onRun">
        <span v-if="setup.active" class="spinner" />
        <AppIcon v-else name="zap" :size="15" />
        {{ setup.active ? t('正在安装 / 修复…') : t('安装 / 修复运行环境') }}
      </button>
      <button type="button" class="btn" :disabled="checking || setup.active || runtimeLoading" @click="onRecheck">
        <span v-if="checking || runtimeLoading" class="spinner" />
        <AppIcon v-else name="refresh" :size="14" />
        {{ t('重新检测') }}
      </button>
      <button type="button" class="btn btn-ghost" :disabled="!pythonOk || checking" @click="() => { reloadBackend({ silent: false }) }">
        <AppIcon name="plug" :size="14" /> {{ t('重试连接后端') }}
      </button>
      <span class="rt-note"><AppIcon name="info" :size="12" /> {{ t('含自动下载缺失模型（约 1.5 GB；RVC 预训练约 780 MB）；模型下载失败不影响运行环境，可稍后一键重试；脚本日志见下方') }}</span>
    </div>

    <div v-if="setup.active || setup.state !== 'idle' || tail" class="rt-setup">
      <div class="rt-setup-head">
        <div class="row" style="gap: 7px">
          <span v-if="setup.active" class="spinner" style="width: 12px; height: 12px" />
          <span class="rt-setup-title">{{ t('安装进度') }}</span>
          <span class="badge" :class="stateClass">{{ stateText }}</span>
        </div>
        <span v-if="setup.startedAt" class="faint tiny">{{ t('开始于 {time}', { time: formatTimeAgo(new Date(setup.startedAt).toISOString()) }) }}</span>
      </div>
      <div v-if="setup.state === 'error'" class="callout danger" style="margin-top: 0">
        <AppIcon name="alert" :size="15" class="callout-icon" />
        <div class="callout-body">
          <div class="callout-title">{{ t('安装脚本执行失败') }}</div>
          <div>{{ setup.error ? tm(setup.error) : t('请查看下方日志；常见原因是网络受限、缺少 uv 或磁盘空间不足。也可在终端手动执行安装命令。') }}</div>
        </div>
      </div>
      <pre ref="logEl" class="setup-log" tabindex="0" :aria-label="t('安装日志')">{{ tail || t('等待安装脚本输出…') }}</pre>
    </div>

    <div class="rt-manual">
      <div class="rt-manual-head">
        <span class="rt-manual-title"><AppIcon name="terminal" :size="13" /> {{ t('手动安装命令') }}</span>
        <button type="button" class="btn btn-sm btn-ghost" @click="onCopy">
          <AppIcon :name="copied ? 'check' : 'copy'" :size="13" /> {{ copied ? t('已复制') : t('复制命令') }}
        </button>
      </div>
      <code class="manual-cmd" data-testid="setup-manual-command">{{ setupManualCommand }}</code>
      <div class="field-hint">
        {{ t('命令已含') }} <code class="inline-code">--with-models</code>{{ t('（Windows 为') }} <code class="inline-code">-WithModels</code>{{ t('），会自动下载缺失模型（约 1.5 GB；RVC 预训练约 780 MB）；模型下载失败不影响运行环境，可稍后在设置页一键重试。') }}
        {{ t('自动安装不可用或网络受限时，在仓库根目录（或打包应用的资源目录）执行上述命令；Windows 使用 PowerShell 脚本。') }}
        {{ t('详细说明见') }} <code class="inline-code">docs/INSTALL.md</code> {{ t('与') }} <code class="inline-code">docs/ELECTRON.md</code>{{ t('。') }}
      </div>
    </div>
  </section>
</template>

<style scoped>
.rt-card {
  padding: 18px 20px;
  display: flex;
  flex-direction: column;
  gap: 13px;
}

.rt-card.danger {
  border-color: rgba(255, 179, 0, 0.32);
  background: rgba(255, 179, 0, 0.08);
}

.rt-head {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  flex-wrap: wrap;
}

.rt-icon {
  width: 42px;
  height: 42px;
  border-radius: 8px;
  display: grid;
  place-items: center;
  flex: none;
  background: rgba(255, 179, 0, 0.14);
  border: 1px solid rgba(255, 179, 0, 0.32);
  color: #ffc94d;
}

.rt-icon.ok {
  background: var(--ok-soft);
  border-color: rgba(76, 217, 100, 0.32);
  color: #7be387;
}

.rt-head-main {
  flex: 1;
  min-width: 240px;
}

.rt-head .eyebrow {
  margin-bottom: 3px;
}

.rt-title {
  font-size: 17px;
  font-weight: 730;
  color: #fff;
  letter-spacing: -0.015em;
  line-height: 1.35;
}

.rt-desc {
  font-size: 12.5px;
  color: var(--muted);
  line-height: 1.7;
  margin-top: 4px;
  max-width: 760px;
}

.rt-badges {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  flex: none;
}

.rt-steps {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 9px;
}

.rt-step {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 10px 11px;
  border-radius: 8px;
  border: 1px solid var(--border);
  background: #1c1c1e;
}

.rts-num {
  width: 20px;
  height: 20px;
  border-radius: 6px;
  background: var(--accent-soft);
  border: 1px solid rgba(77, 163, 255, 0.34);
  color: #9ecbff;
  font-size: 11px;
  font-weight: 700;
  display: grid;
  place-items: center;
  flex: none;
  margin-top: 1px;
}

.rt-step b {
  display: block;
  font-size: 12px;
  color: var(--text);
  font-weight: 700;
  line-height: 1.45;
}

.rt-step span {
  display: block;
  font-size: 11px;
  color: var(--muted);
  line-height: 1.55;
  margin-top: 1px;
}

.rt-facts {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px 10px;
}

.rt-fact-label {
  font-size: 11px;
  font-weight: 650;
  color: var(--faint);
  margin-bottom: 3px;
  letter-spacing: 0.02em;
}

.rt-fact .path-box {
  padding: 6px 8px;
}

.rt-facts .rt-fact:nth-child(2) {
  grid-column: auto;
}

.rt-actions {
  display: flex;
  align-items: center;
  gap: 7px;
  flex-wrap: wrap;
}

.rt-note {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  color: var(--faint);
}

.rt-setup {
  display: flex;
  flex-direction: column;
  gap: 7px;
  padding: 11px 12px;
  border-radius: 8px;
  border: 1px solid rgba(77, 163, 255, 0.28);
  background: rgba(77, 163, 255, 0.06);
}

.rt-setup-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
}

.rt-setup-title {
  font-size: 12.5px;
  font-weight: 700;
  color: var(--text);
}

.setup-log {
  margin: 0;
  max-height: 190px;
  overflow: auto;
  border-radius: 9px;
  border: 1px solid var(--border);
  background: #1a1a1c;
  padding: 8px 10px;
  font-family: var(--mono);
  font-size: 11px;
  line-height: 1.62;
  color: #a8b3c7;
  white-space: pre-wrap;
  word-break: break-word;
  user-select: text;
}

.rt-manual {
  display: flex;
  flex-direction: column;
  gap: 5px;
  padding-top: 10px;
  border-top: 1px dashed var(--border);
}

.rt-manual-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.rt-manual-title {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 11.5px;
  font-weight: 700;
  color: var(--text-2);
}

.manual-cmd {
  display: block;
  padding: 8px 10px;
  border-radius: 9px;
  border: 1px solid var(--border);
  background: #1c1c1e;
  font-family: var(--mono);
  font-size: 11.5px;
  line-height: 1.55;
  color: #9ecbff;
  word-break: break-all;
  user-select: text;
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

@media (max-width: 900px) {
  .rt-steps {
    grid-template-columns: minmax(0, 1fr);
  }
  .rt-facts {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
