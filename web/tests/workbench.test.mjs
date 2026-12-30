// node --test web/tests/workbench.test.mjs
// 用 Vite 加载真实 Vue 组件，替代 DOM、Web Audio 与 Electron 桥接。
import assert from 'node:assert/strict'
import { after, test } from 'node:test'
import { fileURLToPath } from 'node:url'
import { createServer } from 'vite'
import vue from '@vitejs/plugin-vue'
import { createRenderer, h, nextTick, ssrContextKey } from 'vue'

const root = fileURLToPath(new URL('..', import.meta.url))
const server = await createServer({
  root, configFile: false, plugins: [vue()], define: { __MOCK_MODE__: 'false' },
  resolve: { alias: { '@': fileURLToPath(new URL('../src', import.meta.url)) } },
  server: { middlewareMode: true, hmr: false, watch: null },
  optimizeDeps: { noDiscovery: true },
})
after(() => server.close())
const noop = () => {}
const element = () => ({})
const renderer = createRenderer({
  insert: noop, remove: noop, createText: element, createElement: element, createComment: element,
  patchProp: noop, parentNode: noop, nextSibling: noop, setElementText: noop, setText: noop,
})
function mount(t, component, props) {
  const type = { ...component, render: () => null }
  const host = renderer.createApp({ render: () => h(type, props()) })
  host.provide(ssrContextKey, {})
  host.mount({})
  t.after(() => host.unmount())
  return host._instance.subTree.component.setupState
}

const node = () => ({
  connect: noop, start: noop, stop: noop, disconnect: noop, frequency: {}, Q: {}, gain: { setTargetAtTime: noop },
})
class AudioContext {
  state = 'running'
  sampleRate = 44100
  currentTime = 1
  createGain = node
  createBufferSource = node
  createBiquadFilter = node
  createConvolver = node
  createChannelSplitter = node
  createChannelMerger = node
  createBuffer = (_, n) => ({ getChannelData: () => new Float32Array(n) })
  async decodeAudioData() { return { duration: 0.25, numberOfChannels: 2 } }
}
const api = { get_state: noop, jobs: async () => [], job: noop, submit: noop }
globalThis.document = { documentElement: {}, addEventListener: noop, removeEventListener: noop, getElementById: noop }
globalThis.window = {
  addEventListener: noop, removeEventListener: noop, setInterval, clearInterval, setTimeout, clearTimeout,
  AudioContext, musicCover: { api, platform: 'win32' },
}
globalThis.requestAnimationFrame = () => 1
globalThis.cancelAnimationFrame = noop
const { app, setupManualCommand } = await server.ssrLoadModule('/src/lib/store.ts')
const { resolveConfirm } = await server.ssrLoadModule('/src/lib/confirm.ts')
const { loadStemPayload } = await server.ssrLoadModule('/src/lib/audio.ts')
const { useTaskRunner } = await server.ssrLoadModule('/src/lib/use-task-runner.ts')
const { default: Mix } = await server.ssrLoadModule('/src/components/MixWorkbench.vue')
const { default: Separate } = await server.ssrLoadModule('/src/components/ProjectSeparateStage.vue')
const flush = () => new Promise((resolve) => setImmediate(resolve))

test('手动安装命令按平台传递工作区、引擎路径并转义单引号', () => {
  app.runtime = { setup_script: "D:/应用's/setup_windows.ps1", engines_dir: 'D:/用户 目录/engines', data_dir: 'D:/数据' }
  assert.match(setupManualCommand.value, /-File 'D:\/应用''s\/setup_windows.ps1' -EnginesDir 'D:\/用户 目录\/engines' -WorkspaceDir 'D:\/数据' -WithModels$/)
  app.runtime = { setup_script: '/app/setup_macos.sh', engines_dir: '/用户 目录', data_dir: "/a'b" }
  assert.equal(setupManualCommand.value, "MUSIC_COVER_DATA='/a'\"'\"'b' bash '/app/setup_macos.sh' --engines-dir '/用户 目录' --with-models")
})

test('音轨请求并发复用，失败后可以重试', async () => {
  let calls = 0
  api.audio = async () => {
    if (++calls === 1) throw new Error('offline')
    return { b64: 'AA==' }
  }
  const get = () => loadStemPayload('p_test', 's_test')
  const failed = await Promise.allSettled([get(), get()])
  assert.ok(failed.every((r) => r.status === 'rejected'))
  await get()
  assert.equal(calls, 2)
})

