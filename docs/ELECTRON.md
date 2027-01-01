# MusicCover Studio · Electron 架构与开发说明（v0.2.8 已发布 · 2027-01-02）

> 面向开发者、QA 与打包维护者。用户安装步骤见 [INSTALL.md](INSTALL.md)；产品与验收见 [PRODUCT.md](PRODUCT.md)、[ACCEPTANCE.md](ACCEPTANCE.md)。
> 契约基线：[CONTRACT_V2.md](CONTRACT_V2.md)（增量）+ [CONTRACT.md](CONTRACT.md)（后端任务/数据模型）。
>
> **版本状态（重要）**：**GitHub / Release 最新已发布 = v0.2.8（2027-01-02）**——tag `v0.2.8`；v0.2.8 新增应用内 GitHub 更新/强制升级/更新日志，并合并 2027-01-01 的 reveal/复制路径修复；v0.2.7（2026-12-30）为上一已发布版本（tag `v0.2.7` → `1bfbe2f`（annotated tag object `ce0559d2…`；父 `206f99e`，已 rebase 保留用户 README `xattr` 编辑）；CI run **52758659433**（https://github.com/Naiteiy/music-cover/actions/runs/52758659433；Windows 3m56s + macOS 7m08s + Publish 1m24s，全绿；含新「Verify ad-hoc code signing and DMG first-launch helpers (v0.2.7)」步骤通过）；Release **v0.2.7**（https://github.com/Naiteiy/music-cover/releases/tag/v0.2.7）6 附件（2026-12-30T13:30:05Z / 本地 21:30:05；Latest / 非 draft / 非 prerelease；下载/校验以 Release 为准；见 `docs/RELEASE_NOTES_v0.2.7.md`）。**v0.2.6 为上一已发布版本**（tag `v0.2.6`→`e72fb89`；CI run 52712337146；Release 6 附件；历史）。**v0.2.4 本地候选未单独发布、已作废/历史**。**关联 issue #1**：v0.2.3 修复随 v0.2.5/v0.2.6/v0.2.7 保留，`Refs #1`（**不自动关闭**），issue 保持 open（comments 2）待反馈后关闭。**关联 issue #1**：v0.2.3 修复随 v0.2.5/v0.2.6/v0.2.7 保留，`Refs #1`（**不自动关闭**），issue 保持 open 待反馈后关闭。**v0.2.7 已发布（2026-12-30）**——macOS ad-hoc 深度签名 + 首次打开帮助（修复「已损坏」）+ 运行时不写 `__pycache__`；tag `v0.2.7`→`1bfbe2f`（annotated `ce0559d2…`）；CI run 52758659433；Release v0.2.7 6 附件（2026-12-30T13:30:05Z / 本地 21:30:05；Latest/非 draft-pre）；增量见 §5.7、§10.2、§12 与 `docs/RELEASE_NOTES_v0.2.7.md`。
>
> **Issue #1 修复（v0.2.3 已发布）**：`run_setup` 默认含模型（mac `--with-models` / win `-WithModels`）；模型下载失败**不中止安装**（退出码 0，`MODELS_STATE="未全部完成（可在应用「设置 → 缺失依赖」一键重试）"`）；提示框新增直接下载按钮；下载重试/断点续传/国内 ModelScope 镜像回退；可选 `swift.onnx` 不再拖累必需下载——详见 §5.3 与 `docs/RELEASE_NOTES_v0.2.3.md` §6。

---

## 1. 架构总览

```
┌──────────────────────────── Electron 主进程（electron/main.js）────────────────────────────┐
│  BrowserWindow（web/dist/index.html, file://）                                              │
│    ├─ preload（electron/preload.js, sandbox + contextIsolation）                            │
│    │    └─ contextBridge → window.musicCover（冻结；33 个方法）                              │
│    │         ├─ 后端方法：ipcRenderer.invoke('mc:rpc', method, args)                        │
│    │         └─ 原生方法：ipcRenderer.invoke('mc:native', method, args)                     │
│    ├─ IPC 校验：sender / mainFrame / file:// 本应用 URL / 方法白名单 / 参数数组               │
│    ├─ 原生实现：pick_files/pick_folder/reveal/open_workspace/窗口控制/runtime_info/          │
│    │            run_setup/setup_status（+ QA: mc:qa-shot / mc:qa-resize）                    │
│    ├─ 安全：setWindowOpenHandler / will-navigate / will-redirect / will-attach-webview /     │
│    │         permission handler 全拒绝 / 生产关 devtools / 最小菜单 / CSP 由前端 index.html    │
│    ├─ 单实例：app.requestSingleInstanceLock()（按 userData 生效；第二实例聚焦并退出）          │
│    └─ 子进程：Python RPC（stdio 逐行 JSON）+ 安装脚本（run_setup）                             │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
                    │ stdin/stdout: {"id":1,"method":"get_state","args":[]} ⇄ {"id":1,"ok":true,"result":...}
                    ▼
        <python> -u <app_dir>/backend/rpc_server.py   （cwd = app_dir；stderr → userData/logs/python.log）
                    │ 复用 backend/bridge.py（Api）+ backend/{separation,rvc,mixer,training,diarization,...}
                    ├─ UVR：<engines_dir>/uvr-venv/bin/audio-separator（子进程）
                    ├─ RVC：<engines_dir>/Applio/core.py（子进程）
                    └─ 用户数据：<data_dir>/workspace/{projects,models,uploads,exports,tools,datasets,logs}
```

要点：

- **没有自建 HTTP 服务、不需要浏览器、不监听本地端口**（v0.1 pywebview 的 `127.0.0.1:42001` 内部服务已随 pywebview 移除；Electron 用 `file://` 加载 `web/dist`，通过 IPC 通信）。
- **应用身份（v0.2.1）**：`app.setName('MusicCover Studio')`（任何 ready 之前）；macOS 自定义应用菜单（模板首项 `MusicCover Studio` + 关于/隐藏/退出 + 编辑/窗口/帮助），About 面板由 `app.setAboutPanelOptions` 设置应用名/版本/版权；Windows `app.setAppUserModelId('com.naiteiy.musiccover')`。**打包 `.app` 的菜单栏/Dock/切换器/关于/进程名均为 MusicCover Studio**（Info.plist `CFBundleName`=`CFBundleDisplayName`=`CFBundleExecutable`=`MusicCover Studio`）；**dev 系统菜单栏应用菜单标题/Dock/切换器仍显示 Electron**（Electron.app bundle 名决定，无法在源码运行改；自定义菜单子项与 About 面板为 MusicCover Studio）——详见 §8.1。
- **v0.2.2 增量（不改 Electron 外壳/RPC 协议/打包结构）**：① 所有预览波形支持鼠标/指针拖动进度（`Waveform.vue`、`StemCard`、`VoiceWorkbench`、`MixWorkbench`、transport；`data-testid="waveform"`/`"transport-progress"`）；② 混音台每轨「透亮度」`brightness_db`（-12..+12 dB，3200 Hz high-shelf）与「干湿度」`wet`（0..1，确定性立体声卷积混响：1.2 s/20 ms 预延迟/固定种子/包络/低通/归一化），Web Audio 实时预览与后端 `export_mix`（`backend/mixer.py`，纯 numpy）同配方，缺省/0 与旧输出逐位一致；③ 卡片布局重做：`SubTabs.vue` + `BottomActionBar.vue`（sticky 底栏，**最终约 68px：单行摘要、主按钮约 42px、次按钮约 36px**）+ 等高卡片，各页子页签/底栏（`data-testid`：`subtab-*`、`actionbar`、`action-primary`、`mixer-tone-brightness`、`mixer-tone-wet` 等）；**混音台改为横向轨道行**：每条轨道一行（左控制列约 232–243px（1280=232 / 1440=243）：响度 -60…+6 dB 步 0.5 + 「特效」按钮 icon+「特效」+caret 默认折叠，展开为 声像/透亮度/干湿度，同一时刻仅展开一轨；重置紧凑；右侧横向波形约 746px（1280 宽） / 895px（1440 宽）；Master 为横向行；行高约 88px）。**打包无需新增文件/依赖**：`backend/mixer.py` 随 `backend/**`、UI 随 `web/dist/**` 自动入包；无新增 Python/npm 依赖。详见 §5.1 与 `docs/RELEASE_NOTES_v0.2.2.md`。
- **v0.2.3 增量（v0.2.3b 最终口径：10 段 EQ 按钮面板；已发布 2026-12-29；不改 Electron 外壳/RPC 协议/打包结构）**：① 项目页进度合并——删除下方 `.pd-tabs` 三卡，仅保留顶部一条**可点击阶段进度**（导入→分离→音色[可选]→混音；连接线/done/当前/待办/计数；`data-testid=stage-step-<key>`）；② 混音台 **Master/主音量行移到轨道行上方**（顶部 Master 条：主音量 -60…+6 dB 步 0.5+dB 值+导出摘要；`master-row`/`master-volume`；底部不再重复）；③ 每轨新增 **「EQ」按钮 → 点击打开 10 段图示均衡器面板**（`mixer-eq-toggle`/`mixer-eq-panel`/`mixer-eq-band-0..9`/`mixer-eq-preset`/`mixer-eq-reset`/`mixer-eq-close`；中心频率 `[32,64,125,250,500,1000,2000,4000,8000,16000] Hz`，每段 RBJ peaking Q=1.41 ±12 dB 步 0.5；预设「清晰去闷」=`[0,0,-1.0,-2.0,-1.5,-0.5,+1.0,+3.0,+2.5,+2.0]` dB + 透亮 +1.5 dB + 干湿 12%；「特效」仅留 声像/透亮度/干湿度；导出 `eq_bands_db`（旧 3 段 `eq_low/mid/high_db` 废弃））；④ 转换阶段新增 **`de_muffle` 清晰人声（去闷/提亮，实验性）**（`convert`/`convert_file` 可选，默认 false；UI 默认勾选可关；DSP：HP 70Hz Q0.7071 → 250Hz -2.5 dB Q1.0 → 3500Hz +3.0 dB Q0.9 → 9000Hz +2.5 dB S=1；`de_electric` 之后；失败回退；新预设「清晰（去闷）」；`docs/DE_FAKE.md`）；⑤ **底栏精简**（各页摘要 ≤3 关键项；68px 单行/42/36/108/88 不变）。**打包无需新增文件/依赖**：`backend/dsp_eq.py`、`backend/de_muffle.py` 随 `backend/**`，UI 随 `web/dist/**`；无新增 Python/npm 依赖；**v0.2.3 未发布/未打 tag/未触发 CI/未创建 Release**。详见 §5.2 与 `docs/RELEASE_NOTES_v0.2.3.md`。
- **Issue #1 修复（v0.2.3 已发布；不改 Electron 外壳/RPC 协议/打包结构）**：`run_setup` 默认下载缺失模型（mac `--with-models` / win `-WithModels`；QA `--setup-args` 仍追加）；`setupManualCommand` 同步带参数；`setup_macos.sh`/`setup_windows.ps1` 在含模型模式下**下载失败只警告并继续**（退出码 0；`MODELS_STATE`/`$ModelsState` = `未全部完成（可在应用「设置 → 缺失依赖」一键重试）`，成功 `下载完成（缺失项已安装）`）；设置页提示框新增「一键下载缺失依赖（约 X MB）」；`backend/downloads.py` 重试（首试+3 次、退避 0.5/1/2 s、60 s 超时）+ `.part`/Range 断点续传 + 大小校验；`backend/rvc.py` RVC 预训练 URL 顺序 `hf-mirror → ModelScope → HuggingFace`（`swift.onnx` optional 不参与必需下载）；**无新增依赖/文件**（脚本在 `scripts/**`、后端在 `backend/**`、UI 在 `web/dist/**`）。详见 §5.3。
- **v0.2.4 本地候选增量（未单独发布；已并入 v0.2.5；作废/历史；不改 Electron 外壳/打包结构；新增可选 RPC `project_cover`）**：① **专辑封面**——导入时提取歌曲内嵌封面（MP3 ID3v2 APIC/PIC、FLAC PICTURE、M4A covr、NCM 解密后内嵌；可选 ffmpeg 回退；≤约 8 MB + magic 校验；失败/无封面不阻塞导入），存 `workspace/projects/<pid>/cover.<jpg|png|webp>` + `project.source.cover`；新增 `project_cover(project_id)` RPC（按需返回 `{data_url,mime,size}`；无封面 `{data_url:null,mime:""}`；不塞进 `get_state`/`get_project`）；`ProjectDetailPage` 头部 `data-testid="project-cover"`（约 84×84，无封面不渲染占位、加载失败隐藏、三阶段共用）；② **项目页按钮布局**——`ProjectCard` 移除封面右上浮动删除（与格式徽标重叠），删除仅底部操作行；`pd-actions` gap≥8px/分隔/`flex-wrap`，长项目名 1280/1440 不重叠；③ **混音台左列 4 行**（3→4 行：head/meta/音量行/操作行 `特效`+`EQ`+`重置`；行高约 118–124px，Master 行对齐同高；展开特效约 +100px；EQ 浮层 880×389 不变；保留 `mixer-volume`/`mixer-fx-toggle`/`mixer-eq-toggle`/`channel-reset`/`master-row`/`master-volume` 等 testid）。**打包无需新增文件/依赖**：后端在 `backend/**`、UI 在 `web/dist/**`；**v0.2.4 本地候选已作废/历史**（其特性已并入 v0.2.5；v0.2.4 未发布/未打 tag/未触发 CI/未创建 Release）。详见 §5.4 与 `docs/RELEASE_NOTES_v0.2.4.md`（历史）。
- **v0.2.5 增量（已发布 2026-12-30；不改 Electron 外壳/打包结构/RPC 协议）**：① **混音台左列再收窄**——`.tr-main` 第一列 `clamp(192px,17%,212px)`（1280≈192 / 1440≈197；`≤1120` `clamp(184px,22%,204px)`；`≤900` 单列；gap 10/8）；波形约 **786px（1280 宽） / 941px（1440 宽）**；行高约 122/4 行结构/Master 同宽不变；192px 内 4 行不溢出/不换行/按钮 rect 不重叠；② **音量滑块对称 -24…+24 dB、0 dB 居中**——每轨「响度」与 Master「主音量」`min=-24,max=24,step=0.5`、默认 0 dB 居中；`mixer-engine` `GAIN_MIN=-24,GAIN_MAX=24`；`gainFill`/电平表映射 `(db+24)/48`；后端 `GAIN_LIMIT_DB=(-80,24)` 已接受 +24（不改）；视觉：对称中点填充（0 dB→thumb 高亮）+ 50% 处 0 dB 中心刻度 + `0.0/+24.0/-24.0 dB` 显示 + `title`/aria `-24…+24 dB（0 dB 居中）`；大幅提升可能削波（后端硬限幅 ±1 + 警告）；默认 0 dB 导出逐位一致；旧 `-60…+6 dB` 当前文案移除；**v0.2.4 本地候选作废/历史**；**v0.2.5 未发布/未打 tag/未触发 CI/未创建 Release**。详见 §5.5 与 `docs/RELEASE_NOTES_v0.2.5.md`。
- 前端生产构建 `web/dist` 不包含 mock；`web/dist-mock` 仅用于浏览器 mock 演示。
- `backend/bridge.py` 保留，`rpc_server.py` 直接复用 `Api`；`backend/main.py`（pywebview 入口）已废弃/删除。
- 关闭窗口 = 退出应用（macOS 同样），**会终止运行中的任务与子进程**；需要保留结果请等任务完成。

---

## 2. 目录与关键文件

| 路径 | 作用 |
|---|---|
| `electron/main.js` | 主进程：参数解析、窗口、Python 探测与 RPC、原生 IPC、安装管理、单实例、退出清理、QA 钩子 |
| `electron/preload.js` | 仅 `contextBridge` 暴露冻结的 `window.musicCover`（+ QA 模式下的 `window.__musicCoverQA`） |
| `scripts/launch_electron.mjs` | `npm run electron:dev` 入口：找到 Electron 二进制并**清除 `ELECTRON_RUN_AS_NODE`** 后启动 |
| `scripts/run_electron_builder.mjs` | `dist:*` 的 electron-builder 包装器：在 Electron-as-Node 环境下自动改用真实 Node/bun（见 §10.2） |
| `scripts/build_icons.mjs` | 由 `build/icon.svg`、`build/brand-icon.svg` 生成 `build/icon.png|icns|ico` 与 `web/public/brand-icon.svg` |
| `scripts/setup_macos.sh` / `setup_windows.ps1` | 安装运行环境（支持 `--engines-dir`/`-EnginesDir`、`--yes`/`-Yes`、`--with-models`/`-WithModels`；非交互，Electron `run_setup` 调用；v0.2.3 起模型下载失败非致命） |
| `scripts/start_macos.command` / `start_windows.bat` | 源码/仓库启动脚本（Electron；缺 dist 时尝试 bun 构建，否则给指引） |
| `scripts/dev_run_macos.sh` | 开发机并排布局启动（`../envs/uvr/bin/python` 作为后端 Python） |
| `build/icon.svg` / `build/brand-icon.svg` | 图标矢量源（提交）；生成物 `icon.png`（1024）、`icon.icns`、`icon.ico` |
| `web/dist/` | 前端生产构建（提交；Electron 加载 `index.html`） |
| `backend/rpc_server.py` | stdio JSON-RPC 入口（`ALLOWED_METHODS` 与 Electron 白名单一致） |
| `package.json` / `package-lock.json` | 根依赖（electron 45.8.2 / electron-builder 26.18.0 / sharp 0.35.6）与 electron-builder 配置 |
| `.github/workflows/build.yml` | CI：macOS（arm64+x64）+ Windows（x64）打包并上传 artifacts |
| `release/` | electron-builder 输出（gitignore：dmg/zip/exe/解包目录） |

---

## 3. 启动时序与进程管理

### 3.1 启动流程（`electron/main.js`）

1. 解析 CLI（`process.argv`；见 §6），确定 `APP_DIR`、`USER_DATA_DIR`、`DATA_DIR`、`ENGINES_DIR`、`RPC_SCRIPT`、`SETUP_SCRIPT`。
2. `app.setName('MusicCover Studio')`；`app.setPath('userData', USER_DATA_DIR)`（并同步 `sessionData`）。
3. 单实例：`--print-runtime`/`--app-version` 只读模式不取锁；其它模式（`--allow-multiple-instances` 除外）调用 `app.requestSingleInstanceLock()`；拿不到锁 → `app.quit()`，由首个实例的 `second-instance` 事件恢复/聚焦已有窗口。
4. `app.whenReady()` 后：创建日志目录、注册安全策略/IPC/菜单；处理 `--print-runtime`/`--app-version`（打印后退出）；校验 `web/dist/index.html`（缺失 exit 3）；`createWindow()`。
5. 窗口 `show:false` + `ready-to-show` 后显示（`--headless` 时不显示、macOS 隐藏 Dock）；背景色 `#1C1C1E`；加载 `web/dist/index.html`；`dom-ready`/`did-finish-load`/`did-navigate` 时强制缩放回 100%（见 §6.6）。
6. 首次调用后端方法时才**惰性**启动 Python RPC（`startRpc()`）；`runtime_info()` 仅探测不启动。
7. 退出：`before-quit` 拦截一次 → 终止安装脚本 → 终止 Python 子进程树 → `app.exit(code)`；`window-all-closed` 触发 `app.quit()`（macOS 同样退出）。

### 3.2 Python 探测（CONTRACT_V2 §4）

优先级（默认值，可用 CLI/环境变量覆盖）：

1. `--python` / `MUSIC_COVER_PYTHON`：**显式指定，只使用它**；不存在/不可执行 → `python_found:false`（不回退自动探测；便于 QA 用坏路径模拟缺失）。
2. `<engines_dir>/app-venv/{bin/python|Scripts/python.exe}`
3. `<engines_dir>/uvr-venv/...`
4. `<app_dir>/engines/app-venv/...`、`<app_dir>/engines/uvr-venv/...`
5. 开发机 fallback：`<app_dir>/../envs/uvr/{bin/python|Scripts/python.exe}`（仅 dev，packaged 不探测）

- 自动候选需通过 `python -c "import ncmdump"`（10s 超时，`cwd=app_dir`）；v0.2 不再需要 pywebview。
- 探测结果缓存 1.5s；`run_setup` 完成/失败时清缓存；`--no-python` 强制视为无 Python。
- `runtime_info()` 返回：`{python_found, python, app_dir, data_dir, engines_dir, setup_script, platform}`（每次实时探测）。
- **Python 缺失时应用照常打开**；首个后端调用 reject `Error("未找到 Python 运行环境：…")`；设置页/引导可调用 `run_setup`。

### 3.3 数据/引擎路径（dev vs packaged）

| 项 | dev（`!app.isPackaged`） | packaged |
|---|---|---|
| `userData` | `~/Library/Application Support/MusicCover Studio`（mac；可用 `--user-data-dir` 改） | 同左（`appData/MusicCover Studio`；Win `%APPDATA%\MusicCover Studio`） |
| `data_dir` | `<repo>/workspace` | `<userData>/workspace` |
| `engines_dir` | `<repo>/engines` | `<userData>/engines` |
| `app_dir` | 仓库根（`app.getAppPath()`） | `.../Resources/app`（`asar:false`） |
| `setup_script` | `<app_dir>/scripts/setup_macos.sh` | 同左（打进 app；`setup_windows.ps1` on win） |
| 日志 | `<userData>/logs/{electron,setup,python}.log` | 同左 |

- CLI 覆盖（优先级高于环境变量与默认）：`--data-dir`、`--engines-dir`、`--user-data-dir`、`--python`、`--rpc-script`；环境变量：`MUSIC_COVER_DATA`、`MUSIC_COVER_ENGINES_DIR`、`MUSIC_COVER_USER_DATA`、`MUSIC_COVER_PYTHON`、`MUSIC_COVER_RPC_SCRIPT`、`MUSIC_COVER_NO_PYTHON`、`MUSIC_COVER_RPC_TIMEOUT_MS`、`MUSIC_COVER_SETUP_ARGS`（仅 QA 模式）、`MUSIC_COVER_NODE`（builder 包装器）。
- 模型统一在 `<data_dir>/models/{uvr,rvc,diarization}`；RVC 预训练资源在 `<engines_dir>/Applio/rvc/models/`；`engines_dir` 只放 venv + Applio。
- 后端 env（由主进程注入）：`MUSIC_COVER_DATA`、`MUSIC_COVER_ENGINES_DIR`、`MUSIC_COVER_APP_DIR`、`MUSIC_COVER_SHELL=electron`、`PYTHONUNBUFFERED=1`、`PYTHONUTF8=1`、`PYTHONIOENCODING=utf-8`、`PYTORCH_ENABLE_MPS_FALLBACK=1`、`OMP_NUM_THREADS=1`、`KMP_DUPLICATE_LIB_OK=TRUE`；`NO_PROXY`/`no_proxy` 追加 `localhost,127.0.0.1,::1`；macOS 下 `PATH` 前补 `/opt/homebrew/bin:/usr/local/bin`（让后端/安装脚本在 Finder 启动时也能找到 ffmpeg/brew 工具）；继承代理环境变量供模型下载；移除 `ELECTRON_RUN_AS_NODE`。

### 3.4 RPC 协议与健壮性

- 请求：`{"id": <int>, "method": "<name>", "args": [...]}\n`；响应：`{"id": <int>, "ok": true, "result": ...}` / `{"id": <int>, "ok": false, "error": "中文错误"}`；一行一个 JSON，大字段（audio base64）允许。
- 主进程角色：逐行读取 stdout → JSON.parse（坏行记 `python.log` 后忽略）；按 id 匹配 pending；`ok:false` → reject `Error(error)`；主进程对 pending 请求有超时（默认 180s，`MUSIC_COVER_RPC_TIMEOUT_MS` 可调）。
- 并发：主进程可同时发多个请求；`rpc_server.py` 用线程池并发处理；慢 `get_state` 不阻塞 job 轮询。
- 错误：`mc:rpc`/`mc:native` 统一返回 `{ok, result|error}` 信封，preload 解包为 `result` 或**干净的 `Error(message)`**（无 Electron "Error invoking remote method" 前缀）。
- 子进程退出/启动失败：reject 全部 pending（附 stderr 尾部 ≤700 字符）；下次请求自动重新 `startRpc()`（惰性重启）；RPC 超时只 reject 该请求并清理 pending。
- stderr → `userData/logs/python.log`（>5MB 启动时截断）；stdout 仅协议行（`rpc_server.py` 在 fd 层把 stdout dup 到 stderr，协议走独立 fd）。
- 关闭：`stdin.end()` + 向进程组发 `SIGTERM`（POSIX `spawn(... detached:true)` → `kill(-pid)`；Windows `taskkill /PID <pid> /T /F`）；**宽限 3000ms** 后 `SIGKILL`（给 `rpc_server.kill_descendants` 的 1.5s 清理留足时间）；guard 兜底 4.2s；`before-quit` 先终止安装脚本（宽限 2s）再终止 RPC。
- 孤儿风险：运行中 `separate`/`train` 会派生 UVR/Applio 子进程；正常退出由 Python 的 `SIGTERM` 处理器 + 进程组 kill 双保险清理。强制杀/崩溃时可能残留（受限于 OS/第三方进程行为；见 §11）。

### 3.5 单实例

- 锁：`app.requestSingleInstanceLock()`（基于 `userData` 路径）。第二实例静默退出（exit 0），首实例 `second-instance` → `restore/show/focus`。
- 并行/自动化：每用例使用独立 `--user-data-dir`（不同锁域），或加 `--allow-multiple-instances`。**同一 userData 且共享 workspace 并行会产生数据竞争**，不要这样用。
- 只读模式（`--print-runtime`/`--app-version`）不取锁，可在已有实例运行时执行。
- 注意：`--test-js`/`--headless` **不自动绕锁**；若前一个实例未退出，第二个测试实例会静默 exit 0（无 `TEST_JS_RESULT`）。

---

## 4. 桥接 API：`window.musicCover`

preload 通过 `contextBridge` 暴露**只读、冻结**对象（`Object.freeze` 逐层；不暴露 `ipcRenderer`/`require`/`process`/`shell`）：

```ts
window.musicCover = {
  isElectron: true,
  platform: "darwin" | "win32" | "linux",
  versions: { electron, chrome, node, app },
  api: { /* 18 后端 + 15 原生 = 33 个方法，全部返回 Promise */ },
}
```

