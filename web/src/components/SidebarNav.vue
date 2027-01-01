<script setup lang="ts">
/** Left navigation: 工作区 (首页 / 项目) · 工具 (4) · 底部 设置 + 运行环境状态. */
import { computed } from 'vue'
import AppIcon from './AppIcon.vue'
import { routePath } from '@/lib/router'
import { depsForModule, engineIssues } from '@/lib/derived'
import {
  app,
  hasBackend,
  NAV_ITEMS,
  navigateTo,
  needsSetup,
  realProjects,
  state,
  TOOL_NAV,
  ephemeralProjects,
} from '@/lib/store'
import { t } from '@/lib/i18n'
import { jobCenter, runningJobCount } from '@/lib/job-center'

const activeKey = computed(() => app.route.name)
const running = computed(() => runningJobCount())

function isActive(key: string, routeName: string): boolean {
  const r = app.route.name
  if (routeName === 'home') return r === 'home'
  if (routeName === 'projects') return r === 'projects' || r === 'project-new' || r === 'project-detail'
  return r === routeName
}

const projectCount = computed(() => realProjects.value.length)
const modelCount = computed(() => state.value.models.length)
const tempCount = computed(() => ephemeralProjects.value.length)

function badgeFor(key: string): string {
  if (key === 'projects') return projectCount.value ? String(projectCount.value) : ''
  if (key === 'tool-train') return modelCount.value ? String(modelCount.value) : ''
  return ''
}

const envState = computed<{ cls: 'ok' | 'warn' | 'danger'; text: string; sub: string }>(() => {
  if (needsSetup.value) return { cls: 'danger', text: t('运行环境未就绪'), sub: t('未检测到 Python') }
  if (!hasBackend.value) return { cls: 'danger', text: t('后端未连接'), sub: t('请检查运行环境') }
  const issues = engineIssues(state.value)
  const depCount = state.value.deps.length
  const diarDeps = depsForModule(state.value, 'diarization').length
  const uvrOk = !!state.value.engines?.uvr?.ok
  const rvcOk = !!state.value.engines?.rvc?.ok
  const diarOk = !!state.value.engines?.diarization?.ok && diarDeps === 0
  if (!issues.length && !depCount) return { cls: 'ok', text: t('引擎就绪'), sub: t('UVR · RVC · 多人声') }
  if (depCount) return { cls: 'warn', text: t('缺 {n} 项依赖', { n: depCount }), sub: t('可在设置一键下载') }
  if (!uvrOk || !rvcOk) return { cls: 'warn', text: t('部分引擎未就绪'), sub: t('点击查看设置') }
  if (!diarOk) return { cls: 'warn', text: t('多人声不可用'), sub: t('仍可使用单人声') }
  return { cls: 'warn', text: t('{n} 项待处理', { n: issues.length }), sub: t('点击查看设置') }
})

const engineDots = computed(() => {
  const e = state.value.engines
  const diarDeps = depsForModule(state.value, 'diarization').length
  return [
    { key: 'uvr', label: 'UVR', ok: !!e?.uvr?.ok },
    { key: 'rvc', label: 'RVC', ok: !!e?.rvc?.ok },
    { key: 'diar', label: t('多人声'), ok: !!e?.diarization?.ok && diarDeps === 0 },
  ]
})

function go(route: Parameters<typeof routePath>[0]): void {
  navigateTo(route)
}
void jobCenter
void running
void engineDots
void go
</script>

