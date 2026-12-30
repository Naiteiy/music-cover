<script setup lang="ts">
/**
 * Shared RVC model library + checkpoint picker (v0.2).
 * - Every checkpoint can be auditioned (`checkpoint_audio`), generated (`preview_checkpoints`),
 *   and set active (`set_active_checkpoint`).
 * - `selectable` adds radio selection of model+checkpoint (used by project voice stage & tool voice).
 * - `allowImport` adds the "导入模型" entry + ImportModelModal (all three entry points: train page,
 *   voice tool, project voice stage — they all render this component).
 * - `allowDelete` / `allowUse` enable delete + "用它去转换" (train page).
 */
import { computed, onMounted, ref, watch } from 'vue'
import AppIcon from './AppIcon.vue'
import ImportModelModal from './ImportModelModal.vue'
import JobProgress from './JobProgress.vue'
import {
  activeCheckpoint,
  findCheckpoint,
  findModel,
  incompleteModels,
  modelHasUsableCheckpoint,
  usableModels,
} from '@/lib/derived'
import { call } from '@/lib/bridge'
import { confirmDialog } from '@/lib/confirm'
import { formatDateTime, formatTimeAgo } from '@/lib/format'
import { t, tm } from '@/lib/i18n'
import {
  checkpointAuditionKey,
  isAuditionLoading,
  isAuditionPaused,
  isAuditionPlaying,
  stopAudition,
  toggleCheckpointAudition,
} from '@/lib/audition'
import { navigateTo, refreshState, state } from '@/lib/store'
import { toast } from '@/lib/toast'
import { useTaskRunner } from '@/lib/use-task-runner'
import type { Checkpoint, Model } from '@/lib/types'

export interface ModelSelection {
  modelId: string
  checkpointId: string
}

interface PreviewRef {
  project_id?: string
  stem_id?: string
  path?: string
}

const props = withDefaults(
  defineProps<{
    selectable?: boolean
    modelValue?: ModelSelection | null
    highlightModelId?: string | null
    allowDelete?: boolean
    allowUse?: boolean
    allowImport?: boolean
    busy?: boolean
    previewRef?: PreviewRef | null
    compact?: boolean
    title?: string
    showToolbar?: boolean
    preferModelId?: string | null
  }>(),
  {
    selectable: true,
    modelValue: null,
    highlightModelId: null,
    allowDelete: false,
    allowUse: false,
    allowImport: true,
    busy: false,
    previewRef: null,
    compact: false,
    title: '',
    showToolbar: true,
    preferModelId: null,
  },
)

const emit = defineEmits<{
  (e: 'update:modelValue', value: ModelSelection | null): void
  (e: 'use-model', model: Model): void
  (e: 'changed'): void
}>()

const allModels = computed<Model[]>(() => state.value.models || [])
const usable = computed<Model[]>(() => usableModels(state.value))
const incomplete = computed<Model[]>(() => incompleteModels(state.value))
const totalCheckpoints = computed(() => usable.value.reduce((n, m) => n + m.checkpoints.length, 0))

const previewTarget = ref<string | null>(null)
const activeBusyKey = ref<string | null>(null)
const importOpen = ref(false)

const previewRunner = useTaskRunner({
  task: 'preview_checkpoints',
  projectId: () => props.previewRef?.project_id,
  onDone(job) {
    previewTarget.value = null
    const res = (job.result || {}) as { previews?: unknown[] }
    const n = Array.isArray(res.previews) ? res.previews.length : 0
    toast.success(
      n > 0 ? t('已生成 {n} 个保存点试听', { n }) : t('试听已是最新'),
      n > 0 ? t('现在可以逐个试听并设为当前') : '',
    )
    emit('changed')
  },
  onError() {
    previewTarget.value = null
  },
})

const previewing = computed(() => previewRunner.isBusy.value)
const previewJob = computed(() => previewRunner.job.value)

/* ------------------------------------------------------------ selection */

function isSelected(model: Model, cp: Checkpoint): boolean {
  return !!props.modelValue && props.modelValue.modelId === model.id && props.modelValue.checkpointId === cp.id
}

