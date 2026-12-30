// 加载真实 Electron 主进程，替换 IPC 对端和子进程，保证用例不会触碰本机环境。
const { test } = require('node:test')
const assert = require('node:assert/strict')
const { EventEmitter } = require('node:events')
const { readFileSync } = require('node:fs')
const vm = require('node:vm')

function main() {
  const events = []
  const app = {
    setName() {}, setPath() {}, quit() {}, requestSingleInstanceLock: () => false,
    getAppPath: () => __dirname, getPath: () => __dirname,
  }
  const installer = Object.assign(new EventEmitter(), { stdout: new EventEmitter(), stderr: new EventEmitter() })
  const context = vm.createContext({
    process: { platform: 'win32', env: {}, argv: [] },
    require(name) {
      if (name === 'electron') return { app }
      if (name === 'node:fs') return { existsSync: () => true, mkdirSync() {}, writeFileSync() {}, appendFileSync() {} }
      if (name === 'node:child_process') return { spawn: () => { events.push('install'); return installer } }
      return require(name)
    },
    events, setTimeout, clearTimeout, console,
    child: { stdin: { write: (line) => events.push(JSON.parse(line)), end: () => events.push('close') } },
  })
  const src = readFileSync(require.resolve('../electron/main.js'), 'utf8')
  vm.runInContext(src, context)
  vm.runInContext('rpcChild = child; killSpawnedTree = async () => events.push("stop")', context)
  function reply(ready) {
    const id = events[0].id
    context.onRpcStdout(JSON.stringify({ id, ok: ready !== null, result: ready, error: 'offline' }) + '\n')
  }
  return { context, events, reply, installer }
}

test('排队、运行中或无法确认状态时不停止后端', async () => {
  for (const ready of [false, null]) {
    const { context, events, reply } = main()
    const check = context.runSetup()
    assert.equal(events[0].method, 'prepare_setup')
    await assert.rejects(context.requestRpc('submit', []), /安装已在进行/)
    reply(ready)
    assert.equal((await check).started, false)
    assert.equal(events.length, 1)
    assert.equal(context.setupStatus().state, 'idle')
  }
})

test('提交任务的请求尚未返回时不进入维护状态', async () => {
  const { context, events, reply } = main()
  const submit = context.requestRpc('submit', ['train', {}])
  await new Promise((resolve) => setImmediate(resolve))
  assert.equal(events[0].method, 'submit')
  assert.equal((await context.runSetup()).busy, true)
  assert.equal(events.length, 1)
  reply(true)
  await submit
})

test('后端确认空闲后才启动，安装期间轮询不能重新启动后端', async () => {
  for (const code of [0, 1]) {
    const { context, events, reply, installer } = main()
    const check = context.runSetup()
    reply(true)
    assert.equal((await check).started, true)
    assert.deepEqual(events.slice(1), ['close', 'stop', 'install'])
    await assert.rejects(context.requestRpc('jobs', []), /安装已在进行/)
    assert.equal((await context.runSetup()).started, false)
    installer.emit('exit', code)
    assert.equal(context.setupStatus().state, code ? 'error' : 'done')
    await assert.rejects(context.requestRpc('prepare_setup', []), /不允许/)
  }
})