<template>
  <aside class="sidebar" :aria-label="t('侧边导航')">
    <nav class="sb-scroll">
      <div class="sb-group">
        <div class="sb-label">{{ t('工作区') }}</div>
        <a
          v-for="item in NAV_ITEMS"
          :key="item.key"
          class="sb-item"
          :class="{ active: isActive(item.key, item.route) }"
          :href="`#${routePath(item.route)}`"
          :title="item.desc"
          :aria-current="isActive(item.key, item.route) ? 'page' : undefined"
          @click.prevent="navigateTo(item.route)"
        >
          <span class="sb-icon"><AppIcon :name="item.icon" :size="18" /></span>
          <span class="sb-text">{{ item.label }}</span>
          <span v-if="badgeFor(item.key)" class="sb-count">{{ badgeFor(item.key) }}</span>
        </a>
      </div>

      <div class="sb-group">
        <div class="sb-label">{{ t('工具') }}</div>
        <a
          v-for="item in TOOL_NAV"
          :key="item.key"
          class="sb-item"
          :class="{ active: isActive(item.key, item.route) }"
          :href="`#${routePath(item.route)}`"
          :title="item.desc"
          :aria-current="isActive(item.key, item.route) ? 'page' : undefined"
          @click.prevent="navigateTo(item.route)"
        >
          <span class="sb-icon"><AppIcon :name="item.icon" :size="18" /></span>
          <span class="sb-text">{{ item.label }}</span>
          <span v-if="badgeFor(item.key)" class="sb-count">{{ badgeFor(item.key) }}</span>
        </a>
        <button
          v-if="tempCount > 0"
          type="button"
          class="sb-temp"
          :title="t('工具页产生的临时项目不显示在项目列表；前往设置清理')"
          @click="navigateTo('settings')"
        >
          <AppIcon name="eraser" :size="12" /> {{ t('{n} 个临时工具项目', { n: tempCount }) }}
        </button>
      </div>
    </nav>

    <div class="sb-bottom">
      <button
        type="button"
        class="sb-item sb-settings"
        :class="{ active: app.route.name === 'settings' }"
        :aria-current="app.route.name === 'settings' ? 'page' : undefined"
        :title="t('设置：引擎、运行环境、依赖、路径与清理')"
        @click="navigateTo('settings')"
      >
        <span class="sb-icon"><AppIcon name="settings" :size="18" /></span>
        <span class="sb-text">{{ t('设置') }}</span>
      </button>

      <button type="button" class="sb-env" :class="envState.cls" :title="t('查看运行环境与引擎状态')" @click="navigateTo('settings')">
        <span class="sb-env-dot" />
        <span class="sb-env-body">
          <span class="sb-env-title">{{ envState.text }}</span>
          <span class="sb-env-sub">{{ envState.sub }}</span>
        </span>
        <AppIcon name="chevronRight" :size="13" class="sb-env-arrow" />
      </button>

      <div class="sb-foot">
        <span class="sb-ver">v{{ app.state?.version || app.versions?.app || '0.2.8' }}</span>
        <span class="sb-foot-dot">·</span>
        <span class="sb-foot-text">{{ t('本地处理') }}</span>
        <span v-if="app.mock" class="mock-pill" :title="t('浏览器 Mock 演示模式，未连接真实 Electron/后端')">{{ t('演示') }}</span>
      </div>
    </div>
  </aside>
</template>

<style scoped>
.sidebar {
  width: var(--sidebar-w);
  flex: 0 0 var(--sidebar-w);
  height: 100%;
  display: flex;
  flex-direction: column;
  background: #232326;
  border-right: 1px solid #3a3a3d;
  z-index: 30;
}

.sb-scroll {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 12px 8px 8px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.sb-group {
  display: flex;
  flex-direction: column;
  gap: 1px;
}

.sb-label {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.05em;
  text-transform: uppercase;
  color: var(--muted);
  padding: 0 8px;
  margin-bottom: 4px;
}

.sb-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: 8px;
  height: 34px;
  padding: 0 8px;
  border-radius: 6px;
  border: 1px solid transparent;
  background: transparent;
  color: var(--text-2);
  font-family: inherit;
  font-size: 13px;
  font-weight: 400;
  text-align: left;
  cursor: pointer;
  transition: background 0.14s ease, color 0.14s ease, border-color 0.14s ease;
  width: 100%;
}

.sb-item:hover {
  background: #2f2f33;
  color: var(--text);
}