function isModelSelected(model: Model): boolean {
  return !!props.modelValue && props.modelValue.modelId === model.id
}

function selectionFor(model: Model | undefined | null): ModelSelection | null {
  if (!model || !modelHasUsableCheckpoint(model)) return null
  const cp = activeCheckpoint(model) || model.checkpoints[0]
  return cp ? { modelId: model.id, checkpointId: cp.id } : null
}

function defaultSelection(): ModelSelection | null {
  const preferred = props.preferModelId ? usable.value.find((m) => m.id === props.preferModelId) : null
  return selectionFor(preferred || usable.value[0])
}

function ensureSelection(): void {
  if (!props.selectable) return
  const cur = props.modelValue
  if (cur) {
    const m = findModel(state.value, cur.modelId)
    if (m && m.checkpoints.some((c) => c.id === cur.checkpointId)) return
  }
  const def = defaultSelection()
  if (def) {
    if (!cur || cur.modelId !== def.modelId || cur.checkpointId !== def.checkpointId) {
      emit('update:modelValue', def)
    }
  } else if (cur) {
    emit('update:modelValue', null)
  }
}

watch(
  () => usable.value.map((m) => `${m.id}:${m.active_checkpoint_id || ''}:${m.checkpoints.map((c) => c.id).join(',')}`).join('|'),
  () => ensureSelection(),
  { immediate: true },
)

watch(
  () => props.modelValue,
  () => {
    if (props.selectable) ensureSelection()
  },
)

function selectCheckpoint(model: Model, cp: Checkpoint): void {
  if (!props.selectable || props.busy) return
  emit('update:modelValue', { modelId: model.id, checkpointId: cp.id })
}

function selectModel(model: Model): void {
  if (!props.selectable || props.busy || !modelHasUsableCheckpoint(model)) return
  if (isModelSelected(model)) return
  const cp = activeCheckpoint(model) || model.checkpoints[0]
  if (cp) emit('update:modelValue', { modelId: model.id, checkpointId: cp.id })
}

/* ------------------------------------------------------------ audition & actions */

function keyOf(model: Model, cp: Checkpoint): string {
  return checkpointAuditionKey(model.id, cp.id)
}

function playing(model: Model, cp: Checkpoint): boolean {
  return isAuditionPlaying(keyOf(model, cp))
}
function loading(model: Model, cp: Checkpoint): boolean {
  return isAuditionLoading(keyOf(model, cp))
}
function paused(model: Model, cp: Checkpoint): boolean {
  return isAuditionPaused(keyOf(model, cp))
}

function playCheckpoint(model: Model, cp: Checkpoint): void {
  if (!cp.preview_rel) return
  void toggleCheckpointAudition(model.id, cp.id, `${model.name} · ${cp.label}`)
}

function previewParams(modelId: string, refOverride?: PreviewRef): Record<string, unknown> {
  const params: Record<string, unknown> = { model_id: modelId }
  const ref = refOverride ?? props.previewRef
  if (ref) {
    if (ref.project_id && ref.stem_id) {
      params.project_id = ref.project_id
      params.stem_id = ref.stem_id
    }
    if (ref.path) {
      params.path = ref.path
      // 导入模型后自动生成试听时使用指定文件，但仍属于当前项目。
      if (props.previewRef?.project_id) params.project_id = props.previewRef.project_id
    }
  }
  return params
}

async function generatePreviews(model: Model, refOverride?: PreviewRef): Promise<void> {
  if (props.busy) {
    toast.warning(t('当前有任务进行中，请等待完成后再生成试听'))
    return
  }
  if (previewing.value) {
    toast.info(t('正在生成试听，请稍候'))
    return
  }
  stopAudition()
  previewTarget.value = model.id
  const id = await previewRunner.submit(previewParams(model.id, refOverride))
  if (!id) previewTarget.value = null
}

