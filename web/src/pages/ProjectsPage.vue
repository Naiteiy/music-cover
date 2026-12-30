<script setup lang="ts">
/** 项目列表：仅展示非 ephemeral 的正式项目；空状态引导新建；支持打开/删除。 */
import { computed, ref } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import PageHeader from '@/components/PageHeader.vue'
import ProjectCard from '@/components/ProjectCard.vue'
import { call } from '@/lib/bridge'
import { t } from '@/lib/i18n'
import { confirmDialog } from '@/lib/confirm'
import { formatDuration, formatTimeAgo } from '@/lib/format'
import { runningJobCount } from '@/lib/job-center'
import {
  ephemeralProjects,
  hasBackend,
  isExported,
  navigateTo,
  needsSetup,
  realProjects,
  refreshState,
  state,
} from '@/lib/store'
import { toast } from '@/lib/toast'
import type { Project } from '@/lib/types'

const deleting = ref<string | null>(null)
const projects = computed(() => realProjects.value)
const tempCount = computed(() => ephemeralProjects.value.length)
const exportedCount = computed(() => projects.value.filter((p) => isExported(p.id)).length)
const convertedCount = computed(() => projects.value.filter((p) => (p.stems || []).some((s) => s.kind === 'converted')).length)

function openProject(p: Project): void {
  navigateTo('project-detail', { id: p.id })
}

async function onDelete(p: Project): Promise<void> {
  if (deleting.value) return
  if (runningJobCount() > 0) {
    toast.warning(t('有后台任务正在运行，请等待完成后再删除项目'))
    return
  }
  const ok = await confirmDialog({
    title: t('删除项目《{name}》？', { name: p.name }),
    message: t('将同时删除原曲、分离结果、转换结果和项目内导出文件，且无法恢复。\n\n项目：{name}\n{file} · {duration}\n{count} 条音轨 · 更新于 {time}', {
      name: p.name,
      file: p.source?.filename || t('原曲'),
      duration: formatDuration(p.source?.duration),
      count: (p.stems || []).length,
      time: formatTimeAgo(p.updated_at || p.created_at),
    }),
    confirmText: t('删除项目'),
    danger: true,
  })
  if (!ok) return
  deleting.value = p.id
  try {
    await call('delete_project', p.id)
    await refreshState({ silent: true, force: true })
    toast.success(t('已删除项目「{name}」', { name: p.name }))
  } catch {
    // 目录已移走但清理失败时，列表也需要反映真实状态。
    await refreshState({ silent: true, force: true })
  } finally {
    deleting.value = null
  }
}
</script>