.sb-item:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: -2px;
}

.sb-item.active {
  color: var(--text);
  background: #303034;
  border-color: #4a4a4e;
  font-weight: 500;
}

.sb-item.active::before {
  content: '';
  position: absolute;
  left: -1px;
  top: 7px;
  bottom: 7px;
  width: 2px;
  border-radius: 2px;
  background: var(--accent);
}

.sb-icon {
  display: grid;
  place-items: center;
  width: 18px;
  flex: none;
  color: var(--muted);
}

.sb-item:hover .sb-icon {
  color: var(--text-2);
}

.sb-item.active .sb-icon {
  color: var(--accent);
}

.sb-text {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sb-count {
  min-width: 18px;
  height: 17px;
  padding: 0 5px;
  border-radius: 99px;
  background: #3a3a3e;
  color: var(--text-2);
  font-size: 11px;
  font-weight: 500;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-variant-numeric: tabular-nums;
  flex: none;
}

.sb-item.active .sb-count {
  background: var(--accent-soft);
  color: var(--accent-2);
}

.sb-temp {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  margin: 5px 6px 0;
  padding: 4px 7px;
  border: 1px solid #3a3a3d;
  border-radius: 6px;
  background: #1c1c1e;
  color: #ffc94d;
  font-family: inherit;
  font-size: 11px;
  font-weight: 500;
  cursor: pointer;
  text-align: left;
  transition: background 0.14s ease, border-color 0.14s ease;
}

.sb-temp:hover {
  background: #2f2f33;
  border-color: #4a4a4e;
}

.sb-bottom {
  flex: none;
  padding: 8px 8px 10px;
  border-top: 1px solid #3a3a3d;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.sb-settings {
  height: 34px;
}

.sb-env {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 7px 8px;
  border-radius: 8px;
  border: 1px solid #3a3a3d;
  background: #1c1c1e;
  color: var(--text-2);
  font-family: inherit;
  text-align: left;
  cursor: pointer;
  transition: border-color 0.14s ease, background 0.14s ease;
}

.sb-env:hover {
  border-color: #4a4a4e;
  background: #1f1f21;
}

.sb-env:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}

.sb-env-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  flex: none;
  background: var(--faint);
}

.sb-env.ok .sb-env-dot {
  background: var(--ok);
}

.sb-env.warn .sb-env-dot {
  background: var(--warn);
}

.sb-env.danger .sb-env-dot {
  background: var(--danger);
}

.sb-env-body {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 0;
}

.sb-env-title {
  font-size: 12px;
  font-weight: 500;
  color: var(--text);
  line-height: 1.4;
}

.sb-env-sub {
  font-size: 11px;
  color: var(--muted);
  line-height: 1.4;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sb-env-arrow {
  color: var(--faint);
  flex: none;
}

.sb-foot {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 0 2px;
  font-size: 11px;
  color: var(--muted);
  flex-wrap: wrap;
}

.sb-ver {
  font-family: var(--mono);
  font-weight: 500;
}

.sb-foot-text {
  white-space: nowrap;
}

.mock-pill {
  margin-left: auto;
}

/* narrow: icon rail */
@media (max-width: 1024px) {
  .sidebar {
    width: 60px;
    flex-basis: 60px;
  }
  .sb-scroll {
    padding: 10px 6px 6px;
    gap: 10px;
  }
  .sb-label,
  .sb-text,
  .sb-count,
  .sb-temp,
  .sb-env-body,
  .sb-env-arrow,
  .sb-foot,
  .sb-env {
    display: none;
  }
  .sb-item {
    justify-content: center;
    padding: 0;
    height: 36px;
  }
  .sb-bottom {
    padding: 8px 6px 10px;
    align-items: center;
  }
  .sb-env {
    display: flex;
    width: 34px;
    height: 30px;
    padding: 0;
    justify-content: center;
  }
  .sb-settings {
    width: 36px;
  }
}
</style>