async function setActive(model: Model, cp: Checkpoint): Promise<void> {
  if (props.busy) {
    toast.warning(t('当前有转换/训练任务进行中，请等待完成后再切换保存点'))
    return
  }
  if (model.active_checkpoint_id === cp.id) return
  const key = `${model.id}:${cp.id}`
  if (activeBusyKey.value) return
  activeBusyKey.value = key
  try {
    await call('set_active_checkpoint', model.id, cp.id)
    await refreshState({ silent: true, force: true })
    toast.success(t('已将「{label}」设为当前保存点', { label: cp.label }), t('转换时选择「{name}」会默认使用它', { name: model.name }))
    if (props.selectable) emit('update:modelValue', { modelId: model.id, checkpointId: cp.id })
    emit('changed')
  } catch {
    /* call() already toasted */
  } finally {
    activeBusyKey.value = null
  }
}

async function deleteModel(model: Model): Promise<void> {
  if (props.busy) {
    toast.warning(t('任务运行中，暂不能删除模型'))
    return
  }
  const ok = await confirmDialog({
    title: t('删除模型《{name}》？', { name: model.name }),
    message: t('将删除该模型目录下的全部保存点、索引与试听音频，且无法恢复。\n\n已转换到项目/工具结果里的音频不受影响，仍可播放与导出。\n\n保存点：{n} 个', {
      n: model.checkpoints.length,
    }),
    confirmText: t('删除模型'),
    danger: true,
  })
  if (!ok) return
  stopAudition()
  try {
    await call('delete_model', model.id)
    await refreshState({ silent: true, force: true })
    toast.success(t('已删除模型「{name}」', { name: model.name }))
    emit('changed')
    if (props.selectable) {
      // Re-pick a default in case the selected model was removed.
      const cur = props.modelValue
      if (!cur || cur.modelId === model.id) {
        if (usable.value.some((m) => m.id === cur?.modelId)) return
        const def = defaultSelection()
        if (!def) emit('update:modelValue', null)
      }
    }
  } catch {
    /* call() already toasted */
  }
}

function useForConvert(model: Model): void {
  emit('use-model', model)
}

/* ------------------------------------------------------------ import */

function openImport(): void {
  if (props.busy) {
    toast.warning(t('当前有任务进行中，请等待完成后再导入模型'))
    return
  }
  importOpen.value = true
}

async function onImported(payload: { modelId: string; referencePath: string | null }): Promise<void> {
  emit('changed')
  // State was refreshed by the import runner before this callback; pick the new model.
  let model = findModel(state.value, payload.modelId)
  if (!model) {
    await refreshState({ silent: true, force: true })
    model = findModel(state.value, payload.modelId)
  }
  if (model && props.selectable) {
    const cp = activeCheckpoint(model) || model.checkpoints[0]
    if (cp) emit('update:modelValue', { modelId: model.id, checkpointId: cp.id })
  }
  if (model && payload.referencePath) {
    // `import_model` auto-generates previews when a reference_path is supplied (auto_preview default).
    // Only chain `preview_checkpoints` when some checkpoint still lacks a preview (safe no-op otherwise).
    const missing = model.checkpoints.some((c) => !c.preview_rel)
    if (missing) {
      window.setTimeout(() => {
        void generatePreviews(model as Model, { path: payload.referencePath as string })
      }, 120)
    }
  }
}

/* ------------------------------------------------------------ lifecycle */

watch(
  () => props.previewRef,
  () => {
    /* dynamic ref (e.g. selected source stem) is read at submit time */
  },
)

onMounted(() => {
  void previewRunner.resume()
})
</script>