- 版本/平台来自主进程 `mc:bootstrap` 同步 IPC（preload 阶段不依赖 `getURL()`）。
- 参数：尾部 `undefined` 自动裁剪（可选参数可省略）；参数须可 JSON 序列化；后端方法参数必须为数组。
- 失败统一 `reject(new Error(message))`；`message` 为后端/Python 的中文错误或主进程错误。

### 4.1 Python 后端方法（17；与 `rpc_server.ALLOWED_METHODS` 一致）

`ping`、`get_state`、`submit(task, params)`、`job(id)`、`jobs(limit?)`、`audio(project_id, stem_id)`、`checkpoint_audio(model_id, checkpoint_id)`、`save_upload(filename, b64)`、`delete_project(id)`、`delete_stem(project_id, stem_id)`、`set_active_project(id)`、`set_active_checkpoint(model_id, checkpoint_id)`、`delete_model(model_id)`、`save_settings(patch)`、`audio_file(path)`、`get_project(project_id)`、`cleanup_tool_projects()`。

> 任务型能力（`import`、`separate`、`convert`、`convert_file`、`train`、`preview_checkpoints`、`export_mix`、`import_model`、`download_deps`）一律通过 `submit(task, params)` 提交，**不是桥接方法**。

### 4.2 原生方法（15；主进程实现）

| 方法 | 行为 / 返回 | 校验与说明 |
|---|---|---|
| `pick_files(kind?)` | 打开原生多选对话框；**选中文件复制到 `<data_dir>/uploads/picked_<ts>_<rand>/<原名>`**（重名自动 `-1` 后缀）并返回这些 workspace 内路径；取消返回 `[]` | `kind`: `"audio"`（默认：mp3/wav/flac/m4a/aac/ogg/opus/wma/ncm/mp4/mkv/mov/webm）、`"model"`（pth/index + 音频参考）、`"any"`（所有文件）；未知 kind → reject；复制中途失败会清理本次 staging 目录；单个文件不存在/不可读 → reject |
| `pick_folder()` | 原生目录选择；返回本机路径或 `null` | 返回的宿主路径不保证在 workspace 内（备用；受限后端接口不接受） |
| `reveal(path)` | `shell.showItemInFolder`；返回 boolean | 仅允许位于 `data_dir` 或 `engines_dir` 内且**已存在**的路径；否则 `false`（不抛错）。判定同时支持词法路径与 `realpath`（`workspace`/`engines` 为软链、后端返回真实路径时仍可用，仍拒绝根外路径）；`path` 可为绝对路径，或相对工作区/项目目录的路径（如 `exports/mix_x.wav`） |
| `copy_text(text)` | 写入系统剪贴板（`clipboard.writeText`）；返回 `true` | 仅接受非空字符串。前端 `copyTextToClipboard()` 优先用原生剪贴板，失败再回退 Web `navigator.clipboard` / `execCommand`，修复打包环境下「复制路径」失败 |
| `update_check()` | 读取 GitHub `releases/latest` 并与当前版本比较；返回 `{current, latest, tag, hasUpdate, notes, publishedAt, htmlUrl, name, platform, arch, asset, assetMissing}` | 默认 feed `https://api.github.com/repos/Naiteiy/music-cover/releases/latest`；仅接受 `api.github.com`；`prerelease`/`draft` 不触发升级；版本按 semver 数字比较（忽略 `v` 前缀）；QA 可用 `MC_UPDATE_FEED`/`MC_UPDATE_CURRENT_VERSION` 覆盖 |
| `update_download()` | 下载当前平台资产→SHA-256 校验（GitHub API `digest`）→解压→版本/签名校验；返回 `{ok, version, assetName, kind, sha256, verified}`；进度经 `mc:update-progress` 事件推送 | 资产优先 API asset URL（`Accept: application/octet-stream`）再回退 `browser_download_url`；默认域名白名单 `api.github.com`/`github.com`/`objects.githubusercontent.com`/`release-assets.githubusercontent.com`；macOS 校验 Info.plist 版本 + `codesign --verify --deep --strict`；失败抛可读中文错误 |
| `update_install()` | 启动离线 helper 替换应用并重启（macOS `ditto` 替换 `.app` 后 `open -n`；Windows PowerShell 替换安装目录后启动），随后应用退出；返回 `{ok, dry, version, method, appPath, script, pid}` | macOS 要求目标应用所在目录可写；日志 `<userData>/logs/update.log`；QA 钩子：`MC_UPDATE_INSTALL_DRY=1`（不替换/不退出）、`MC_UPDATE_APP_PATH`（替换目标临时副本）、`MC_UPDATE_RELAUNCH=0` |
| `window_minimize()` | 最小化；返回 `true` | 无参数 |
| `window_toggle_maximize()` | 切换最大化；返回**切换后的** `win.isMaximized()` boolean | 前端可直接用返回值更新图标 |
| `window_is_maximized()` | 返回当前是否最大化 | 初始状态查询 |
| `window_close()` | 关闭窗口（先回包再关窗）；返回 `true` | 关窗=退出应用并清理子进程 |
| `runtime_info()` | `{python_found, python, app_dir, data_dir, engines_dir, setup_script, platform}` | 每次实时探测（1.5s 缓存） |
| `run_setup()` | 启动运行环境安装；`{started: true}` 或 `{started:false, message}` | 防重入；找不到脚本返回 `{started:false,message}`；先停旧 RPC；非交互（stdin ignore）；**v0.2.3 起固定带模型**：Windows `powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File setup_windows.ps1 -EnginesDir <dir> -Yes -WithModels`；mac/linux `bash setup_macos.sh --engines-dir <dir> --yes --with-models`（QA `--setup-args` extra 仍追加在固定参数后；v0.2.2 及以前不含模型参数） |
| `setup_status()` | `{state: "idle"|"running"|"done"|"error", tail: string}` | tail 去 ANSI、UTF-8、≤16000 字符；日志文件 `<userData>/logs/setup.log`（每次 run_setup 截断重写）；退出码 0→done，非 0→error；结束后清 Python 缓存，下次 RPC 惰性重启 |

> **2027-01-01 热修复回归测试**（软链 workspace 下的 `reveal` / `copy_path`）：
> `node tests/unit_path_guard.js`、`node tests/unit_clipboard.test.mjs`；
> Electron QA：`tests/electron_reveal_copy.js`（`MC_REVEAL_DRY=1` 时跳过实际激活 Finder；用 `--data-dir` 指向软链目录可复现原故障）。
>
> **v0.2.8 更新器测试**：`node tests/unit_updater.js`（16 组：版本比较/资产选择/URL 白名单/download+SHA/错误路径/macOS 替换 helper/Windows helper 静态）、`node tests/unit_markdown.test.mjs`（含 XSS 与 v0.2.7 更新日志渲染）、`python3 tests/run_updater_qa.py --shots /tmp/mc-upd-shots`（mock feed：启动强制弹窗/日志/Esc 无效/进度/安装中；无资产；已最新；feed 500；**全流程 0.2.7→0.2.8 替换**；截图）。详见 §5.8。

### 4.3 QA 专用全局（仅 `--test-js` / `--screenshot` / `--qa` 模式挂载）

```ts
window.__musicCoverQA = {
  shot(name: string) → Promise<string>,           // 写 PNG 到 --screenshot 目录（否则 userData/screenshots/），返回绝对路径
  resize(width, height) → Promise<{width, height, maximized}>,  // 最小 1120×720，小于则被钳制；同时复位缩放
  info() → Promise<{                             // 只读诊断（防模糊/布局/应用名断言）
    zoomFactor, window: {width,height,x,y}, content: {width,height},
    maximized, fullScreen, displayScaleFactor, zoomBlockedCount, lastZoomInput,
    appName, appVersion, appId, packaged, menuLabels, menuFirstLabel,
    dpr, inner: {width,height}, outer: {width,height}, visualScale
  }>,
  triggerZoom(action: 'in'|'out'|'reset') → Promise<{
    action, before: {zoomFactor, zoomBlockedCount},
    after: {zoomFactor, zoomBlockedCount, lastZoomInput, window: {width,height}}
  }>,  // 用 webContents.sendInputEvent 发真实 Cmd/Ctrl + '='/'-'/'0'，经 before-input-event 拦截；非法 action reject
}
```

生产（普通启动）不注入该对象。`mc:qa-shot`/`mc:qa-resize`/`mc:qa-info`/`mc:qa-zoom` 同样校验 QA 模式与调用来源。

---

## 5. 运行环境安装（run_setup）与模型

- `run_setup()` 执行 `scripts/setup_macos.sh --engines-dir <engines_dir> --yes --with-models`（Windows 对应 `setup_windows.ps1 -EnginesDir <dir> -Yes -WithModels`），env 带 `MUSIC_COVER_ENGINES_DIR`、`MUSIC_COVER_DATA`、`MUSIC_COVER_NONINTERACTIVE=1`；`stdin` 为 `ignore`，脚本无 `read`/暂停。
  - **v0.2.3 / Issue #1 起**：普通运行**固定包含** `--with-models` / `-WithModels`（安装/修复运行环境同时下载缺失模型，约 1.5 GB）；QA 模式 `--setup-args` / `MUSIC_COVER_SETUP_ARGS` 的 extra 仍追加在固定参数之后；**v0.2.2 及以前不含模型参数**（只装引擎）。模型下载失败**不中止安装**（脚本 warn/Warning 后继续、退出码 0；`MODELS_STATE`/`$ModelsState` = `未全部完成（可在应用「设置 → 缺失依赖」一键重试）`；成功 `下载完成（缺失项已安装）`）——详见 §5.3。
- 安装内容：`<engines>/app-venv`（requirements.txt：ncmdump/sherpa-onnx/numpy/soundfile/requests/psutil；**无 pywebview**）、`<engines>/uvr-venv`（audio-separator[cpu] 0.49.1 + torch 2.15.0 锁定）、`<engines>/Applio` + `.venv`（Applio requirements-engine.txt；Windows 可选 CUDA/CPU）、`ffmpeg` 检测（不自动装；mac 会探测 `/opt/homebrew/bin`、`/usr/local/bin`）、写 `<data_dir>/settings.json`（保留有效旧值）。
- 状态机：`idle → running → done|error`；运行中再次调用返回 `{started:false, message:'运行环境安装已在进行中，请稍候。'}`；应用退出会终止安装子进程（`terminateSetup`，宽限 2s，POSIX 进程组 / Windows `taskkill /T /F`）。
- 完成后：`invalidatePython()` → 下次 `runtime_info()` / RPC 使用新环境；若安装前有旧 RPC 已被终止，下一次调用自动惰性重启。
- **模型随 `run_setup` 下载（v0.2.3 / Issue #1 起）**：Electron 安装/修复默认带 `--with-models` / `-WithModels`（见上）；模型下载失败不中止安装（warn/Warning 继续、退出码 0；`MODELS_STATE`/`$ModelsState` 见 §5.3）；仍可在「设置 → 缺失依赖」或提示框「一键下载缺失依赖」重试（`submit('download_deps')`）；**v0.2.2 及以前不含模型**。模型清单/位置见 [INSTALL.md](INSTALL.md) §4。
- QA 快速测试：`UV_BIN=/path/to/uv MUSIC_COVER_SETUP_ARGS="--skip-app --skip-engines"`（见 §6.4）。

### 5.1 v0.2.2 混音 DSP（透亮度/干湿度）与打包说明

- **后端**（`backend/mixer.py`，`export_mix`）：`tracks[]` / `files[]` 每项新增可选 `brightness_db`（clamp `[-12, 12]`，默认 0）与 `wet`（clamp `[0, 1]`，默认 0）。缺省或 0 时**跳过处理**，输出与旧版逐位一致；非法数值给中文可读错误；日志记录 `透亮度 ±x dB，干湿度 n%`。
- **DSP 配方（前后端一致，见 `docs/CONTRACT_V2.md` §8.2）**：高架 3200 Hz / Q 0.7071 / gain dB（RBJ high-shelf S=1；0 dB 恒等）→ 推子/等功率 pan → 干湿混合（`dry=1-wet`、`wet`）→ 汇总；混响 IR：1.2 s、20 ms 预延迟、xorshift32（左 `0x4D435631` / 右 `0x4D435632`）、均匀噪声、`exp(-6.9078*n/N)` 包络、前 5 ms 线性淡入、一阶低通 `y+=0.5*(x-y)`、每声道 `sum(y^2)=1` 归一化；混响尾部按总时长截断，输出时长/采样率/声道不变。Python 仅用 numpy（FFT/OLA 卷积），无新增依赖。
- **前端**（`web/src/lib/mixer-engine.ts` + `MixWorkbench`/`ToolMixerPage`）：Web Audio 链为 `BufferSource → Biquad(highshelf 3200Hz, Q=0.7071) → Gain(推子) → 声像/上混（mono×0.7071；stereo×1）→ ChannelSplitter(2) → GainL(gl)/GainR(gr) → ChannelMerger(2) → dry/wet 分支 + Convolver(normalize=false, 同配方 IR) → master`；其中 `gl/gr = min(1, √2·cosθ)` / `min(1, √2·sinθ)` 与后端 `_pan_gains` 同律（**v0.2.2 P1 修复**：不再用 `StereoPanner`，消除立体声输入在中心位置的 −3 dB 差异；缺省/0 的后端输出逐位不变；mono 输入先 ×0.7071 上混为立体声）；滑块 `setTargetAtTime` 实时生效、不重启播放；导出 payload 带 `brightness_db`/`wet`；重置同时还原音量/声像/透亮度/干湿度。**预览与导出同律**：声像/电平（等功率 pan、推子/增益/Master）与后端 `export_mix` 对齐，透亮度/干湿度同配方；湿声尾部按 `total_len` 截断（不延长总时长）。
- **混音台 UI（v0.2.2 终版）**：横向轨道行（每轨一行：左控制列约 **232–243px**（1280=232 / 1440=243）——响度 -60…+6 dB 步 0.5 + 「特效」按钮（icon+「特效」+caret，默认折叠，展开=声像/透亮度/干湿度，同一时刻仅展开一轨）+ 紧凑重置；右侧横向波形约 **746px（1280 宽） / 895px（1440 宽）**；Master 横向行；行高约 88px；transport/导出在混音/导出子页签与底栏；`data-testid`：`mixer-tone-brightness`/`mixer-tone-wet`/`mixer-fx-toggle`/`mixer-volume`/`master-row`/`waveform`/`transport-progress`）。旧竖向通道条与 320–370px 左列均为中间版本，已废弃。
- **打包/发布**：`backend/mixer.py` 已在 `backend/**` 内、前端在 `web/dist/**` 内，`files` 清单/`build` 配置无需变化；`export_mix` 返回结构不变；旧项目/旧工具输出/旧 API 调用（不带新字段）行为不变。CI/打包命令与 v0.2.1 相同（见 §10）。
- **QA/验收**：`tests/test_mixer.py` 含默认逐位一致、±12 dB 高频能量、wet=0.5 干湿/尾部、clamp/非法值、tracks/files 两模式；Electron 中由 QA 以真实指针事件验证波形拖动、滑块实时性与导出 payload。细节见 `docs/QA_REPORT.md`、`docs/REVIEW.md` v0.2.2 章节；DSP 配方、JS 参考实现与测试证据见 `docs/MIXER_DSP.md`（已落盘）。

### 5.2 v0.2.3 增量（进度合并/主音量顶/10 段 EQ 按钮面板/底栏精简/`de_muffle`；已发布 2026-12-29）

- **项目页进度合并**（`ProjectDetailPage.vue`）：删除下方 `.pd-tabs` 三卡，仅保留顶部一条阶段进度并升级为可点击导航（导入 → 分离 → 音色[可选] → 混音）；节点保留连接线/状态/计数摘要（`data-testid=stage-step-<key>`、`aria-current`）；点击切换阶段；1440/1280 不换行溢出；`stage-content` 只渲染当前阶段。
- **混音台 Master 上移**（`MixWorkbench.vue`）：`master-row` 移到轨道行列表上方（色点 + Master + 主音量水平滑块 -60…+6 dB 步 0.5 + dB 值 + 导出摘要；`master-volume` 保留），底部不再重复；轨道行在其下方；等高/无横滚/底栏不变。
- **每轨 10 段图示均衡器（「EQ」按钮 → 弹出面板；`mixer-engine.ts` + `MixWorkbench.vue` + `backend/mixer.py` + `backend/dsp_eq.py`）**：
  - **入口**：每轨左侧控制行新增紧凑 **「EQ」按钮**（`data-testid=mixer-eq-toggle`、`aria-expanded`/`aria-controls`，非默认时显示小圆点；与「特效」按钮并列，左列仍 `clamp(232px,21%,268px)` 不溢出）；**默认不展开**；点击打开该轨 **EQ 面板**（同一时间仅一个；`data-testid=mixer-eq-panel`；Esc/点外部/完成关闭）；Master 无 EQ。**「特效」下拉面板**仅保留 声像 Pan、透亮度（3200 Hz high-shelf ±12 dB）、干湿度（0–100% 卷积混响）；移除 3 段 EQ 区块。
  - **10 段**：中心频率固定 `[32, 64, 125, 250, 500, 1000, 2000, 4000, 8000, 16000] Hz`；每段 ±12 dB、步 0.5 dB、默认 0；每段 RBJ **peaking**（Q=1.41，约 1 倍频程）；面板 10 根竖直滑块（带频率刻度与 dB 值；`data-testid=mixer-eq-band-0..9` + `mixer-eq-band-<i>-value`），标尺 ±12/0；实时 `setTargetAtTime` 不重启；按钮 `清晰去闷`（`mixer-eq-preset`）、`重置 EQ`（`mixer-eq-reset`）、`完成`（`mixer-eq-close`）；每轨「重置」清 响度/声像/透亮度/干湿度/10 段 EQ。
  - **「清晰去闷」预设**：10 段（32→16k）= `[0, 0, -1.0, -2.0, -1.5, -0.5, +1.0, +3.0, +2.5, +2.0]` dB，同时透亮度 +1.5 dB、干湿度 12%（声像/响度不变）；可继续手调。
  - **DSP 链与配方**：`EQ band0..9 (peaking 32..16k Hz, Q=1.41) → 透亮度(3200 shelf) → Gain → 声像/上混（mono×0.7071）→ dry/wet（1.2s IR）→ 汇总 → Master`；全部 RBJ biquad（`backend/dsp_eq.py` 共享实现，numpy-only）；**默认/全 0/缺省 → 旧路径逐位一致**，每个 0 dB 段跳过。
  - **Web Audio**：在 3200 highshelf 前串联 10 个 `BiquadFilterNode('peaking', freq, Q=1.41, gain=band)`；实时更新 `gain` 不重启；`exportTracks`/payload/mock/`__mcLastExport` 使用 `eq_bands_db`（10 元数组）。
  - **导出**：`export_mix` tracks/files 新增可选 **`eq_bands_db`**（长度必须为 10 的数值数组；缺省/null → 全 0；每项 clamp [-12,12]；非数组/长度≠10/非数字/bool/NaN/Inf → 中文可读错误；数字字符串接受）；旧 `eq_low_db`/`eq_mid_db`/`eq_high_db` **废弃（不再使用）**；日志保留 `透亮度 ±x.x dB，干湿度 n%` 子串，任一 EQ 段非零时追加 `，EQ 10段 32Hz +2.0/125Hz -1.5/4kHz +3.0 dB`（只列非零段）；默认不追加；返回仍 `{rel,path,duration}`。`docs/MIXER_DSP.md` §10 已同步 10 段配方/验证（替换原 3 段）。
  - **旧 3 段 EQ 作废**：`mixer-eq-low/mid/high` 三滑块与 `eq_low_db/eq_mid_db/eq_high_db` 为 v0.2.3 中间设计（23:40 旧包），已作废；旧 3 段测试/文档同步替换为 10 段。
- **`de_muffle` 清晰人声**（`backend/de_muffle.py` + `backend/rvc.py`）：`convert`/`convert_file` 可选 `de_muffle?: bool`（默认 `false`）；UI 转换页默认勾选、可关 A/B；DSP：`highpass 70 Hz Q0.7071 → peaking 250 Hz -2.5 dB Q1.0 → peaking 3500 Hz +3.0 dB Q0.9 → high-shelf 9000 Hz +2.5 dB S=1`（确定性、只作用于转换后干声，`de_electric` 之后；不改时长/采样率/声道；未启用/0 不处理且旧输出逐位一致；失败保留转换并回填 `de_muffle=false`+`de_muffle_error`+日志警告；成功 `de_muffle=true`）；新预设「清晰（去闷）」（`protect 0.33` / `index_rate 0.6` / `rmvpe` / 原调 / 去电音开 / 清晰人声开），保留「自然（少电音）」（`protect 0.33` / `index_rate 0.5` / `rmvpe` / 原调 / 去电音开 / 清晰人声关）；**`protect` 官方语义：0.5=关闭保护、数值越低保护越强，故两预设统一 0.33**；调研与排查表见 `docs/DE_FAKE.md`（不夸大：不是 AI 音质修复/修音，模型与数据第一因素）。
- **底栏精简**：各页摘要 ≤3 关键项（Voice=源/音色/去电音+清晰人声；Mix=transport+发声/主音量/格式；新建=原唱/项目/自动分离；分离=选项/已有 N 条分轨/临时|正式项目；训练=素材/模型/N 轮；阻塞/警告 chip 仅必要）；参数/结果/预设等明细移入页面；**底栏规格不变**（68px 单行 / 主 42 / 次 36 / 内容留白 108 / Toast 88）；1440/1280 不溢出、不裁关键项。
- **测试**：`tests/test_mixer.py`（+10 段 EQ）：默认/全 0/缺省逐位一致、单段/多段频响（32Hz/125Hz/1kHz/4kHz/16kHz 对独立 RBJ 参考）、组合链、`eq_bands_db` 长度/类型/clamp/错误无残留、tracks/files 同 SHA、日志、3min 性能；`tests/test_v023_eq.py`（10 段）；`tests/test_rvc.py` + `tests/test_v023_demuffle.py`（默认不处理逐位一致、四段频响/时长采样率声道、失败回退、与 de_electric 顺序、预设）；QA/REVIEW 结果见 `docs/QA_REPORT.md`/`docs/REVIEW.md` v0.2.3/v0.2.3b 章节。
- **打包/发布**：`backend/dsp_eq.py`、`backend/de_muffle.py` 在 `backend/**` 内、UI 在 `web/dist/**` 内 → `files`/`build` 配置无需变化；无新增 Python/npm 依赖（DSP numpy-only）；**v0.2.3 已发布**（2026-12-29；tag `v0.2.3`→`34dd1f1`；CI run 52429843988；Release 6 附件）。

---
### 5.3 Issue #1（v0.2.3；已发布 2026-12-29）：安装含模型 + 下载鲁棒性/国内镜像

> 现象（GitHub issue #1，v0.2.1 macOS）：点「安装/修复运行环境」后引擎 3/3 就绪，但一直提示缺少 RVC 预训练资源（contentvec / rmvpe / fcpe / f0G40k / f0D40k）。根因：`run_setup` 只装引擎不下载约 1.5 GB 模型；RVC 预训练走 HF Xet 国内易失败；提示框无直接下载入口；可选 `swift.onnx` 拖累必需下载。