<template>
  <div class="page-stack projects-page">
    <PageHeader
      :eyebrow="t('WORKSPACE · 项目')"
      :title="t('项目')"
      :desc="t('每首歌是一个项目：从导入原唱、分离人声、转换音色到混音导出，项目页按阶段串联整条制作流程。工具页的临时项目不会出现在这里。')"
    >
      <template #actions>
        <button type="button" class="btn" :title="t('清理工具页产生的临时项目')" @click="navigateTo('settings')">
          <AppIcon name="eraser" :size="14" /> {{ t('清理临时项目') }}
          <span v-if="tempCount" class="badge badge-warn" style="margin-left: 2px">{{ tempCount }}</span>
        </button>
        <button type="button" class="btn btn-primary" :disabled="!hasBackend" @click="navigateTo('project-new')">
          <AppIcon name="plus" :size="15" /> {{ t('新建项目') }}
        </button>
      </template>
    </PageHeader>

    <!-- backend / setup hints -->
    <div v-if="needsSetup" class="callout warn">
      <AppIcon name="zap" :size="16" class="callout-icon" />
      <div class="callout-body">
        <div class="callout-title">{{ t('运行环境尚未就绪') }}</div>
        <div>{{ t('当前无法导入或处理音频。请先到设置页安装 / 修复运行环境，完成后回到这里新建项目。') }}</div>
        <div style="margin-top: 7px">
          <button type="button" class="btn btn-sm btn-primary" @click="navigateTo('settings')"><AppIcon name="settings" :size="13" /> {{ t('前往设置安装') }}</button>
        </div>
      </div>
    </div>
    <div v-else-if="!hasBackend" class="callout danger">
      <AppIcon name="alert" :size="16" class="callout-icon" />
      <div class="callout-body">
        <div class="callout-title">{{ t('本地后端未就绪') }}</div>
        <div>{{ t('暂时无法读取项目列表；请到设置页查看运行环境或重试连接。') }}</div>
        <div style="margin-top: 7px">
          <button type="button" class="btn btn-sm" @click="navigateTo('settings')"><AppIcon name="settings" :size="13" /> {{ t('前往设置') }}</button>
        </div>
      </div>
    </div>

    <!-- summary strip -->
    <div v-if="projects.length" class="proj-summary" data-testid="projects-summary">
      <div class="ps-item"><AppIcon name="projects" :size="14" /> <b>{{ projects.length }}</b> {{ t('个项目') }}</div>
      <span class="ps-sep" />
      <div class="ps-item"><AppIcon name="wand" :size="14" /> <b>{{ convertedCount }}</b> {{ t('个已转换') }}</div>
      <span class="ps-sep" />
      <div class="ps-item"><AppIcon name="download" :size="14" /> <b>{{ exportedCount }}</b> {{ t('个已导出') }}</div>
      <span class="spacer" />
      <div v-if="tempCount" class="ps-temp">
        <AppIcon name="eraser" :size="13" /> {{ t('工具页另有 {n} 个临时项目（不在此列表）', { n: tempCount }) }}
        <button type="button" class="text-link" @click="navigateTo('settings')">{{ t('去清理') }}</button>
      </div>
    </div>

    <!-- project grid (full-width, equal-height rows) -->
    <div v-if="projects.length" class="project-grid" data-testid="projects-grid">
      <ProjectCard
        v-for="p in projects"
        :key="p.id"
        :project="p"
        :exported="isExported(p.id)"
        show-actions
        @open="openProject(p)"
        @delete="onDelete(p)"
      />
    </div>

    <!-- empty state -->
    <div v-else-if="hasBackend" class="card empty-card">
      <div class="empty">
        <div class="empty-icon"><AppIcon name="library" :size="28" /></div>
        <div class="empty-title">{{ t('还没有项目，从第一首歌开始吧') }}</div>
        <div class="empty-desc">
          {{ t('点击「新建项目」上传原唱文件（支持网易云 .ncm 自动解密，以及 mp3 / wav / flac / m4a 等格式）。') }}
          {{ t('创建后会自动进入项目页，按「分离 → 音色 → 混音」逐步完成翻唱制作。') }}
        </div>
        <div class="empty-actions">
          <button type="button" class="btn btn-primary btn-lg" @click="navigateTo('project-new')">
            <AppIcon name="plus" :size="16" /> {{ t('新建项目') }}
          </button>
          <button type="button" class="btn" @click="navigateTo('tool-separate')">
            <AppIcon name="separate" :size="14" /> {{ t('先试试独立分离台') }}
          </button>
          <button type="button" class="btn btn-ghost" @click="navigateTo('settings')">
            <AppIcon name="settings" :size="14" /> {{ t('检查运行环境') }}
          </button>
        </div>
        <div class="empty-tip"><AppIcon name="info" :size="12" /> {{ t('请仅导入你合法拥有的音频；.ncm 解密仅限个人合法获得的文件。') }}</div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.proj-summary {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  padding: 9px 12px;
  border-radius: 8px;
  border: 1px solid var(--border);
  background: #1c1c1e;
  font-size: 12px;
  color: var(--muted);
}

.ps-item {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}

.ps-item b {
  color: var(--text);
  font-weight: 700;
}

.ps-item svg {
  color: #6ab4ff;
}

.ps-sep {
  width: 1px;
  height: 14px;
  background: var(--border);
}

.ps-temp {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 11px;
  color: #ffc94d;
}

.ps-temp .text-link {
  margin-left: 2px;
}

/* full-width equal-height grid: equal-width columns, every row shares one track height */
.project-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  grid-auto-rows: 1fr;
  align-items: stretch;
  gap: 13px;
}

.project-grid > * {
  min-width: 0;
}

.project-grid :deep(.pcard) {
  height: 100%;
}

.empty-card {
  padding: 10px;
  min-height: 320px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.empty-card > .empty {
  width: 100%;
}

.empty-tip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  margin-top: 8px;
  font-size: 11px;
  color: var(--faint);
}

@media (max-width: 640px) {
  .project-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