<template>
  <div class="model-library" :class="{ compact }">
    <div v-if="showToolbar" class="ml-toolbar">
      <div class="ml-summary">
        <span class="ml-summary-title"><AppIcon name="disc" :size="14" /> {{ title || t('模型库') }}</span>
        <span class="ml-count">{{ t('{n} 个可用模型', { n: usable.length }) }}</span>
        <span class="ml-count">{{ t('{n} 个保存点', { n: totalCheckpoints }) }}</span>
        <span v-if="incomplete.length" class="badge badge-warn">{{ t('{n} 个无可用保存点', { n: incomplete.length }) }}</span>
      </div>
      <div class="ml-toolbar-actions">
        <slot name="toolbar" />
        <button
          v-if="allowImport"
          type="button"
          class="btn btn-sm"
          :disabled="busy"
          :title="busy ? t('任务运行中，暂不能导入模型') : t('导入自己的 RVC 模型（.pth / .index / 参考音频）')"
          @click="openImport"
        >
          <AppIcon name="upload" :size="13" /> {{ t('导入模型') }}
        </button>
      </div>
    </div>

    <JobProgress
      v-if="previewJob && (previewing || previewJob.status === 'error')"
      :job="previewJob"
      :title="t('生成保存点试听')"
      compact
    />

    <div v-if="!usable.length && !incomplete.length" class="ml-empty">
      <slot name="empty" :open-import="openImport">
        <div class="ml-empty-icon"><AppIcon name="rvc" :size="22" /></div>
        <div class="ml-empty-title">{{ t('还没有可用的 RVC 音色模型') }}</div>
        <div class="ml-empty-desc">
          {{ t('先训练一个专属音色，或导入你已有的 RVC 模型（.pth）；导入/训练完成后，每个保存点都可以在这里试听并设为当前。') }}
        </div>
        <div class="ml-empty-actions">
          <button type="button" class="btn btn-primary" @click="navigateTo('tool-train')">
            <AppIcon name="train" :size="15" /> {{ t('去人声训练') }}
          </button>
          <button v-if="allowImport" type="button" class="btn" @click="openImport">
            <AppIcon name="upload" :size="14" /> {{ t('导入已有模型') }}
          </button>
        </div>
      </slot>
    </div>

    <div v-else class="ml-list">
      <article
        v-for="m in allModels"
        :key="m.id"
        class="ml-model"
        :class="{
          selected: selectable && isModelSelected(m),
          highlighted: highlightModelId === m.id,
          incomplete: !modelHasUsableCheckpoint(m),
          disabled: busy,
        }"
      >
        <div class="ml-head" :class="{ clickable: selectable && modelHasUsableCheckpoint(m) }" @click="selectModel(m)">
          <div class="ml-avatar" :class="{ external: m.source !== 'trained' }">
            <AppIcon :name="m.source === 'trained' ? 'train' : 'fileAudio'" :size="18" />
          </div>
          <div class="ml-info">
            <div class="ml-title-row">
              <h3 class="ml-name" :title="m.name">{{ m.name }}</h3>
              <span class="badge" :class="m.source === 'trained' ? 'badge-accent' : 'badge-neutral'">
                {{ m.source === 'trained' ? t('自训练') : t('已导入') }}
              </span>
              <span v-if="!modelHasUsableCheckpoint(m)" class="badge badge-warn">{{ t('无可用保存点') }}</span>
              <span v-if="highlightModelId === m.id" class="badge badge-ok"><AppIcon name="sparkles" :size="11" /> {{ t('刚生成') }}</span>
              <span v-if="selectable && isModelSelected(m)" class="badge badge-accent"><AppIcon name="check" :size="11" /> {{ t('已选') }}</span>
              <span v-if="activeCheckpoint(m) && selectable && isModelSelected(m)" class="badge badge-neutral">{{ t('当前 {label}', { label: activeCheckpoint(m)?.label || '' }) }}</span>
            </div>
            <div class="ml-meta">
              <span><AppIcon name="sparkles" :size="11" /> {{ t('{n} 个保存点', { n: m.checkpoints.length }) }}</span>
              <span v-if="activeCheckpoint(m)"><AppIcon name="check" :size="11" /> {{ t('默认：{label}', { label: activeCheckpoint(m)?.label || '' }) }}</span>
              <span v-if="m.index_rel"><AppIcon name="layers" :size="11" /> {{ t('含索引') }}</span>
              <span v-if="m.params?.sample_rate">{{ m.params.sample_rate }} Hz</span>
              <span v-if="m.params?.f0_method">F0 {{ m.params.f0_method }}</span>
              <span :title="formatDateTime(m.created_at)">{{ formatTimeAgo(m.created_at) }}</span>
            </div>
          </div>
          <div class="ml-head-actions" @click.stop>
            <button
              v-if="allowUse"
              type="button"
              class="btn btn-sm btn-primary"
              :disabled="busy || !modelHasUsableCheckpoint(m)"
              :title="t('用这个模型去转换音色')"
              @click="useForConvert(m)"
            >
              <AppIcon name="wand" :size="13" /> {{ t('用它去转换') }}
            </button>
            <button
              v-if="allowDelete"
              type="button"
              class="icon-btn danger btn-sm"
              :disabled="busy"
              :aria-label="t('删除模型 {name}', { name: m.name })"
              :title="busy ? t('任务运行中，暂不能删除模型') : t('删除模型')"
              @click="deleteModel(m)"
            >
              <AppIcon name="trash" :size="14" />
            </button>
          </div>
        </div>

        <div v-if="m.checkpoints.length" class="ml-cps">
          <div
            v-for="cp in m.checkpoints"
            :key="cp.id"
            class="ml-cp"
            :class="{ active: cp.id === m.active_checkpoint_id, selected: selectable && isSelected(m, cp) }"
          >
            <label v-if="selectable" class="ml-radio-wrap" :title="t('选择 {label}', { label: cp.label })">
              <input
                type="radio"
                class="ml-radio"
                name="ml-checkpoint"
                :checked="isSelected(m, cp)"
                :disabled="busy"
                :aria-label="t('选择 {name} · {label}', { name: m.name, label: cp.label })"
                @change="selectCheckpoint(m, cp)"
              />
            </label>
            <span v-else class="ml-radio-dot" :class="{ on: cp.id === m.active_checkpoint_id }" aria-hidden="true" />

            <div class="ml-cp-info">
              <div class="ml-cp-title-row">
                <button
                  v-if="selectable"
                  type="button"
                  class="ml-cp-label-btn"
                  :disabled="busy"
                  :title="t('选择 {name} · {label}', { name: m.name, label: cp.label })"
                  @click="selectCheckpoint(m, cp)"
                >
                  {{ cp.label }}
                </button>
                <span v-else class="ml-cp-label">{{ cp.label }}</span>
                <span v-if="cp.id === m.active_checkpoint_id" class="badge badge-accent">{{ t('当前') }}</span>
                <span v-if="selectable && isSelected(m, cp)" class="badge badge-info">{{ t('已选') }}</span>
                <span v-if="!cp.preview_rel" class="badge badge-neutral">{{ t('暂无试听') }}</span>
              </div>
              <div class="ml-cp-sub">
                <span v-if="cp.filename" class="mono ml-cp-file" :title="cp.filename">{{ cp.filename }}</span>
                <span v-if="cp.preview_duration" class="ml-cp-dur">{{ t('试听约 {n} 秒', { n: Math.round(cp.preview_duration) }) }}</span>
                <span v-if="cp.epoch != null" class="ml-cp-dur">{{ t('第 {n} 轮', { n: cp.epoch }) }}</span>
              </div>
            </div>

            <div class="ml-cp-actions">
              <button
                v-if="cp.preview_rel"
                type="button"
                class="btn btn-sm"
                :class="{ 'btn-primary': playing(m, cp) }"
                :aria-label="t('{action} {name} {label}', { action: playing(m, cp) ? t('暂停') : t('试听'), name: m.name, label: cp.label })"
                :title="t('试听该保存点')"
                @click="playCheckpoint(m, cp)"
              >
                <span v-if="loading(m, cp)" class="spinner" />
                <AppIcon v-else :name="playing(m, cp) ? 'pause' : 'play'" :size="12" />
                {{ loading(m, cp) ? t('加载中') : playing(m, cp) ? t('暂停') : paused(m, cp) ? t('继续') : t('试听') }}
              </button>
              <button
                v-else
                type="button"
                class="btn btn-sm"
                :disabled="busy || previewing"
                :title="previewing ? t('正在生成试听…') : t('为该保存点生成 12 秒试听（优先用当前选中的源人声作参考）')"
                @click="generatePreviews(m)"
              >
                <span v-if="previewTarget === m.id && previewing" class="spinner" />
                <AppIcon v-else name="sparkles" :size="12" />
                {{ previewTarget === m.id && previewing ? t('生成中…') : t('生成试听') }}
              </button>
              <button
                type="button"
                class="btn btn-sm"
                :class="cp.id === m.active_checkpoint_id ? 'btn-outline' : 'btn-primary'"
                :disabled="busy || cp.id === m.active_checkpoint_id || activeBusyKey === `${m.id}:${cp.id}`"
                :title="cp.id === m.active_checkpoint_id ? t('已是当前保存点') : t('设为当前保存点（转换时默认使用）')"
                @click="setActive(m, cp)"
              >
                <span v-if="activeBusyKey === `${m.id}:${cp.id}`" class="spinner" />
                <AppIcon v-else-if="cp.id === m.active_checkpoint_id" name="check" :size="12" />
                {{ cp.id === m.active_checkpoint_id ? t('已设为当前') : t('设为当前') }}
              </button>
            </div>
          </div>
        </div>

        <div v-else class="ml-cp-empty">
          <AppIcon name="info" :size="14" />
          {{ t('该模型目录里没有可推理的保存点（G_ / D_ 是续训断点，不会被列出）。可重新训练，或删除后导入包含') }}
          <code class="inline-code">.pth</code>{{ t('的模型。') }}
        </div>
      </article>
    </div>

    <div v-if="selectable && usable.length" class="ml-foot">
      <AppIcon name="info" :size="12" />
      {{ t('选择保存点（单选）即确定本次转换使用的模型与保存点；「设为当前」会持久化为该模型的默认保存点。') }}
      <template v-if="allowImport">{{ t('没有合适的音色？可点击「导入模型」导入自己的 RVC 模型，或去人声训练新音色。') }}</template>
    </div>

    <ImportModelModal :open="importOpen" @close="importOpen = false" @imported="onImported" />
  </div>