- **Electron `run_setup`**（`electron/main.js`）：macOS args 追加 `--with-models`（`[SETUP_SCRIPT, '--engines-dir', ENGINES_DIR, '--yes', '--with-models']`）；Windows 追加 `-WithModels`（`... '-EnginesDir', ENGINES_DIR, '-Yes', '-WithModels'`）；**QA `--setup-args` extra 仍 `args.concat(extra)` 追加**；注释说明安装含模型/失败非致命/重试。前端 `setupManualCommand`（`web/src/lib/store.ts`）同步带 `--with-models` / `-WithModels`。
- **脚本非致命**（`scripts/setup_macos.sh` / `scripts/setup_windows.ps1`）：`--with-models`/`-WithModels` 下 `download_models.py` 失败 → mac `warn "模型下载未全部成功（运行环境已就绪，安装继续）…"` + 继续；win `Warning "…"` + 继续（不 `throw`）；无解释器时同样 warn/Warning 继续；`MODELS_STATE`/`$ModelsState` = **`未全部完成（可在应用「设置 → 缺失依赖」一键重试）`**；成功 = `下载完成（缺失项已安装）`；**退出码 0**（脚本不 `die`/不 `throw`，`if cmd; then` 分支不触发 `set -e`/trap）；`--help`/注释说明 Electron 安装默认含模型（约 1.5 GB；RVC 预训练约 780 MB）与失败重试；未带参数时行为不变（提示待下载）。
- **前端**（frontend 范围，非 infra 改动）：设置页「检测到 N 项需要处理」提示框新增主按钮「一键下载缺失依赖（约 X MB）」（`download_deps`，下载中禁用/spinner，与下方「缺失依赖」同源；完成后刷新）；`SystemBanner`/`RuntimeSetupCard`/安装完成 toast 文案：安装完成仍有缺失 → 警告「运行环境已就绪，仍有 N 项模型未下载…点一键下载重试」，否则成功提示；`setupManualCommand` 含 `--with-models`/`-WithModels`。
- **下载鲁棒性**（`backend/downloads.py`）：`_download_to` 重试（**首试 + 3 次重试**，退避 0.5/1/2 s，60 s 超时）+ `.part`/`Range` 断点续传（206 追加/200 重下；Content-Length 与最终大小校验；失败保留有效 `.part`）+ 日志记录重试/续传/来源；`download_missing` 按 `urls` 顺序尝试全部来源（`hf-mirror` **1 次**、ModelScope/HF **各最多 2 次**），失败继续其余项、汇总失败项+重试提示、成功后清缓存重检；可选 `rvc.swift` 不参与必需下载/失败清单；`deps()` 的 `urls` 含全部回退镜像与 `sources`。
- **国内镜像回退**（`backend/rvc.py`）：RVC 预训练 URL 顺序 = **`hf-mirror` → ModelScope → HuggingFace**；contentvec `pytorch_model.bin`（189 MB，与官方 378 MB 在 `HubertModel` 输出逐值一致、config 同 SHA `2ddde063…`）、`config.json`（同 SHA）、rmvpe（`6d62215f…` 逐位一致）、f0G40k（`3b2c4403…`）、f0D40k（`6b6ab091…`）；fcpe（`licyks/rvc-model`，torchfcpe 兼容、仅最后回退、非 Applio 同名文件逐位一致，日志注明）；`swift.onnx` optional；每 URL 最多 2 次尝试 + 合理超时；日志注明来源；不新增第三方依赖。
- **测试**：`tests/test_scripts.py` 新增 `test_09_issue1_install_includes_models` + 既有断言扩充（`main.js` `--with-models`/`-WithModels` + QA extra；mac 不 `die`/state/无解释器 warn/`bash -n`；win 不 `throw`/`$ModelsState`/help）**9/9 PASS**；`tests/test_packaging.py` 增断言并 **13/13 PASS**；后端下载/镜像单测与 QA 端到端（缺 contentvec `config.json`→一键下载→恢复+sha 校验、`download_models.py --list`、镜像可达/哈希）结果见 `docs/QA_REPORT.md`/`docs/REVIEW.md` Issue #1 章节：QA v0.2.3 / Issue #1 终稿（`docs/QA_REPORT.md` §0.3c，09:52，237,164 B）：`ui_electron_report.json` **1055 checks / 1055 passed / 0 failed / 0 JS error / 32 图 / shot_quality**；`flow` 1008/1008、`layout` 1017/1017、`interact` 1022/1022、`v023` 1023/1023、`v023c` **24/24**（真实缺 contentvec `config.json`→首页 Banner/设置提示框/`--with-models` 手动命令→点击一键下载→`download_deps` done（hf-mirror）→恢复 SHA `2ddde063…` 与备份一致；1440/1280 无溢出；新图 31/32）、`desktop` PASS；**`packaged` PASS**（firstrun_nopy 4.54s + real_env 10.33s；`12-setup-firstrun.png` 09:52 新包重拍）+ **`test_packaging` 13/13 PASS**（11.85s，新包；devmgr 独立复跑 13/13 20.025s）；后端 `test_downloads_v023` 14/14、QA 独立 `test_downloads_indep_qa` 5/5、`test_scripts` **9/9**（含 `test_09_issue1_install_includes_models`）、`test_state` 5/5、`test_v023_eq` 7/7、`test_mixer` 20/20、`v022_dsp` 8/8、`test_rvc test_08` PASS 5.01s；QA mock 35/35、frontend mock 73、真实 Electron 21；**devmgr 独立复核**：下载鲁棒性 **12/12**（重试/206 续传/忽略 Range 覆盖/Content-Length/`.part`+meta 跨 run/跨 URL 丢弃/416/404/预算/optional/失败继续汇总）、RVC 镜像/可选/恢复 **7/7**；rmvpe/f0G40k/f0D40k 与官方逐位一致、contentvec 镜像 == `official.half()` 且 `HubertModel` 输出 maxdiff=0.0、fcpe 官方+镜像均 torchfcpe 加载推理、config 同 SHA `2ddde063…`、ModelScope 直连 config 0.46s、hf-mirror 真实恢复 1.4s；`setup_macos.sh` 沙箱失败非致命 **EXIT=0** + `未全部完成（…一键重试）`；隔离 rvc_dir 缺 config 真实 Electron **15/15**（警告框/按钮/下载中禁用+spinner+aria-busy/恢复 SHA/1280+1440 无溢出）；v0.2.3b 回归新 dist 1440/1280 各 33/33；详见 `docs/ISSUE1_FIX.md` 与 QA §0.3c。**截图 32 张（01–32）**：新增 `31-settings-warning-download.png`（466,424 B/09:51，设置页提示框「一键下载缺失依赖（约 1 MB）」）、`32-home-banner-rvc-missing.png`（329,628 B/09:51，首页 RVC 预训练缺失 Banner）；旧 30 张中 01/11/12/06/10/14/22–25/27/28/30 等重拍、15/18/19/20/29 沿用（详见 QA §0.3c.4）。`test_v023_demuffle` 沿用 v0.2.3 结论（主机内存压力 OOM 137 非产品 + 交叉证据）；RVC 推理跨 run 非确定性为既有特性。。
- **打包/发布**：脚本在 `scripts/**`、`backend/downloads.py`/`rvc.py` 在 `backend/**`、UI 在 `web/dist/**` → `files`/`build` 配置无需变化；无新增 Python/npm 依赖；**v0.2.3 已发布**（2026-12-29；tag `v0.2.3`→`34dd1f1`；CI run 52429843988；Release 6 附件）；关联 issue #1（`Refs #1`，不自动关闭，issue 保持 open 待反馈）。

---
### 5.4 v0.2.4 本地候选增量（未发布）：专辑封面 / 项目页按钮 / 混音台左列 4 行

> 背景（CONTRACT_V2 §11，用户反馈）：① 添加歌曲专辑封面（默认取文件内嵌封面；取不到不展示；整个项目流程头部显示）；② 项目页按钮/删除与徽标重叠；③ 混音台音轨左侧按钮太紧凑。**仅本地候选：未 push/tag/CI/Release/gh**（当前已发布仍 v0.2.3）。

- **专辑封面**：
  - 提取（导入时执行；失败/没有不报错、不阻塞导入）：MP3 ID3v2 `APIC`/`PIC`（front cover type 3 优先）、FLAC `PICTURE`（type 3 优先）、M4A/MP4 `covr`；NCM 解密后的文件内嵌封面；可选 ffmpeg 回退（仅当系统 ffmpeg 可用且纯解析未取到）；上限约 8 MB，magic 校验（JPEG/PNG/WebP），不支持/损坏忽略；Ogg/WAV 等无内嵌 → 不展示。
  - 存储：`workspace/projects/<pid>/cover.<jpg|png|webp>`；成功 `project.source.cover = "cover.jpg"`（相对项目目录）；不写入 `original/`/`stems/`；删除项目随目录清理；失败不留半成品。
  - API：**`project_cover(project_id)` → `{data_url, mime, size}`**；无封面 `{data_url: null, mime: ""}`；校验项目存在/封面在项目目录内/mime 合法；按需加载（不把 base64 塞进 `get_state`/`get_project`）；`bridge.ts`/mock 同步；错误可忽略（不弹错）。
  - UI（`ProjectDetailPage` 头部，分离/音色/混音三阶段共用）：有封面 → 头部左上圆角封面约 84×84、`object-fit: cover`（替换原渐变音乐图标占位；`data-testid="project-cover"`、`alt="专辑封面"`；保留格式小标）；**无封面 → 不渲染任何封面占位/元素**（头部自适应）；加载失败隐藏；不影响头部按钮/进度条；1440/1280 不重叠/不溢出；mock 带封面示例（`?cover=1`）；项目列表卡片本轮不强制显示封面。
- **项目页按钮布局**：
  - `ProjectCard`：移除封面右上浮动删除图标（与 `MP3` 等格式徽标重叠）；删除只在底部操作行（`打开项目` / `删除` / `下一步`）；格式徽标与封面图标左右分布不重叠；按钮/文字间距 ≥6px；compact 卡（首页最近项目）无操作行/无浮动删除；1440/1280 不重叠/不溢出。
  - `ProjectDetailPage` 头部 `pd-actions`：gap ≥8px、分组清晰、删除与其它按钮分隔（左侧分隔线/额外间距）、`flex-wrap` 允许换行；长项目名、1280/1440 下按钮/标题/进度条不重叠；保留 `在文件夹中显示 / 去混音台 / 导出 / 删除` 与现有 testid/title/aria。
- **混音台左列 4 行**（`MixWorkbench.vue`）：左列宽保持 `clamp(232px,21%,268px)`（1280=232 / 1440=243；波形 746/895 不变），3 行 → **4 行**：① head（色点+音色名+M/S/试听/删除）；② meta（子标题+kind/状态徽标）；③ 音量行（`响度`+range 占满剩余+dB 值，不再放按钮）；④ **操作行**（`特效` icon+文字+caret、`EQ`、`重置`：高约 26px、字号 11px、内边距 8–10px、间距 6–8px；`重置` 可右对齐；不换行/不溢出/不裁切；保留默认/激活态与圆点）。行高约 88→**118–124px**；Master 行对齐同高（第 1–3 行同结构，第 4 行导出摘要 `导出格式 WAV · 参与导出 N/M 条 · 保存至 …`，右侧仅说明提示）；轨道/Master 等高差 ≤2px；展开特效约 +100px（`fx-panel` 不变）；EQ 浮层仍 880×389 不改行高；5 轨纵向滚动、无横滚；保留 `mixer-volume`/`mixer-volume-value`/`mixer-fx-toggle`/`mixer-eq-toggle`/`channel-reset`/`master-row`/`master-volume`/`channel`；`特效`/`EQ`/`重置` rect 互不重叠、距左列边界 ≥4px、文字不截断。
- **附带**：v0.2.3 Release Contributors「1280」误识别已在 v0.2.3 发布说明清理并 `gh release edit`（发布记录修复，非 v0.2.4 代码）。
- **打包/发布**：后端在 `backend/**`、UI 在 `web/dist/**` → `files`/`build` 配置无需变化；无新增 Python/npm 依赖；**v0.2.4 仅本地候选：未 push/tag/CI/Release/gh**，GitHub 仍 v0.2.3（`72a8386` 为 docs 修复）；不发布待用户明确要求。详见 `docs/RELEASE_NOTES_v0.2.4.md`。

---
### 5.5 v0.2.5 增量（已发布 2026-12-30）：混音台左列再收窄 + 音量滑块对称 ±24 dB（0 dB 居中）

> 背景（CONTRACT_V2 §12，用户反馈）：① 混音页面左侧再窄一点；② 调整分贝的滑块现在增大不了很多声音，要一半一半默认在中间，0 dB。**v0.2.5 已发布（2026-12-30）**（tag `v0.2.5`→`709bd58`；CI run 52660737328；Release 6 附件；v0.2.4 本地候选作废/历史）。

- **混音台左列再收窄**（`MixWorkbench.vue`/样式）：`.tr-main` 第一列 `clamp(232px,21%,268px)` → **`clamp(192px,17%,212px)`**（1280≈192 / 1440≈197）；`≤1120px` → `clamp(184px,22%,204px)`；`≤900px` 仍单列；列 gap 10（`≤1120` 8）。右列波形随之变长约 **786px（1280 宽） / 941px（1440 宽）**（原 746/895；实测为准 ±4px）；行宽/行高（约 122px）/4 行结构/Master 同宽不变。左列 4 行（head：色点+音色名省略+`title`+M/S/试听 22px+删除 20px；meta：子标题省略+kind/状态徽标；音量行：`响度`+range flex+dB 值；操作行：`特效`+`EQ`+`重置`，高 26、gap 7、重置靠右）在 192px 内不溢出/不换行/不裁关键值；按钮 rect 互不重叠、距列边 ≥4px；5 轨纵向滚动、无横滚；1440/1280 无溢出；`data-testid`/aria/交互/EQ 面板（880×389）/FX 展开不变。
- **音量滑块对称 -24…+24 dB，0 dB 居中**：每轨「响度」与 Master「主音量」统一 `min=-24, max=24, step=0.5`（`-24,-23.5,…,0,…,+24`）、**默认 0 dB**、thumb 位于轨道正中；`data-testid=mixer-volume`/`master-volume` 的 `min/max/step/value` 同步；`mixer-engine` `GAIN_MIN=-24, GAIN_MAX=24`（`setGainDb`/`setMasterGainDb` clamp）；`gainFill`/电平表映射 `(db+24)/48`；后端 `GAIN_LIMIT_DB=(-80,24)` 已接受 +24（不改；验证 payload/log/导出/削波）；**视觉**：对称中点填充（0 dB 中心→当前 thumb 高亮；正向向右、负向向左，其余轨道灰）+ 轨道 50% 处 **0 dB 中心刻度**（细线；thumb 居中时被覆盖、移动后可见）；dB 值显示 `0.0 dB`/`+24.0 dB`/`-24.0 dB`；`title`/aria `-24…+24 dB（0 dB 居中）`；+24 dB ≈15.85×、-24 dB≈0.063×；大幅提升可能削波（保留后端硬限幅 ±1 + 警告）；默认 0 dB 导出逐位一致；移除界面/测试/当前文档中的旧 `-60…+6 dB` 范围文案（历史注记可留）。
- **v0.2.4 本地候选改动继续包含**：专辑封面（`project_cover` RPC/`project-cover`/`source.cover`/无封面不渲染/仅内嵌不联网）、项目页按钮布局（ProjectCard 去浮动删除、`pd-actions` gap/分隔/`flex-wrap`）、混音台左列 4 行（Master 同高 122、第 4 行导出摘要、展开 +100、EQ 浮层不变）；**v0.2.4 本地候选作废/历史**（旧 0.2.4 本地包已移出 `release/` 至 `/tmp/mc-obsolete-release-v024/`）。
- **兼容性**：默认 0 dB 导出逐位一致；旧范围 `-60…+6` 项目/设置中的增益按新范围 clamp 到 `-24…+24`（低于 -24 的旧负增益夹到 -24 dB）；旧项目无封面不显示、无需迁移；`project_cover` 为可选新增 RPC；未改数据格式/打包配置/安装脚本。
- **打包/发布**：后端 `GAIN_LIMIT_DB` 未改，UI/引擎在 `web/dist/**`、样式在 `web/dist/**` → `files`/`build` 配置无需变化；无新增 Python/npm 依赖；**v0.2.5 已发布**（tag `v0.2.5`→`709bd58`；CI run 52660737328；Release 6 附件；下载/校验以 Release v0.2.5 为准）。详见 `docs/RELEASE_NOTES_v0.2.5.md`。

---
### 5.6 v0.2.6 增量（已发布 2026-12-30）：应用界面英文选项（i18n）

> 用户要求：应用页面提供英文选项（默认简体中文；设置页切 English 后刷新并持久化，重启保持；v0.2.6 已发布 2026-12-30）。约定见 `docs/I18N.md`。

- **语言切换/持久化**：`settings.language`（`zh` 默认 / `en`；`backend/config.py` `normalize_language`、`load/save_settings` 保留、其他设置 patch 不清掉、旧 settings.json 无 language→zh）；设置页 `LanguageSwitch.vue`（`data-testid="settings-language-card"`；下拉 `data-testid="settings-language"`，选项 `简体中文`/`English` 原生语言名不译）；切换 = `save_settings({language})` → `localStorage 'mc.uiLang'` 首屏缓存 → 刷新 renderer（模块级 `t()` 重建）→ 立即生效；重启保持（后端 settings + 缓存；仅后端 en 无缓存时 `syncLanguageFromSettings` 一次性 reload，`sessionStorage 'mc.langSync'` 防循环）；`<html lang>` 同步 `zh-CN`/`en`；页面/路由标题随语言。
- **核心 API**：`web/src/lib/i18n.ts`：`t('中文源串', {vars})`（源串即 key；词典按区 `web/src/lib/locales/en/{common,projects,voice,mixer,tools,backend}.ts`，`t` 合并全部）；`tm(后端消息)` 先精确表、再 `backend.ts` 正则规则（变量/数字/路径模板，只命中中文），未知原样返回（缺译不破坏界面）；`hasCjk()` 供检查；`LANG_OPTIONS`。
- **覆盖**：模板可见文本/属性（title/aria-label/placeholder/alt/组件 props）/脚本可见字符串（toast/确认框/错误/校验/禁用原因/空态/派生标签/动态拼接）；页面：首页/项目列表/新建/项目详情三阶段/工具四页/设置/顶栏与任务中心/模型库/导入模型弹窗/删除确认/提示与错误；后端 job stage/message/error、引擎/依赖/安装/下载状态经 `tm()`（`docs/I18N_BACKEND.md` 记录范围/规则/已知未译/证据；原始长日志 `job.log` 行可保留中文）。
- **不翻译**：品牌/技术名（`MusicCover Studio`/`Applio`/`UVR`/`RVC`/`FFmpeg`/`ncmdump`/`sherpa-onnx`/`hf-mirror`/`ModelScope`/`HuggingFace`/`ContentVec`/`rmvpe`/`fcpe`/`f0G40k`/`f0D40k`/`swift` 等）、格式/技术标识（`WAV`/`MP3`/`FLAC`/`M4A`/`NCM`/`EQ`/`FX`/`M/S`/testid/CSS/URL/路径/环境变量/命令）、用户数据（项目名/歌名/模型名/文件名/路径/日志原文）、原生语言名、注释。
- **覆盖检查/测试**：`scripts/check_i18n.py`（忽略注释/`locales/en/*`；允许 `简体中文`）目标 **0**；`tests/electron_v026_i18n.js` + QA §0.3h：默认 zh、切 EN→刷新→重启保持、9 路由 EN CJK 残留扫描、关键流程 EN 交互、1440/1280 无溢出、切回 zh；中文回归（flow/layout/interact/v023/v024/v025/desktop/packaged/test_packaging）。
- **英文布局**：英文文案可能略长——混音台左列仍 192/197、波形 786/941，`FX` 59×26 / `EQ` 34×26 / `Reset` 48×26（Reset 右缘在左列内、距边 4）；项目页按钮/卡片/设置/模型库/弹窗/工具页 1280/1440 不溢出；实测 9 路由 1280/1440 无横滚、CJK 残留 0（允许项除外）。
- **打包/发布**：UI/词典在 `web/dist/**`、后端语言设置/归一在 `backend/config.py` → `files`/`build` 配置无需变化；无新增依赖；**v0.2.6 已发布**（2026-12-30；tag `v0.2.6`→`e72fb89`；CI run 52712337146；Release 6 附件；下载/校验以 Release v0.2.6 为准）。详见 `docs/RELEASE_NOTES_v0.2.6.md`、`docs/I18N.md`、`docs/I18N_BACKEND.md`。

---
### 5.7 v0.2.7 增量（已发布 2026-12-30）：macOS ad-hoc 深度签名 + 首次打开帮助（修复「已损坏」）+ 运行时不污染签名

> 用户反馈：下载后 macOS 报「已损坏，无法移到废纸篓」。根因：无 Developer ID 时外层 `.app` 仅 linker-signed、未完整签名；浏览器 quarantine 后 Gatekeeper 误判。**v0.2.7 已发布 2026-12-30**（tag `v0.2.7`→`1bfbe2f`；CI run 52758659433；Release 6 附件；用户侧已确认「仍要打开」并手动允许）。

- **构建期 ad-hoc 深度签名**：`scripts/after_pack_macos_sign.cjs`（`package.json` `build.afterPack`）：对 `.app` 执行 `codesign --force --deep --sign - --timestamp=none` + `--verify --deep --strict`；产出有效本地签名（`Identifier=com.naiteiy.musiccover`、`flags=adhoc`、`Sealed Resources files=50`）。配置 `CSC_LINK`/`CSC_NAME`/`CSC_IDENTITY`（Developer ID）时钩子自动让位正式签名；`MC_ADHOC_SIGN=0` 可跳过（仅实验；DMG 步骤拒绝未通过校验的 app）。
- **打包/CI 校验**：`scripts/make_dmg.sh` 打 DMG 前强制 `codesign --verify --deep --strict`（失败中止）；DMG 内加入 `Open MusicCover Studio.command`（755）与 `FIRST LAUNCH.txt`（644）及 `/Applications` 软链；`.github/workflows/build.yml` 新增步骤校验 arm64/x64 app 与每个 DMG 内 app 签名 + helper/guide。
- **首次打开帮助**：`scripts/open_macos.command`（未安装时从当前目录 `ditto` 复制到 `/Applications`、`xattr -dr com.apple.quarantine`、`open -a`；`unset ELECTRON_RUN_AS_NODE`；支持 `MC_APP_PATH`/`MC_SOURCE_APP`/`MC_DRY_RUN=1`/`MC_SKIP_OPEN=1`）与 `scripts/FIRST_LAUNCH.txt`（方式 A 系统设置 → 隐私与安全性 → 「仍要打开」；方式 B helper；方式 C `xattr`+`open`；「已损坏」核对 SHA/重新下载，勿点移到废纸篓；v0.2.6 及更早说明；未公证与未来 Developer ID 预留）。**helper 升级逻辑**：已装旧版（如 v0.2.6）时比较版本——源更新→提示替换（旧版运行中→提示先 ⌘Q、不替换；`MC_ASSUME_YES=1` 非交互；替换保留 `~/Library/Application Support/MusicCover Studio` 数据）；同版本/旧源不替换；支持 `MC_DRY_RUN=1`/`MC_SKIP_OPEN=1`。
- **用户侧实测（Gatekeeper）**：ad-hoc 深签 app 模拟 Safari quarantine 后 `open` → 不再「已损坏」；弹「正在验证…」→ 系统设置 → 隐私与安全性 → 「已阻止“MusicCover Studio.app”以保护 Mac」+「仍要打开」→ 管理员认证后打开；`spctl` 对 ad-hoc 未公证应用仍 `rejected`（预期）。
- **运行时保持签名有效（禁止向签名包写 `__pycache__`）**：`electron/main.js` `childEnv()` 设 `env.PYTHONDONTWRITEBYTECODE='1'`；`backend/rpc_server.py` 顶部 `sys.dont_write_bytecode=True`；签名 sealed resources 含 `Contents/Resources/app/backend/**`，运行真实 Python 不再新增 `.pyc` → `codesign --verify --deep --strict` 保持有效（此前运行后 17 个 `.pyc` 出现即失效）；`tests/test_macos_signing.py` 增 `test_06b`（静态两处防护）/`test_20b`（包内无 `__pycache__`）与 helper 升级逻辑测试，**现共 18 tests（18/18 OK）**。
- **版本**：0.2.7（root/web/lock/config/store/fallbacks/App key/test_v021_assets；UI 仅版本串变化）；保留 v0.2.6 全部功能（i18n 中文默认/English、混音台 192/197、滑块 ±24/0 居中、封面/按钮/4 行、10 段 EQ、Issue #1 等）。
- **打包/发布**：`afterPack`/`make_dmg.sh`/CI 校验改动；无新增 Python/npm 依赖（`codesign` 系统自带）；**v0.2.7 已发布**（tag `v0.2.7`→`1bfbe2f`；CI run 52758659433；Release 6 附件；下载/校验以 Release v0.2.7 为准；本地验证包移出 `release/` 至 `/tmp/mc-obsolete-release-v027/` 仅历史）。详见 `docs/RELEASE_NOTES_v0.2.7.md`。

---

### 5.8 v0.2.8 增量（已发布 2027-01-02）：应用内 GitHub 更新 + 强制升级弹窗 + 更新日志；reveal/copy 修复

- **新增文件**：`electron/updater.js`（纯 Node，可单测）；`web/src/lib/updater.ts`（状态/启动检测/手动检测/升级流程/进度订阅）；`web/src/lib/markdown.ts`（安全 Markdown 渲染）；`web/src/components/UpdateModal.vue`（强制弹窗）；`web/src/lib/locales/en/update.ts`（英文串）；`tests/unit_updater.js`、`tests/unit_markdown.test.mjs`、`tests/update_mock_server.py`、`tests/run_updater_qa.py`、`tests/electron_updater_*.js`。
- **原生方法**（API 33 = 18 后端 + 15 原生）：`update_check` / `update_download` / `update_install`；进度事件 `mc:update-progress`（preload 暴露 `musicCover.onUpdateProgress` / `offUpdateProgress`，非冻结 API 方法）。
- **启动检测**：`App.vue` onMounted（bootApp 后）→ `bindUpdateProgress(); scheduleStartupUpdateCheck()`（约 1.2s 后静默 `update_check`；网络失败不打扰用户）。发现新版本 → 强制弹窗打开（`updateState.modalOpen`）。
- **强制升级弹窗**：无关闭按钮；`Esc`/遮罩不关闭；只能「立即升级」或「退出应用」；展示版本（当前→新）、发布日期、更新包名/大小/SHA-256、更新日志（Markdown 渲染：标题/列表/粗体/行内代码/代码块/表格/引用/链接，全部先 HTML 转义，链接仅 `http(s)`）；下载进度（百分比+已下载/总大小）、校验/解压/安装阶段；下载/校验/安装失败→错误提示 +「重试」+「重新检查」+「退出应用」；无平台资产时主按钮变为「打开发布页」+「重新检查」+「退出应用」。
- **设置页**：新增「UPDATE · 更新 / 软件更新」卡片（`data-testid="settings-update"`）：当前版本、说明、最近状态、**检查更新**（`data-testid="settings-check-update"`）、**更新日志** 外链（`/releases/latest`）；已最新手动检查 → toast「已是最新版本 vX」；失败 → 卡片状态 + toast。
- **一键升级流程**：`update_check` → 点「立即升级」→ `update_download`（下载→SHA-256→解压→版本+codesign 校验）→ `update_install`（helper 等旧 PID 退出→替换→重启）。macOS helper：`ditto` 替换 `/Applications/MusicCover Studio.app`（`MC_UPDATE_APP_PATH` 可覆盖）、清 quarantine、`unset ELECTRON_RUN_AS_NODE` 后 `open -n`，失败自动回滚旧 app；Windows helper：PowerShell 等进程退出→替换安装目录→重启；日志 `<userData>/logs/update.log`（`update.log` 追加，含 `swapped app ok`/失败原因）。
- **资产与安全**：macOS arm64→`*-arm64.zip`；macOS x64→`*-x64.zip`；Windows x64→`*-x64-win.zip`（兼容 GitHub 点号文件名；`setup.exe` 不用于自动替换）。默认仅信任 `api.github.com` feed 与 GitHub 相关资产域名；SHA-256 来自 GitHub API `digest`（缺失则跳过校验并在结果 `verified=false`）；macOS 更新包必须通过 `codesign --verify --deep --strict` 且 Info.plist 版本匹配，否则中止。
- **QA 钩子（测试/排障）**：`MC_UPDATE_FEED`（mock feed，允许 `http://127.0.0.1`）、`MC_UPDATE_CURRENT_VERSION`（模拟当前版本）、`MC_UPDATE_APP_PATH`（替换目标，用于临时副本）、`MC_UPDATE_RELAUNCH=0`、`MC_UPDATE_INSTALL_DRY=1`（下载/校验/解压但不替换/不退出）。
- **已知限制**：Windows 自动替换仅 CI 构建 + 静态单测（未实机）；macOS 自动替换已实机用临时目标副本验证（0.2.7→0.2.8，codesign/Info.plist/helper 日志/无残留）；无 Developer ID/公证；Linux 不支持应用内更新；离线时启动检测静默、手动检查提示错误。
- **修复并入**：软链 workspace 下 `reveal` 失败（`electron/path_guard.js` realpath 归属 + 相对路径候选）、打包环境「复制路径」失败（原生 `copy_text` + 三路回退），详见 §4.2。

## 6. CLI 与 QA 自动化

### 6.1 启动方式