test('三轨只请求三次，试听不改变导出，删除源人声后仅导出伴奏并保留参数', async (t) => {
  const id = 'p_00000001'
  const track = (kind, id) => ({ kind, id, label: kind, duration: 0.25 })
  const backing = track('instrumental', 's_00000001')
  const source = track('vocals', 's_00000002')
  const converted = { ...track('converted', 's_00000003'), source_stem_id: source.id }
  const state = (stems) => ({ projects: [{ id, name: '测试', stems }], settings: {}, engines: {} })
  const calls = []
  let exported
  api.audio = async (_, sid) => { calls.push(sid); return { b64: 'AA==', peaks: [0], duration: 0.25 } }
  api.get_state = async () => state([backing])
  api.delete_stem = async (pid, sid) => pid === id && sid === source.id
  api.submit = async (_, params) => { exported = params; return { id: 'j_00000001' } }
  app.state = state([backing, source, converted])
  const mix = mount(t, Mix, () => ({
    mode: 'project', contextKey: id, projectId: id, project: app.state.projects[0],
  }))
  await flush()
  assert.deepEqual(calls.sort(), [backing.id, source.id, converted.id])
  const vocal = mix.tracks.find((tr) => tr.id === source.id)
  assert.equal(vocal.muted, true)
  mix.setGainDb(backing.id, -4)
  mix.setPan(backing.id, 0.5)
  mix.setEqBand(backing.id, 3, 2)
  mix.toggleSolo(backing.id)
  const before = mix.exportTracks()
  await mix.toggleTrackPlay(source.id)
  assert.equal(mix.playing, true)
  assert.equal(mix.audibleCount, 1)
  assert.ok(mix.effectiveGain(vocal) > 0)
  assert.deepEqual(mix.exportTracks(), before)
  mix.pause()
  assert.equal(mix.effectiveGain(vocal), 0)
  assert.deepEqual(mix.exportTracks(), before)
  const remove = mix.onDeleteTrack(vocal)
  resolveConfirm(true)
  await remove
  await nextTick()
  assert.deepEqual(mix.tracks.map((tr) => tr.id), [backing.id])
  await mix.onExport()
  assert.deepEqual(exported.tracks.map((tr) => tr.stem_id), [backing.id])
  assert.equal(exported.tracks[0].gain_db, -4)
  assert.equal(exported.tracks[0].pan, 0.5)
  assert.equal(exported.tracks[0].eq_bands_db[3], 2)
  app.state = state([backing, source])
  await flush()
  assert.equal(mix.tracks.length, 2)
  assert.equal(calls.filter((sid) => sid === backing.id).length, 1)
})

test('项目 B 不接管 A 的分离任务，详情也必须与当前项目匹配', async (t) => {
  const project = { id: 'p_00000002', name: 'B', stems: [] }
  const a = { id: 'a', task: 'separate', project_id: 'p_00000001', status: 'running' }
  const b = { ...a, id: 'b', project_id: project.id, status: 'queued' }
  api.jobs = async () => [a]
  api.job = async () => a
  const stage = mount(t, Separate, () => ({ project }))
  await flush()
  assert.equal(stage.busy, false)
  api.jobs = async (_, activeOnly) => activeOnly ? [a, b] : [a]
  api.job = async () => ({ ...a, id: b.id })
  assert.equal(await stage.runner.resume(), false)
  api.job = async () => b
  assert.equal(await stage.runner.resume(), true)
  assert.equal(stage.job.id, b.id)
})

test('创建项目时不恢复工具页的临时导入任务', async (t) => {
  const jobs = [
    { id: 'tool', task: 'import', ephemeral: true, status: 'running' },
    { id: 'formal', task: 'import', ephemeral: false, status: 'queued' },
  ]
  api.jobs = async () => jobs
  api.job = async (id) => jobs.find((j) => j.id === id)
  const { runner } = mount(t, { setup: () => ({ runner: useTaskRunner({ task: 'import' }) }) }, () => ({}))
  assert.equal(await runner.resume(), true)
  assert.equal(runner.job.value.id, 'formal')
})