</template>

<style scoped>
.model-library {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.ml-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
}

.ml-summary {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.ml-summary-title {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 12.5px;
  font-weight: 700;
  color: var(--text);
}

.ml-count {
  font-size: 11px;
  color: var(--muted);
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 99px;
  padding: 1px 7px;
  white-space: nowrap;
}

.ml-toolbar-actions {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.ml-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 7px;
  padding: 26px 18px;
  border-radius: 8px;
  border: 1px dashed var(--border-strong);
  background: #1c1c1e;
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
  max-width: 420px;
}

.ml-empty-actions {
  display: flex;
  align-items: center;
  gap: 7px;
  flex-wrap: wrap;
  justify-content: center;
  margin-top: 6px;
}

/* v0.2.2: full-width equal-height grid (2 columns on wide pages; 1 column on narrow). */
.ml-list {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(460px, 1fr));
  gap: 10px;
  align-items: stretch;
}

.ml-list > .ml-model {
  height: 100%;
}

@media (max-width: 900px) {
  .ml-list {
    grid-template-columns: minmax(0, 1fr);
  }
}

.ml-model {
  border-radius: 8px;
  border: 1px solid var(--border);
  background: #1c1c1e;
  padding: 10px 11px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  transition: border-color 0.18s ease, background 0.18s ease, box-shadow 0.18s ease;
}