```bash
# 开发/源码（推荐；自动清除 ELECTRON_RUN_AS_NODE）
npm run electron:dev -- <flags>

# 或启动脚本（会检查 web/dist；缺 dist 时尝试 bun 构建）
bash scripts/start_macos.command <flags>

# 开发机并排布局（后端 Python 用 ../envs/uvr/bin/python）
bash scripts/dev_run_macos.sh <flags>

# 打包版二进制（Finder 双击等价；自动化时注意 unset ELECTRON_RUN_AS_NODE）
env -u ELECTRON_RUN_AS_NODE "release/mac-arm64/MusicCover Studio.app/Contents/MacOS/MusicCover Studio" <flags>
```

> ⚠️ **`ELECTRON_RUN_AS_NODE` 陷阱**：某些 IDE/DSH/Node 集成环境会设置 `ELECTRON_RUN_AS_NODE=1`（甚至其 `node` 包装器会重新注入）。此时直接执行 Electron 二进制或 `node_modules/.bin/electron` 会以 Node 模式运行（`electron --version` 输出 `v24.x` 而非 `v45.8.2`，`app` 未定义）。`npm run electron:dev`（`scripts/launch_electron.mjs`）与 `start_*.{command,bat}` 已处理；**自动化脚本直启 Electron 二进制/打包二进制时请 `env.pop('ELECTRON_RUN_AS_NODE', None)` 或 `env -u ELECTRON_RUN_AS_NODE`**。正式用户从 Finder/开始菜单启动不受影响。
>
> ⚠️ **`--debug` 与 Electron 自身冲突（v0.2.1 修复）**：Electron/Node 会把 `--debug` 当作已废弃的 `node --debug` 并拒绝：`electron: [DEP0062]: node --debug and node --debug-brk are invalid`，进程直接退出（code 9），主进程代码不会执行。因此应用层调试开关为 **`--mc-debug`**：`npm run electron:dev -- --debug`、`scripts/start_macos.command`、`scripts/dev_run_macos.sh`、`scripts/start_windows.bat` 会自动把 `--debug` 映射为 `--mc-debug`；**直接执行 Electron 二进制时请传 `--mc-debug`**（或设 `MUSIC_COVER_DEBUG=1`）。

### 6.2 完整 flag 表

| flag | 说明 |
|---|---|
| `--test-js <file|inline>` | 等 `did-finish-load` + `--test-wait` 后 `webContents.executeJavaScript(code)`（**支持 async/await/Promise**，会 await 结果）；输出 `TEST_JS_RESULT: <JSON>` 后退出（exit 0）；异常输出 `TEST_JS_ERROR: <msg>` 并 exit 1。`<arg>` 若为存在的文件则读文件内容，否则当作 JS 代码 |
| `--test-wait <秒>` | 页面加载后等待时间，默认 3（≥0） |
| `--test-timeout <秒>` | `--test-js` 兜底超时，默认 240；超时输出 `TEST_JS_ERROR: test-js 执行超时（N 秒）` 并 exit 1 |
| `--window-size <WxH>` | 初始窗口尺寸（如 `1280x800`）；小于最小尺寸会被钳制到 1120×720；非法值 exit 2（`TEST_JS_ERROR` 提示）。默认 1440×920。实测 `--window-size 1280x800` → `innerWidth/Height` 恰为 1280/800（`info().inner`） |
| `--headless` | 不显示窗口（macOS 同时 `app.dock.hide()`；不抢焦点/不弹 Dock）；页面正常渲染，`capturePage`、`__musicCoverQA.shot` 可用（实测）；`backgroundThrottling:false`、`paintWhenInitiallyHidden:true` |
| `--screenshot <dir>` | 在 `--test-js` 完成后（无 test-js 时等 `--test-wait` 后）自动 `capturePage()` 写 `<dir>/window.png` 并打印 `TEST_SCREENSHOT: <abs path>`；失败打印 `TEST_SCREENSHOT_ERROR: ...` |
| `--qa` | 启用 QA 模式（注入 `__musicCoverQA`；`--test-js`/`--screenshot` 也会启用） |
| `--data-dir <dir>` | 覆盖 `MUSIC_COVER_DATA`（workspace 根） |
| `--engines-dir <dir>` | 覆盖 `MUSIC_COVER_ENGINES_DIR`（引擎根） |
| `--user-data-dir <dir>` | 覆盖 Electron `userData`（日志、会话、单实例锁域） |
| `--python <path>` | 覆盖 `MUSIC_COVER_PYTHON`（显式指定；无效则 `python_found:false`，不回退） |
| `--rpc-script <path>` | 覆盖 RPC 入口（默认 `<app_dir>/backend/rpc_server.py`；可指向 mock 脚本，参数仍为 `-u <script>`） |
| `--no-python` | 强制 `python_found:false`（不探测） |
| `--allow-multiple-instances` | 绕过单实例锁（同一 userData 也可并行；注意 workspace 竞争） |
| `--setup-args <args>` | 仅 QA 模式下追加给 setup 脚本的参数（等价 `MUSIC_COVER_SETUP_ARGS`；普通模式忽略） |
| `--print-runtime` | 打印 `runtime_info()` JSON 到 stdout 后退出（只读模式，不取单实例锁、不开窗） |
| `--app-version` | 打印 `MusicCover Studio <版本>` 后退出（只读模式） |
| `--debug` / `--mc-debug` | 主进程调试：`[electron]` 日志（stdout/stderr）、`rpc_server.py --debug` 堆栈、打开 devtools、菜单加「视图」、devTools 可用。启动器/启动脚本把 `--debug` 自动映射为 `--mc-debug`；直启 Electron 用 `--mc-debug`（`--debug` 会被 Electron 拒绝，DEP0062）；也可 `MUSIC_COVER_DEBUG=1` |

退出码：`0` 成功/正常退出，以及第二实例被单实例锁拒绝（`app.quit()`，通常无输出）；`1` `--test-js` 失败、页面加载失败或未捕获启动错误；`2` 参数错误（如非法 `--window-size`）或启动脚本找不到 Electron；`3` 缺 `web/dist/index.html`；`4` 当前未使用（保留）。

### 6.3 输出约定

- **stdout**：`TEST_JS_RESULT: <JSON>`、`TEST_JS_ERROR: <msg>`、`TEST_SCREENSHOT: <abs path>`、`TEST_SCREENSHOT_ERROR: <msg>`、`--print-runtime` 的 JSON、`--app-version` 的文本、`--debug` 的 `[electron] ...`。
- **stderr**：Electron/Chromium 自身诊断（在沙箱/无显示环境可能出现 `CVDisplayLinkCreateWithCGDisplay failed`、`bootstrap_look_up ... Permission denied`、`sandbox_extension_issue_file failed` 等噪声，**不影响功能**）；请按行解析 stdout，勿把 stderr 当失败判据。
- 截图：`window.png`（`--screenshot`）与 `shot(name)` 写的 PNG 均为 `webContents.capturePage()` 原始尺寸（受窗口尺寸/缩放影响）；`--headless` 下实测 1440×920 与 1820KB 级 PNG 正常。

### 6.4 最短可用示例（QA）

```bash
# 每用例独立 userData/data/engines；engines 可用真实 dev 引擎或留空（配合 --no-python 模拟缺环境）
npm run electron:dev --silent -- \
  --user-data-dir /tmp/mc-qa/case1/ud \
  --data-dir /tmp/mc-qa/case1/data \
  --engines-dir /Users/music/tool/music-cover/engines \
  --headless --window-size 1440x920 \
  --test-js /tmp/qa_case1.js --test-wait 2 --test-timeout 120 \
  --screenshot /tmp/mc-qa/case1/shots
```

```js
// /tmp/qa_case1.js —— 单文件 async IIFE；一次 evaluate 内可完成多步交互 + 命名截图
(async () => {
  const api = window.musicCover.api
  const rt = await api.runtime_info()
  const st = await api.get_state()
  await window.__musicCoverQA.shot('01-home')
  await window.__musicCoverQA.resize(1280, 800)   // 1280×800 布局测试
  // 例：点击新建项目、提交 import → 轮询 job → 截图 …（按实际 UI 选择器）
  return { rt, projects: st.projects.length, title: document.title }
})()
```

其它常用：

```bash
# 仅检查运行环境（不开窗、不受单实例锁影响）
npm run electron:dev --silent -- --print-runtime
# 模拟无 Python（窗口仍打开；RPC reject 干净错误）
npm run electron:dev --silent -- --no-python --headless --test-js /tmp/nopy.js --test-wait 2
# 快速测 run_setup / setup_status（跳过重型环境；用本机 uv 避免自动安装 uv）
UV_BIN=/Users/music/tool/bin/uv MUSIC_COVER_SETUP_ARGS="--skip-app --skip-engines" \
  npm run electron:dev --silent -- --user-data-dir /tmp/mc-qa/setup/ud \
  --data-dir /tmp/mc-qa/setup/data --engines-dir /tmp/mc-qa/setup/engines \
  --headless --test-js /tmp/setup_probe.js --test-wait 2
# 用 mock RPC 脚本（绕过真实后端）
npm run electron:dev --silent -- --rpc-script /tmp/mock_rpc.py --headless --test-js /tmp/probe.js
```

`run_setup` 探测示例：

```js
(async () => {
  const api = window.musicCover.api
  const started = await api.run_setup()
  let st = { state: 'idle', tail: '' }
  for (let i = 0; i < 240; i++) {
    await new Promise(r => setTimeout(r, 250))
    st = await api.setup_status()
    if (st.state !== 'running' && st.state !== 'idle') break
  }
  return { started, state: st.state, tail: st.tail.slice(-400) }
})()
```

实测（本机）：`run_setup` → `{started:true}` → `state:'done'`；运行中二次调用 → `{started:false,message:'运行环境安装已在进行中，请稍候。'}`；日志写入 `<userData>/logs/setup.log`；`--print-runtime` 在另一实例持锁时仍可执行。

### 6.5 自动化注意事项

- **不要**依赖 `pick_files`/`pick_folder` 原生对话框可被自动点选；它们无法在无 UI 自动化下驱动。测试上传/导入请用 `save_upload(filename, b64)`（拖拽路径）或直接把文件放入 `<data_dir>/uploads/` 后用 `submit('import', {paths})`；`pick_files` 的 staging 逻辑在手动冒烟验证（选中后复制到 `uploads/picked_*`）。
- `window.__musicCoverQA.shot/resize` 仅在 QA 模式存在；生产无此全局。
- 同一 `data_dir` 上不要并行跑会写数据的用例；不同 `--user-data-dir` + 不同 `--data-dir` 可并行。
- 关闭应用会终止运行中的 UVR/Applio 子进程；自动化结束请等 `TEST_JS_RESULT` 后进程自然退出（测试结束后会走 `terminateRpc`/`terminateSetup`）。
- `--test-js` 的值若像文件路径但文件不存在，会被当 JS 代码执行并报语法错（`TEST_JS_ERROR`）。
- 截图尺寸：`capturePage()` 输出与设备缩放相关。本机无头环境 `info().dpr === 1`、`displayScaleFactor === 1`，1440×920 窗口的 PNG 为 1440×920；Retina（dpr=2）上应为 2880×1840 物理像素（可用 `info().dpr` 与 PNG 尺寸交叉断言 `pngW ≈ innerW * dpr`；本机无法复现 dpr=2）。

### 6.6 缩放锁定与清晰度（V2-24）

用户反馈字体模糊/缩放异常，Electron 侧固定 100% 缩放并保持高 DPI：

- `webPreferences.zoomFactor: 1`；不设置 `--force-device-scale-factor` / `deviceScaleFactor`，保持系统默认高 DPI。
- 窗口 `dom-ready` / `did-finish-load` / `did-navigate` / `zoom-changed` 事件与创建后立即调用 `enforceZoom()`：`webContents.setZoomFactor(1)` + `setVisualZoomLevelLimits(1, 1)`（Promise 结果忽略）。
- `before-input-event` 拦截 Cmd(mac)/Ctrl(win/linux) + `+`、`=`、`-`、`_`、`0`，以及 `code` 为 `Equal/Minus/Digit0/NumpadAdd/NumpadSubtract/Numpad0/NumpadEqual` 的按键：`event.preventDefault()` 并复位缩放（`--mc-debug`/经启动器的 `--debug` 同样拦截）；`0`/`-`/`=` 全部被拦截并复位为 1。
- `app.commandLine.appendSwitch('disable-pinch')` 禁用双指捏合；`zoom-changed`（滚轮/捏合）复位；菜单无 `zoomIn/zoomOut/resetZoom` 角色；生产关闭 devtools。
- QA/实测（`--window-size 1280x800 --headless --no-python`）：
  - 初始 `info()`：`zoomFactor:1`、`window/content/inner/outer` 均 1280×800、`dpr:1`、`visualScale:1`、`displayScaleFactor:1`（本机无头显示为 1x）；
  - `triggerZoom('in'/'out'/'reset')` 依次返回 `after.zoomFactor` 均为 1，`zoomBlockedCount` 1→2→3，`lastZoomInput` 为 `=/Equal`、`-/Minus`、`0/Digit0`（证明键盘缩放事件到达并被拦截）；
  - `resize(1280,800)` → `inner 1280×800`、`resize(1440,920)` → `inner 1440×920`，期间 `zoomFactor` 恒为 1。
- 前端配合（契约 §6.2）：system 字体栈、移除 `-webkit-font-smoothing: antialiased`/`text-rendering: optimizeLegibility`、不在祖先上用 `transform`/`scale`/`zoom`/`filter`/`backdrop-filter`/`will-change`；窗口背景 `#1C1C1E` 与页面一致避免白闪（由 frontend 落地）。
- 若用户通过外部命令行参数强行传入 `--force-device-scale-factor`，Electron 会遵循该参数；应用自身不传。

---

## 7. 安全基线

已实现（devmgr 静态审核 + 实测）：

- `webPreferences`：`contextIsolation: true`、`nodeIntegration: false`、`sandbox: true`、`webSecurity: true`、`webviewTag: false`、`allowRunningInsecureContent: false`、`nodeIntegrationInWorker: false`、`nodeIntegrationInSubFrames: false`、`navigateOnDragDrop: false`、`spellcheck: false`、`zoomFactor: 1`；生产（非 debug）`devTools: false`；窗口 `backgroundColor: '#1C1C1E'`。
- preload：仅 `contextBridge.exposeInMainWorld`；`window.musicCover`、`api`、`versions` 逐层 `Object.freeze`；不暴露 `ipcRenderer`/`require`/`process`/`shell`；QA 全局仅 QA 模式注入。
- 导航：`will-navigate` / `will-redirect` 只允许本应用 `file://.../web/dist/index.html`（`URL.pathname` 匹配且 `host === ''`）；其它 URL 阻止，`http(s)` 交系统浏览器（`shell.openExternal`，仅 http/https）。
- 新窗口：`setWindowOpenHandler` 一律 `deny`（http/https 交系统浏览器；`file://` 等直接拒绝）；`will-attach-webview` 拒绝。
- 权限：`session.defaultSession.setPermissionRequestHandler` / `setPermissionCheckHandler` 一律拒绝（媒体、通知、剪贴板读取等）。
- IPC：`event.sender === win.webContents`、主框架（`frame.parent` 为空）、`file://` 本应用 URL（`isTrustedEvent`）；`mc:bootstrap` 仅校验 sender（preload 阶段 URL 可能为空）；`mc:rpc` 校验 method ∈ 18 后端白名单且 args 为数组、参数可序列化；`mc:native` 校验 method ∈ 15 原生白名单；`mc:qa-shot`/`mc:qa-resize` 额外要求 QA 模式；`mc:rpc`/`mc:native`/`mc:qa-*` 返回 `{ok, result|error}` 信封。
- 原生参数：`reveal` 仅 `data_dir`/`engines_dir` 内已存在路径；`pick_files` filters 固定三档；staging 文件名清洗（去路径分隔符/控制字符、限长）、重名后缀、失败清理；`run_setup` 以参数数组 spawn（无 shell 注入），脚本路径在 `app_dir/scripts/`；`--setup-args`/`MUSIC_COVER_SETUP_ARGS` 仅 QA 模式生效；`run_setup` 防重入。
- CSP：生产 `web/index.html` 含  
  `default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src 'self' data: blob:; font-src 'self' data:; connect-src 'self'`。  
  （`web/dist` 由前端构建带入；dev mock 页不加。）
- 菜单：macOS 自定义应用菜单——模板首项 `MusicCover Studio`（关于/隐藏/隐藏其他/全部显示/退出）+ 编辑 + 窗口 + 帮助（安装指南/架构说明/关于；debug 时加「视图」）；Window 菜单用自定义「缩放窗口」切换最大化，**不挂 `zoomIn/zoomOut/resetZoom` 或 `role:'zoom'`**；win/linux `Menu.setApplicationMenu(null)`（frame:false 自绘标题栏）；生产无 Reload/DevTools 入口。**打包 app 系统菜单栏显示 `MusicCover Studio 编辑 窗口 帮助`；dev 系统菜单栏应用菜单标题仍为 Electron（bundle 名），仅子项/About 为自定义（见 §8.1）**。
- 应用身份/关于：`app.setName('MusicCover Studio')` 在 ready 前；`app.setAboutPanelOptions({applicationName, applicationVersion, copyright, credits, authors})`；`about` 菜单 role 走该面板；Windows `setAppUserModelId('com.naiteiy.musiccover')`；打包 Info.plist Name/DisplayName/Executable 均为 MusicCover Studio。
- `shell.openExternal` 仅 http/https；无远程内容加载；应用不加载 `http://` 页面。
- `--test-js`/`--screenshot`/`--qa`/`--headless` 仅 CLI 生效；生产正常启动不注入 QA 全局。

> 说明：`asar:false` 是为简化 Python 读取 `backend/`、`scripts/`、`web/dist` 而做的取舍（应用为本地离线工具，包内无 secrets；不加载远程代码）。签名/公证：当前构建为**未签名**（`identity: null`），分发时用户需右键打开/放行；正式对外发布建议配置 Apple Developer ID 与公证 + Windows 代码签名（本仓库未包含证书）。

---

## 8. 图标与品牌

- 设计（v0.2.1 按用户反馈**再次极简化**，覆盖 2026-12-27 早先的「Logic 蓝弧 + 细环」版与更早的紫青渐变版）：
  - **深石墨色圆角 squircle**：`#28282C → #1B1B1E` 仅极轻纵向明暗（无发光/无投影/无渐变装饰），约 10% 留白、透明外缘、连续圆角（macOS squircle 规范）。
  - **中心 5 根等宽圆角竖条**：中间最高、左右对称递减（height 172/300/452/300/172，宽 76、圆角 38，间距 48）；4 根银白 `#EDEEF0`，**仅中间一根 Logic 蓝 `#4DA3FF`**。
  - 无圆环、无星芒、无蓝弧、无投影、无发光、无渐变装饰；1024 画布；32/64px 目视清晰（已检查 16/24/32/48/64/96/128 与顶栏 28/24/20px 预览）。
- 源文件：`build/icon.svg`（应用图标，1024）、`build/brand-icon.svg`（品牌小图标，128，**仅符号版**：5 根竖条透明底、无 squircle，供深色顶栏/侧边栏）、`build/favicon.svg`（favicon，128，App 图标同款 squircle+符号，保证浅/深色标签页可辨）。
- 生成：`npm run build:icons`（`node scripts/build_icons.mjs`，依赖 sharp；macOS 上额外用系统 `iconutil` 生成 icns；非 mac 跳过 icns 并保留已提交文件）。
  - 输出（v0.2.1）：`build/icon.png`（1024×1024 RGBA，21KB）、`build/icon.ico`（16/24/32/48/64/128/256 PNG 条目，9.5KB）、`build/icon.icns`（89KB）、`web/public/brand-icon.svg`（616B，由 `build/brand-icon.svg` 复制）、`web/public/favicon.svg`（1.0KB，由 `build/favicon.svg` 复制）。
  - 校验：`node scripts/build_icons.mjs --check`。
- 应用图标接入：electron-builder `mac.icon`/`win.icon`/`dmg.icon`；开发模式 `app.dock.setIcon(build/icon.png)`（mac）与 `BrowserWindow.icon`（非 mac）；`build/icon.*` 随 app 打包并在 `files` 中显式包含；打包后 `Contents/Resources/icon.icns` 与 `build/icon.icns` 同 hash。
- 顶栏/侧边栏使用 `web/public/brand-icon.svg`（`<img src="./brand-icon.svg">`；Vite 拷到 dist 根；`BrandMark.vue` 使用）。favicon 由 `web/index.html` 引用 `/favicon.svg`。
- 应用名：**MusicCover Studio**（v0.2.1：打包 app 的菜单栏/Dock/切换器/关于/进程名全部为 MusicCover Studio；dev 的菜单栏标题/Dock/切换器仍为 Electron，详见 §8.1）；appId：`com.naiteiy.musiccover`；窗口标题 `MusicCover Studio` / 路由标题 `首页 · MusicCover Studio`；打包版本 `0.2.1`。

### 8.1 应用名、菜单栏与关于面板（v0.2.1 修复）

用户反馈任务栏/菜单栏名称仍显示 Electron → 全面改为 **MusicCover Studio**：

- `app.setName('MusicCover Studio')` 在**任何 ready 之前**调用（模块顶层，早于参数解析/单实例/窗口）；`APP_ID='com.naiteiy.musiccover'`。
- macOS 自定义 `Menu.setApplicationMenu`（`applyMenu()`，在 `whenReady` 中、创建窗口前调用，`--print-runtime`/`--app-version` 只读模式也会应用）：
  - 首项 `label: 'MusicCover Studio'` → 关于（`role:'about'`）/ 隐藏 / 隐藏其他 / 全部显示 / 退出；
  - 编辑（撤销/重做/剪切/复制/粘贴/全选）；窗口（最小化 / **自定义「缩放窗口」**切换最大化 / 前置全部窗口；**不用 `role:'zoom'`**）；帮助（安装指南 `docs/INSTALL.md`、架构与开发说明 `docs/ELECTRON.md`、关于）；
  - `--mc-debug`/经启动器 `--debug` 时追加「视图」（重新加载 / 开发者工具）；生产无 Reload/DevTools。
- `app.setAboutPanelOptions({ applicationName:'MusicCover Studio', applicationVersion, version, copyright:'Copyright © 2026 Naiteiy · MusicCover Studio', credits, authors, iconPath })`；mac 关于面板显示应用名/版本/版权。
- Windows：`app.setAppUserModelId('com.naiteiy.musiccover')`（任务栏分组/通知）；Windows/Linux `frame:false` 自绘标题栏，`Menu.setApplicationMenu(null)`；打包后任务栏/进程名为 MusicCover Studio，dev 下仍为 Electron（见下）。
- 打包：`productName=MusicCover Studio` → `.app` 名、可执行名、Info.plist `CFBundleName`/`CFBundleDisplayName`/`CFBundleExecutable` 均为 `MusicCover Studio`；`CFBundleShortVersionString=0.2.1`。
- **dev 模式限制（如实）**：从仓库 `node_modules/electron` 启动时，进程的 bundle 仍是 `Electron.app`（`lsappinfo` 显示 `"Electron"`、bundleID `com.github.Electron`）。macOS 的**系统菜单栏最左侧应用菜单标题由应用 bundle 名决定，不取 Menu 模板的 label** → **dev 系统菜单栏实际显示 `Electron 编辑 窗口 帮助`**（dev 实测记录，devmgr 复核；`docs/screenshots/20-menubar-appname.png` 现为打包 app 截屏，见下）；**Dock 名称/图标、应用切换器、进程名也仍为 Electron**，均无法在源码运行改为 MusicCover Studio。dev 下能生效的是：自定义菜单的**子项/结构**（`关于 MusicCover Studio…`、编辑/窗口/帮助，debug 时「视图」）与 About 面板的 `applicationName`（MusicCover Studio）、版本、版权（About 图标在 dev 下仍受 Electron.app 图标影响）。**`info().menuFirstLabel='MusicCover Studio'`、`menuLabels=[...]` 只是 `Menu.getApplicationMenu()` 的模板值，不代表 macOS 实际渲染的菜单栏标题**。
- **打包 app（验收口径）**：系统菜单栏显示 `MusicCover Studio 编辑 窗口 帮助`（实测桌面截屏：QA 已更新 `docs/screenshots/20-menubar-appname.png`（2026-12-27 22:57，约 175KB）为**打包 app 菜单栏**截屏；devmgr 独立核 `/tmp/mc-v021-pkgmenu/menubar.png`）；`lsappinfo` 显示 `"MusicCover Studio"`、bundleID `com.naiteiy.musiccover`、进程名 MusicCover Studio；Dock/切换器/About 为 MusicCover Studio + 新图标；`CFBundleName`=`CFBundleDisplayName`=`CFBundleExecutable`=`MusicCover Studio`、`CFBundleShortVersionString=0.2.1`。**正式使用与验收一律以打包 `.app`/dmg 为准。**
- QA 自动化：`__musicCoverQA.info()` 返回 `appName`、`appVersion`、`appId`、`packaged`、`menuLabels`、`menuFirstLabel`（mac 下从 `Menu.getApplicationMenu().items` 读取=模板值）——**不能证明 dev 系统菜单栏显示 MusicCover Studio**；本机 `osascript` 访问 System Events 被拒（`-1719 不允许辅助访问`）。系统菜单栏标题以桌面截屏为准：**打包 app 为 MusicCover Studio（`docs/screenshots/20-menubar-appname.png`，QA 22:57 更新为打包 app 截屏）**；dev 实测为 Electron（该截图已替换为打包版，dev 记录见 QA/devmgr 报告）。

---

## 9. 开发与调试

### 9.1 环境要求

- **Node.js ≥ 22.12**（Electron 45.8.2 的 engines 要求；本机实测 v22.17.1 与 v24.21.0 均可用）。
- **bun**（仅构建前端 `web/` 需要；版本锁 `web/bun.lock`，本机 1.4.2）。普通用户不需要 Node/bun。
- `npm`（根依赖）；`git`（克隆 Applio）；`ffmpeg`（运行功能）。
- 国内网络：npm 可用镜像（`npm config set registry https://registry.npmmirror.com` 或 `--registry`）；Electron 二进制可用 `ELECTRON_MIRROR=https://npmmirror.com/mirrors/electron/`；pip/uv 见 INSTALL §7。

### 9.2 首次准备

```bash
# 根依赖（Electron 二进制通过 postinstall 下载；国内建议先设 ELECTRON_MIRROR 或代理）
ELECTRON_MIRROR=https://npmmirror.com/mirrors/electron/ npm install
# 若 Electron 二进制未就绪：npm run electron:install（= node node_modules/electron/install.js）
# 前端依赖 + 构建（bun）
npm run install:web      # cd web && bun install --frozen-lockfile
npm run build:web        # cd web && bun run build
# 启动
npm run electron:dev
```

