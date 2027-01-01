<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch, type Component } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import BrandMark from '@/components/BrandMark.vue'
import ConfirmDialog from '@/components/ConfirmDialog.vue'
import SidebarNav from '@/components/SidebarNav.vue'
import SystemBanner from '@/components/SystemBanner.vue'
import ToastHost from '@/components/ToastHost.vue'
import UpdateModal from '@/components/UpdateModal.vue'
import TopBar from '@/components/TopBar.vue'
import HomePage from '@/pages/HomePage.vue'
import NewProjectPage from '@/pages/NewProjectPage.vue'
import ProjectDetailPage from '@/pages/ProjectDetailPage.vue'
import ProjectsPage from '@/pages/ProjectsPage.vue'
import SettingsPage from '@/pages/SettingsPage.vue'
import ToolMixerPage from '@/pages/ToolMixerPage.vue'
import ToolSeparatePage from '@/pages/ToolSeparatePage.vue'
import ToolTrainPage from '@/pages/ToolTrainPage.vue'
import ToolVoicePage from '@/pages/ToolVoicePage.vue'
import { stopAudition } from '@/lib/audition'
import { t } from '@/lib/i18n'
import { bindUpdateProgress, scheduleStartupUpdateCheck } from '@/lib/updater'
import { closePanel, resetJobCenter, startJobCenter, stopJobCenter } from '@/lib/job-center'
import {
  app,
  bootApp,
  hasBackend,
  navigateTo,
  onHashChange,
  retryConnect,
  scrollMainToTop,
  setDocumentTitle,
  syncActiveProject,
  syncRouteFromHash,
} from '@/lib/store'
import type { RouteName } from '@/lib/router'

const PAGE_COMPONENTS: Record<RouteName, Component> = {
  home: HomePage,
  projects: ProjectsPage,
  'project-new': NewProjectPage,
  'project-detail': ProjectDetailPage,
  'tool-separate': ToolSeparatePage,
  'tool-voice': ToolVoicePage,
  'tool-train': ToolTrainPage,
  'tool-mixer': ToolMixerPage,
  settings: SettingsPage,
  'not-found': HomePage,
}

const pageComp = computed(() => PAGE_COMPONENTS[app.route.name] || HomePage)
const pageKey = computed(() => `${app.route.name}:${app.route.projectId || ''}:${app.route.stage || ''}`)
const isNotFound = computed(() => app.route.name === 'not-found')

const reconnecting = ref(false)

async function onReconnect(): Promise<void> {
  if (reconnecting.value) return
  reconnecting.value = true
  try {
    await bootApp()
    if (app.phase === 'ready') startJobCenter()
    bindUpdateProgress()
    scheduleStartupUpdateCheck(600)
  } finally {
    reconnecting.value = false
  }
}

watch(
  () => app.route,
  (r) => {
    setDocumentTitle()
    stopAudition()
    closePanel()
    scrollMainToTop()
    if (r.name === 'project-detail' && r.projectId && hasBackend.value) {
      void syncActiveProject(r.projectId)
    }
  },
  { deep: true },
)

watch(
  () => app.phase,
  (phase) => {
    if (phase === 'ready') startJobCenter()
    else resetJobCenter()
  },
)

onMounted(async () => {
  window.addEventListener('hashchange', onHashChange)
  syncRouteFromHash()
  setDocumentTitle()
  await bootApp()
  bindUpdateProgress()
  if (app.phase === 'ready') startJobCenter()
  scheduleStartupUpdateCheck()
})

onBeforeUnmount(() => {
  window.removeEventListener('hashchange', onHashChange)
  stopJobCenter()
  stopAudition()
})
</script>