.ml-model.selected {
  border-color: rgba(77, 163, 255, 0.56);
  background: #2a2a2d;
  box-shadow: none;
}

.ml-model.highlighted {
  border-color: rgba(76, 217, 100, 0.52);
  box-shadow: none;
}

.ml-model.incomplete {
  border-style: dashed;
}

.ml-head {
  display: flex;
  align-items: flex-start;
  gap: 9px;
}

.ml-head.clickable {
  cursor: pointer;
}

.ml-avatar {
  width: 36px;
  height: 36px;
  border-radius: 10px;
  display: grid;
  place-items: center;
  flex: none;
  color: #fff;
  background: var(--accent-grad);
  box-shadow: none;
}

.ml-avatar.external {
  background: #3a3a3d;
  color: #c7c7cc;
  box-shadow: none;
}

.ml-info {
  flex: 1;
  min-width: 0;
}

.ml-title-row {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.ml-name {
  font-size: 14px;
  font-weight: 720;
  color: #fff;
  letter-spacing: -0.01em;
  line-height: 1.4;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 100%;
}

.ml-meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 3px 10px;
  margin-top: 3px;
  font-size: 11px;
  color: var(--muted);
  font-variant-numeric: tabular-nums;
}

.ml-meta > span {
  display: inline-flex;
  align-items: center;
  gap: 3px;
}