- `postinstall` 会执行 `node node_modules/electron/install.js` 下载 Electron 二进制；`ELECTRON_MIRROR` 控制镜像。若安装时网络失败可单独运行 `npm run electron:install`。
- 开发时 `web/dist` 必须存在；推荐前端开发流程：`cd web && bun run dev`（mock 浏览器调试）→ 需要真实 Electron 时 `bun run build` 后 `npm run electron:dev`。
- 根 `package-lock.json` 已提交（`npm ci` 用）；`web/bun.lock` 由 bun 使用（`bun install --frozen-lockfile`）。

### 9.3 调试

- `npm run electron:dev:debug` 或 `npm run electron:dev -- --debug`（启动器自动映射 `--mc-debug`；直启 Electron 二进制要用 `--mc-debug`/`MUSIC_COVER_DEBUG=1`，见 §6.1）：`[electron]` 启动日志、`rpc_server.py --debug` 堆栈、DevTools（独立窗口）、菜单「视图」。
- 日志：`<userData>/logs/electron.log`（启动参数/路径/异常）、`python.log`（RPC 子进程 stderr + 退出）、`setup.log`（安装）；dev 默认 userData=`~/Library/Application Support/MusicCover Studio/`。
- `--debug --print-runtime` 可看实际解析的路径（stdout 的 `[electron]` 行包含 app_dir/data_dir/engines_dir/user_data；走 npm/启动脚本时自动映射 `--mc-debug`）。
- 后端 RPC 手工验证：

  ```bash
  echo '{"id":1,"method":"ping","args":[]}' | engines/app-venv/bin/python -u backend/rpc_server.py
  # → {"id": 1, "ok": true, "result": {"ok": true, "version": "0.2.2"}}
  ```
- 用 mock RPC 验证壳层（`--rpc-script /tmp/mock_rpc.py`）：mock 需从 stdin 读行、向 stdout 写 `{"id","ok","result"}`，普通日志走 stderr。
- 常见错误：
  - `Unknown argument: .../electron-builder`：在 Electron-as-Node 环境直接跑 electron-builder 触发 yargs 兼容问题 → 用 `scripts/run_electron_builder.mjs`（`npm run dist:*` 已用）；详见 §10.2。
  - `npm run electron:dev` 以 Node 跑（`app` undefined）：launcher 已清除 `ELECTRON_RUN_AS_NODE`；直启二进制时请 `env -u ELECTRON_RUN_AS_NODE`。
  - `web/dist` 缺失：`npm run build:web`。
  - `Python 后端已退出（code=1）：…`：看 `userData/logs/python.log`；多为缺依赖（运行 setup/`--update`）或 rpc_server 启动异常。

---

## 10. 打包与发布

### 10.1 配置（`package.json` → `build`）

- `appId: com.naiteiy.musiccover`；`productName: MusicCover Studio`；`asar: false`；`npmRebuild: false`；`directories.output: release`；`directories.buildResources: build`。
- `files`：`electron/**`、`backend/**`、`web/dist/**`、`scripts/{setup_macos.sh,setup_windows.ps1,configure_settings.py,download_models.py}`、`requirements*.txt`、`build/icon.{png,icns,ico}`、`docs/{INSTALL,ELECTRON}.md`、`LICENSE`、`package.json`；排除 `__pycache__`/`*.pyc`/`.DS_Store`/`backend/main.py`。**不包含** `engines/`、`workspace/`、`models/`、`tests/`、`web/src`、`node_modules`、`.github/`。
- macOS：`icon: build/icon.icns`；`target: [dmg, zip]`；`identity: null`（未签名）；`hardenedRuntime: false`；`artifactName: MusicCover Studio-${version}-${arch}.${ext}`；`dmg` 含 Applications 快捷方式。
- Windows：`icon: build/icon.ico`；`target: [nsis, zip]`；`artifactName: MusicCover Studio-${version}-${arch}-win.${ext}`；`nsis.artifactName: MusicCover Studio-${version}-${arch}-setup.${ext}`；`oneClick: false`、`allowToChangeInstallationDirectory: true`、`perMachine: false`、`deleteAppDataOnUninstall: false`、桌面/开始菜单快捷方式、`shortcutName: MusicCover Studio`。
- 产物命名（v0.2.2）：`release/MusicCover Studio-0.2.2-arm64.dmg|.zip`（+ `-x64` 可选）、`release/MusicCover Studio-0.2.2-x64-setup.exe`、`release/MusicCover Studio-0.2.2-x64-win.zip`；解包目录 `release/mac-arm64/MusicCover Studio.app`、`release/win-unpacked/`。`release/` 已 gitignore。
- v0.2.2 打包差异：**无新增配置/依赖**（`backend/mixer.py` 在 `backend/**`、UI 在 `web/dist/**`）；`version=0.2.2` 使产物名/Info.plist/`--app-version`/关于面板/后端 `get_state().version` 一致；`docs/RELEASE_NOTES_v0.2.2.md` 作为仓库文档提交（不随 app 打包）。

### 10.2 本机构建命令与 builder 包装器

```bash
npm run dist:mac        # build:web → electron-builder zip（arm64）→ scripts/make_dmg.sh（hdiutil）→ dmg + zip
npm run dist:mac:zip    # 只出 app + zip（不生成 dmg）
npm run dist:mac:eb-dmg # 走 electron-builder 原生 dmg+zip（会下载 dmgbuild；受限网络可能长时间卡住）
npm run dist:mac:x64    # 仅 x64（zip + hdiutil dmg；未验证）
npm run dist:mac:all    # arm64 + x64（zip 各一份 + make_dmg.sh --all）
npm run dist:mac:dir    # 仅未打包 .app（release/mac-arm64/；快速验证）
npm run make:dmg        # 仅用 hdiutil 把已有 release/mac-arm64/*.app 打成 dmg
npm run dist:win        # 需在 Windows 或 CI 上运行（macOS 上构建 NSIS 需 wine，本机未验证）
npm run dist:win:dir
```

**为什么 `dist:mac` 的 DMG 用 hdiutil 而不是 electron-builder 的 dmg 目标**：本机实测 `electron-builder --mac --arm64`（配置含 dmg）在 zip/blockmap 完成后卡在 DMG 阶段 7 分钟无子进程——原因是它要从 GitHub 下载 `dmgbuild-bundle-arm64`（临时目录里可见未完成的 tar.gz，网络受限时挂起）。`scripts/make_dmg.sh` 用 macOS 自带 `hdiutil` 把 electron-builder 产出的 `.app` 打成标准 UDZO 镜像（内含 `MusicCover Studio.app` + `/Applications` 软链），10 秒完成、无需联网；`hdiutil verify` 校验通过。`electron-builder` 的 `mac.target: [dmg, zip]` 与 `dmg` 配置仍保留，供网络良好时用 `dist:mac:eb-dmg`；CI 与默认 `dist:mac` 走 hdiutil 方案。
- `dist:*` 调用 `scripts/run_electron_builder.mjs`：正常情况下等价于直接运行 electron-builder；若当前 Node 进程是 **Electron-as-Node**（`process.versions.electron` 存在，例如 DSH/IDE 内置 Node），electron-builder 26 的 yargs 会报 `Unknown argument: .../electron-builder`。包装器自动寻找真实 Node（`/usr/local/bin/node`、`/opt/homebrew/bin/node`、`/usr/bin/node`，或 `MUSIC_COVER_NODE`）或 bun 来运行；CI/普通环境直接用当前 Node。
- Electron 二进制缓存：`~/Library/Caches/electron/`（`electron-v45.8.2-*.zip`）；本地可用 `ELECTRON_MIRROR=https://npmmirror.com/mirrors/electron/` 加速；`CSC_IDENTITY_AUTO_DISCOVERY=false` 可避免无证书时探测签名。
- 本机实测（macOS 27.4 arm64，**v0.2.2 最终**；main `edee1b8`）：`dist:mac:dir` 成功产出 `release/mac-arm64/MusicCover Studio.app`（约 265MB；`CFBundleIdentifier=com.naiteiy.musiccover`、`CFBundleName=CFBundleDisplayName=CFBundleExecutable=MusicCover Studio`、版本 `0.2.2`、`icon.icns` 与 `build/icon.icns` 同 hash（`876f3488…`）；`Resources/app` 含 backend/electron/web/dist/scripts/docs/build/requirements，无 engines/workspace/node_modules/tests）；`dist:mac` 产出 `release/MusicCover Studio-0.2.2-arm64.dmg`（131,773,121 B / 126 MiB；sha256 `fc1dcea2d874d3be991bdddfebc08a1499661582f16f024f8ba9c276fec0a445`）与 `...-arm64.zip`（117,764,697 B / 112 MiB；sha256 `6909d83e76ec06a05a0b5ef7663e21fa67f62293c0076c1d71b658128a266382`）；app 内 dist=`index-Bx6pT2zf.js`+`style-Csk8zdlT.css`（与仓库同 hash）；DMG 只读挂载验证内含 app + Applications 软链、挂载卷内 app `--app-version`=`MusicCover Studio 0.2.2`；`hdiutil verify` 校验通过。最终数字见 §12。
- 历史（v0.2.1，已被 v0.2.2 取代）：`release/MusicCover Studio-0.2.1-arm64.dmg`（131,730,666 B / sha256 `5a567084…`）、`...-arm64.zip`（117,732,109 B / sha256 `99902847…`）、dist=`index-C8uay1ls.js`/`style-D20E0S05.css`；`release/` 旧 0.2.1 产物已清除。
- **v0.2.7 发布前本地验证构建（历史）**：本地 `git log` 基线 `0201928`（v0.2.6 发布文档收尾；远端 main 含用户 README 编辑 `206f99e`）+ v0.2.7 工作区改动（后由 lead rebase 提交为 `1bfbe2f` 并打 tag `v0.2.7`）本地构建产出 `release/MusicCover Studio-0.2.7-arm64.{dmg,zip}` 与 `-x64.{dmg,zip}`（bytes/SHA 见 `docs/RELEASE_NOTES_v0.2.7.md` 本地候选表）；app 内 dist=`index-ECzM9i-T.js`+`style-CDyPcF70.css`（index `501b98ff47f8fc2eb7066cfc3ea836373f1e5880d5e2d2cbc480686275bf450b`；与仓库冻结 dist 同 hash）；Info.plist **0.2.7**、`--app-version`=`MusicCover Studio 0.2.7`、`icon.icns`=`build/icon.icns`；arm64/x64 `.app` 均 **ad-hoc 深签**（`codesign --verify --deep --strict` 通过、`Identifier=com.naiteiy.musiccover`、`Signature=adhoc`）；**发布物为 Release v0.2.7 的 CI 6 附件**（arm64.dmg 131,963,222/`28bfc763…` 等，见 `docs/RELEASE_NOTES_v0.2.7.md`）；本地验证包已移出 `release/` 至 `/tmp/mc-obsolete-release-v027/`（旧 v0.2.6 本地包 `/tmp/mc-obsolete-release-v026/`）仅历史。详见 `docs/RELEASE_NOTES_v0.2.7.md`。
- **v0.2.6 本地验证构建（发布前；历史）**：发布前本地工作区（v0.2.5 基线 `075fc3b` + i18n 改动；后由 lead 提交为 `e72fb89` 并打 tag `v0.2.6`）`npm run dist:mac` 产出 `release/MusicCover Studio-0.2.6-arm64.dmg`（131,912,344 B；sha256 `675a95b4d2bc031be96230d859aacd94e21c0c49eb0953d5ea988675453764d4`）与 `...-arm64.zip`（117,897,519 B；sha256 `8a25f0410171596be58a1f789ef0a5aacb2b03780698dadc840d7c53eaba3cb6`）；app 内 dist=`index-DdwVSkUr.js`+`style-CUjGkHIW.css`（及 index `ef538eb4…`；与仓库冻结 dist 同 hash）；Info.plist **0.2.6**、`--app-version`=`MusicCover Studio 0.2.6`、`icon.icns`=`build/icon.icns`；**发布物以 Release v0.2.6 的 CI 6 附件为准**；本地验证包已移出 `release/` 至 `/tmp/mc-obsolete-release-v026/`（旧 v0.2.5 本地包 `/tmp/mc-obsolete-release-v025/`）仅历史。详见 `docs/RELEASE_NOTES_v0.2.6.md`。
- **v0.2.5 本地验证构建（发布前；历史）**：发布前本地工作区（基线 `cab9275`；后由 lead 提交为 `709bd58` 并打 tag `v0.2.5`）`npm run dist:mac` 产出 `release/MusicCover Studio-0.2.5-arm64.dmg`（131,854,069 B / 126 MiB；sha256 `080dfe0324ac06161b973768e2ec73a0e2ffae846b1fb7498ee4fd45d27677c1`）与 `...-arm64.zip`（117,832,576 B / 112 MiB；sha256 `eacfbb3f39aa6edb436f43b42c32e355c7361ba9dc9675b2cf7247deb17821c8`）；app 内 dist=`index-By9gFPof.js`+`style-BKblF6Mf.css`（与仓库同 hash；index `bd00969dcd061b14e116921a40d6e29ae68940fba243a6842af0106272872a29`）；Info.plist **0.2.5**、`--app-version`=`MusicCover Studio 0.2.5`、`icon.icns`=`build/icon.icns`；**旧 v0.2.4 本地候选包已移出 `release/` 至 `/tmp/mc-obsolete-release-v024/` 作废**（其特性已并入 v0.2.5；旧 v0.2.3 本地验证包在 `/tmp/mc-obsolete-release-v023/`）；**发布物以 Release v0.2.5 的 CI 6 附件为准**；本地验证包已移出 `release/` 至 `/tmp/mc-obsolete-release-v025/` 仅历史。详见 `docs/RELEASE_NOTES_v0.2.5.md`。
- **v0.2.4 本地候选构建（未发布；仅本地验证；已被 v0.2.5 取代/作废）**：main 基线 `72a8386`（v0.2.3 后 docs 修复）+ v0.2.4 本地工作区改动（未提交；本地 commit 由 lead 统一）`npm run dist:mac` 产出 `release/MusicCover Studio-0.2.4-arm64.dmg`（131,875,243 B / 126 MiB；sha256 `b7855fb33c441d65abaa98405c167ff4a82afbf14526f6ef5ee594f5cbe2c2e7`）与 `...-arm64.zip`（117,821,123 B / 112 MiB；sha256 `a0a0c7fdd0f2269c279edb14e1bd8ff89e1d0d96c36a8fe02c5f46ff9025f134`）；app 内 dist=`index-DVOIXPZp.js`+`style-_R7jem13.css`（与仓库同 hash；index `0a6775ed73df9055493882a9e95972f92b28d5dde4a86f9d875000971a75b8a6`）；Info.plist **0.2.4**、`--app-version`=`MusicCover Studio 0.2.4`、`icon.icns`=`build/icon.icns`；**旧 v0.2.3 本地验证包已移出 `release/` 至 `/tmp/mc-obsolete-release-v023/` 作废**（发布物仍是 CI Release v0.2.3 的 6 附件）；v0.2.4 **没有** CI/Release/下载；GitHub 保持 v0.2.3。详见 `docs/RELEASE_NOTES_v0.2.4.md`。
- **v0.2.3 本地验证构建（发布前；历史）**：发布前在本地工作区（commit 基线 `b79755e` + Issue #1 改动，后由 lead 提交为 `34dd1f1` 并打 tag `v0.2.3`）`npm run dist:mac` 产出 `release/MusicCover Studio-0.2.3-arm64.dmg`（131,848,584 B；sha256 `72a86953ce03ab2de475585516ea7e0ec34bcf7508f90e95a944a7395371a44d`）与 `...-arm64.zip`（117,801,744 B；sha256 `3f7ceebd1067b3d4547b0355df5a8adbd98c474838d90603c0e2dcbbca81b426`）；app 内 dist=`index-yOEpaKbd.js`+`style-BqPuBp_R.css`（与仓库同 hash；index `bff85790…`）；Info.plist 0.2.3、`--app-version`=`MusicCover Studio 0.2.3`、`icon.icns`=`build/icon.icns`。**下载/校验以 Release v0.2.3 的 CI 6 附件为准**（本地包与 CI 附件 app 内容一致、容器哈希不同）；旧 v0.2.2 本地包（`/tmp/mc-obsolete-release-v022/`）、旧 0.2.3 3 段包（`/tmp/mc-v023-old-eq3/`）与旧 0.2.3b 10 段包（`/tmp/mc-v023b-issue1-old/`：dmg 131,831,214 B/`82d34ce3…`、zip 117,791,146 B/`eb51ed5c…`、dist `CwewHTdc`/`CMcwKONn`）均作废。详见 `docs/RELEASE_NOTES_v0.2.3.md`。

### 10.3 GitHub Actions（`.github/workflows/build.yml`）

- 触发：`push`（main、`v*` tag）、`pull_request`、`workflow_dispatch`；顶层 `permissions: contents: read`，仅 `release` job 提升为 `contents: write`。
- `build-macos`（**`macos-15-intel`**）：checkout → setup-node@v4（Node 22，npm cache）→ `oven-sh/setup-bun@v2`（bun 1.4.2）→ 根 `npm ci` → `web/` `bun install --frozen-lockfile` → `bun run build` → `node scripts/run_electron_builder.mjs --mac zip --arm64 --x64 --publish never`（electron-builder 出 app+zip；`CSC_IDENTITY_AUTO_DISCOVERY=false`）→ `bash scripts/make_dmg.sh --all`（hdiutil 出 dmg）→ upload-artifact `release/*.dmg`、`release/*.zip`（`musiccover-macos`，保留 14 天）。
  - 为什么用 `macos-15-intel` 而不是 `macos-latest`：免费 arm64 runner 在 2026 年频繁排队 15 分钟超时（`The job was not acquired by Runner of type hosted`），且与架构无关——electron-builder 在 x64 runner 上同样交叉产出 arm64 + x64 安装包；`macos-15-intel` 是 GitHub 最后一个 Intel 标准 runner（支持到约 2027-08）。
  - 修复：`scripts/make_dmg.sh` 中 `$out（` 在 runner 的 C locale 下会被 bash 误当变量名（`out?: unbound variable`），已改为 `${out}（`；`setup_windows.ps1` 同类插值统一加花括号。