<template>
  <div class="app-root">
    <div class="app-bg" aria-hidden="true" />

    <!-- connecting: Electron bridge / preload handshake -->
    <div v-if="app.phase === 'connecting'" class="splash">
      <div class="splash-card">
        <BrandMark :size="72" />
        <div class="splash-brand">MusicCover <span>Studio</span></div>
        <div class="splash-tag">{{ t('本地 AI 翻唱工作台') }} · v{{ app.versions?.app || app.state?.version || '0.2.8' }}</div>
        <div class="splash-loading">
          <span class="spinner" />
          <span>{{ t('正在连接桌面桥接与本地后端…') }}</span>
        </div>
        <div class="splash-hint">{{ t('首次启动需要探测运行环境与引擎状态，可能需要几秒，请稍候。') }}</div>
        <div class="splash-steps">
          <span>{{ t('新建项目') }}</span><i /><span>{{ t('分离人声') }}</span><i /><span>{{ t('音色转换') }}</span><i /><span>{{ t('混音导出') }}</span>
        </div>
      </div>
    </div>

    <!-- no Electron bridge (opened in a plain browser) -->
    <div v-else-if="app.phase === 'no-bridge'" class="splash">
      <div class="splash-card no-bridge">
        <div class="splash-logo warn"><AppIcon name="alert" :size="32" /></div>
        <div class="splash-brand">{{ t('未连接到桌面应用') }}</div>
        <div class="splash-tag">{{ t('MusicCover Studio v0.2.8 通过 Electron 桌面端运行；当前页面没有检测到') }} <code class="inline-code">window.musicCover</code> {{ t('桥接。') }}</div>
        <div class="no-bridge-help">
          <div class="nb-row">
            <span class="nb-num">1</span>
            <div>
              <b>{{ t('正常使用') }}</b>{{ t('：在仓库根目录执行') }} <code class="inline-code">npm run electron:dev</code> {{ t('启动桌面应用；打包版直接双击应用图标即可。') }}
            </div>
          </div>
          <div class="nb-row">
            <span class="nb-num">2</span>
            <div>
              <b>{{ t('界面预览 / 前端开发') }}</b>{{ t('：在') }} <code class="inline-code">web/</code> {{ t('目录执行') }} <code class="inline-code">bun install && bun run dev</code>{{ t('，使用 Mock 演示数据在浏览器中查看交互（不会进行真实音频处理）。') }}
            </div>
          </div>
          <div class="nb-row">
            <span class="nb-num">3</span>
            <div>
              <b>{{ t('刚启动桌面端？') }}</b>{{ t('预加载桥接可能还在注入，点击下方按钮重试即可。') }}
            </div>
          </div>
        </div>
        <div class="splash-actions">
          <button type="button" class="btn btn-primary btn-lg" :disabled="reconnecting" @click="onReconnect">
            <span v-if="reconnecting" class="spinner" />
            <AppIcon v-else name="refresh" :size="16" />
            {{ reconnecting ? t('正在重新连接…') : t('重新连接桌面桥接') }}
          </button>
        </div>
      </div>
    </div>

    <!-- main shell (also renders when Python runtime is missing → in-app setup onboarding) -->
    <template v-else>
      <TopBar />
      <div class="app-body">
        <SidebarNav />
        <main id="app-main" class="app-main" tabindex="-1">
          <div class="page-wrap">
            <SystemBanner />
            <div v-if="isNotFound" class="card card-pad not-found">
              <div class="empty">
                <div class="empty-icon warn"><AppIcon name="search" :size="24" /></div>
                <div class="empty-title">{{ t('页面不存在') }}</div>
                <div class="empty-desc">{{ t('链接可能已失效，或页面已被移动。可以回到首页或项目列表继续。') }}</div>
                <div class="empty-actions">
                  <button type="button" class="btn btn-primary" @click="navigateTo('home')"><AppIcon name="home" :size="15" /> {{ t('返回首页') }}</button>
                  <button type="button" class="btn" @click="navigateTo('projects')"><AppIcon name="projects" :size="14" /> {{ t('查看项目') }}</button>
                </div>
              </div>
            </div>
            <component :is="pageComp" v-else :key="pageKey" />
          </div>
        </main>
      </div>
    </template>

    <ToastHost />
    <ConfirmDialog />
    <UpdateModal />
  </div>
</template>