.ml-head-actions {
  display: flex;
  align-items: center;
  gap: 5px;
  flex: none;
}

.ml-cps {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.ml-cp {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 7px 8px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: #1c1c1e;
  transition: border-color 0.15s ease, background 0.15s ease;
  flex-wrap: wrap;
}

.ml-cp:hover {
  border-color: var(--border-strong);
}

.ml-cp.active {
  border-color: rgba(77, 163, 255, 0.42);
  background: #2f3034;
}

.ml-cp.selected {
  border-color: rgba(77, 163, 255, 0.62);
  background: #2f3034;
}

.ml-radio-wrap {
  display: inline-grid;
  place-items: center;
  flex: none;
  cursor: pointer;
  padding: 2px;
}

.ml-radio {
  width: 15px;
  height: 15px;
  accent-color: #4da3ff;
  margin: 0;
  cursor: pointer;
}

.ml-radio-dot {
  width: 13px;
  height: 13px;
  border-radius: 50%;
  border: 2px solid var(--border-strong);
  flex: none;
  position: relative;
  margin: 0 2px;
}

.ml-radio-dot.on {
  border-color: #6ab4ff;
}

.ml-radio-dot.on::after {
  content: '';
  position: absolute;
  inset: 2px;
  border-radius: 50%;
  background: var(--accent-grad);
}

.ml-cp-info {
  flex: 1;
  min-width: 0;
}

.ml-cp-title-row {
  display: flex;
  align-items: center;
  gap: 5px;
  flex-wrap: wrap;
}

.ml-cp-label {
  font-size: 12.5px;
  font-weight: 700;
  color: var(--text);
}

.ml-cp-label-btn {
  border: none;
  background: transparent;
  padding: 1px 3px;
  margin: -1px -3px;
  border-radius: 6px;
  font-family: inherit;
  font-size: 12.5px;
  font-weight: 700;
  color: var(--text);
  cursor: pointer;
}

.ml-cp-label-btn:hover:not(:disabled) {
  color: #fff;
  background: rgba(77, 163, 255, 0.16);
}

.ml-cp-label-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.ml-cp-sub {
  display: flex;
  align-items: center;
  gap: 7px;
  flex-wrap: wrap;
  margin-top: 2px;
  font-size: 11px;
  color: var(--faint);
}

.ml-cp-file {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 240px;
}

.ml-cp-dur {
  color: var(--faint);
}

.ml-cp-actions {
  display: flex;
  align-items: center;
  gap: 5px;
  flex-wrap: wrap;
  flex: none;
}

.ml-cp-empty {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  padding: 9px 10px;
  border-radius: 10px;
  border: 1px dashed var(--border);
  background: #1c1c1e;
  font-size: 11.5px;
  color: var(--muted);
  line-height: 1.6;
}

.ml-cp-empty svg {
  flex: none;
  margin-top: 2px;
}

.ml-foot {
  display: flex;
  align-items: flex-start;
  gap: 5px;
  font-size: 11px;
  color: var(--faint);
  line-height: 1.55;
}

.ml-foot svg {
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

.compact .ml-model {
  padding: 8px 9px;
}

@media (max-width: 720px) {
  .ml-cp-actions {
    width: 100%;
    padding-left: 26px;
  }
  .ml-head {
    flex-wrap: wrap;
  }
  .ml-head-actions {
    width: 100%;
    justify-content: flex-end;
  }
}
</style>