- `build-windows`（`windows-latest`）：同流程 → `node scripts/run_electron_builder.mjs --win --x64 --publish never`（electron-builder nsis+zip）→ upload `release/*.exe`、`release/*.zip`（`musiccover-windows`）。
- `release`（仅 `v*` tag）：下载 macOS + Windows 全部 artifacts → `gh release create "$TAG" dist/* --generate-notes`；若同名 Release 已存在则 `gh release upload --clobber`。使用内置 `GITHUB_TOKEN`，无需额外 secrets。
  - 已实跑（历史）：tag `v0.2.1`（[run 52209717039](https://github.com/Naiteiy/music-cover/actions/runs/52209717039)，macOS 7m16s + Windows 2m58s + release 45s）→ <https://github.com/Naiteiy/music-cover/releases/tag/v0.2.1>，6 个附件；CI 的 arm64 dmg 已本机冒烟（`--app-version` 0.2.1、dist=`C8uay1ls`/`D20E0S05`、icon 同 build），发布说明由 `docs/RELEASE_NOTES_v0.2.1.md` 覆盖（含 SHA-256）。
  - **v0.2.7（已发布，2026-12-30）**：main 提交 `1bfbe2f`（父 `206f99e`，rebase 保留用户 README `xattr` 编辑）→ annotated tag `v0.2.7`（object `ce0559d2…`）→ tag CI run [52758659433](https://github.com/Naiteiy/music-cover/actions/runs/52758659433)（Windows 3m56s + macOS 7m08s + Publish 1m24s；含「Verify ad-hoc code signing and DMG first-launch helpers (v0.2.7)」步骤通过）→ **Release v0.2.7**（6 附件；2026-12-30T13:30:05Z / 本地 21:30:05；Latest / 非 draft / 非 prerelease）；v0.2.6 tag/Release 未动；v0.2.4 本地候选未单独发布/作废。
  - **v0.2.6（已发布，2026-12-30）**：main 提交 `e72fb89` → annotated tag `v0.2.6`（object `6e642d5d…`）→ tag CI run [52712337146](https://github.com/Naiteiy/music-cover/actions/runs/52712337146)（macOS + Windows + Publish）→ **Release v0.2.6**（6 附件；2026-12-30T08:42:16Z / 本地 16:42:16；Latest / 非 draft / 非 prerelease）；v0.2.5 tag/Release 未动；v0.2.4 本地候选未单独发布/作废。
  - **v0.2.5（已发布，2026-12-30）**：main 提交 `709bd58`（v0.2.4 本地候选改动 + v0.2.5）→ tag `v0.2.5` → tag CI run [52660737328](https://github.com/Naiteiy/music-cover/actions/runs/52660737328)（macOS + Windows + Publish）→ **Release v0.2.5**（6 附件；2026-12-30T02:18:47Z（本地 2026-12-30 10:18:47 +08:00）；Latest / 非 draft / 非 prerelease）；v0.2.3 tag/Release 未动；v0.2.4 本地候选未单独发布/作废。
  - **v0.2.4 本地候选（未发布；已并入 v0.2.5，作废/历史）**：**未触发任何 CI/tag/Release/gh 写**——仅本地 `npm run dist:mac` 构建与本地冒烟；GitHub main=`72a8386`（docs 修复）、tag/Release 最新 `v0.2.3` 保持不变；是否/何时发布由用户明确要求决定；详见 §10.2/§12 与 `docs/RELEASE_NOTES_v0.2.4.md`。
  - **v0.2.3（已发布，2026-12-29）**：main 最终提交 `34dd1f1`（含 `Refs #1`）→ tag `v0.2.3` → tag CI run [52429843988](https://github.com/Naiteiy/music-cover/actions/runs/52429843988)（macOS + Windows + Publish）→ Release v0.2.3（6 附件）；v0.2.2 未动。
  - **v0.2.2**：main 上最终代码冻结提交（`edee1b8`）先触发 main CI（仅构建验证、不发布 Release）；验收通过后打 tag `v0.2.2`（指向 `be582dd` = `edee1b8` + docs；**tag 未移动**）触发 tag CI：**run 52319847533**（<https://github.com/Naiteiy/music-cover/actions/runs/52319847533>）——macOS (`macos-15-intel`) 15:04:02–15:12:02Z（8m00s，成功）、Windows (`windows-latest`) 14:54:00–14:57:18Z（3m18s，成功）、Publish GitHub Release 15:12:11–15:13:59Z（1m48s，成功）；**Release v0.2.2 已发布**（<https://github.com/Naiteiy/music-cover/releases/tag/v0.2.2>，2026-12-28T15:13:57Z，6 个附件：arm64 dmg+zip、x64 dmg+zip、x64 setup.exe+win.zip；大小/SHA-256 与 CI arm64 dmg 冒烟记录见 `docs/RELEASE_NOTES_v0.2.2.md`）。本地验证包与 CI 产物 app 内容一致（dist=`Bx6pT2zf`/`Csk8zdlT`、icon 同 build），容器哈希因打包时间戳不同（CI arm64 dmg 131,744,555 B / sha256 `0c01ff51…`；本地 131,773,121 B / `fc1dcea2…`）。
- **CI 状态**：macOS / Windows 构建与 `release` job 已在 GitHub Actions 实跑成功（v0.2.1、v0.2.2 tag run 均绿，6 附件齐全）；附件为 CI 重新构建的安装包（与本地验证产物 app 内容一致；容器哈希因打包时间戳不同）。Windows 实机仍未验证；macOS CI 使用 `macos-15-intel` 交叉构建 arm64+x64。
- **v0.2.3 已发布（2026-12-29）**：tag `v0.2.3` → `34dd1f1`（含 `Refs #1`）；tag CI run **52429843988**（https://github.com/Naiteiy/music-cover/actions/runs/52429843988；macOS 6m39s + Windows 3m05s + Publish 54s，全绿）→ **Release v0.2.3**（https://github.com/Naiteiy/music-cover/releases/tag/v0.2.3；2026-12-29T02:09:51Z（本地 2026-12-29 10:09:51 +08:00）；6 附件；详见 `docs/RELEASE_NOTES_v0.2.3.md`）；CI arm64 dmg 冒烟：本机对 CI Release 的 `MusicCover.Studio-0.2.3-arm64.dmg`（**131,819,071 B**；sha256 `e841ff371474d1008aba2aed08301fa9f9505d6c6021407b16e42c3b39326d1f`，与 GitHub Release digest 一致）做了发布后冒烟：下载→校验→只读挂载成功（含 app + `/Applications` 软链）→拷出 app→`--app-version`=`MusicCover Studio 0.2.3`；Info.plist 0.2.3 / Name=DisplayName=Executable=MusicCover Studio / bundleID `com.naiteiy.musiccover`；app 内 dist=`index-yOEpaKbd.js`（`55995a24…`）+`style-BqPuBp_R.css`（`582ede41…`）=仓库冻结版；`icon.icns`=`build/icon.icns`（`876f3488…`）；包内 `electron/main.js`、`scripts/setup_macos.sh`/`setup_windows.ps1`、`backend/downloads.py`、`backend/rvc.py` 与仓库**逐文件同 hash**；`--print-runtime --no-python`（空 engines→`python_found:false`、app_dir 在 .app 内）；无 Python 首启 `tests/electron_firstrun.js` **13/13**、无 JS 错误；真实桥接 UI（1280 宽）×800：7 路由无 JS 错误/无横向溢出、`get_state().version=0.2.3`、`appName/menuFirstLabel=MusicCover Studio`、`zoomFactor=1`；设置页 `setup-manual-command` = `bash "…/scripts/setup_macos.sh" --engines-dir "…/engines" --with-models`（含 `--with-models`）、设置页/首页含 `约 1.5 GB` 与「安装运行环境并下载模型」、`runtime-setup-run` 存在、无横向溢出（`--no-python` 下缺项提示框不显示属预期；真实缺 contentvec config→提示框一键下载由 QA `v023c` 24/24 覆盖）；带真实 Python 运行 6s 后退出：运行中 rpc_server PID 消失、无新增残留（退出清理正常）。x64 dmg / win 为 CI 构建、**未实机运行**。。发布前本地候选阶段未 push/tag/CI/Release；**用户明确授权后**发布；issue #1 保持 open（`Refs #1`，不自动关闭，待反馈后关闭）；`v0.2.2` tag/Release 未动。

### 10.4 分发注意

- 当前产物**未签名/未公证**：macOS 首次打开需右键「打开」或 `xattr -dr com.apple.quarantine "/Applications/MusicCover Studio.app"`；Windows 可能触发 SmartScreen「更多信息 → 仍要运行」。正式对外发布建议配置签名证书与公证（Apple Developer ID + notarize；Windows 代码签名）。
- 应用不包含运行环境与模型：首次启动需 `run_setup`（安装到 `<userData>/engines`；**v0.2.3 起同时自动下载缺失模型**，失败不中止安装、可在「设置 → 缺失依赖」重试）；`userData` 在应用升级/重装时保留。
- 不要跨平台拷贝 `userData/engines`（venv 与平台绑定）；`workspace/`（项目/模型/导出）与 `models/` 可备份迁移（路径变化后靠自动探测或设置页高级路径）。

---

## 11. 已知限制与排错

- **Windows 未实机验证**：外壳、路径、脚本、NSIS/zip 配置与 CI 已就绪，但首次实机可能遇到 PowerShell 策略、路径/编码、Python 探测、CUDA/CPU 依赖、`taskkill` 时机等问题；Linux 仅理论可运行（`frame:false` + 自绘按钮），不提供安装包/未验证。
- **退出清理**：正常退出（关窗/Cmd+Q/`app.quit`）会终止安装与 Python 进程树（POSIX 进程组 SIGTERM→3s→SIGKILL；Windows `taskkill /T /F`）；若应用被强制杀（`kill -9`/崩溃）或子进程自行 `setsid`，可能残留 UVR/Applio 进程；可在活动监视器/任务管理器按 `audio-separator`、`Applio`、`core.py`、`rpc_server.py` 清理。运行中任务被中断可能留下未完成文件/半成品模型（训练失败会清理半成品；见 rvc/training 模块说明）。
- **关闭窗口即退出**：任务运行中关闭会中断；界面/文档已提示「任务运行中不要关闭应用」。macOS 无「关窗保留后台」模式。
- **无签名/无公证/无自动更新**：首次打开需手动放行；升级需重新安装产物。
- **`ELECTRON_RUN_AS_NODE`**：见 §6.1；自动化脚本请用 `npm run electron:dev` 或清除该 env。
- **builder 的 yargs 兼容**：见 §10.2；`npm run dist:*`/CI 已用包装器，不要直接 `npx electron-builder`（在 Electron-as-Node 环境会失败）。
- **`--debug` 导致 DEP0062/exit 9**：Electron 自身拒绝 `--debug`；用 `npm run electron:dev -- --debug`/启动脚本（自动映射）或直传 `--mc-debug`/`MUSIC_COVER_DEBUG=1`（v0.2.1 已修）。
- **dev 菜单栏标题/Dock/切换器仍显示 Electron**：源码运行使用 `node_modules/electron` 的 `Electron.app`，macOS 系统菜单栏应用菜单标题、Dock、应用切换器、进程名均由 bundle 名决定，无法在 dev 改（dev 实测为 `Electron 编辑 窗口 帮助`；`20-menubar-appname.png` 现为打包 app 截屏 `MusicCover Studio 编辑 窗口 帮助`）；dev 仅自定义菜单子项（关于 MusicCover Studio…）与 About 面板应用名为 MusicCover Studio。**打包 app** 的菜单栏（`MusicCover Studio 编辑 窗口 帮助`）、Dock、切换器、关于面板、进程名均为 MusicCover Studio；验收以打包 app 为准（见 §8.1）。
- **只读 DMG 挂载卷内运行 stderr 噪声**：可能出现 `shared_memory_switch.cc: No rendezvous client, terminating process (parent died?)` / `bootstrap_look_up ... Permission denied` / `sandbox_extension_issue_file_to_process failed`（Chromium 在只读/沙箱挂载下的共享内存初始化；本机从只读挂载卷直跑 `--app-version`/`--print-runtime` 时出现，stdout 与功能正常）；拖入 Applications 或拷出到可写目录后不复现，属无害噪声。
- **electron-builder 原生 DMG 卡住**：dmg 目标会下载 `dmgbuild` bundle，受限网络下可能长时间无输出；用 `npm run dist:mac`（zip + hdiutil）或 `npm run make:dmg`；`dist:mac:eb-dmg` 仅在网络良好时使用。CI 已走 hdiutil。
- **stderr 噪声**：无显示/沙箱环境出现 Chromium 诊断属正常；勿据此判失败。
- **v0.2.7（已发布 2026-12-30）边界**：提供 CI 6 附件（macOS arm64/x64、Windows x64）；**x64/Windows 未实机**；Windows 无行为变化；当前已发布 v0.2.7（下载/校验以 Release v0.2.7 为准）。**未公证（ad-hoc）**：首次打开需系统设置「仍要打开」一次或运行 DMG 内 helper/`xattr`；`spctl` 仍 `rejected`（预期）；Gatekeeper 文案随 macOS 版本略有差异；helper 已装旧版会提示替换（旧版运行中需先 ⌘Q；同版本/旧源不替换）；**v0.2.6 旧版下载后仍可能「已损坏」**；`test_packaging` 不可并发（测试环境）；本地验证包移出 `release/` 作废。其余功能边界同 v0.2.6。
- **v0.2.6（已发布 2026-12-30）边界**：提供 CI 6 附件（macOS arm64/x64、Windows x64）；**x64/Windows 未实机**；当前已发布 v0.2.6（下载/校验以 Release v0.2.6 为准）。仅支持简体中文/English；原始日志/用户数据/品牌技术名不译；未覆盖稀有错误可能回退中文（以 QA §0.3h/§0.3i 残留清单为准）；英文文案较长，1280/1440 已验、极窄窗口非本轮验收范围。混音台/封面/滑块等边界同 v0.2.5。
- **v0.2.5（已发布 2026-12-30）边界**：提供 CI 6 附件（macOS arm64/x64、Windows x64）；**x64/Windows 未实机**；v0.2.4 本地候选作废/历史。**音量滑块**：-24…+24 dB 对称、0 dB 居中；大幅提升（尤其接近 +24 dB）可能削波（后端硬限幅 ±1 + 告警）；默认 0 dB 导出逐位一致；旧范围 `-60…+6` 项目按新范围 clamp（低于 -24 夹到 -24）。**左列宽**：192/197（1280/1440）；`≤1120` `clamp(184px,22%,204px)`、`≤900` 单列；音色名/子标题以省略+`title` 展示。专辑封面仅内嵌（不联网；Ogg/WAV 无内嵌不展示）；混音台 5 轨纵向滚动、无横滚；Windows/Linux/Intel 未实机、未签名、无自动更新。
- **v0.2.4 本地候选（未发布；已被 v0.2.5 取代/作废）边界**：v0.2.4 仅本地实现/构建/验证，**无 v0.2.4 GitHub Release/CI/下载**；当前已发布仍 v0.2.3（下载/校验以 Release v0.2.3 为准）。专辑封面仅取文件**内嵌**封面（不联网抓取；Ogg/WAV 等无内嵌不展示；>约 8 MB/损坏/伪造忽略；历史项目不自动补封面）；混音台左列 4 行后行高约 118–124px（5 轨纵向滚动、无横滚；展开特效约 +100px；EQ 浮层 880×389 不变）；项目列表卡片本轮不强制显示封面。Windows/Linux/Intel 未实机、未签名、无自动更新。
- **v0.2.3（已发布 2026-12-29）边界**：提供 CI 6 附件（arm64/x64 dmg+zip、win setup+zip）；**Windows/Linux/Intel 未实机**（x64/Windows 为 CI 构建）、未签名/公证、无自动更新。10 段 EQ /「清晰去闷」/ `de_muffle` 清晰人声 为确定性 DSP（RBJ EQ 链 + 卷积混响），**不是 AI 音质修复/修音/降噪/去电音**；不能修复劣质素材/模型机械感；效果因素材/模型/设备/预设而异、**未做大规模盲测**；建议 A/B 并复核导出（起步：EQ ±1–3 dB、透亮度 ±2–4 dB、干湿度 15–40%；「清晰去闷」预设可作起点）。进度合并后仅顶部一条阶段进度；底栏摘要 ≤3 关键项（68px 单行不变）；`docs/DE_FAKE.md` 明确局限，不做“一键变真人”承诺。Windows/Linux/Intel 未实机、未签名、无自动更新等见下。
- **Issue #1 / 模型下载（v0.2.3）**：安装含模型后首次耗时明显变长（约 1.5 GB；视网络 5–20 分钟或更久）；**不承诺所有网络环境成功**——失败不致命（运行环境仍成功、退出码 0），可在「设置 → 缺失依赖」重试（重试/断点续传/国内 ModelScope 镜像回退）；镜像可用性/速度随地区/时间变化；fcpe 回退模型非 Applio 同名逐位一致（仅兼容回退）；`swift.onnx` 可选、不影响必需下载；目标目录 `<engines>/Applio/rvc/models/...`。
- **v0.2.2 音色控制边界**：透亮度/干湿度是确定性 DSP（高架 EQ + 卷积混响），**不是 AI 音质修复**；效果因素材/模型/设备而异、未做大规模盲测。旧 API/旧 payload（不带 `brightness_db`/`wet` 或为 0）与旧输出逐位一致；导出时长/采样率/声道不变。
- **波形拖动**：预览卡片按下暂停、拖动中只移指针、松开后从落点播放/加载；混音台实时 seek；极小窗口或超长音频下定位精度受波形像素密度限制（可配合时间显示/键盘）；键盘（方向键/Home/End）与 aria 保持。
- **清晰度/缩放**：应用固定 100% 缩放且不强制 device scale factor；本机无头显示环境 `dpr=1`，Retina 上由系统按 2x 渲染（`capturePage` 输出物理像素）。若外部强制 `--force-device-scale-factor` 或系统缩放异常，需在用户系统层面排查；v0.2.1 图标为极简石墨 + 银白 5 竖条 + 仅中间 Logic 蓝（无圆环/星芒/弧/投影/发光），UI 为 Logic 风格皮肤（由 frontend 构建进 `web/dist`）。
- **`--headless` 动画/rAF**：窗口隐藏时页面仍渲染、截图正常（实测）；若某些依赖 `requestAnimationFrame` 的动画在隐藏窗口不推进，可加 `--window-size` 保持窗口可见做视觉用例，或等待 `--test-wait` 后用 DOM/状态断言。`backgroundThrottling:false` 已设置以尽量保持定时器/rAF。
- **首次 `pick_files` staging 复制大文件**：选中大文件会先复制到 `uploads/picked_*`（返回 workspace 路径），耗时随文件大小增加；`uploads/` 可定期手动清理（确认无运行中任务）。
- **RPC 超时**：默认 180s/请求；若某次 `audio`/`audio_file`/`get_state` 超时，可调 `MUSIC_COVER_RPC_TIMEOUT_MS`；任务本身是异步 job（submit 立即返回），不会因超时中断。
- **模型下载/依赖安装仍受网络影响**：见 INSTALL §7/§8。
- **`--setup-args`/`MUSIC_COVER_SETUP_ARGS` 仅 QA 模式**：普通运行忽略，避免意外改变安装行为。

---

## 12. 本次实测记录（2026-12-27 ~ 2026-12-28，macOS arm64；Electron 45.8.2 / electron-builder 26.18.0 / Node v22.17.1 与 v24.21.0 / bun 1.4.2）

> 表格顶部为 **v0.2.7 发布记录（2026-12-30；CI/Release）** 与发布前本地验证记录，其后为 **v0.2.6 发布记录（2026-12-30；CI/Release）** 与发布前本地验证记录，其后为 **v0.2.5 发布记录（2026-12-30；CI/Release）** 与发布前本地验证记录，再后为 v0.2.4 本地候选（**未单独发布、已作废/历史**，并入 v0.2.5）、**v0.2.3 发布记录（2026-12-29；CI/Release）**、**v0.2.2 已发布记录**、v0.2.1/v0.2.0 历史。v0.2.7 已发布（2026-12-30）；v0.2.6 为上一版本。

| 项目 | 结果 |
|---|---|
| **v0.2.7 发布（tag run 52758659433；2026-12-30）** | tag `v0.2.7` → `1bfbe2f`（annotated `ce0559d2…`；父 `206f99e`）；CI run [52758659433](https://github.com/Naiteiy/music-cover/actions/runs/52758659433)（Windows 3m56s + macOS 7m08s + Publish 1m24s；含「Verify ad-hoc code signing and DMG first-launch helpers (v0.2.7)」步骤通过）；**Release v0.2.7**（https://github.com/Naiteiy/music-cover/releases/tag/v0.2.7；2026-12-30T13:30:05Z / 本地 21:30:05；Latest / 非 draft / 非 prerelease；6 附件：arm64.dmg 131,963,222/`28bfc763…`、arm64.zip 117,936,312/`c706c5ec…`、x64.dmg 139,279,094/`d1cfc72a…`、x64.zip 123,861,625/`2e67c989…`、x64-setup.exe 121,998,608/`46f53e72…`、x64-win.zip 154,081,886/`a04a68c4…`；bytes/SHA 见 `docs/RELEASE_NOTES_v0.2.7.md`）；CI arm64 dmg 冒烟：dmg sha=digest→挂载+helper/guide+Dmg app verify PASS/首启 13/13/EN 两阶段/**运行后 verify PASS & 0 pyc**/helper T2/退出清理（见 `docs/RELEASE_NOTES_v0.2.7.md`）；v0.2.6 tag/Release 未动；**issue #1 保持 open（`Refs #1`，comments 2）** |
| **v0.2.7 发布前本地验证产物（历史；版本 0.2.7；dist `index-ECzM9i-T.js` / `style-CDyPcF70.css`）** | `release/MusicCover Studio-0.2.7-arm64.dmg`（130,797,754 B / 125 MiB；sha256 `ad4562f04f1e4684b8adaa961c6060ca4ba90ad3d8c1e6da4e21a7f64a1746cf`）；`-arm64.zip`（116,707,965 B / 111 MiB；`2b64d3158383952eadf92c0c9b2a6fd0a87fee9c46f8c34d562ba94f3cbf369c`）；`-x64.dmg`（139,377,042 B / 133 MiB；`3430d9d2e6ab2f113ff0a6ebcdbc1d62a35b8a55198bcb6d9c92a11d3eab44b7`）；`-x64.zip`（123,857,148 B / 118 MiB；`4d941ec57503a1bb7db515d4fc83a07ad736cdb8d5e0dc2bad919b5285dcc209`）；arm64/x64 `.app` **ad-hoc 深签**（`codesign --verify --deep --strict` 通过；`Identifier=com.naiteiy.musiccover`、`Signature=adhoc`、`Sealed Resources files=50`）；DMG 内 `Open MusicCover Studio.command`（755）与 `FIRST LAUNCH.txt`（644）；**无 CI/Release/下载**；旧 v0.2.6 本地验证包已移出 `release/` 作废（`/tmp/mc-obsolete-release-v026/`）；当前发布物仍 CI Release v0.2.6 6 附件 |
| **v0.2.7 发布前本地验证与 CI 冒烟（通过）** | **签名/产物**：arm64/x64 `.app` 均 `codesign --verify --deep --strict` 通过（`Identifier=com.naiteiy.musiccover`、`Signature=adhoc`、`Sealed Resources files=50`）；DMG 内 app valid + `__pycache__`=0；zip 解压 app valid + `__pycache__`=0；`--app-version`=`MusicCover Studio 0.2.7`；Info.plist 0.2.7；`icon.icns`=`876f3488…`；app 内 dist=`index-ECzM9i-T.js`（`361ac1dc…`）/`style-CDyPcF70.css`（`77f12dae…`）/index `501b98ff…`=仓库；`spctl` 对 ad-hoc 为 `rejected`（预期，非损坏包）。**DMG**：arm64/x64 DMG 均含 `MusicCover Studio.app`、`Applications -> /Applications`、`Open MusicCover Studio.command`（755）、`FIRST LAUNCH.txt`（644，3,738 B）；helper 含版本比较/替换逻辑。**helper 沙箱（/tmp 伪 app；未触碰 /Applications）**：T1 未安装→从源复制+清 quarantine（v0.2.7，quarantine=none）；T2 已装 v0.2.6+源 v0.2.7→提示替换并更新到 0.2.7（项目/模型数据路径不变）；T3 同版本→不替换；T4 `MC_DRY_RUN=1`→仅打印计划、不改动；T5 旧版运行中→提示先 ⌘Q、不替换；T6 已装更新版本（0.2.8）→不降级；quarantine 清除实测（`0081;…;Safari;`→none）。**首启/EN（新 DMG 干净副本，独立 user-data/data-dir；用户 /Applications 的 v0.2.6 未触碰）**：运行前 `codesign --verify` PASS；无 Python 首启 `electron_firstrun.js` **13/13**、0 错误；默认 zh（`state.version=0.2.7`、`settings.language=zh`、html lang=`zh-CN`、`mc.uiLang`=null、`settings-language`=zh、选项 `[简体中文, English]`、`设置 · MusicCover Studio`）→ 设置页切 English（`settings.json language=en`；reload 中断脚本属预期）→ 重启同 user-data 保持 EN（html lang=`en`、`mc.uiLang=en`、`Settings · MusicCover Studio`）→ **9 路由 CJK=0**（allowlist 用户数据 庐州月/宴宁/许嵩/心安之地/test01/`简体中文`/品牌技术名）→ **1280/1440 无横滚** → EN 混音 5 轨（行高 122、左列 **192/197**、右列 **796/951**、`FX` 59×26/`EQ` 34×26/`Reset` 48×26、滑块 -24/24/0.5/0）。**运行时签名保持（v0.2.7 关键修复）**：真实 Python 首启/EN/混音运行后再次 `codesign --verify --deep --strict` **仍 PASS**、app 内 `__pycache__`=**0**（旧包运行后 17 pyc + verify FAIL 的问题已消除）；`test_macos_signing.py` **18/18 OK**（11.785s；含 06b/20b、helper 10–13、20/21/22/23）；退出清理：运行中 rpc PID 15494 退出后 ours bundle rpc=none；`release/mac-arm64`、`release/mac` 测试后仍 verify PASS/0 pyc。**用户侧 Gatekeeper 路径**：lead 模拟 Safari quarantine → open 不再「已损坏」→ 系统设置 → 隐私与安全性 → 「已阻止…」+「仍要打开」→ 管理员认证可打开；**用户已反馈收到系统设置「仍要打开」请求并手动允许（Open Anyway 路径用户侧确认）**；`spctl` 对 ad-hoc 仍 `rejected`（预期）。 |
| **v0.2.7 版本/发布记录** | 版本：`package.json`/`package-lock.json`/`web/package.json`/`backend/config.py`/store/fallbacks/App key/test_v021_assets 均 `0.2.7`；**v0.2.7 已发布（2026-12-30）**：tag `v0.2.7`→`1bfbe2f`、CI run 52758659433、Release v0.2.7（6 附件；Latest / 非 draft / 非 prerelease）；v0.2.6 为上一版本；v0.2.4 本地候选未单独发布/作废；**issue #1 保持 open**（`Refs #1` 不自动关闭，comments 2） |
| **v0.2.7 功能与验收（QA/devmgr；发布前 + 发布后 CI 冒烟）** | ad-hoc 深签（DMG/zip/app valid、Gatekeeper Open Anyway 路径、helper/guide、xattr 备选）；运行时无 `__pycache__`（`PYTHONDONTWRITEBYTECODE=1` + `sys.dont_write_bytecode=True`；运行后签名仍有效）；DMG helper 安装/替换/清 quarantine/运行中保护/dry-run（T1–T6）；EN 两阶段/9 路由 CJK=0/1280+1440/首启 13/13/退出清理；证据：QA v0.2.7 终稿（`docs/QA_REPORT.md` **§0.3j 361,351 B/21:17:14**（L941–L1010；§0.3h/§0.3i 保留；无占位）；`ui_electron_report.json` **987,832 B/21:17:20**：**1433 checks / 0 failed / 0 errors / 41 图 / quality 37/41**（`published_version=v0.2.6`、`version=0.2.7 LOCAL CANDIDATE`、`v0_2_7_local_candidate`）；`qa_timings.json` 66,457 B/21:17:14（`v0_2_7`）；**QA 独立复核**：`test_macos_signing` **18/18 OK**（7.708s）；`test_packaging` **13/13 OK**（独占 56.414s；不可并发）；静态 12/12、language 5/5、assets 5/5；arm64+x64 DMG（`hdiutil verify` VALID、挂载、app verify rc=0、`Identifier=com.naiteiy.musiccover`、`Signature=adhoc`、`Sealed Resources version=2 rules=13 files=50`、`spctl` rejected 非 damaged、helper 6,775 B sha `8442a67f…`、guide 3,738 B）；x64 zip（verify/plist 0.2.7/dist 一致/0 pyc）；arm64 zip（`--app-version`=MusicCover Studio 0.2.7、`--print-runtime --no-python` `python_found=false`）；helper quarantine 清除+verify 保持+旧版替换（test_14/15）；**clean arm64 zip 副本 smoke**：zh 7/7→切 EN reload→重启保持 EN→EN 1440 宽 16/16 → EN 1280 宽 16/16（12 路由 + Job center 0 CJK、无横滚）→运行后 0 pyc、verify rc=0、`spctl` rejected、0 rpc 残留；`test_packaging` 后 release app 仍 0 pyc + verify rc=0；**放行=lead 实机触发「仍要打开」+ 用户手动允许成功**（QA 未重复管理员认证）；**限制**：未公证、v0.2.6 旧版仍可能「已损坏」、x64/Windows 未实机、`test_packaging` 不可并发；devmgr 独立复核/REVIEW 第十三部分见 `docs/REVIEW.md`。 |
| **v0.2.6 发布（tag run 52712337146；2026-12-30）** | tag `v0.2.6` → `e72fb89`（annotated `6e642d5d…`）；CI run [52712337146](https://github.com/Naiteiy/music-cover/actions/runs/52712337146)（Windows 2m19s + macOS 5m20s + Publish 51s）；**Release v0.2.6**（https://github.com/Naiteiy/music-cover/releases/tag/v0.2.6；2026-12-30T08:42:16Z / 本地 16:42:16；Latest / 非 draft / 非 prerelease；6 附件：arm64/x64 dmg+zip、x64-setup.exe+win zip；bytes/SHA-256 见 `docs/RELEASE_NOTES_v0.2.6.md`）；CI arm64 dmg 冒烟：见 `docs/RELEASE_NOTES_v0.2.6.md`「CI arm64 dmg 冒烟」；v0.2.5 tag/Release 未动；**issue #1 保持 open（`Refs #1`）** |
| **v0.2.6 发布前本地验证产物（历史；v0.2.5 基线 `075fc3b` + i18n 工作区；后提交为 `e72fb89`；dist `index-DdwVSkUr.js` / `style-CUjGkHIW.css`）** | `release/MusicCover Studio-0.2.6-arm64.dmg`（131,912,344 B；sha256 `675a95b4d2bc031be96230d859aacd94e21c0c49eb0953d5ea988675453764d4`）；`...-arm64.zip`（117,897,519 B；sha256 `8a25f0410171596be58a1f789ef0a5aacb2b03780698dadc840d7c53eaba3cb6`）；app 内 dist 与仓库同 hash（index `ef538eb4…`）；`icon.icns`=`876f3488…`；Info.plist **0.2.6** / MusicCover Studio；`--app-version`=`MusicCover Studio 0.2.6`；**无 CI/Release/下载**；旧 v0.2.5 本地验证包已移出 `release/` 作废（`/tmp/mc-obsolete-release-v025/`）；当前发布物仍 CI Release v0.2.5 6 附件 |
| **v0.2.6 发布前本地冒烟（历史；通过）** | 默认 zh：`state.version=0.2.6`、`settings.language=zh`、`<html lang>=zh-CN`、`settings-language` 值 zh、选项 `[简体中文, English]`、页面中文、首启 **13/13**、7 路由无错误/无横滚、DMG/zip；设置页 select 切 English → 保存 `settings.json language=en` → 刷新（脚本被 reload 中断属预期）；**重启同 user-data/data-dir 保持 EN**：`<html lang>=en`、`mc.uiLang=en`、select=en、`Settings · MusicCover Studio`；**9 路由 EN CJK 残留=0**（allowlist `简体中文`/品牌/技术名/用户数据 庐州月/宴宁/许嵩/心安之地/test01）；**1280/1440 无横滚**；EN 混音（真实 5 轨）：行高 122、左列 **192/197**、右列 **796/951**、`FX` 59×26 / `EQ` 34×26 / `Reset` 48×26（右缘在左列内、距边 4）、滑块 -24/24/0.5/0；`test_packaging` **13/13**（19.933s）；退出清理无残留；bundle `settings-language`=4、`settings-language-card`=1、`mc.uiLang`=1、`mc.langSync`=3、`LanguageSwitch`=1、`简体中文`=3、`English`=1；包内文件与 repo 同 hash；backend `normalize_language`/默认 `language: zh`；`check_i18n.py`=**0**；`docs/I18N_BACKEND.md` 13,731 B/16:00。 |
| **v0.2.6 版本/发布记录** | 版本：`package.json`/`package-lock.json`/`web/package.json`/`backend/config.py` 均 `0.2.6`；**v0.2.6 已发布（2026-12-30）**：tag `v0.2.6`→`e72fb89`、CI run 52712337146、Release v0.2.6（6 附件；Latest / 非 draft / 非 prerelease）；v0.2.5 为上一版本；v0.2.4 本地候选未单独发布/作废；**issue #1 保持 open**（`Refs #1` 不自动关闭） |
| **v0.2.6 功能与验收（QA/devmgr；发布前 + 发布后 CI 冒烟）** | i18n：默认 zh（`settings.language=zh`）、设置页 `settings-language`/`settings-language-card` 切 English → 保存 → 刷新 → 重启保持 EN；`mc.uiLang`/`mc.langSync`；9 路由 EN CJK=0；1280/1440 无横滚；EN 混音左列 192/197、`FX`59×26/`EQ`34×26/`Reset`48×26、滑块 -24/24/0.5/0；后端消息英译（`docs/I18N_BACKEND.md`）；`check_i18n.py`=0；中文回归；证据：QA v0.2.6 终稿（`docs/QA_REPORT.md` **§0.3h 331,733 B/16:23:30 + §0.3i 发布验收 344,722 B/16:51:54**；§0.3g/§0.3f/§0.3d 保留）：`ui_electron_report.json` **955,915 B/16:51:41**（`published_version=v0.2.6`、`release_v0_2_6_published`、`ci.v0_2_6`）：**1352 checks / 0 failed / 0 errors / 41 图 / shot_quality 37/41**（v0.2.5 基线 1189 − legacy flow 68 + v0.2.6 增量 231；`published_version=v0.2.5`、`v0_2_6_local_candidate` 本地候选未发布）；`qa_timings.json` 55,944 B/16:51:41；**EN E2E（冻结 dist 重跑）`v0.2.6-*` 167/167 全 PASS、0 JS errors**；EN 扫描 35 项 0 CJK；EN 真实导出 WAV 有效（+24/master 0）；布局 1440/1280 全过；`zh_default→switch_en(reload)→en_main→switch_zh(reload)→zh_after→empty_en→setup_en` 全过；静态 12/12（UI 1604 / backend 215 + 282 rules、strict 89.2%）；language 5/5；中文回归 `v022_flow/layout/interact` + v023/v024/v025/desktop/packaged（0.2.6 包 4.33+10.31s）+ `test_packaging` 13/13（19.64s）+ 后端全套（`v02_backend` 7/7 135.7s、`test_mixer` 23/23、`test_pipeline --skip-uvr` 191 passed/7 skipped）全 PASS；`docs/I18N_BACKEND.md` 282 rules；**截图 41 张**：新增 `36`–`41`（英文界面：设置/首页/项目/混音/工具等）；重拍 `11`（含语言卡 `391,125 B/16:16`）、`12`（0.2.6 包首启 `216,957 B/16:19`）、`13`（`2,535,908 B/16:22`）、`21`（`302,973 B/16:22`）及 01–09/15–16/17–18/22–28/30；沿用 `19/20/29/31/32`（`31` 为 v0.2.5 旧图：设置页警告态未含新语言卡片；`v023c` 未重跑，详见 QA §0.3h）；`36`=427,727B/16:19、`37`=363,551B/16:20、`38`=370,624B/16:19、`39`=392,485B/16:19、`40`=404,301B/16:19、`41`=357,584B/16:21；`33`=179,121B、`34`=363,408B、`35`=389,512B/16:13、`02`=170,415B、`14`=312,341B；说明：`36–41` 中 `37/39/40` 可见真实环境横幅 `Runtime is not fully ready — Multi-vocal separation models missing (speaker segmentation model, speaker embedding model) …`（v026 工作区未 seed diarization 模型；EN 文案非残留）；devmgr 独立复核见 `docs/REVIEW.md` 第十二部分。 |
| **v0.2.5 发布（tag run 52660737328；2026-12-30）** | tag `v0.2.5` → `709bd58`（含 v0.2.4 本地候选改动 + v0.2.5）；CI run [52660737328](https://github.com/Naiteiy/music-cover/actions/runs/52660737328)（macOS 5m48s + Windows 2m52s + Publish 1m12s，全绿）；**Release v0.2.5**（https://github.com/Naiteiy/music-cover/releases/tag/v0.2.5；2026-12-30T02:18:47Z（本地 2026-12-30 10:18:47 +08:00）；Latest / 非 draft / 非 prerelease；6 附件：arm64/x64 dmg+zip、x64-setup.exe+win zip；bytes/SHA-256 见 `docs/RELEASE_NOTES_v0.2.5.md`）；CI arm64 dmg 冒烟：本机对 CI Release 的 `MusicCover.Studio-0.2.5-arm64.dmg`（**131,837,718 B**；sha256 `da4100717d226900a576a4aeab71d864c48ced58dd4879dfb2628fbc26e4e026`，与 GitHub Release digest 一致）与 `MusicCover.Studio-0.2.5-arm64.zip`（**117,835,576 B**；sha256 `95cea69a6d73f9ff5a032d05bea458b682ae184ab0e63ffc59c61d3b90232c4c`，=digest）做了发布后冒烟：下载→校验→DMG 只读挂载成功（含 app + `/Applications` 软链）→拷出 app→`--app-version`=`MusicCover Studio 0.2.5`；Info.plist 0.2.5 / Name=DisplayName=Executable=MusicCover Studio / bundleID `com.naiteiy.musiccover`；app 内 dist=`index-By9gFPof.js`（`49bc2798…`；455,263 B）+`style-BKblF6Mf.css`（`cbd399a8…`；150,894 B）+index `bd00969d…`=仓库冻结版；zip 解压→`MusicCover Studio 0.2.5`、dist 同 hash；`icon.icns`=`build/icon.icns`（`876f3488…`）；包内 `electron/main.js`、`electron/preload.js`、`backend/covers.py`/`bridge.py`/`rpc_server.py`/`separation.py`/`config.py`、`scripts/setup_macos.sh` 与仓库**逐文件同 hash**；bundle `vol-zero-tick`=4、`vol-end`=8、`mixer-clip-hint`=1、`fill-lo`=2、`fill-hi`=2、`v0.2.5`=1、`project-cover`=1、`project_cover`=3、`master-summary`=1、`pc-del`=0、旧 `min="-60"`=0；`--print-runtime --no-python`（空 engines→`python_found:false`、app_dir 在 .app 内）；无 Python 首启 `tests/electron_firstrun.js` **13/13**、无 JS 错误；真实桥接 UI（1280×800）：7 路由无 JS 错误/无横向溢出、`get_state().version=0.2.5`、`appName/menuFirstLabel=MusicCover Studio`、`zoomFactor=1`；**真实 5 轨（庐州月副本）**：左列 `.tr-left` **192（1280 宽）/ 197（1440 宽）**、波形内容（skeleton/canvas）**786（1280 宽）/ 941（1440 宽）**（`.tr-right` 列 796/951）；5 轨行高 **122**/Master **122**；`特效` 67×26 / `EQ` 34×26 / `重置` 40×26 无重叠/无截断/`fxEdgeGap=4`；5 轨+Master 滑块 `-24/24/0.5/0`、`0.0 dB`、fill 50/50、`vol-zero-tick`×6、端点 `-24/+24`；+24→`+24.0 dB`/fill 50→100/`mixer-clip-hint` 出现（+12 无、+13 有、回 0 消失）；-24→`-24.0 dB`/fill 0→50；回 0→`0.0 dB`/50/50；`master-summary`「导出格式 WAV·参与导出 2 / 5 条 保存至 项目 exports」；无横滚；退出清理无 rpc 残留（`new_rpc_after_exit=[]`）。x64 dmg/zip / win setup/zip 仅 CI 构建与 Release 元数据静态核对（digest/bytes），**未实机运行**。；v0.2.3 tag/Release 未动；**issue #1 保持 open（`Refs #1`）** |
| **v0.2.5 发布前本地验证产物（历史；基线 `cab9275` + v0.2.5 工作区；后提交为 `709bd58`；dist `index-By9gFPof.js` / `style-BKblF6Mf.css`）** | `release/MusicCover Studio-0.2.5-arm64.dmg`（131,854,069 B / 126 MiB；sha256 `080dfe0324ac06161b973768e2ec73a0e2ffae846b1fb7498ee4fd45d27677c1`）；`release/MusicCover Studio-0.2.5-arm64.zip`（117,832,576 B / 112 MiB；sha256 `eacfbb3f39aa6edb436f43b42c32e355c7361ba9dc9675b2cf7247deb17821c8`）；app 内 dist 与仓库同 hash（index `bd00969dcd061b14e116921a40d6e29ae68940fba243a6842af0106272872a29`）；`icon.icns`=`build/icon.icns`（`876f3488…`）；Info.plist **0.2.5** / MusicCover Studio；`--app-version`=`MusicCover Studio 0.2.5`；**无 CI/Release/下载**；旧 v0.2.4 本地候选包已移出 `release/` 作废（`/tmp/mc-obsolete-release-v024/`）；当前发布物仍 CI Release v0.2.3 6 附件 |
| **v0.2.5 发布前本地冒烟（历史；通过）** | DMG 只读挂载→拷出 app→`--app-version`=`MusicCover Studio 0.2.5`；`--print-runtime --no-python`（空 engines→`python_found:false`、app_dir 在 .app 内）；zip 解压→`MusicCover Studio 0.2.5`；无 Python 首启 `tests/electron_firstrun.js` **13/13**、无 JS 错误；真实桥接 UI（1280 宽）×800：7 路由无 JS 错误/无横向溢出；`get_state().version=0.2.5`；`info()`：appName=`MusicCover Studio`、appVersion=0.2.5、packaged=true、menuFirstLabel=`MusicCover Studio`、zoomFactor=1、inner=1280×800；**包内核对**：app 内 `electron/main.js`/`preload.js`、`backend/covers.py`/`bridge.py`/`rpc_server.py`/`separation.py`/`config.py`、`scripts/setup_macos.sh` 与仓库**逐文件同 hash**；`icon.icns`=`876f3488…`；dist=`index-By9gFPof.js`（`49bc2798…`；455,263 B）+`style-BKblF6Mf.css`（`cbd399a8…`；150,894 B）+index `bd00969d…`；bundle `vol-zero-tick`=4、`vol-end`=8、`mixer-clip-hint`=1、`fill-lo`=2、`fill-hi`=2、`v0.2.5`=1、`project-cover`=1、`project_cover`=3、`master-summary`=1、`pc-del`=0、旧 `min="-60"`=0；**真实项目副本实测（庐州月 5 轨+Master；1280×900/1440×900）**：① 左列 `.tr-left` **192px（1280 宽） / 197px（1440 宽）**；波形内容（skeleton/canvas）**786px（1280 宽） / 941px（1440 宽）**（`.tr-right` 列 796/951；行宽 1005/1158；行高全 **122px**、Master **122px**）；② 操作行 `特效` 67×26 / `EQ` 34×26 / `重置` 40×26：两两**不重叠**、无截断、距列边 **4px**（`fxEdgeGap=4`）；③ 每轨与 Master 滑块：`min=-24`、`max=24`、`step=0.5`、默认 `value=0`、显示 `0.0 dB`、`--fill-lo/--fill-hi`=`50%/50%`；`vol-zero-tick`×6、端点 `-24`/`+24`；`title`/aria=`-24…+24 dB（0 dB 居中）…`；④ 交互：设 **+24** → `+24.0 dB`、fill `50%→100%`、`mixer-clip-hint` 出现（「已大幅提升（> +12 dB），可能削波…」）；**+12** 不出现、**+13** 出现；设 **-24** → `-24.0 dB`、fill `0%→50%`；回 **0** → `0.0 dB`、`50%/50%`、提示消失；⑤ `master-summary`=「导出格式 WAV·参与导出 2 / 5 条 保存至 项目 exports」；无横滚；旧 `-60/+6` 文本=0；⑥ 退出清理：带真实 Python 运行 6s 后退出→运行中 rpc PID 消失、无新增残留（`new_rpc_after_exit=[]`）。 |
| **v0.2.5 版本/发布记录** | 版本：`package.json`/`package-lock.json`/`web/package.json`/`backend/config.py` 均 `0.2.5`；**v0.2.5 已发布（2026-12-30）**：tag `v0.2.5`→`709bd58`、CI run 52660737328、Release v0.2.5（6 附件；Latest / 非 draft / 非 prerelease）；**v0.2.4 本地候选未单独发布、已作废/历史**（并入 v0.2.5）；**issue #1 保持 open**（`Refs #1` 不自动关闭）；`v0.2.3` tag/Release 未动 |
| **v0.2.5 功能与验收（QA/devmgr；发布前 + 发布后 CI 冒烟）** | 混音台左列再收窄（192/197；波形 786/941；`≤1120`/`≤900`；4 行不溢出、按钮 rect 不重叠/不截断、5 轨纵滚无横滚）；音量/主音量滑块 `-24…+24` 步 0.5、默认 0 居中、`GAIN_MIN/MAX`、`(db+24)/48` 映射、中点填充/0 dB 中心刻度/`0.0/+24.0/-24.0 dB`、`title`/aria、+24 削波提示、默认 0 dB 逐位、旧 -60/+6 文案清理；v0.2.4 特性继续（封面/按钮/4 行）；回归 v0.2.3 发布功能；证据：QA v0.2.5 终稿（`docs/QA_REPORT.md` §0.3f，09:23，290,872 B）：`ui_electron_report.json` **1189/1189 / 0 failed / 0 errors / 35 图 / shot_quality 31/35**；`v025` **PASS**（80.25s，8 次真实导出 + Python RMS/削波分析）；`flow`/`layout`/`interact`/`v023`/`v024`/`desktop`/`packaged` 全 PASS；`test_packaging` **13/13**（20.528s）；`test_v025_gain_indep_qa` 6/6、`test_mixer` 23/23、`test_v023_eq` 7/7、`test_covers_v024` 11/11、`v02_*`、`test_scripts` 9/9、`test_state` 5/5、`test_downloads_v023` 14/14、`v02_visual` 7/7、`test_v021_assets` 5/5；真实导出：+24 dB → `exports/mix_20261230_091054.wav`（日志 `增益 +24.0 dB`；峰值 14.139 / 14,148,959 采样削波告警，硬限幅 ±1、导出成功）、全 0 dB → `exports/mix_20261230_091057.wav`（`增益 +0.0 dB`/`主增益 +0.0 dB`；默认混音峰值 1.284 → 661 采样自然告警，既有行为）；frontend mock **70** + 真实 Electron **40** PASS；**devmgr 独立复核**：dmg 131,854,069 B/`080dfe03…`、zip 117,832,576 B/`eacfbb3f…`、dmg 挂载+zip 解压 app 内 dist=`By9gFPof`/`BKblF6Mf`/`bd00969d…`、app 内 `covers`/`bridge`/`rpc_server`/`separation`/`config`/`main`/`preload`/`setup_macos` 同 repo、plist/`--app-version` **0.2.5**、icon `876f3488…`、bundle markers（`vol-zero-tick`=4/`vol-end`=8/`mixer-clip-hint`=1/`fill-lo`=2/`fill-hi`=2/`v0.2.5`=1/`pc-del`=0/旧 `min=-60`=0）、`--print-runtime --no-python`、包内 firstrun 13/13、`test_packaging` 独立 **13/13**（23.331s）；`docs/REVIEW.md` 第十部分已签（2026-12-30 09:40，v0.2.5 本地候选、未发布 → 通过）；旧 0.2.4 本地包 `/tmp/mc-obsolete-release-v024/` 作废、`release/` 仅 0.2.5、当前已发布仍 v0.2.3。 |
| **v0.2.4 本地候选产物（未发布；**已作废/历史**，被 v0.2.5 取代；版本 0.2.4；main 基线 `72a8386` + 工作区；dist `index-DVOIXPZp.js` / `style-_R7jem13.css`）** | `release/MusicCover Studio-0.2.4-arm64.dmg`（131,875,243 B / 126 MiB；sha256 `b7855fb33c441d65abaa98405c167ff4a82afbf14526f6ef5ee594f5cbe2c2e7`）；`release/MusicCover Studio-0.2.4-arm64.zip`（117,821,123 B / 112 MiB；sha256 `a0a0c7fdd0f2269c279edb14e1bd8ff89e1d0d96c36a8fe02c5f46ff9025f134`）；app 内 dist 与仓库同 hash（index `0a6775ed73df9055493882a9e95972f92b28d5dde4a86f9d875000971a75b8a6`）；`icon.icns`=`build/icon.icns`（`876f3488…`）；Info.plist **0.2.4** / MusicCover Studio；`--app-version`=`MusicCover Studio 0.2.4`；**无 CI/Release/下载**；旧 v0.2.3 本地验证包已移出 `release/` 作废（`/tmp/mc-obsolete-release-v023/`） |
| **v0.2.4 本地候选冒烟（未发布）** | DMG 只读挂载→拷出 app→`--app-version`=`MusicCover Studio 0.2.4`；`--print-runtime --no-python`（空 engines→`python_found:false`、app_dir 在 .app 内）；zip 解压→`MusicCover Studio 0.2.4`；无 Python 首启 `tests/electron_firstrun.js` **13/13**、无 JS 错误；真实桥接 UI（1280 宽）×800：7 路由无 JS 错误/无横向溢出；`get_state().version=0.2.4`；`info()`：appName=`MusicCover Studio`、appVersion=0.2.4、packaged=true、menuFirstLabel=`MusicCover Studio`、zoomFactor=1、inner=1280×800；**包内核对**：app 内 `electron/main.js`、`electron/preload.js`、`backend/covers.py`、`backend/bridge.py`、`backend/rpc_server.py`、`backend/separation.py`、`scripts/setup_macos.sh` 与仓库**逐文件同 hash**；`project_cover` 在 app 内 `bridge.py`/`rpc_server.py`；bundle 含 `project-cover`=1、`project_cover`=3、`master-summary`=1、`tr-ops-row`=2、`pd-actions-sep`=1、`v0.2.4`=1，**旧浮动删除 `pc-del`=0**；**真实项目副本实测（1280×800，2 个项目）**：① 有封面项目（`p_0612ef41` 庐州月；副本注入 `cover.png` + `source.cover`，走真实 `project_cover` RPC）→ 头部 `[data-testid="project-cover"]` 显示：`alt=专辑封面`、`src=data:image/png;base64,…`、natural 1024×1024、rect **84×84**（x253,y171）；与头部 4 按钮（在文件夹中显示/去混音台/导出/删除）**无重叠**（`coverOverlapsButtons=false`）；`pd-actions-sep`×1；切到分离/混音阶段封面保持；无横向溢出；② 无封面项目（`p_c01de1ca`）→ `project-cover` 数量 **0**（不渲染占位/无元素）、`pd-info` 从 x=253 起、头部按钮无重叠、无横向溢出；③ **混音台 5 轨 + Master**：5 个轨道行高 **122px**、`master-row` 高 **122px**（等高）；`tr-ops-row` 存在；首轨按钮 rect：`特效` 67×26、`EQ` 34×26、`重置` 40×26（y754–780），两两**无重叠**、文字无截断（`truncFx/Eq/Reset=false`）；`master-summary`=「导出格式 WAV·参与导出 2 / 5 条 保存至 项目 exports」；`mixer-eq-toggle` 默认折叠、无横向溢出；④ 项目列表：`pc-del`=0（无浮动删除）、卡片 2 个、底部操作行「删除」按钮保留（2）、无横向溢出；⑤ 退出清理：带真实 Python 运行 6s 后退出，运行中 rpc_server PID 消失、无新增残留（`new_rpc_after_exit=[]`）。 |
| **v0.2.4 版本/发布纪律** | 版本：`package.json`/`package-lock.json`/`web/package.json`/`backend/config.py` 均 `0.2.4`（本地候选）；**未 `git push`/`git tag`/CI/Release/`gh` 写**；GitHub main=`72a8386`（docs 修复）、tag/Release 最新 `v0.2.3` 保持不变；当前已发布仍 v0.2.3（下载/校验以 Release v0.2.3 的 6 附件为准）；本地文件由 lead 统一 commit（未 push）；`docs/RELEASE_NOTES_v0.2.4.md` 顶部标注「未发布 · 本地候选」 |
| **v0.2.4 功能与验收（QA/devmgr）** | 专辑封面（`project_cover` RPC/`project-cover`/`source.cover`/无封面不渲染/按需加载/失败忽略、安全校验）；项目页按钮布局（ProjectCard 去浮动删除/徽标不重叠、`pd-actions` gap/分隔/flex-wrap、1280/1440 无重叠）；混音台左列 4 行（head/meta/音量行/操作行 `特效`+`EQ`+`重置`、行高约 118–124、Master 对齐同高、展开约 +100、EQ 浮层不变、5 轨纵滚无横滚、按钮 rect 不重叠/文字不截断）；回归 v0.2.3 发布功能；证据：QA v0.2.4 终稿（`docs/QA_REPORT.md` §0.3e，23:42，270,457 B）：`ui_electron_report.json` **1123 checks / 0 failed / 0 errors / 34 图 / shot_quality 30**；**`packaged` PASS**（firstrun_nopy 4.43s + real_env 10.3s；`12-setup-firstrun.png` 23:41 新包重拍）+ **`test_packaging` 13/13**（19.863s；新包 dmg 131,875,243 B/`b7855fb3…`、zip 117,821,123 B/`a0a0c7fd…`；DMG 挂载/拷出、zip、`--print-runtime --no-python`、无 Python 首启、真实窗口桥接、退出无残留）；Electron：`flow` 1058/1058、`layout` 1073/1073、`interact` 77/77、`v023` 74/74、`desktop` 5/5、**`v024` 34/34**（真实 import 带封面 mp3/flac/m4a/NCM→`cover.jpg` 262,429 B == 解密 APIC；`project-cover` 84×84/alt/三阶段保持；无封面/坏封面隐藏不崩；卡片无浮动删除+操作行 gap 7；头部 4 按钮 gap 8/8/23+分隔线；5 轨行高 122/Master 122、左列 243/232、波形 895/746、展开特效 +106、EQ 浮层 880×389）；后端：`test_covers_v024` 11/11、独立 7/7、`test_v023_eq` 7/7、`test_mixer` 20/20、`v022_dsp` 8/8、`v02_*`、`test_scripts`/`state`/`downloads_v023` 全 PASS；frontend mock **96** + 真实 Electron **42** PASS；测试侧修复（非产品）：interact 旧 tool 会话→fresh userdata、desktop 休眠→唤醒重拍 13/21、v024 脚本 `vol` 键、`project_cover` 入 API 白名单（28→29）、`test_v021_assets` 版本断言 0.2.4、报告累计重建（1055+68）→ 0 failed；**截图 34 张**：新增 `33-project-cover.png`（178,878 B/23:37，专辑封面）、`34-mixer-left-spacious.png`（363,476 B/23:38，混音台左列 4 行）；重拍 01–11/13/14/16/17/21–28/30/12；沿用 15/18/19/20/29/31/32（详见 QA §0.3e.4）；**devmgr 独立复核**：后端封面 **36/36**（MP3 v2.3/v2.4 APIC、v2.2 PIC、FLAC、M4A、真实 NCM 心安之地→`cover.jpg` 262,429 B、庐州月无封面；type3 优先/type0 回退；无封面/垃圾/>8MB/截断/坏 magic→None；`save_cover` 原子/清旧扩展名；真实 import→`source.cover`+日志+回滚；`project_cover` 无封面/无效/越界/symlink/扩展名冒充/超限全空；`get_state`/`get_project` 无 base64；删项目清 cover；真实 stdio RPC 白名单实测 PNG 6349B/NCM JPEG 262,429B/无封面空/坏 magic 隐藏）；真实 Electron 1280 **44/44**；包独立复核（dmg/zip/dist/文件同 hash/plist/`--app-version` 0.2.4/icon/bundle markers/`--print-runtime --no-python`/包内 firstrun 13/13）与 `test_packaging` 独立 **13/13**（20.025s）；`test_pipeline --skip-uvr` 191；详见 `docs/REVIEW.md` 第九部分（v0.2.4 本地候选）。 |
| **v0.2.3 发布（tag run 52429843988；2026-12-29）** | tag `v0.2.3` → `34dd1f1`（含 `Refs #1`；issue #1 保持 open/未关闭）；CI run [52429843988](https://github.com/Naiteiy/music-cover/actions/runs/52429843988)（macOS 6m39s + Windows 3m05s + Publish 54s，全绿）；**Release v0.2.3**（https://github.com/Naiteiy/music-cover/releases/tag/v0.2.3；2026-12-29T02:09:51Z（本地 2026-12-29 10:09:51 +08:00）；6 附件：arm64/x64 dmg+zip、x64-setup.exe+win zip；bytes/SHA-256 见 `docs/RELEASE_NOTES_v0.2.3.md`）；CI arm64 dmg 冒烟：本机对 CI Release 的 `MusicCover.Studio-0.2.3-arm64.dmg`（**131,819,071 B**；sha256 `e841ff371474d1008aba2aed08301fa9f9505d6c6021407b16e42c3b39326d1f`，与 GitHub Release digest 一致）做了发布后冒烟：下载→校验→只读挂载成功（含 app + `/Applications` 软链）→拷出 app→`--app-version`=`MusicCover Studio 0.2.3`；Info.plist 0.2.3 / Name=DisplayName=Executable=MusicCover Studio / bundleID `com.naiteiy.musiccover`；app 内 dist=`index-yOEpaKbd.js`（`55995a24…`）+`style-BqPuBp_R.css`（`582ede41…`）=仓库冻结版；`icon.icns`=`build/icon.icns`（`876f3488…`）；包内 `electron/main.js`、`scripts/setup_macos.sh`/`setup_windows.ps1`、`backend/downloads.py`、`backend/rvc.py` 与仓库**逐文件同 hash**；`--print-runtime --no-python`（空 engines→`python_found:false`、app_dir 在 .app 内）；无 Python 首启 `tests/electron_firstrun.js` **13/13**、无 JS 错误；真实桥接 UI（1280 宽）×800：7 路由无 JS 错误/无横向溢出、`get_state().version=0.2.3`、`appName/menuFirstLabel=MusicCover Studio`、`zoomFactor=1`；设置页 `setup-manual-command` = `bash "…/scripts/setup_macos.sh" --engines-dir "…/engines" --with-models`（含 `--with-models`）、设置页/首页含 `约 1.5 GB` 与「安装运行环境并下载模型」、`runtime-setup-run` 存在、无横向溢出（`--no-python` 下缺项提示框不显示属预期；真实缺 contentvec config→提示框一键下载由 QA `v023c` 24/24 覆盖）；带真实 Python 运行 6s 后退出：运行中 rpc_server PID 消失、无新增残留（退出清理正常）。x64 dmg / win 为 CI 构建、**未实机运行**。；`v0.2.2` tag/Release 未动 |
| **v0.2.3 本地验证产物（发布前；本地 commit 基线 `b79755e` + 工作区；后提交为 `34dd1f1`；dist `index-yOEpaKbd.js` / `style-BqPuBp_R.css`）** | `release/MusicCover Studio-0.2.3-arm64.dmg`（131,848,584 B / 126 MiB；sha256 `72a86953ce03ab2de475585516ea7e0ec34bcf7508f90e95a944a7395371a44d`）；`release/MusicCover Studio-0.2.3-arm64.zip`（117,801,744 B / 112 MiB；sha256 `3f7ceebd1067b3d4547b0355df5a8adbd98c474838d90603c0e2dcbbca81b426`）；app 内 dist 与仓库同 hash（index `bff8579072640f3bc0657a2244f39872e54e7fcb3ea6d46b230c5b3f6db92aa3`）；`icon.icns`=`build/icon.icns`（`876f3488…`）；Info.plist 0.2.3 / MusicCover Studio；`--app-version`=`MusicCover Studio 0.2.3`；**无 CI/Release/下载**；旧 v0.2.2/旧 3 段/旧 0.2.3b 包均已清出作废 |
| **v0.2.3 本地冒烟（发布前；通过）** | DMG 只读挂载→拷出 app→`--app-version`=`MusicCover Studio 0.2.3`；`--print-runtime --no-python`（空 engines→`python_found:false`、app_dir 在 .app 内）；zip 解压→`MusicCover Studio 0.2.3`；无 Python 首启 `tests/electron_firstrun.js` **13/13**、无 JS 错误；真实桥接 UI（1280 宽）×800：7 路由无 JS 错误/无横向溢出；`get_state().version=0.2.3`；`info()`：appName=`MusicCover Studio`、appVersion=0.2.3、packaged=true、menuFirstLabel=`MusicCover Studio`、zoomFactor=1、inner=1280×800；**包内文件核对**：app 内 `electron/main.js`、`scripts/setup_macos.sh`、`scripts/setup_windows.ps1`、`backend/downloads.py`、`backend/rvc.py` 与仓库同 hash（main.js 含 `--with-models`/`-WithModels`；rvc.py 含 ModelScope；setup_macos 含非致命/`MODELS_STATE` 文案）；bundle 含 `一键下载缺失依赖`/`with-models`/`WithModels`/`安装运行环境并下载模型`/`eq_bands_db`/`mixer-eq-toggle`，旧 `mixer-eq-low`=0；**Issue #1 文案/命令实测（`--no-python`，设置页与首页）**：设置页 `[data-testid="setup-manual-command"]` = `bash ".../scripts/setup_macos.sh" --engines-dir ".../engines" --with-models`（含 `--with-models`）；设置页/首页文案含 `约 1.5 GB` 与「安装运行环境并下载模型/自动下载缺失模型」；`runtime-setup-run` 按钮存在、无横向溢出；`--no-python` 下无后端缺失依赖提示框（`settings-warning-download` 不显示属预期；真实缺项→提示框一键下载由 QA `?rvcpre=missing`/缺 contentvec config E2E 验证）；10 段 EQ 面板/EQ 预设/`de_muffle`/进度合并/Master 顶部/底栏 68/42/36/单行≤3/108/800 等前版功能由 QA 回归验证（见 QA/REVIEW） |
| **v0.2.3 版本/发布记录** | 版本：`package.json`/`package-lock.json`/`web/package.json`/`backend/config.py` 均 `0.2.3`；**v0.2.3 已发布（2026-12-29）**：tag `v0.2.3`→`34dd1f1`、CI run 52429843988、Release v0.2.3（6 附件）；**发布前本地候选阶段**未 push/tag/CI/Release；用户明确授权后由 lead 推送 `34dd1f1`（含 `Refs #1`）并打 tag；**issue #1 保持 open**（不自动关闭，待反馈后关闭）；`v0.2.2` 未动 |
| **v0.2.3 功能与验收（QA/devmgr；发布前本地候选验证）** | 10 段 EQ 按钮面板/进度合并/Master 顶部/`de_muffle`/底栏 68 单行同上；**Issue #1**：安装/修复运行环境默认含模型（`run_setup` mac `--with-models`/win `-WithModels`；QA extra 保留）；模型下载失败非致命（warn/Warning 继续、退出码 0；`MODELS_STATE`/`$ModelsState`=`未全部完成（可在应用「设置 → 缺失依赖」一键重试）`；成功 `下载完成（缺失项已安装）`）；设置页提示框「一键下载缺失依赖」；`downloads.py` 重试/续传、`rvc.py` `hf-mirror→ModelScope→HF` + swift optional；QA/REVIEW 证据：QA v0.2.3 / Issue #1 终稿（`docs/QA_REPORT.md` §0.3c，09:52，237,164 B）：`ui_electron_report.json` **1055 checks / 1055 passed / 0 failed / 0 JS error / 32 图 / shot_quality**；`flow` 1008/1008、`layout` 1017/1017、`interact` 1022/1022、`v023` 1023/1023、`v023c` **24/24**（真实缺 contentvec `config.json`→首页 Banner/设置提示框/`--with-models` 手动命令→点击一键下载→`download_deps` done（hf-mirror）→恢复 SHA `2ddde063…` 与备份一致；1440/1280 无溢出；新图 31/32）、`desktop` PASS；**`packaged` PASS**（firstrun_nopy 4.54s + real_env 10.33s；`12-setup-firstrun.png` 09:52 新包重拍）+ **`test_packaging` 13/13 PASS**（11.85s，新包；devmgr 独立复跑 13/13 20.025s）；后端 `test_downloads_v023` 14/14、QA 独立 `test_downloads_indep_qa` 5/5、`test_scripts` **9/9**（含 `test_09_issue1_install_includes_models`）、`test_state` 5/5、`test_v023_eq` 7/7、`test_mixer` 20/20、`v022_dsp` 8/8、`test_rvc test_08` PASS 5.01s；QA mock 35/35、frontend mock 73、真实 Electron 21；**devmgr 独立复核**：下载鲁棒性 **12/12**（重试/206 续传/忽略 Range 覆盖/Content-Length/`.part`+meta 跨 run/跨 URL 丢弃/416/404/预算/optional/失败继续汇总）、RVC 镜像/可选/恢复 **7/7**；rmvpe/f0G40k/f0D40k 与官方逐位一致、contentvec 镜像 == `official.half()` 且 `HubertModel` 输出 maxdiff=0.0、fcpe 官方+镜像均 torchfcpe 加载推理、config 同 SHA `2ddde063…`、ModelScope 直连 config 0.46s、hf-mirror 真实恢复 1.4s；`setup_macos.sh` 沙箱失败非致命 **EXIT=0** + `未全部完成（…一键重试）`；隔离 rvc_dir 缺 config 真实 Electron **15/15**（警告框/按钮/下载中禁用+spinner+aria-busy/恢复 SHA/1280+1440 无溢出）；v0.2.3b 回归新 dist 1440/1280 各 33/33；详见 `docs/ISSUE1_FIX.md` 与 QA §0.3c。**截图 32 张（01–32）**：新增 `31-settings-warning-download.png`（466,424 B/09:51，设置页提示框「一键下载缺失依赖（约 1 MB）」）、`32-home-banner-rvc-missing.png`（329,628 B/09:51，首页 RVC 预训练缺失 Banner）；旧 30 张中 01/11/12/06/10/14/22–25/27/28/30 等重拍、15/18/19/20/29 沿用（详见 QA §0.3c.4）。`test_v023_demuffle` 沿用 v0.2.3 结论（主机内存压力 OOM 137 非产品 + 交叉证据）；RVC 推理跨 run 非确定性为既有特性。 |
| **v0.2.2 本地产物（main `edee1b8`；frontend 冻结 dist `index-Bx6pT2zf.js` / `style-Csk8zdlT.css`，22:48；22:51–22:52 重打）** | `release/MusicCover Studio-0.2.2-arm64.dmg`（131,773,121 B / 126 MiB；sha256 `fc1dcea2d874d3be991bdddfebc08a1499661582f16f024f8ba9c276fec0a445`）；`release/MusicCover Studio-0.2.2-arm64.zip`（117,764,697 B / 112 MiB；sha256 `6909d83e76ec06a05a0b5ef7663e21fa67f62293c0076c1d71b658128a266382`）；`release/mac-arm64/MusicCover Studio.app`（约 265MB；dist=`index-Bx6pT2zf.js` + `style-Csk8zdlT.css`，与仓库同 hash；`icon.icns`=`build/icon.icns`（`876f3488…`）；Info.plist 0.2.2 + Name/DisplayName/Executable=MusicCover Studio）；dist hash：index.html `37e309798f819086…`、`index-Bx6pT2zf.js` `83508af55f4c9464…`、`style-Csk8zdlT.css` `0d0547cc911a98b4…`；`release/` 仅 0.2.2（旧 0.2.1 已清） |
| **v0.2.2 本地冒烟（含底栏几何）** | `npm run dist:mac`（22:51–22:52，build:web 复现 `Bx6pT2zf`/`Csk8zdlT` 0.82s → zip → hdiutil dmg，`hdiutil verify` 通过）；DMG 只读挂载→拷出 app（模拟拖入 Applications）→ `--app-version`=`MusicCover Studio 0.2.2`、`--print-runtime --no-python`（空 engines→`python_found:false`、app_dir 在 .app 内）；zip 解压→`MusicCover Studio 0.2.2`；无 Python 首启 `tests/electron_firstrun.js` **13/13**、无 JS 错误；真实桥接 UI（1280 宽）×800：7 路由全渲染、无 JS 错误、无横向溢出；新建/分离台/音色转换/人声训练出现 `actionbar`+`action-primary` 与子页签（separate 3 / voice 4 / train 3 个 `subtab-*`）；**底栏实测**：`--actionbar-h=68px`、`actionbar` 高 **68px**、`action-primary` 高 **42px**、次按钮 **36px**、摘要高 24px（**单行**，无第二行/无 `actionbar-summary-2`）、`page-wrap padding-bottom=108px`、barBottom=800（sticky 贴底）；`get_state().version=0.2.2`；`info()`：`appName=MusicCover Studio`、`appVersion=0.2.2`、`packaged=true`、`menuFirstLabel=MusicCover Studio`、`zoomFactor=1`、`inner=1280×800`；`icon.icns`=`build/icon.icns`（`876f3488…`）；Info.plist 0.2.2/Name=DisplayName=Executable=MusicCover Studio；**横向轨道行/左响度/「特效」下拉默认折叠与展开/Master 横向行**由 QA/devmgr/frontend 真实 Electron 验证（frontend 111 断言、QA layout/interact、devmgr 独立实测） |
| **v0.2.2 CI / Release（tag run 52319847533）** | tag `v0.2.2` → `be582dd`（`edee1b8` + docs；tag 未移动）；run [52319847533](https://github.com/Naiteiy/music-cover/actions/runs/52319847533) **全绿**：macOS 8m00s + Windows 3m18s + Publish 1m48s；**Release v0.2.2**（<https://github.com/Naiteiy/music-cover/releases/tag/v0.2.2>，2026-12-28T15:13:57Z）6 附件：arm64 dmg 131,744,555 B / `0c01ff51…`、arm64 zip 117,764,688 B / `c928a845…`、x64 dmg 137,273,881 B / `9b44fc86…`、x64 zip 121,916,791 B / `a16522e3…`、x64-setup.exe 121,891,598 B / `d0ae491b…`、x64-win.zip 153,932,498 B / `53f6861e…`；CI arm64 dmg 冒烟：**通过**（`0c01ff51…`，131,744,555 B；只读挂载→拷出→`--app-version`=0.2.2、dist=`Bx6pT2zf`/`Csk8zdlT`、icon=`build/icon.icns`、`--print-runtime --no-python`、无 Python 首启 13/13、真实桥接 7 路由（1280 宽）×800 无 JS 错误/无横向溢出、带真实 Python 运行 6s 后退出无 rpc_server 残留；详见 `docs/RELEASE_NOTES_v0.2.2.md`）；完整校验表见 `docs/RELEASE_NOTES_v0.2.2.md` |
| **v0.2.2 功能与验收（QA/devmgr）** | 波形拖动（StemCard/Voice 源声/转换轨/混音通道/transport；真实指针事件）、透亮度/干湿度（UI 默认/范围/重置/实时不改播放状态/导出 payload；后端 tracks+files 默认逐位一致/±12 dB 高频能量/wet 干湿与尾部/时长不变/clamp/非法值）、布局（各页子项页签一次一屏/底栏 sticky 可见/1280×800 与 1440×920 无横向滚动/不等高列消除）——结果以 `docs/QA_REPORT.md` v0.2.2 章节与 `docs/REVIEW.md` v0.2.2 为准 |
| **v0.2.2 打包说明** | 无新增文件/依赖：`backend/mixer.py` 随 `backend/**`、UI 随 `web/dist/**` 入包；`version=0.2.2`；CI workflow 未改动；发布说明 `docs/RELEASE_NOTES_v0.2.2.md`（6 附件+校验+升级+已知限制） |
| 根 `npm install` | 291 包；`package-lock.json` 生成；electron/electron-builder/sharp 解析成功（注意：本会话 `~/.npm` 缓存 EEXIST，改用 `--cache /tmp/mc-npm-cache` 成功；常规环境无此问题） |
| Electron 二进制 | `node_modules/electron/install.js` 经 `ELECTRON_MIRROR=https://npmmirror.com/mirrors/electron/` 安装成功；直启 `env -u ELECTRON_RUN_AS_NODE .../Electron --version` → `v45.8.2` |
| 图标（v0.2.0 旧版，已被 v0.2.1 极简版替换） | `node scripts/build_icons.mjs` → `icon.png` 1024×1024 111KB、`icon.ico` 43KB（7 尺寸）、`icon.icns` 430KB、`web/public/brand-icon.svg` 2.6KB；`--check` 通过；目视 1024/96/64/48/32 与顶栏 34px 预览：石墨 squircle + 银白声波 + 灰环 + Logic 蓝弧线，小尺寸清晰、无紫青渐变/发光（旧版已废弃） |
| `--app-version` / `--print-runtime` | dev 与 packaged 均正常；dev 默认 `python_found:true`（`engines/app-venv/bin/python`）；`--no-python` 与无效 `--python` → `python_found:false`；只读模式绕单实例锁实测通过 |
| `window.musicCover` | `isElectron:true`、`platform:'darwin'`、`versions:{electron:'45.8.2',chrome:'156.0.8078.159',node:'24.24.0',app:'0.2.2'}`（v0.2.2 实测；v0.2.1 为 0.2.1）；API 33（后端 18 + 原生 15）；`__musicCoverQA` 仅在 QA 模式；preload 阶段 `mc:bootstrap` 实测拿到完整 versions/qa（sender 校验方案有效） |
| RPC 真实后端 | dev + packaged：`ping` → `{ok:true,version:'0.2.1'}`（v0.2.1 实测）；`get_state` 成功（engines uvr/rvc/多人声与项目数据）；`--no-python` 时 reject 干净中文 `Error`；stderr 落 `logs/python.log` |
| `--headless` + `--test-js` | 成功；`capturePage` 输出 1440×920 PNG（约 207KB）；`__musicCoverQA.shot('01-missing-python')` 正常；`--screenshot` 输出 `TEST_SCREENSHOT` |
| `--window-size` / resize | `--window-size 1280x800` → `window/content/inner 均 1280×800`；`resize(1200,760)`、`resize(1440,920)` 生效；`resize(800,500)` 钳制为 `1120×720`；`window_toggle_maximize` 返回 `true→false`，`window_is_maximized` 一致 |
| **缩放锁定 + QA info/triggerZoom** | `info()`：初始 `zoomFactor:1`、`inner 1280×800`、`dpr:1`、`visualScale:1`、`displayScaleFactor:1`；`triggerZoom('in'/'out'/'reset')` → `after.zoomFactor` 均 1、`zoomBlockedCount` 1→2→3、`lastZoomInput`=`=/Equal`、`-/Minus`、`0/Digit0`；`resize(1280,800)/(1440,920)` 后 `zoomFactor` 仍 1；非法 action reject 干净错误；`--screenshot`/`shot()` PNG 为 1440×920（本机 dpr=1） |
| 单实例 | 同 `--user-data-dir` 第一实例运行时：`--print-runtime` 仍可执行（只读绕锁）；第二正常实例静默 exit 0（无输出，聚焦已有窗口）；加 `--allow-multiple-instances` 可并行（独立 data）并正常输出 `TEST_JS_RESULT` |
| `run_setup` / `setup_status` | 真实调用 `scripts/setup_macos.sh --engines-dir <tmp> --yes`（`UV_BIN` 指定本机 uv + `MUSIC_COVER_SETUP_ARGS="--skip-app --skip-engines"`）：`{started:true}` → `state:'done'`，tail 含安装输出，`<userData>/logs/setup.log` 写入，settings 写到 `data_dir`；运行中二次调用返回「已在进行中」；退出时安装进程被终止（日志有「应用退出：终止安装脚本」） |
| `reveal`/`open_workspace`/`pick_files` | `reveal('/etc/hosts')`→false；`reveal(data_dir)`→true（打开 Finder）；`open_workspace` 打开 data_dir；`pick_files` 对话框无法自动化点选，staging 逻辑静态审查+手动验证 |
| 打包 `--dir` | 成功：`release/mac-arm64/MusicCover Studio.app` 265MB；Info.plist appId/name/version/icon 正确；`Resources/app` 内容符合 files 清单；无 engines/workspace/node_modules/tests |
| 打包 app 启动 | 缺 Python 场景（空 engines dir）：窗口打开、`python_found:false`、ping reject 干净错误、API 33、截图正常；带真实 Python + dev 引擎 env：`ping`/`get_state` 成功、`engines.uvr/rvc:true`、deps=2（多人声模型未在临时 workspace）、`reveal` 限制正确、窗口控制正确 |
| `start_macos.command` / `dev_run_macos.sh` | `--app-version`、`--print-runtime`、`--print-runtime --no-python` 均正常；dev_run 后端 Python 为 `../envs/uvr/bin/python`；`unset ELECTRON_RUN_AS_NODE` 生效 |
| `setup_macos.sh` | `--engines-dir`、`--yes`、`--skip-app/--skip-engines` 实测；Electron 健康检查改为 `ncmdump/sherpa_onnx/numpy/soundfile/requests/psutil`（无 pywebview）；`run_setup` 路径验证 |
| `setup_windows.ps1` | 静态：PowerShell 7.7.1 AST 解析 `PARSE_OK`；`-EnginesDir`/`-Yes`/psutil/无 pywebview 变更已审；未实机 |
| CI workflow | YAML 解析通过（2 jobs × 8 steps）；本地未在 GitHub 运行；Windows 构建待 CI 实跑 |
| 打包 zip + hdiutil DMG（v0.2.0 历史） | `node scripts/run_electron_builder.mjs --mac zip --arm64` → app（265MB）+ zip（113MB）；`scripts/make_dmg.sh --arch arm64` → dmg（126MB，10s，`hdiutil verify` 通过）；只读挂载验证含 `MusicCover Studio.app` 与 `/Applications` 软链，挂载卷内 app `--app-version` 正常。electron-builder 原生 dmg 目标在本机卡在 dmgbuild 下载（已弃用为默认，保留 `dist:mac:eb-dmg`） |
| **v0.2.1 历史产物（frontend 冻结 dist `index-C8uay1ls.js` / `style-D20E0S05.css`，22:51；22:52–22:53 重打）** | `release/MusicCover Studio-0.2.1-arm64.dmg`（**131,730,666 B / 126 MiB**；sha256 `5a56708418437125f799680742b0157e071726891f329e76a48d704e2ce1c982`）；`release/MusicCover Studio-0.2.1-arm64.zip`（**117,732,109 B / 112 MiB**；sha256 `999028474855ea5578def77df6c4ee23a37fa29ed0b2c38029e042b8a21a3d51`）；`release/mac-arm64/MusicCover Studio.app`（约 265MB；app dist = `index-C8uay1ls.js` + `style-D20E0S05.css`，与仓库同 hash；`icon.icns`=`build/icon.icns`；Info.plist 0.2.1 + Name/DisplayName/Executable=MusicCover Studio）；旧 0.2.0 包已清。dist hash：index.html `3162512c…`、`index-C8uay1ls.js` `5a4715b5…`、`style-D20E0S05.css` `090df269…` |
| **v0.2.1 历史：应用名/菜单/About（dev vs 打包）** | **dev**：`info()` → `appName='MusicCover Studio'`、`appVersion='0.2.1'`、`packaged=false`、`menuFirstLabel='MusicCover Studio'`（**仅菜单模板值**）、`menuLabels=['MusicCover Studio','编辑','窗口','帮助']`（debug 加 `'视图'`）；**实际 dev 系统菜单栏标题仍为 Electron**（dev 实测；`20-menubar-appname.png` 已由 QA 替换为打包 app 截屏），`lsappinfo` dev 进程=Electron；About 面板应用名/版本/版权为 MusicCover Studio（图标在 dev 受 Electron.app 影响）。**打包 app**（DMG 拷出）：`packaged=true`、appName/menuFirstLabel/appVersion 同上；**系统菜单栏=`MusicCover Studio 编辑 窗口 帮助`**（QA 已更新 `docs/screenshots/20-menubar-appname.png`（22:57，约 175KB）为打包 app 菜单栏截屏；devmgr 独立截屏 `/tmp/mc-v021-pkgmenu/menubar.png`）；`lsappinfo list`=`"MusicCover Studio"`、bundleID `com.naiteiy.musiccover`、in front；Info.plist 0.2.1/Name/DisplayName/Executable 均 MusicCover Studio；`--app-version`=`MusicCover Studio 0.2.1`；`icon.icns`=`build/icon.icns`（`876f3488…`）。**验收以打包 app 为准** |
| **v0.2.1 历史：图标（极简重做）** | `npm run build:icons`：`icon.png` 1024 21KB、`icon.icns` 89KB、`icon.ico` 9.5KB（16–256）；`brand-icon.svg` 616B（仅符号）、`favicon.svg` 1.0KB（squircle+符号）；`web/public` 与 `web/dist` 同 hash（`bd83bbeb…`/`f15c117b…`）；目视 1024/128/96/64/48/32/24/16 + 顶栏 28/24/20px：石墨 squircle + 银白 5 竖条 + 仅中间 Logic 蓝，无圆环/星芒/弧/投影/发光；打包 app/DMG icon 同源 |
| **v0.2.1 历史：DMG/zip/首启/UI/清理实测** | DMG 只读挂载→拷出 app（模拟拖入 Applications）→ `--app-version`=`MusicCover Studio 0.2.1`、`--print-runtime`（空 engines→`python_found:false`、app_dir 在 .app 内）；zip 解压→app `--app-version` 0.2.1；打包无 Python 首启 `tests/electron_firstrun.js` **13/13**、无 JS 错误；打包真实桥接 UI（1280 宽）×800：7 路由全渲染、无 JS 错误、无横向溢出（含 5 轨+Master 的 CSS 修复）、zoomFactor 1、dpr 1、UVR/RVC 就绪；`--debug`（经 npm 映射 `--mc-debug`）与直传 `--mc-debug` 均正常启动、菜单含「视图」、zoom 仍=1；`--debug` 直传 Electron 会 DEP0062（见 §6.1）；DMG 挂载卷内运行 stderr 有 `shared_memory_switch.cc` 噪声（无害，见 §11） |
| Logic 新皮肤 UI 冒烟（Electron 内，v0.2.0 历史） | 21:13 临时 dist（`index-DqFr5D9I.js`/`style-Bw2FAmVa.css`）在 Electron 中 headless 走 7 个路由（首页/项目/分离台/音色转换/人声训练/混音台/设置）：全部正常渲染、**无 JS 错误**、无横向溢出（1440×920）、顶栏 46px + 新 brand icon（`web/dist/brand-icon.svg` 与 `build/brand-icon.svg` 同 hash）+ Logic 蓝；`get_state` 正常（uvr/rvc 就绪、多人声缺 2 项依赖提示）；`__musicCoverQA.shot` 抓 7 张页面截图目视 Logic 风格正确；`zoomFactor:1`、`dpr:1` |
| **v0.2.0 历史最终产物（`index-BiTXgRsq.js` / `style-Bw2FAmVa.css`；已于 v0.2.1 被替换）** | 原记录：`release/MusicCover Studio-0.2.0-arm64.dmg`（132,567,935 B；sha256 `0848c0f2…`）、`...-0.2.0-arm64.zip`（118,524,965 B；sha256 `6829f84d…`）、`index-BiTXgRsq.js`/`style-Bw2FAmVa.css` 已废弃；`release/` 旧 0.2.0 文件已清除。以下为历史记录： |
| **v0.2.0 历史产物（frontend 定稿并冻结 dist `index-BiTXgRsq.js` / `style-Bw2FAmVa.css`；`waitForBridge` 无桥接 2.5s 快速降级；frontend 2026-12-27 21:25 确认冻结、不再 rebuild）** | `release/MusicCover Studio-0.2.0-arm64.dmg`（132,567,935 bytes / 126 MiB；sha256 `0848c0f21241fad6eb899a756326c798fa7597232f580bd0d5ac9d4c434c1102`）；`release/MusicCover Studio-0.2.0-arm64.zip`（118,524,965 bytes / 113 MiB；sha256 `6829f84d005487f0790571b5f3a4d3c35a5b411a9c652beb28f336ce124aad6f`）；`release/mac-arm64/MusicCover Studio.app`（约 265MB；app 内 dist = `index-BiTXgRsq.js` + `style-Bw2FAmVa.css`，与仓库 `web/dist` 同 hash）。`npm run dist:mac` 实跑（21:22–21:23）：build:web 668ms → zip → hdiutil dmg（10s，`hdiutil verify` 通过）。dist hash：index.html `198ec6c1…`、`index-BiTXgRsq.js` `14732c81…`、`style-Bw2FAmVa.css` `9f6c2b05…` |
| DMG / zip 实机验证（v0.2.0 `BiTXgRsq` 历史构建） | **DMG**：只读挂载成功，含 `MusicCover Studio.app` + `/Applications` 软链；把 app 拷出到临时目录（模拟拖入 Applications）后 `--app-version`→`MusicCover Studio 0.2.0`、`--print-runtime`（空 engines → `python_found:false`，`app_dir` 在 .app 内）正常。**zip**：`ditto -x -k` 解压后 app `--app-version` 正常。**打包版首启（无 Python）**：`tests/electron_firstrun.js` 13/13 checks 通过（窗口打开、bridge 存在、get_state/audio_file 可读错误、引导文案、setup_status、1440×920@zoom1、截图 `12-setup-firstrun.png`）、无 JS 错误。**打包版真实桥接 UI**：7 路由全部渲染、无 JS 错误、无横向溢出、topbar 46px、zoomFactor 1、dpr 1；UVR/RVC 就绪（dev 引擎 env）、models=1。**打包版 run_setup**：`UV_BIN` + `MUSIC_COVER_SETUP_ARGS="--skip-app --skip-engines"` → `{started:true}` → `state:'done'`、`setup.log` 写入、`settings.json` 生成。**退出清理**：带真实 Python 运行 6s 后退出，运行中 rpc_server PID 消失且无新增残留 rpc_server/audio-separator/Applio 进程（QA 自身并发任务进程除外） |
| 静态检查（QA） | `python tests/test_packaging.py PackagingStaticTest` → 7/7 OK（配置/安全/无旧依赖残留/图标/生产 dist/CI+脚本/文档） |