<style scoped>
.app-root {
  position: relative;
  min-height: 100vh;
  height: 100vh;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  background: var(--bg);
}

/* ------------------------------------------------------------ splash */

.splash {
  position: relative;
  z-index: 2;
  min-height: 100vh;
  display: grid;
  place-items: center;
  padding: 32px 20px;
}

.splash-card {
  width: min(560px, 100%);
  border-radius: 10px;
  border: 1px solid var(--border-strong);
  background: #232326;
  box-shadow: none;
  padding: 32px 32px 26px;
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 8px;
  animation: fadeUp 0.16s ease both;
}

.splash-card.no-bridge {
  width: min(640px, 100%);
  align-items: stretch;
  text-align: left;
  padding: 32px 32px 26px;
}

.splash-logo {
  width: 56px;
  height: 56px;
  border-radius: 10px;
  display: grid;
  place-items: center;
  color: #ff7a72;
  background: var(--danger-soft);
  border: 1px solid rgba(255, 69, 58, 0.35);
  margin-bottom: 8px;
}

.splash-logo.warn {
  background: var(--danger-soft);
}

.splash-brand {
  font-size: 22px;
  font-weight: 600;
  letter-spacing: -0.01em;
  color: var(--text);
  line-height: 1.35;
}

.splash-brand span {
  color: var(--muted);
  font-weight: 400;
}

.splash-tag {
  font-size: 12.5px;
  color: var(--muted);
  line-height: 1.65;
}

.splash-loading {
  display: flex;
  align-items: center;
  gap: 9px;
  margin-top: 16px;
  font-size: 13px;
  font-weight: 600;
  color: var(--text-2);
}

.splash-hint {
  font-size: 11.5px;
  color: var(--faint);
  line-height: 1.6;
}

.splash-steps {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  justify-content: center;
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px dashed var(--border);
  width: 100%;
  font-size: 11px;
  color: var(--faint);
}

.splash-steps i {
  width: 14px;
  height: 1px;
  background: var(--border-strong);
}

.splash-actions {
  display: flex;
  align-items: center;
  gap: 9px;
  flex-wrap: wrap;
  margin-top: 18px;
}

.no-bridge-help {
  display: flex;
  flex-direction: column;
  gap: 9px;
  margin-top: 16px;
  padding: 13px 14px;
  border-radius: 8px;
  border: 1px solid var(--border);
  background: #1c1c1e;
}

.nb-row {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  font-size: 12.5px;
  color: var(--muted);
  line-height: 1.65;
  text-align: left;
}

.nb-row b {
  color: var(--text);
  font-weight: 700;
}

.nb-num {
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

.inline-code {
  font-family: var(--mono);
  font-size: 11px;
  padding: 1px 5px;
  border-radius: 5px;
  background: rgba(77, 163, 255, 0.14);
  color: #9ecbff;
  border: 1px solid rgba(77, 163, 255, 0.24);
  white-space: nowrap;
}

/* ------------------------------------------------------------ shell */

.app-body {
  display: flex;
  flex: 1;
  min-height: 0;
  padding-top: var(--topbar-h);
}

.app-main {
  flex: 1;
  min-width: 0;
  height: 100%;
  overflow-y: auto;
  overflow-x: hidden;
  scroll-behavior: smooth;
  outline: none;
}

.page-wrap {
  width: 100%;
  max-width: 1280px;
  margin: 0 auto;
  padding: 18px 24px 48px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.not-found {
  padding: 14px;
}

.empty-icon.warn {
  color: #ffc94d;
  background: rgba(255, 179, 0, 0.08);
  border-color: rgba(255, 179, 0, 0.32);
}

@media (max-width: 1120px) {
  .page-wrap {
    padding: 14px 18px 40px;
  }
}

@media (max-width: 640px) {
  .page-wrap {
    padding: 12px 14px 40px;
  }
  .splash-card {
    padding: 28px 20px 24px;
  }
  .splash-card.no-bridge {
    padding: 24px 18px 20px;
  }
}
</style>
