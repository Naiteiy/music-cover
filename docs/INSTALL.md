# MusicCover Studio · 安装指南（v0.2.8 已发布 · 2027-01-02）

> 面向第一次使用的普通用户与想从源码运行/打包的进阶用户。**普通用户只需看「3.1 / 4.1 安装包」+「5. 首次启动」**；开发/打包/自动化/排错见后续章节。
> **版本状态（重要）**：**已发布版本 = v0.2.8（2027-01-02）**（GitHub Release v0.2.8 → https://github.com/Naiteiy/music-cover/releases/tag/v0.2.8；v0.2.8 新增**应用内更新/一键升级/强制升级提示/更新日志**，并合并 reveal/复制路径修复；v0.2.7 为上一版本，tag `v0.2.7`→`1bfbe2f`）——**下载/校验以 Release 附件为准**（SHA-256/大小见 `docs/RELEASE_NOTES_v0.2.8.md`）。ease v0.2.7 为准**；**v0.2.6 为上一版本**（tag `v0.2.6`→`e72fb89`/CI run 52712337146/6 附件保留为历史）；v0.2.4 本地候选未单独发布/作废/历史。**关联 issue #1**：v0.2.3 修复随 v0.2.5/v0.2.6/v0.2.7 保留（`Refs #1`，**不自动关闭**）；issue 保持 **open**（comments 2）待反馈者验证后由维护者关闭。v0.2.7 修复「已损坏，无法移到废纸篓」：macOS ad-hoc 深度签名 + DMG 内 `Open MusicCover Studio.command`/`FIRST LAUNCH.txt` + 系统设置「仍要打开」+ `xattr` 备选 + 运行时不写 `__pycache__` 保持签名有效；保留 v0.2.6 全部功能（i18n 英文选项等）。
> **v0.2.7 首次打开（三选一）**：A. 双击应用 → **系统设置 → 隐私与安全性 → 「仍要打开」**（管理员认证）；B. 双击 DMG 内 `Open MusicCover Studio.command`；C. 终端 `xattr -dr com.apple.quarantine "/Applications/MusicCover Studio.app"` 后 `open -a`。详见 §7.9、FAQ Q31 与 DMG 内 `FIRST LAUNCH.txt`。**用户侧已确认收到「仍要打开」请求并手动允许成功**。
> 版本：**v0.2.8 已发布（2027-01-02）**（Electron 桌面外壳 + Python stdio JSON-RPC 后端；上一版本 v0.2.7 为历史）。v0.1 的安装方式已不适用。
> **v0.2.2 增量**：① 所有预览波形支持鼠标拖动进度指针（含混音通道/transport）；② 混音台改为**横向轨道行**（左控制列约 232–243px（1280=232/1440=243）：响度 -60…+6 dB 步 0.5 + 「特效」按钮默认折叠，内含 声像/透亮度（-12..+12 dB，3200 Hz high-shelf）/干湿度（0–100%，确定性卷积混响）；右侧横向波形约 746px（1280 宽） / 895px（1440 宽）；Master 横向行；同一时刻仅展开一轨；行高约 88px），**预览与导出同配方/同律**（声像/电平亦对齐后端；混响尾部按总时长截断）；③ 卡片布局重做（子页签 + 底部固定操作栏 68px 单行 + 等高卡片）。详见 [RELEASE_NOTES_v0.2.2.md](RELEASE_NOTES_v0.2.2.md)。
> 配套：`README.md`（总览）、`docs/QUICKSTART.md`（新手教程）、`docs/ELECTRON.md`（架构/RPC/CLI 自动化/打包/安全基线，技术细节以它为准）、`docs/PRODUCT.md`、`docs/ACCEPTANCE.md`。
> 本文档与 `scripts/`、`package.json`、`electron/main.js` 对齐；如文档与脚本行为不一致，以脚本/代码为准并欢迎反馈。

---

## 1. 概览与阅读指引

MusicCover Studio v0.2 由三部分组成：

| 部分 | 说明 | 谁需要关心 |
|---|---|---|
| **Electron 桌面应用** | 原生窗口 + 自绘顶栏 + 内嵌 H5 界面；负责窗口、文件选择、运行环境安装、Python 子进程管理 | 所有用户 |
| **Python 后端（RPC 子进程）** | `backend/rpc_server.py`；UVR 分离、RVC 转换/训练、多人声、混音导出等；由 Electron 自动启动，**不需要你手动运行，也不监听 HTTP 端口** | 普通用户无需操作；排错时看 `python.log` |
| **运行环境 + 模型** | Python 依赖 / UVR（audio-separator）/ Applio（RVC）/ 多人声（sherpa-onnx）/ FFmpeg + 模型文件；安装到用户目录（安装包版）或仓库 `engines/`（源码版） | 首次启动时按引导安装/下载 |

**两种使用方式**：

- **A. 安装包（推荐普通用户）**：从 GitHub Release **v0.2.8**（https://github.com/Naiteiy/music-cover/releases/tag/v0.2.8）下载：macOS `MusicCover.Studio-0.2.8-arm64.dmg`（GitHub 显示为点；本地构建命名为 `MusicCover Studio-0.2.7-arm64.dmg`）/ Windows `MusicCover.Studio-0.2.7-x64-setup.exe`（Windows 为 CI 构建、未实机验证）→ 安装 → 首次打开按 §7.9/FAQ Q31 允许一次（系统设置「仍要打开」或 DMG 内 helper）→ 按引导安装运行环境 + 下载模型（**v0.2.3 起「安装/修复运行环境」会同时自动下载缺失模型，约 1.5 GB；失败不中止安装、可稍后一键重试**；见 §5.2/§8 Q25）。**不需要 Node/Python/命令行**。**6 附件 bytes/SHA-256 见 [RELEASE_NOTES_v0.2.7.md](RELEASE_NOTES_v0.2.7.md)「下载与校验」**；x64 macOS 与 Windows 产物由 CI 构建、未实机运行（v0.2.6 历史产物见 Release v0.2.6）。**默认简体中文；如需英文：设置 → 界面语言 → English（见 §7.8 / Q30）**。
- **B. 源码运行/自行打包（进阶）**：需要 **Node.js ≥ 22.12**（Electron 45 要求）、**bun 1.4.2**（仅 web 安装/构建）、git；`npm install` → `npm run install:web` → `npm run build:web` → `npm run electron:dev`；打包 `npm run dist:mac` / `dist:win`。

> 安装包**不包含**运行环境与模型（不打包 `engines/`、`workspace/`、`models/`）。首次使用需联网安装运行环境（约 10–40 分钟）并下载模型（约 1.5 GB）；之后可离线使用。**v0.2.3 起（Issue #1 修复）**：点「安装/修复运行环境」会**同时自动下载缺失模型**（约 1.5 GB；RVC 预训练约 780 MB；首次总体视网络 5–20 分钟或更久）；**模型下载失败不中止安装**（运行环境仍成功、退出码 0），可在应用「设置 → 缺失依赖」一键重试。
> 当前构建**未签名/未公证**：macOS 首次需右键「打开」或 `xattr` 放行；Windows 可能触发 SmartScreen。正式对外分发建议配置签名（见 §8.4）。

---

## 2. 前置条件

### 2.1 安装包用户

| 项目 | 要求 |
|---|---|
| 系统 | **macOS 12+**（Apple Silicon 实机验证；Intel 未验证）；**Windows 10/11 x64**（安装包/脚本/CI 已提供，**未实机验证**）；Linux 无安装包、未验证 |
| 内存 | 建议 16 GB（8 GB 可分离/转换；训练易内存不足；一次只跑一个重任务） |
| 磁盘 | 建议 ≥ 10 GB：应用约 265 MB（解包后；dmg 约 126MB、zip 约 112MB）+ 运行环境/模型数 GB + 每首歌数百 MB + 模型/训练集/工具输出 |
| 网络 | 首次安装运行环境（约 10–40 分钟）与下载模型（约 1.5 GB）需联网；之后可离线。**v0.2.3 起**安装运行环境会同时自动下载模型（失败不中止安装、可重试；RVC 预训练走 `hf-mirror → ModelScope → HuggingFace` 回退） |
| 其他 | 无需 Node/Python/git；**FFmpeg 不在自动安装范围**（可选：MP3 导出/部分音频处理需要；没有 FFmpeg 时可先导出 WAV，或按 §9/§12 安装） |

### 2.2 源码运行 / 自行打包用户

| 依赖 | 版本/说明 |
|---|---|
| Node.js | **≥ 22.12**（Electron 45 要求；CI 用 22；本机验证 22/24）；npm |
| bun | **1.4.2**（仅 `web/` 安装与构建；`npm run install:web` = `cd web && bun install --frozen-lockfile`，`npm run build:web` = `cd web && bun run build`；无 bun 无法构建前端） |
| git | 安装脚本克隆 Applio 需要；源码拉取需要 |
| FFmpeg | 建议 `brew install ffmpeg`（mac）或 `winget install Gyan.FFmpeg`（Win）；或让设置页指向已有 ffmpeg |
| 运行环境脚本依赖 | `scripts/setup_macos.sh` / `setup_windows.ps1` 会准备 Python 3.12（通过 `uv`；缺 uv 时自动安装）、venv、UVR、Applio；Linux 未提供安装脚本（未验证） |
| 系统 | 与 §2.1 相同；Windows 源码运行未实机验证 |

> 仅在**源码运行/打包**时需要 Node/bun；安装包用户不需要。CI（`.github/workflows/build.yml`）使用 Node 22 + bun 1.4.2。

---

## 3. macOS 安装

### 3.1 安装包（推荐普通用户）

1. 获取构建产物（**推荐从 GitHub Release v0.2.8 下载 6 个 CI 附件**；也可本地 `npm run dist:mac` 产出，`release/` 不随仓库提交）：
   - Release v0.2.8 附件（https://github.com/Naiteiy/music-cover/releases/tag/v0.2.8；GitHub 文件名以点代空格）：`MusicCover.Studio-0.2.8-arm64.dmg`、`MusicCover.Studio-0.2.7-arm64.zip`、`MusicCover.Studio-0.2.7-x64.dmg`、`MusicCover.Studio-0.2.7-x64.zip`、`MusicCover.Studio-0.2.7-x64-setup.exe`、`MusicCover.Studio-0.2.7-x64-win.zip`（**精确 bytes/SHA-256 见 [RELEASE_NOTES_v0.2.7.md](RELEASE_NOTES_v0.2.7.md)「下载与校验」**）。
   - **CI 产物与本地验证包 app 内容一致**（dist 资源以 v0.2.8 构建为准、Info.plist 0.2.8），容器哈希因打包时间戳不同；**下载/校验以 Release 附件为准**。发布前本地验证包（dmg 130,797,754 B/`ad4562f0…` 等）已移出 `release/`（`/tmp/mc-obsolete-release-v027/`）仅历史。
   - 历史：v0.2.6 Release（6 附件、CI run 52712337146）、v0.2.5 Release（6 附件、CI run 52660737328）、v0.2.3 Release（6 附件、CI run 52429843988）与 v0.2.2 Release（6 附件、CI run 52319847533）仍保留在 Releases；旧本地包仅历史记录。
2. 双击 dmg → 把 **MusicCover Studio** 拖到「应用程序」→ 推出 dmg。
3. **首次打开（未签名构建）**：系统可能提示「无法验证开发者」或直接拦截：
   - 方法 A：在「应用程序」里**右键（Control-点击）MusicCover Studio → 打开 → 再点「打开」**；
   - 方法 B：「系统设置 → 隐私与安全性」→ 底部点「仍要打开」；
   - 方法 C（进阶）：`xattr -dr com.apple.quarantine "/Applications/MusicCover Studio.app"`（先确认文件来源可信）。
4. 若提示「已损坏/无法打开」：多为下载/解压不完整，重新下载；仍不行请核对来源。
5. 打开后进入「5. 首次启动与运行环境安装」。

> 应用名/进程名：`MusicCover Studio`（打包 app 的 `.app` 名、可执行名、Info.plist `CFBundleName/CFBundleDisplayName/CFBundleExecutable`、Dock/任务栏/菜单栏/关于面板均为 MusicCover Studio）；appId：`com.naiteiy.musiccover`；图标为极简深石墨 squircle + 5 根等宽圆角银白竖条（中间最高、左右对称递减，**仅中间一根 Logic 蓝 `#4DA3FF`**；无圆环/星芒/蓝弧/投影/发光）。**源码 dev 模式**：自定义菜单子项（`关于 MusicCover Studio…`）与 About 面板应用名为 MusicCover Studio，但**系统菜单栏最左侧应用菜单标题仍显示 Electron**（dev 实测为 `Electron 编辑 窗口 帮助`；`docs/screenshots/20-menubar-appname.png` 为打包 app 截屏 `MusicCover Studio 编辑 窗口 帮助`，QA 22:57 更新），Dock/应用切换器/进程名也仍为 Electron——均由 `node_modules/electron` 的 Electron.app bundle 名决定，无法在源码运行改；**打包 app** 的系统菜单栏为 `MusicCover Studio 编辑 窗口 帮助`，Dock/切换器/关于/进程名均为 MusicCover Studio。正式使用与验收请用打包 `.app`/dmg（详见 `docs/ELECTRON.md` §8.1）。

### 3.2 源码运行（开发/进阶）

```bash
cd /path/to/music-cover
npm install                 # 根依赖（Electron 45.8.2、electron-builder、sharp 等；postinstall 会下载 Electron）
npm run install:web         # web 依赖（bun install --frozen-lockfile）
npm run build:web           # 构建前端 → web/dist
npm run electron:dev        # 启动 Electron（实际入口 scripts/launch_electron.mjs）
```

- 也可 `npm run electron:dev -- --debug`（打开 DevTools/调试菜单；启动器会把 `--debug` 自动映射为 `--mc-debug`——Electron 自身会拒绝 `--debug`（DEP0062）；直接执行 Electron 二进制时请用 `--mc-debug` 或设 `MUSIC_COVER_DEBUG=1`）；`npm run electron:dev -- --print-runtime` 查看运行环境探测。
- 也可双击/运行 `bash scripts/start_macos.command`：优先仓库内 Electron，其次 `release/` 下已打包 `.app`，都没有则打印构建指引；缺 `web/dist` 时若已装 web 依赖且有 bun 会尝试自动构建。`scripts/start_macos.command` 支持把 `--debug/--test-js/--headless/--print-runtime/--app-version` 等参数透传给 Electron。
- 开发机已有本机引擎（如 `/Users/music/tool/envs/uvr`、`/Users/music/tool/rvc/Applio`、`/Users/music/tool/models/*`）时，可运行 `bash scripts/dev_run_macos.sh`（自动以 `../envs/uvr/bin/python` 作后端并复用本机引擎/模型），或把路径写进 `workspace/settings.json`（见 §6.3）；也可用环境变量 `MUSIC_COVER_DATA`、`MUSIC_COVER_ENGINES_DIR`、`MUSIC_COVER_PYTHON` 覆盖（见 §6.2）。
- **首次运行仍可能需要安装运行环境/模型**：若未复用本机引擎，请按「5. 首次启动」在设置页安装/下载；开发机未复用时源码模式默认使用仓库 `workspace/` 与 `engines/`。
- `ELECTRON_RUN_AS_NODE=1` 的终端/IDE 环境：请用 `npm run electron:dev`/`scripts/start_macos.command`（会自动清除该变量）；详见 `docs/ELECTRON.md` §6.1。

### 3.3 手动安装运行环境（可选，等价于应用内「安装运行环境」）

```bash
cd /path/to/music-cover
bash scripts/setup_macos.sh                 # 完整安装（幂等；装到 ./engines；可加 --engines-dir <dir>）
bash scripts/setup_macos.sh --with-models   # 装依赖后顺带下载缺失模型（单独命令行默认不下载；应用内「安装/修复运行环境」自 v0.2.3 起默认带 --with-models）
bash scripts/setup_macos.sh --help          # 全部选项
```

- 安装内容（默认 `./engines`）：`app-venv`（后端依赖：ncmdump/sherpa-onnx/numpy/soundfile/requests/psutil）、`uvr-venv`（audio-separator + torch）、`Applio` + `.venv`（RVC 引擎）；不污染系统 Python；写 `workspace/settings.json`（保留有效旧值）。
- 常用选项：`--engines-dir <dir>`、`--yes/-y`（非交互；Electron 调用）、`--with-models`、`--update-applio`、`--skip-uvr`、`--skip-applio`、`--no-uv-install`；环境变量：`MUSIC_COVER_PYTHON_VERSION`（默认 3.12，或填已有 3.12 解释器）、`HTTPS_PROXY/https_proxy`、`PIP_INDEX_URL`/`UV_DEFAULT_INDEX`、`UV_OFFLINE=1`、`UV_BIN`、`APPLIO_REPO`。
- 若只缺某项：`run_setup`/本脚本为幂等，可重复运行；失败后看输出/日志重试。**v0.2.3 起** Electron 应用内「安装/修复运行环境」默认带 `--with-models`（Windows `-WithModels`），模型下载失败不中止安装（退出码 0；`MODELS_STATE="未全部完成（可在应用「设置 → 缺失依赖」一键重试）"`），可稍后一键重试；单独命令行不加参数时默认不下载。

### 3.4 自行打包（macOS）

```bash
npm run dist:mac        # arm64：build:web → electron-builder zip → make_dmg.sh(hdiutil) → dmg + zip
npm run dist:mac:zip    # 只出 app + zip（不产 dmg）
npm run dist:mac:all    # arm64 + x64（x64 未验证）
npm run dist:mac:dir    # 只出未打包 .app（release/mac-arm64/；快速验证）
npm run make:dmg        # 仅把已有 release/mac-arm64/*.app 打成 dmg（hdiutil）
```

> DMG 由 `scripts/make_dmg.sh`（macOS 自带 `hdiutil`）生成：electron-builder 的原生 dmg 目标会从 GitHub 下载 `dmgbuild` bundle，受限网络下可能长时间卡住（本机实测）；`electron-builder` 配置中的 `dmg` 目标仍保留（`npm run dist:mac:eb-dmg` 可走原生路径；CI 与默认 `dist:mac` 走 hdiutil）。
>
> 详见 §7 与 `docs/ELECTRON.md` §10。

---

## 4. Windows 安装（**未实机验证**）

> Windows 外壳（`frame:false` + 自绘最小化/最大化/关闭）、NSIS/zip 打包配置、`setup_windows.ps1`、`start_windows.bat`、CI（windows-latest）均已提供并静态审查；**本轮未在 Windows 实机运行**。首次在 Windows 使用可能遇到 PowerShell 策略、路径/编码、Python 探测、CUDA/CPU 依赖、`taskkill` 时机、杀软拦截等问题；如遇问题请保留日志（`%APPDATA%\MusicCover Studio\logs\`）反馈。

### 4.1 安装包（普通用户）

1. 获取构建产物（Windows 或 CI 构建；**本机 mac 不产 Windows 包**）：
   - `release/MusicCover Studio-0.2.1-x64-setup.exe`（NSIS 安装器）或 `MusicCover Studio-0.2.1-x64-win.zip`（免安装解压版）。
2. 运行 `setup.exe`：可选安装目录；创建桌面/开始菜单快捷方式；可勾选安装后立即运行；若 SmartScreen 提示未知发布者 →「更多信息 → 仍要运行」。
3. 安装器配置：`oneClick:false`、`allowToChangeInstallationDirectory:true`、`perMachine:false`、`deleteAppDataOnUninstall:false`（**卸载不删用户数据**，见 §11.3）。
4. 打开后进入「5. 首次启动与运行环境安装」。

### 4.2 源码运行（进阶；未实机验证）

需要 Node.js ≥ 22.12、bun 1.4.2、git、PowerShell；在仓库根：

```powershell
npm install
npm run install:web
npm run build:web
npm run electron:dev
# 或：scripts\start_windows.bat（缺 web/dist 时尝试 bun 构建，否则给指引）
```

- 首次运行环境可用应用内「安装运行环境」（会调用 `scripts/setup_windows.ps1 -EnginesDir <engines> -Yes`）；也可手动：

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1            # 完整安装（默认 .\engines）
powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1 -WithModels
powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1 -ApplioBackend CPU   # 或 Auto / CUDA（按机器）
```

- 选项：`-EnginesDir <dir>`、`-WithModels`、`-UpdateApplio`、`-SkipUvr`、`-SkipApplio`、`-ApplioBackend Auto|CPU|CUDA`、`-Yes`、`-Help`；环境变量：`HTTPS_PROXY`、`UV_OFFLINE`、`UV_BIN`、`MUSIC_COVER_PYTHON_VERSION`、`MUSIC_COVER_DATA`、`APPLIO_REPO`。
- 若 PowerShell 执行策略拦截：用 `-ExecutionPolicy Bypass`（如上）或按组织策略放行。
- 无 NVIDIA GPU 时 Applio 用 CPU（训练慢）；有 CUDA 可在安装时选 CUDA 版（未实机验证）。

### 4.3 自行打包（Windows）

```powershell
npm run dist:win       # → release/MusicCover Studio-0.2.1-x64-setup.exe + MusicCover Studio-0.2.1-x64-win.zip
npm run dist:win:dir   # 未打包目录 release/win-unpacked/
```

- 需在 Windows（或 CI windows-latest）运行；在 macOS 上构建 NSIS 需 wine，本机未验证。

---

## 5. 首次启动与运行环境安装

首次启动（尤其安装包/新电脑）需要**两步**：① 安装运行环境（Python/UVR/Applio）；② 下载模型。两步都完成，顶栏引擎状态才显示「全部就绪」。
> **v0.2.3 起（Issue #1 修复）**：点「安装 / 修复运行环境」会**同时完成两步**——自动安装 Python/UVR/Applio/FFmpeg **并下载缺失模型（约 1.5 GB；RVC 预训练约 780 MB；首次视网络 5–20 分钟或更久）**；**模型下载失败不中止安装**（运行环境仍成功、退出码 0，`MODELS_STATE="未全部完成（可在应用「设置 → 缺失依赖」一键重试）"`），可在设置页一键重试；旧版/手动命令行场景仍可分步（见 §5.3）。

### 5.1 没有运行环境时会发生什么

- 即使电脑没有 Python/引擎，应用也能正常打开（不会白屏/闪退）；顶栏引擎状态显示「环境未就绪/缺依赖」，相关功能（新建项目、分离、转换、训练）会禁用或提交前提示。
- 首页/设置页显示引导：「运行环境尚未安装」+ 说明 + **「安装运行环境/修复运行环境」**按钮；也可按 §3.3/§4.2 手动执行安装脚本。

### 5.2 应用内安装运行环境（`run_setup`）

1. 打开「设置 → 运行环境」→ 点「安装/修复运行环境」。
2. 后台执行：`scripts/setup_macos.sh --engines-dir <engines_dir> --yes --with-models`（Windows 为 `setup_windows.ps1 -EnginesDir <dir> -Yes -WithModels`），非交互、无 TTY 挂起。
3. 界面显示状态（`idle → running → done|error`）与日志尾部；**首次约 10–40 分钟**（看网络；下载 Python/依赖/Applio；**v0.2.3 起含模型约 1.5 GB，首次总体视网络 5–20 分钟或更久**）。日志文件：`<userData>/logs/setup.log`（每次安装截断重写；去 ANSI）。
4. 安装内容（到 `<engines_dir>`）：`app-venv`（后端依赖，**不再包含旧版 Python 窗口依赖**）、`uvr-venv`（audio-separator+torch）、`Applio`+`.venv`；写 `<data_dir>/settings.json`；**并自动下载缺失模型（约 1.5 GB；RVC 预训练约 780 MB）**。
5. 完成后：主进程自动重新探测 Python，下一次请求惰性拉起新后端（**无需手动重启**；若界面未刷新，点刷新/重检或重启应用）。
6. **不要关闭应用/关窗**：关闭窗口会终止安装子进程（宽限 2s 后强制结束），安装需重来；可切页浏览，任务继续。
7. 失败：看设置页状态/日志尾部（`setup.log`）与原因（网络/代理/磁盘/权限/克隆失败），可重试或按 §3.3/§4.2 手动；常见问题见 §12。

> 说明（v0.2.3 / Issue #1）：**模型随 `run_setup` 默认下载**（Electron 自动传 `--with-models` / `-WithModels`）；**下载失败不中止安装**（`warn`/`Warning` 后继续，退出码 0；`MODELS_STATE`/`$ModelsState` = `未全部完成（可在应用「设置 → 缺失依赖」一键重试）`；成功 `下载完成（缺失项已安装）`）；仍缺的模型可在「设置 → 缺失依赖」或提示框「一键下载缺失依赖（约 X MB）」重试（支持重试/断点续传/国内镜像回退）。未带 `--with-models` 的旧手动命令行为不变（提示待下载）。
> 重入保护：运行中再次调用返回「运行环境安装已在进行中，请稍候」。

### 5.3 下载模型（设置页一键下载）

1. 运行环境就绪后，打开「设置 → 缺失依赖（N 项）」：列出缺失项/大小/总大小（缺失什么模块的模型、影响哪些功能）。
2. 点「一键下载全部（N 项）」（`download_deps` 任务）：逐个下载/解压/校验；进度/日志可见；完成后自动重检，顶栏状态变绿、缺失列表清空。
3. 完整约 **1.5 GB**（UVR 模型 ≈580MB + RVC 预训练 ≈780MB + 多人声离线模型 ≈35MB；以页面显示/实际为准）；可只下载所需项（如只分离：UVR；只换声：RVC 预训练）。
4. 下载失败：看失败项/原因（网络/镜像/磁盘/解压），重试；也可按 §6.4 手动放置/命令行下载。
5. 下载完成后可离线使用。
6. **Issue #1 修复（v0.2.3）**：① 安装/修复运行环境默认含模型（`run_setup` 自动带 `--with-models`/`-WithModels`；见 §5.2）；② 设置页「检测到 N 项需要处理」提示框内新增主按钮「**一键下载缺失依赖（约 X MB）**」（与下方「缺失依赖」同源、下载中禁用、完成后刷新）；③ 下载器 `_download_to` 重试（首试 + 3 次重试，退避 0.5/1/2 s，60 s 超时）+ `.part`/Range 断点续传 + Content-Length/最终大小校验 + 失败保留 `.part`；`download_missing` 按 `urls` 顺序尝试全部来源（`hf-mirror` 1 次、ModelScope/HuggingFace 各最多 2 次），失败继续其余项并汇总；**可选 `rvc.swift` 不参与必需下载**；④ RVC 预训练国内镜像回退：URL 顺序 **`hf-mirror` → ModelScope → HuggingFace**，日志注明来源；`docs/RELEASE_NOTES_v0.2.3.md` §6 有完整说明。
7. **RVC 预训练镜像/哈希（v0.2.3，供校验/排错）**：

| 资源（目标 `<engines>/Applio/rvc/models/...`） | ModelScope 回退来源 | 大小/哈希说明 |
|---|---|---|
| contentvec `pytorch_model.bin` | `baicai1145/usvc-pretrained` `contentvec/pytorch_model.bin` | **189 MB**（官方 378 MB；在 `HubertModel` 上输出逐值一致） |
| contentvec `config.json` | 同仓库 `contentvec/config.json` | 与官方同 SHA `2ddde063…` |
| `rmvpe.pt` | `rookie6667/RVC-BaseModels` `rmvpe/rmvpe.pt` | SHA `6d62215f…` 与官方逐位一致 |
| `f0G40k.pth` | `rookie6667/RVC-BaseModels` `pretrained_v2/f0G40k.pth` | SHA `3b2c4403…` 与官方逐位一致 |
| `f0D40k.pth` | `rookie6667/RVC-BaseModels` `pretrained_v2/f0D40k.pth` | SHA `6b6ab091…` 与官方逐位一致 |
| `fcpe_c_v001.pt` | `licyks/rvc-model` `fcpe/fcpe_c_v001.pt` | torchfcpe 兼容模型、仅最后回退（非 Applio 同名逐位一致，日志注明） |
| `swift.onnx` | 无（optional） | **不参与必需下载/失败清单**，不影响 RVC 就绪；应用未使用 |

> 镜像可用性/速度随地区/时间变化；**不承诺所有网络环境一次成功**；失败不致命，可重试（重试/续传/回退）。v0.2.3 截图 **32 张（01–32）**：新增 `31-settings-warning-download.png`（设置页提示框「一键下载缺失依赖」）、`32-home-banner-rvc-missing.png`（首页 RVC 预训练缺失 Banner）；旧 30 张中多张重拍、15/18/19/20/29 沿用；详见 QA §0.3c.4。

**命令行查看/下载（可选）**：

```bash
# 查看缺失（--list）；下载缺失模型。用后端 Python 运行（安装包版在 <userData>/engines/app-venv）
<engines>/app-venv/bin/python scripts/download_models.py --list
<engines>/app-venv/bin/python scripts/download_models.py
# Windows：<engines>\app-venv\Scripts\python.exe scripts\download_models.py --list
# 或：bash scripts/setup_macos.sh --with-models（安装时顺带下载；Electron 安装/修复已在 v0.2.3 起默认启用）
# 失败不致命：退出码 0；汇总「模型」状态 = 未全部完成（可在应用「设置 → 缺失依赖」一键重试）
```

### 5.4 就绪检查

- 顶栏引擎状态：「全部就绪」；设置页：Python/UVR/RVC/多人声/FFmpeg 状态正常、缺失依赖为空。
- 可选：`npm run electron:dev -- --print-runtime`（或 `--app-version`）核对探测/版本；`--no-python` 可模拟无 Python 首启引导（见 §10.2）；`--window-size 1280x800` 可验证窄窗布局。
- **缩放锁定（V2-24）**：Electron 侧 `zoomFactor:1`；加载/导航/`zoom-changed` 时复位 `setZoomFactor(1)`；`setVisualZoomLevelLimits(1,1)` + `disable-pinch`；拦截 Cmd/Ctrl + `+`/`=`/`-`/`_`/`0`（含小键盘）；`--debug` 下同样锁定；不设 device-scale-factor。QA 可用 `__musicCoverQA.info()`/`triggerZoom("in"|"out"|"reset")` 验证缩放不变。
- 之后：打开首页 →「新建项目」开始（见 QUICKSTART）。

---

### 5.5 应用内更新（v0.2.8 起）

v0.2.8 起，应用内可直接检测并一键升级到新的 GitHub Release，无需重新下载安装包：

- **启动自动检测**：应用启动并就绪后（约 1–2 秒）静默请求 GitHub `releases/latest`；已是最新或网络不可用时**不打扰**。
- **强制升级弹窗**：只要检测到新版本（启动或设置页手动检查），会弹出**不可关闭**的升级提示（只能「立即升级」或「退出应用」；`Esc`/点击遮罩无效），并展示 **更新日志**（Markdown：新增/修复/校验表等）。
- **一键升级**：点「立即升级」→ 下载对应平台更新包（macOS arm64：`-arm64.zip`；macOS x64：`-x64.zip`；Windows x64：`-x64-win.zip`；`setup.exe` 不用于自动替换）→ 校验 SHA-256 → 解压并校验版本/签名 → 自动退出、替换应用并重启。进度与阶段（下载/校验/解压/安装）在弹窗内显示；失败可「重试」「重新检查」或「退出应用」；若当前平台无可用更新包，可「打开发布页」手动下载。
- **设置页手动检查**：设置 → 「软件更新」卡片显示当前版本与状态，提供「检查更新」与「更新日志」；已是最新时提示「已是最新版本 vX」；检查失败会显示错误与重试（不弹窗、不阻塞）。
- **日志与回滚**：升级 helper 日志写入 `<userData>/logs/update.log`（如 `~/Library/Application Support/MusicCover Studio/logs/update.log`）；macOS 替换失败会自动恢复旧应用；替换保留 `userData`（项目/模型/设置/运行环境）。
- **权限与网络**：macOS 自动替换要求当前用户对 `/Applications` 下应用所在目录有写权限（标准安装位置通常满足）；若不可写会提示手动下载安装。更新检测/下载需访问 `api.github.com` 与 GitHub 资产域名（`github.com`/`objects.githubusercontent.com`）；受限网络下可手动从 Release 页下载安装包覆盖安装。
- **已知限制**：应用内自动替换在 macOS 上已实机验证；**Windows 自动替换仅 CI 构建/静态测试层验证（未实机）**；Linux 不支持应用内更新；无 Developer ID/公证，首次打开仍需按 §7.9 允许一次；安装包不带运行环境/模型（首次使用仍需按 §5 安装）。

## 6. 数据、引擎与模型目录

### 6.1 dev vs 安装包

| | 源码/dev | 安装包（packaged） |
|---|---|---|
| `userData` | 默认 `~/Library/Application Support/MusicCover Studio`（可由 `--user-data-dir`/`MUSIC_COVER_USER_DATA` 改；Windows 为 `%APPDATA%\MusicCover Studio`） | 同左 |
| `data_dir`（workspace） | `<repo>/workspace` | `<userData>/workspace` |
| `engines_dir` | `<repo>/engines` | `<userData>/engines` |
| 日志 | `<userData>/logs/{electron,setup,python}.log` + `<workspace>/logs/`（训练/任务） | 同左 |

- 可用 CLI `--data-dir`、`--engines-dir`、`--user-data-dir`、`--python`、`--rpc-script` 覆盖；环境变量：`MUSIC_COVER_DATA`、`MUSIC_COVER_ENGINES_DIR`、`MUSIC_COVER_USER_DATA`、`MUSIC_COVER_PYTHON`、`MUSIC_COVER_SETUP_ARGS`（仅 QA 模式生效）等；详见 `docs/ELECTRON.md` §3.3/§6.2。

### 6.2 目录结构（安装包版示例；dev 同理）

```
~/Library/Application Support/MusicCover Studio/        # userData（Win: %APPDATA%\MusicCover Studio）
├── workspace/                                          # 用户数据（MUSIC_COVER_DATA）
│   ├── projects/<项目>/                                # 原曲 original/、stems/、转换轨、exports/、project.json
│   │   └── （临时项目 ephemeral 也在此，但不进项目列表）
│   ├── tools/convert/                                  # 工具·音色转换输出（convert_<ts>_<模型>.wav）
│   ├── exports/                                        # 工具·混音台导出（mix_<ts>.wav/.mp3）
│   ├── models/{uvr,rvc,diarization}/                   # 模型统一在 workspace/models（UVR / 用户 RVC / 多人声）
│   ├── datasets/<模型名>/                              # 训练集（保留，可手动清理）
│   ├── cache/audio/                                    # 预览缓存（可清理）
│   ├── uploads/                                        # 拖拽/选择文件暂存（picked_<id>/ 等）
│   ├── logs/                                           # 训练/任务日志
│   └── settings.json                                   # 路径与设置
├── engines/                                            # 运行环境（run_setup 安装）
│   ├── app-venv/  uvr-venv/  Applio/                   # Applio/rvc/models 含 RVC 预训练资源
│   └── ...
└── logs/                                               # electron.log、setup.log、python.log
```

- **RVC 预训练**（ContentVec/RMVPE/FCPE/f0G40k/f0D40k）在 `<engines>/Applio/rvc/models`；**UVR 模型、多人声离线模型、用户 RVC 模型**在 `<workspace>/models`（或 `settings.json` 指定路径）。
- 临时项目、工具输出、转换为临时会话服务，可按 §11.3 清理；**删除项目/模型不会自动删训练集/工具输出**（见 §11.3）。
- 备份/迁移：备份 `<workspace>`（项目/模型/训练集/settings）即可；跨平台不要拷 `engines/`（venv 与平台绑定）；换机后路径变化可在设置页「高级路径」调整或靠自动探测。

### 6.3 `settings.json`（高级路径；一般无需手改）

```json
{
  "uvr_python": "/path/to/envs/uvr/bin/python",
  "rvc_dir": "/path/to/Applio",
  "rvc_python": "/path/to/Applio/.venv/bin/python",
  "uvr_models_dir": "/path/to/models/uvr",
  "rvc_models_dir": "/path/to/models/rvc",
  "ffmpeg": "/opt/homebrew/bin/ffmpeg"
}
```

- 开发机可用 `scripts/configure_settings.py --uvr-python ... --rvc-dir ... --rvc-python ... --uvr-models-dir ... --rvc-models-dir ... --ffmpeg ...` 合并写入（`--overwrite` 覆盖有效旧值；`--print-only` 只打印）；也可在应用「设置 → 高级路径」修改并保存（保存后重检）。
- 默认自动探测（`MUSIC_COVER_PYTHON` → `<engines>/app-venv` → `uvr-venv` → `<app_dir>/engines` → dev `../envs/uvr` 等）；无效路径会被清空/忽略并提示。

### 6.4 模型清单与手动放置

| 模块 | 资源（约） | 默认位置 |
|---|---|---|
| UVR 分离 | `UVR-MDX-NET-Inst_HQ_3`/`Kim`/`Karaoke` 模型 + 索引 json（≈580MB） | `<workspace>/models/uvr/` |
| RVC 预训练 | ContentVec / RMVPE / FCPE / f0G40k / f0D40k（≈780MB；Swift 预留不阻塞） | `<engines>/Applio/rvc/models/` |
| 多人声 | 离线 diarization 模型（segmentation + embedding；≈35MB） | `<workspace>/models/diarization/` |
| 用户 RVC 模型 | 训练/导入的模型（每个保存点约 55MB + index 等） | `<workspace>/models/rvc/<模型名>/` |

- 模型下载镜像优先（hf-mirror → HuggingFace / GitHub）；失败可在设置页重试或手动按 §9 放置；放好后刷新/重开应用/重检。
- 手动下载 UVR 模型：把对应 `.onnx`/`.json` 放到 `uvr_models_dir`；RVC 预训练放 `<rvc_dir>/rvc/models`（`pretrained_v2/` 等）；多人声按 `diarization` 期望文件名放 `models/diarization/`。具体文件名/URL 以设置页缺失项与后端 deps 为准。

### 6.5 导入自己的 RVC 模型

- **推荐：应用内「导入模型」**——人声训练模型库、工具·音色转换、项目详情·音色阶段三处均可；弹窗选 `.pth`（可多个）+ 可选 `.index` + 可选参考音频 → 导入到 `<workspace>/models/rvc/<模型名>/`；同名不可覆盖；只能导入本人训练或已获授权的模型；`G_*`/`D_*` 断点不能导入。详见 README / QUICKSTART / PRODUCT §5.2。
- **手动放置（备选）**：把模型文件夹放进 `<workspace>/models/rvc/<模型名>/`（内含推理 `.pth`、可选 `.index`、可选 `previews/`）后刷新/重开应用扫描；来源显示「导入模型」。
- 删除模型：模型库删除（确认；删除该模型目录及保存点/索引/试听；不删训练集/项目转换轨/工具输出）。

---

## 7. 打包与发布

### 7.1 配置（`package.json` → `build`）

- `appId: com.naiteiy.musiccover`、`productName: MusicCover Studio`、`version: 0.2.2`、`asar:false`、`npmRebuild:false`；输出目录 `release/`；图标资源 `build/`。
- **v0.2.2 打包差异**：无新增 `files`/依赖/配置——`backend/mixer.py`（混音 DSP）随 `backend/**` 打包，波形拖动/透亮度-干湿度/子页签底栏随 `web/dist/**` 打包；CI workflow 未改；`package.json`/`package-lock.json`/`web/package.json`/`backend/config.py` 版本均 0.2.2。
- 打包内容：`electron/**`、`backend/**`、`web/dist/**`、`scripts/{setup_macos.sh,setup_windows.ps1,configure_settings.py,download_models.py}`、`requirements*.txt`、`build/icon.{png,icns,ico}`、`docs/{INSTALL,ELECTRON}.md`、`LICENSE`、`package.json`；**不含** `engines/`、`workspace/`、`models/`、`tests/`、`web/src`、`node_modules`、`.github/`、`backend/main.py`。
- macOS：`icon: build/icon.icns`、`target:[dmg,zip]`（dmg 目标保留；默认 `dist:mac` 实际用 `--mac zip` + `scripts/make_dmg.sh` 的 hdiutil 方案，见 §7.2）、`identity:null`（未签名）、`hardenedRuntime:false`、`LSMinimumSystemVersion 12.0`、`artifactName: MusicCover Studio-${version}-${arch}.${ext}`；DMG 含 Applications 快捷方式。
- Windows：`icon: build/icon.ico`、`target:[nsis,zip]`、`artifactName: MusicCover Studio-${version}-${arch}-win.${ext}`、NSIS `artifactName: MusicCover Studio-${version}-${arch}-setup.${ext}`；NSIS 选项见 §4.1。

### 7.2 本机构建命令与产物

```bash
npm run build:icons     # 由 build/icon.svg 生成 build/icon.png(1024)/icon.icns/icon.ico（+ brand-icon.svg 同款）
npm run dist:mac        # build:web → electron-builder zip（arm64）→ make_dmg.sh(hdiutil) → release/…-arm64.dmg + …-arm64.zip
npm run dist:mac:zip    # 只出 app + zip
npm run dist:mac:eb-dmg # electron-builder 原生 dmg+zip（需下载 dmgbuild；受限网络可能卡住）
npm run dist:mac:x64    # 仅 x64（未验证；zip + hdiutil dmg）
npm run dist:mac:all    # arm64 + x64（zip 各一份 + make_dmg.sh --all）
npm run dist:mac:dir    # 仅未打包 .app → release/mac-arm64/MusicCover Studio.app（快速验证）
npm run make:dmg        # 仅用 hdiutil 把已有 release/mac-arm64/*.app 打成 dmg
npm run dist:win        # 需 Windows/CI → release/…-x64-setup.exe + …-x64-win.zip
npm run dist:win:dir    # release/win-unpacked/
```

- **DMG 方案**：`dist:mac` 先用 electron-builder 出 `.app` + zip，再用 `scripts/make_dmg.sh`（`hdiutil create -format UDZO`）把 app + `/Applications` 软链打成 DMG（约 10 秒，无需联网）；本机实测 electron-builder 的原生 dmg 目标会卡在从 GitHub 下载 `dmgbuild-bundle-arm64`（7 分钟无进展），因此不作为默认。`electron-builder` 的 `dmg` 配置保留，可用 `dist:mac:eb-dmg`；CI 也走 hdiutil 方案。
- `dist:*` 经 `scripts/run_electron_builder.mjs` 调用 electron-builder：若当前 Node 是 Electron-as-Node（IDE/DSH 内置 Node），自动切换到真实 Node/bun（`MUSIC_COVER_NODE` 可指定），避免 yargs 报 `Unknown argument`；CI/普通环境直接使用当前 Node。
- Electron 二进制缓存：`~/Library/Caches/electron/`；国内可用 `ELECTRON_MIRROR=https://npmmirror.com/mirrors/electron/` 加速；无证书环境可设 `CSC_IDENTITY_AUTO_DISCOVERY=false`。
- 实测参考（macOS arm64，2026-12-28 最终 v0.2.2）：`dist:mac:dir` 产出 `.app` 约 265MB；`dist:mac` 产出 `release/MusicCover Studio-0.2.2-arm64.zip`（117,764,697 B / 112 MiB，sha256 `6909d83e76ec06a05a0b5ef7663e21fa67f62293c0076c1d71b658128a266382`）与 `release/MusicCover Studio-0.2.2-arm64.dmg`（131,773,121 B / 126 MiB，sha256 `fc1dcea2d874d3be991bdddfebc08a1499661582f16f024f8ba9c276fec0a445`；`hdiutil verify` 通过；只读挂载含 `MusicCover Studio.app` + `/Applications` 软链，挂载卷内 app `--app-version` = `MusicCover Studio 0.2.2`）；`CFBundleIdentifier=com.naiteiy.musiccover`、`CFBundleName=CFBundleDisplayName=CFBundleExecutable=MusicCover Studio`、`CFBundleShortVersionString=0.2.2`、`icon.icns` 与 `build/icon.icns` 同 hash（89KB）；`Resources/app` 含 backend/electron/web/dist/scripts/docs/build/requirements，无 engines/workspace/node_modules/tests；app 内 dist = `index-Bx6pT2zf.js` + `style-Csk8zdlT.css`（与仓库 dist 同 hash）。
- 历史（v0.2.1）：`release/MusicCover Studio-0.2.1-arm64.zip`（117,732,109 B / sha256 `99902847…`）与 `.dmg`（131,730,666 B / sha256 `5a567084…`）；dist=`index-C8uay1ls.js` + `style-D20E0S05.css`；已被 v0.2.2 取代。
- **v0.2.3 发布（2026-12-29）**：见 §7.3/§7.5；下载/校验以 Release v0.2.3 的 CI 6 附件为准；`release/` 仅本地验证包（历史，旧本地包已清出）。
- **图标（v0.2.1 极简终版）**：`build/icon.svg`——深石墨圆角 squircle（仅极轻纵向明暗 `#28282C→#1B1B1E`）+ **5 根等宽圆角银白竖条**（中间最高、左右对称递减；**仅中间一根 Logic 蓝 `#4DA3FF`**）；无圆环/无星芒/无蓝弧/无投影/无发光/无渐变装饰；透明外缘、1024 画布约 10% 留白。生成 `build/icon.png`（1024，21KB）、`icon.icns`（89KB）、`icon.ico`（16–256，9.5KB）；`build/brand-icon.svg` = 仅符号版（5 竖条透明底，无 squircle；顶栏/侧边栏，616B）；`build/favicon.svg` = App 图标同款 squircle+符号（1.0KB）；`web/public/brand-icon.svg`/`favicon.svg` 已同步。生成脚本 `npm run build:icons`（含 favicon 复制；`--check`）。32/64px 目视清晰；Dock/任务栏/窗口/关于/打包 icon.icns 同源。

### 7.3 GitHub Actions

- `.github/workflows/build.yml`：`push`（main、`v*` tag）/`pull_request`/`workflow_dispatch`；`build-macos`（**`macos-15-intel`**，避开 arm64 runner 排队；交叉产 arm64+x64）与 `build-windows`（`windows-latest`）：setup-node 22 + setup-bun 1.4.2 → 根 `npm ci` → web `bun install --frozen-lockfile` → `bun run build` → macOS：`node scripts/run_electron_builder.mjs --mac zip --arm64 --x64 --publish never` + `bash scripts/make_dmg.sh --all`；Windows：`node scripts/run_electron_builder.mjs --win --x64 --publish never` → 上传 artifacts（`musiccover-macos` 的 `release/*.dmg|*.zip` / `musiccover-windows` 的 `release/*.exe|*.zip`，14 天）。
- **发布**：推送 `v*` tag 时，`release` job 会下载全部 artifacts 并用内置 `GITHUB_TOKEN` 创建/更新 GitHub Release（`gh release create/upload`；无需额外 secrets；未签名）。**当前发布：https://github.com/Naiteiy/music-cover/releases/tag/v0.2.7**（`v0.2.7`，2026-12-30T13:30:05Z / 本地 21:30:05，6 附件：arm64/x64 dmg+zip、x64-setup.exe+win.zip；tag `v0.2.7`→`1bfbe2f`；完整 bytes/SHA-256 与 CI 冒烟见 `docs/RELEASE_NOTES_v0.2.7.md`；历史 `v0.2.6`/`v0.2.5`/`v0.2.3`/`v0.2.2` 仍保留在 Releases）。
- **状态**：macOS/Windows 构建与 Release 已在 GitHub Actions 实跑成功（`v0.2.1` 起及 `v0.2.5`/`v0.2.6`/`v0.2.7` tag run 均绿；v0.2.7 run **52758659433**，Windows 3m56s + macOS 7m08s + Publish 1m24s；含「Verify ad-hoc code signing and DMG first-launch helpers (v0.2.7)」步骤通过）；`v0.2.7` release 由 tag 触发自动发布（CI 重建产物；与本地验证的 app 内容一致，容器哈希因打包时间戳不同）。Windows 实机仍未验证；macOS CI 使用 `macos-15-intel` 交叉构建 arm64+x64。
- **v0.2.5 发布（2026-12-30；已获用户明确授权）**：tag `v0.2.5` → `709bd58`（含 v0.2.4 本地候选改动 + v0.2.5；`Refs #1`）；CI run **52660737328**（https://github.com/Naiteiy/music-cover/actions/runs/52660737328；macOS 5m48s + Windows 2m52s + Publish 1m12s，全绿）→ **Release v0.2.5**（https://github.com/Naiteiy/music-cover/releases/tag/v0.2.5；2026-12-30T02:18:47Z（本地 2026-12-30 10:18:47 +08:00）；Latest / 非 draft / 非 prerelease；6 附件）；CI arm64 dmg 冒烟：本机对 CI Release 的 `MusicCover.Studio-0.2.5-arm64.dmg`（**131,837,718 B**；sha256 `da4100717d226900a576a4aeab71d864c48ced58dd4879dfb2628fbc26e4e026`，与 GitHub Release digest 一致）与 `MusicCover.Studio-0.2.5-arm64.zip`（**117,835,576 B**；sha256 `95cea69a6d73f9ff5a032d05bea458b682ae184ab0e63ffc59c61d3b90232c4c`，=digest）做了发布后冒烟：下载→校验→DMG 只读挂载成功（含 app + `/Applications` 软链）→拷出 app→`--app-version`=`MusicCover Studio 0.2.5`；Info.plist 0.2.5 / Name=DisplayName=Executable=MusicCover Studio / bundleID `com.naiteiy.musiccover`；app 内 dist=`index-By9gFPof.js`（`49bc2798…`；455,263 B）+`style-BKblF6Mf.css`（`cbd399a8…`；150,894 B）+index `bd00969d…`=仓库冻结版；zip 解压→`MusicCover Studio 0.2.5`、dist 同 hash；`icon.icns`=`build/icon.icns`（`876f3488…`）；包内 `electron/main.js`、`electron/preload.js`、`backend/covers.py`/`bridge.py`/`rpc_server.py`/`separation.py`/`config.py`、`scripts/setup_macos.sh` 与仓库**逐文件同 hash**；bundle `vol-zero-tick`=4、`vol-end`=8、`mixer-clip-hint`=1、`fill-lo`=2、`fill-hi`=2、`v0.2.5`=1、`project-cover`=1、`project_cover`=3、`master-summary`=1、`pc-del`=0、旧 `min="-60"`=0；`--print-runtime --no-python`（空 engines→`python_found:false`、app_dir 在 .app 内）；无 Python 首启 `tests/electron_firstrun.js` **13/13**、无 JS 错误；真实桥接 UI（1280×800）：7 路由无 JS 错误/无横向溢出、`get_state().version=0.2.5`、`appName/menuFirstLabel=MusicCover Studio`、`zoomFactor=1`；**真实 5 轨（庐州月副本）**：左列 `.tr-left` **192（1280 宽）/ 197（1440 宽）**、波形内容（skeleton/canvas）**786（1280 宽）/ 941（1440 宽）**（`.tr-right` 列 796/951）；5 轨行高 **122**/Master **122**；`特效` 67×26 / `EQ` 34×26 / `重置` 40×26 无重叠/无截断/`fxEdgeGap=4`；5 轨+Master 滑块 `-24/24/0.5/0`、`0.0 dB`、fill 50/50、`vol-zero-tick`×6、端点 `-24/+24`；+24→`+24.0 dB`/fill 50→100/`mixer-clip-hint` 出现（+12 无、+13 有、回 0 消失）；-24→`-24.0 dB`/fill 0→50；回 0→`0.0 dB`/50/50；`master-summary`「导出格式 WAV·参与导出 2 / 5 条 保存至 项目 exports」；无横滚；退出清理无 rpc 残留（`new_rpc_after_exit=[]`）。x64 dmg/zip / win setup/zip 仅 CI 构建与 Release 元数据静态核对（digest/bytes），**未实机运行**。；**issue #1 保持 open**（`Refs #1` 不自动关闭）；`v0.2.3` tag/Release 未动；v0.2.4 本地候选未单独发布/作废。
- **v0.2.3 发布（2026-12-29；已获用户明确授权）**：tag `v0.2.3` → `34dd1f1`（含 `Refs #1`）；CI run **52429843988**（https://github.com/Naiteiy/music-cover/actions/runs/52429843988；macOS 6m39s + Windows 3m05s + Publish 54s，全绿）→ **Release v0.2.3**（https://github.com/Naiteiy/music-cover/releases/tag/v0.2.3；6 附件）；CI arm64 dmg 冒烟：本机对 CI Release 的 `MusicCover.Studio-0.2.3-arm64.dmg`（**131,819,071 B**；sha256 `e841ff371474d1008aba2aed08301fa9f9505d6c6021407b16e42c3b39326d1f`，与 GitHub Release digest 一致）做了发布后冒烟：下载→校验→只读挂载成功（含 app + `/Applications` 软链）→拷出 app→`--app-version`=`MusicCover Studio 0.2.3`；Info.plist 0.2.3 / Name=DisplayName=Executable=MusicCover Studio / bundleID `com.naiteiy.musiccover`；app 内 dist=`index-yOEpaKbd.js`（`55995a24…`）+`style-BqPuBp_R.css`（`582ede41…`）=仓库冻结版；`icon.icns`=`build/icon.icns`（`876f3488…`）；包内 `electron/main.js`、`scripts/setup_macos.sh`/`setup_windows.ps1`、`backend/downloads.py`、`backend/rvc.py` 与仓库**逐文件同 hash**；`--print-runtime --no-python`（空 engines→`python_found:false`、app_dir 在 .app 内）；无 Python 首启 `tests/electron_firstrun.js` **13/13**、无 JS 错误；真实桥接 UI（1280 宽）×800：7 路由无 JS 错误/无横向溢出、`get_state().version=0.2.3`、`appName/menuFirstLabel=MusicCover Studio`、`zoomFactor=1`；设置页 `setup-manual-command` = `bash "…/scripts/setup_macos.sh" --engines-dir "…/engines" --with-models`（含 `--with-models`）、设置页/首页含 `约 1.5 GB` 与「安装运行环境并下载模型」、`runtime-setup-run` 存在、无横向溢出（`--no-python` 下缺项提示框不显示属预期；真实缺 contentvec config→提示框一键下载由 QA `v023c` 24/24 覆盖）；带真实 Python 运行 6s 后退出：运行中 rpc_server PID 消失、无新增残留（退出清理正常）。x64 dmg / win 为 CI 构建、**未实机运行**。；**issue #1 保持 open**（`Refs #1`，不自动关闭，待反馈后关闭）；`v0.2.2` tag/Release 未动。发布前本地候选阶段（未 push/tag/CI/Release）记录见 §7.5（历史）。

### 7.4 分发注意

- **未签名/未公证**：macOS 首次右键「打开」或 `xattr -dr com.apple.quarantine`；Windows SmartScreen「仍要运行」；正式发布建议 Apple Developer ID + notarize、Windows 代码签名。
- **首次使用需联网**安装运行环境+下载模型（安装包不含）；`userData` 在升级/重装时保留；**v0.2.3 起**安装运行环境会同时自动下载缺失模型（约 1.5 GB；失败不中止安装，可稍后「设置 → 缺失依赖」一键重试）。
- 不要跨平台拷贝 `engines/`；`workspace/`（项目/模型/设置）可备份迁移。
- 无自动更新：升级需重新安装新版本（保留 userData 即可沿用数据/设置；引擎通常可继续用，必要时重装/修复）。

### 7.5 v0.2.3 本地验证与 CI 发布记录（已发布 2026-12-29）

> ✅ **v0.2.3 已发布（2026-12-29）**：下载/校验以 **Release v0.2.3 的 CI 6 附件**为准（https://github.com/Naiteiy/music-cover/releases/tag/v0.2.3；tag `v0.2.3`→`34dd1f1`；CI run 52429843988；见 `docs/RELEASE_NOTES_v0.2.3.md`）。以下为**发布前本地验证记录**（历史；旧本地候选/旧包已作废，仅作追溯）；发布前本地候选阶段未 push/tag/CI/Release，**用户明确授权后**由 lead 推送 `34dd1f1` 并打 tag；issue #1 保持 open（`Refs #1`，不自动关闭）。

```bash
# 前提：本地工作区已含 v0.2.3 改动（版本 0.2.3；基线 dbc3c0d）；frontend 冻结的 web/dist 已落盘
npm run dist:mac        # build:web 复现冻结 dist → electron-builder zip(arm64) → scripts/make_dmg.sh(hdiutil)
npm run dist:mac:dir    # 只出未打包 .app（快速验证）
```

- 本地产物（`release/`，已 gitignore；旧 v0.2.2 本地包、旧 3 段包、旧 0.2.3b 10 段包均已清出作废）：
  - `release/MusicCover Studio-0.2.3-arm64.dmg`：**131,848,584 B / 126 MiB**；sha256 `72a86953ce03ab2de475585516ea7e0ec34bcf7508f90e95a944a7395371a44d`
  - `release/MusicCover Studio-0.2.3-arm64.zip`：**117,801,744 B / 112 MiB**；sha256 `3f7ceebd1067b3d4547b0355df5a8adbd98c474838d90603c0e2dcbbca81b426`
  - `release/mac-arm64/MusicCover Studio.app`：app 内 dist=`index-yOEpaKbd.js`+`style-BqPuBp_R.css`（与仓库冻结 dist 同 hash；index `bff8579072640f3bc0657a2244f39872e54e7fcb3ea6d46b230c5b3f6db92aa3`）；`icon.icns`=`build/icon.icns`（`876f3488…`）；Info.plist 0.2.3 / MusicCover Studio；`--app-version`=`MusicCover Studio 0.2.3`；构建时间 `2026-12-29 09:43–09:44`（本地 `npm run dist:mac`）。
- 本地冒烟（**通过**）：DMG 只读挂载→拷出 app→`--app-version`=`MusicCover Studio 0.2.3`；`--print-runtime --no-python`（空 engines→`python_found:false`、app_dir 在 .app 内）；zip 解压→0.2.3；无 Python 首启 `tests/electron_firstrun.js` **13/13**；真实桥接 UI（1280 宽）×800 7 路由无 JS 错误/无横向溢出；包内 `electron/main.js`/`scripts/*`/`backend/downloads.py`/`rvc.py` 与仓库同 hash；设置页 `setup-manual-command` 含 `--with-models`、设置页/首页含 `约 1.5 GB` 与「安装运行环境并下载模型」文案、`runtime-setup-run` 存在、无横向溢出；详见 `docs/ELECTRON.md` §12 与 `docs/RELEASE_NOTES_v0.2.3.md`。
- v0.2.3 新特性（进度合并 / Master 上移 / **10 段图示均衡器（「EQ」按钮 → 面板）** +「清晰去闷」/ `de_muffle` +「清晰（去闷）」预设 / 底栏精简 / **Issue #1 安装含模型 + 下载鲁棒性/国内镜像**）与边界见 `docs/RELEASE_NOTES_v0.2.3.md`（§6 为 Issue #1）、`docs/DE_FAKE.md`、`docs/MIXER_DSP.md`（§10 已同步 10 段配方）；**旧 3 段 EQ、旧 0.2.3b 10 段包（dmg 131,831,214 B/`82d34ce3…`、zip 117,791,146 B/`eb51ed5c…`、dist `CwewHTdc`/`CMcwKONn`）与旧 v0.2.2 本地包作废**；**v0.2.3 无 CI/Release 记录**。
- 本地验证记录（`docs/QA_REPORT.md` §0.3f / `docs/REVIEW.md` 第十部分，v0.2.5 本地候选）与 CI arm64 dmg 冒烟见上/RELEASE_NOTES_v0.2.5；**发布物以 Release v0.2.5 的 6 个 CI 附件为准**（本地验证包仅历史，不再作为分发/校验依据）。

### 7.6 v0.2.4 本地候选构建（未发布；已被 v0.2.5 取代/作废；历史）

> ⚠️ **v0.2.4 本地候选已作废/历史**（被 v0.2.5 取代；旧 v0.2.4 本地包已移出 `release/` → `/tmp/mc-obsolete-release-v024/`）；以下仅历史记录。**v0.2.5 已发布（2026-12-30；见 §7.7）；当前发布物为 v0.2.6（见 §7.8）**。**不执行** `git push`/`git tag`/GitHub Release/`gh` 远端写。

```bash
# 前提：本地工作区已含 v0.2.4 改动（版本 0.2.4；基线 72a8386）；frontend 冻结的 web/dist 已落盘
npm run dist:mac        # build:web 复现冻结 dist → electron-builder zip(arm64) → scripts/make_dmg.sh(hdiutil)
npm run dist:mac:dir    # 只出未打包 .app（快速验证）
```

- 本地产物（`release/`，已 gitignore；**旧 v0.2.3 本地验证包已移出 `release/` 至 `/tmp/mc-obsolete-release-v023/` 作废**；发布物仍为 Release v0.2.3 CI 6 附件）：
  - `release/MusicCover Studio-0.2.4-arm64.dmg`：**131,875,243 B / 126 MiB**；sha256 `b7855fb33c441d65abaa98405c167ff4a82afbf14526f6ef5ee594f5cbe2c2e7`
  - `release/MusicCover Studio-0.2.4-arm64.zip`：**117,821,123 B / 112 MiB**；sha256 `a0a0c7fdd0f2269c279edb14e1bd8ff89e1d0d96c36a8fe02c5f46ff9025f134`
  - `release/mac-arm64/MusicCover Studio.app`：app 内 dist=`index-DVOIXPZp.js`+`style-_R7jem13.css`（与仓库冻结 dist 同 hash；index `0a6775ed73df9055493882a9e95972f92b28d5dde4a86f9d875000971a75b8a6`）；`icon.icns`=`build/icon.icns`（`876f3488…`）；Info.plist **0.2.4** / MusicCover Studio；`--app-version`=`MusicCover Studio 0.2.4`；构建时间 `2026-12-29 23:27–23:28`（本地 `npm run dist:mac`）。
- 本地冒烟（DMG 只读挂载→拷出 app→`--app-version`=`MusicCover Studio 0.2.4`；`--print-runtime --no-python`（空 engines→`python_found:false`、app_dir 在 .app 内）；zip 解压→`MusicCover Studio 0.2.4`；无 Python 首启 `tests/electron_firstrun.js` **13/13**、无 JS 错误；真实桥接 UI（1280 宽）×800：7 路由无 JS 错误/无横向溢出；`get_state().version=0.2.4`；`info()`：appName=`MusicCover Studio`、appVersion=0.2.4、packaged=true、menuFirstLabel=`MusicCover Studio`、zoomFactor=1、inner=1280×800；**包内核对**：app 内 `electron/main.js`、`electron/preload.js`、`backend/covers.py`、`backend/bridge.py`、`backend/rpc_server.py`、`backend/separation.py`、`scripts/setup_macos.sh` 与仓库**逐文件同 hash**；`project_cover` 在 app 内 `bridge.py`/`rpc_server.py`；bundle 含 `project-cover`=1、`project_cover`=3、`master-summary`=1、`tr-ops-row`=2、`pd-actions-sep`=1、`v0.2.4`=1，**旧浮动删除 `pc-del`=0**；**真实项目副本实测（1280×800，2 个项目）**：① 有封面项目（`p_0612ef41` 庐州月；副本注入 `cover.png` + `source.cover`，走真实 `project_cover` RPC）→ 头部 `[data-testid="project-cover"]` 显示：`alt=专辑封面`、`src=data:image/png;base64,…`、natural 1024×1024、rect **84×84**（x253,y171）；与头部 4 按钮（在文件夹中显示/去混音台/导出/删除）**无重叠**（`coverOverlapsButtons=false`）；`pd-actions-sep`×1；切到分离/混音阶段封面保持；无横向溢出；② 无封面项目（`p_c01de1ca`）→ `project-cover` 数量 **0**（不渲染占位/无元素）、`pd-info` 从 x=253 起、头部按钮无重叠、无横向溢出；③ **混音台 5 轨 + Master**：5 个轨道行高 **122px**、`master-row` 高 **122px**（等高）；`tr-ops-row` 存在；首轨按钮 rect：`特效` 67×26、`EQ` 34×26、`重置` 40×26（y754–780），两两**无重叠**、文字无截断（`truncFx/Eq/Reset=false`）；`master-summary`=「导出格式 WAV·参与导出 2 / 5 条 保存至 项目 exports」；`mixer-eq-toggle` 默认折叠、无横向溢出；④ 项目列表：`pc-del`=0（无浮动删除）、卡片 2 个、底部操作行「删除」按钮保留（2）、无横向溢出；⑤ 退出清理：带真实 Python 运行 6s 后退出，运行中 rpc_server PID 消失、无新增残留（`new_rpc_after_exit=[]`）。）：DMG 只读挂载→拷出 app→`--app-version`=`MusicCover Studio 0.2.4`、`--print-runtime --no-python`（空 engines→`python_found:false`）；zip 解压→0.2.4；无 Python 首启 `tests/electron_firstrun.js` 13/13；真实桥接 UI（1280 宽）×800 7 路由无 JS 错误/无横向溢出；v0.2.4 特征（`project-cover`/`project_cover` RPC 在包内；`source.cover`；混音台左列 4 行行高约 118–124px、`特效`/`EQ`/`重置` 操作行；`project_cover` RPC 在 app 内 `backend/**`）；详见 `docs/ELECTRON.md` §12 与 `docs/RELEASE_NOTES_v0.2.4.md`。
- v0.2.4 新特性（专辑封面 / 项目页按钮布局 / 混音台左列 4 行）与边界见 `docs/RELEASE_NOTES_v0.2.4.md`；**无 v0.2.4 CI/Release/下载**；本地验证记录（QA/REVIEW v0.2.4 章节）随本地候选；（v0.2.4 本地候选未发布、已作废/历史；当前发布物为 v0.2.6）。
- **注**：v0.2.4 本地候选与 v0.2.3 发布记录的边界——当前已发布/下载/校验仍以 Release v0.2.3（6 附件：`e841ff37…` 等）为准；v0.2.4 待用户明确要求发布后才补 CI/Release/6 附件校验。

### 7.7 v0.2.5 本地验证与 CI 发布记录（已发布 2026-12-30）

> ✅ **v0.2.5 已发布（2026-12-30）**：下载/校验以 **Release v0.2.5 的 CI 6 附件**为准（https://github.com/Naiteiy/music-cover/releases/tag/v0.2.5；tag `v0.2.5`→`709bd58`；CI run 52660737328；见 `docs/RELEASE_NOTES_v0.2.5.md`）。以下为**发布前本地验证记录**（历史；旧 0.2.4/0.2.5 本地验证包在 `/tmp/mc-obsolete-release-v024/`、`/tmp/mc-obsolete-release-v025/` 作废）；**v0.2.4 本地候选未单独发布、已作废/历史**（并入 v0.2.5）；issue #1 保持 open（`Refs #1`，不自动关闭）。

```bash
# 前提：本地工作区已含 v0.2.5 改动（版本 0.2.5；基线 cab9275）；frontend 冻结的 web/dist 已落盘
npm run dist:mac        # build:web 复现冻结 dist → electron-builder zip(arm64) → scripts/make_dmg.sh(hdiutil)
npm run dist:mac:dir    # 只出未打包 .app（快速验证）
```

- 发布前本地验证产物（历史；**本地验证包已移出 `release/`：v0.2.5 → `/tmp/mc-obsolete-release-v025/`、v0.2.4 → `/tmp/mc-obsolete-release-v024/`、v0.2.3 → `/tmp/mc-obsolete-release-v023/`；发布物为 Release v0.2.5 CI 6 附件**）：
  - `release/MusicCover Studio-0.2.5-arm64.dmg`：**131,854,069 B / 126 MiB**；sha256 `080dfe0324ac06161b973768e2ec73a0e2ffae846b1fb7498ee4fd45d27677c1`
  - `release/MusicCover Studio-0.2.5-arm64.zip`：**117,832,576 B / 112 MiB**；sha256 `eacfbb3f39aa6edb436f43b42c32e355c7361ba9dc9675b2cf7247deb17821c8`
  - `release/mac-arm64/MusicCover Studio.app`：app 内 dist=`index-By9gFPof.js`+`style-BKblF6Mf.css`（与仓库冻结 dist 同 hash；index `bd00969dcd061b14e116921a40d6e29ae68940fba243a6842af0106272872a29`）；`icon.icns`=`build/icon.icns`（`876f3488…`）；Info.plist **0.2.5** / MusicCover Studio；`--app-version`=`MusicCover Studio 0.2.5`；构建时间 `2026-12-30 09:06–09:08`（本地 `npm run dist:mac`）。
- 本地冒烟（DMG 只读挂载→拷出 app→`--app-version`=`MusicCover Studio 0.2.5`；`--print-runtime --no-python`（空 engines→`python_found:false`、app_dir 在 .app 内）；zip 解压→`MusicCover Studio 0.2.5`；无 Python 首启 `tests/electron_firstrun.js` **13/13**、无 JS 错误；真实桥接 UI（1280 宽）×800：7 路由无 JS 错误/无横向溢出；`get_state().version=0.2.5`；`info()`：appName=`MusicCover Studio`、appVersion=0.2.5、packaged=true、menuFirstLabel=`MusicCover Studio`、zoomFactor=1、inner=1280×800；**包内核对**：app 内 `electron/main.js`/`preload.js`、`backend/covers.py`/`bridge.py`/`rpc_server.py`/`separation.py`/`config.py`、`scripts/setup_macos.sh` 与仓库**逐文件同 hash**；`icon.icns`=`876f3488…`；dist=`index-By9gFPof.js`（`49bc2798…`；455,263 B）+`style-BKblF6Mf.css`（`cbd399a8…`；150,894 B）+index `bd00969d…`；bundle `vol-zero-tick`=4、`vol-end`=8、`mixer-clip-hint`=1、`fill-lo`=2、`fill-hi`=2、`v0.2.5`=1、`project-cover`=1、`project_cover`=3、`master-summary`=1、`pc-del`=0、旧 `min="-60"`=0；**真实项目副本实测（庐州月 5 轨+Master；1280×900/1440×900）**：① 左列 `.tr-left` **192px（1280 宽） / 197px（1440 宽）**；波形内容（skeleton/canvas）**786px（1280 宽） / 941px（1440 宽）**（`.tr-right` 列 796/951；行宽 1005/1158；行高全 **122px**、Master **122px**）；② 操作行 `特效` 67×26 / `EQ` 34×26 / `重置` 40×26：两两**不重叠**、无截断、距列边 **4px**（`fxEdgeGap=4`）；③ 每轨与 Master 滑块：`min=-24`、`max=24`、`step=0.5`、默认 `value=0`、显示 `0.0 dB`、`--fill-lo/--fill-hi`=`50%/50%`；`vol-zero-tick`×6、端点 `-24`/`+24`；`title`/aria=`-24…+24 dB（0 dB 居中）…`；④ 交互：设 **+24** → `+24.0 dB`、fill `50%→100%`、`mixer-clip-hint` 出现（「已大幅提升（> +12 dB），可能削波…」）；**+12** 不出现、**+13** 出现；设 **-24** → `-24.0 dB`、fill `0%→50%`；回 **0** → `0.0 dB`、`50%/50%`、提示消失；⑤ `master-summary`=「导出格式 WAV·参与导出 2 / 5 条 保存至 项目 exports」；无横滚；旧 `-60/+6` 文本=0；⑥ 退出清理：带真实 Python 运行 6s 后退出→运行中 rpc PID 消失、无新增残留（`new_rpc_after_exit=[]`）。）：DMG 只读挂载→拷出 app→`--app-version`=`MusicCover Studio 0.2.5`、`--print-runtime --no-python`（空 engines→`python_found:false`）；zip 解压→0.2.5；无 Python 首启 `tests/electron_firstrun.js` 13/13；真实桥接 UI（1280 宽）×800 7 路由无 JS 错误/无横向溢出、`state.version=0.2.5`；v0.2.5 特征（左列 192/197、波形 786/941、滑块 `-24…+24` 步 0.5/默认 0 居中/0 dB 中心刻度/中点填充、削波提示、`master-summary`、`project-cover`/`project_cover` RPC、`pc-del`=0）；详见 `docs/ELECTRON.md` §5.5/§12 与 `docs/RELEASE_NOTES_v0.2.5.md`。
- v0.2.5 新特性（混音台左列再收窄 / 音量滑块对称 ±24 dB 0 dB 居中）与边界见 `docs/RELEASE_NOTES_v0.2.5.md`；v0.2.5 已发布（2026-12-30；Release v0.2.5 6 附件），本文为发布前本地验证记录（仅历史）；当前发布物为 v0.2.6（见 §7.8）。

### 7.8 v0.2.6 本地验证与 CI 发布记录（已发布 2026-12-30）

> ✅ **v0.2.6 已发布（2026-12-30）**：下载/校验以 **Release v0.2.6 的 CI 6 附件**为准（https://github.com/Naiteiy/music-cover/releases/tag/v0.2.6；tag `v0.2.6`→`e72fb89`；CI run 52712337146；见 `docs/RELEASE_NOTES_v0.2.6.md`）。以下为**发布前本地验证记录**（历史；旧 0.2.6/0.2.5/0.2.4 本地验证包在 `/tmp/mc-obsolete-release-v026/`、`/tmp/mc-obsolete-release-v025/`、`/tmp/mc-obsolete-release-v024/` 作废）；issue #1 保持 open（`Refs #1`，不自动关闭）。

```bash
# 前提：本地工作区已含 v0.2.6 i18n 改动（版本 0.2.6；基线 075fc3b）；frontend 冻结的 web/dist 已落盘
npm run dist:mac        # build:web 复现冻结 dist → electron-builder zip(arm64) → scripts/make_dmg.sh(hdiutil)
npm run dist:mac:dir    # 只出未打包 .app（快速验证）
```

- 发布前本地验证产物（历史；**本地验证包已移出 `release/`：v0.2.6 → `/tmp/mc-obsolete-release-v026/`、v0.2.5 → `/tmp/mc-obsolete-release-v025/`、v0.2.4 → `/tmp/mc-obsolete-release-v024/`、v0.2.3 → `/tmp/mc-obsolete-release-v023/`；发布物为 Release v0.2.6 CI 6 附件**）：
  - `release/MusicCover Studio-0.2.6-arm64.dmg`：**131,912,344 B / 126 MiB**；sha256 `675a95b4d2bc031be96230d859aacd94e21c0c49eb0953d5ea988675453764d4`
  - `release/MusicCover Studio-0.2.6-arm64.zip`：**117,897,519 B / 112 MiB**；sha256 `8a25f0410171596be58a1f789ef0a5aacb2b03780698dadc840d7c53eaba3cb6`
  - `release/mac-arm64/MusicCover Studio.app`：app 内 dist=`index-DdwVSkUr.js`+`style-CUjGkHIW.css`（index `ef538eb4…`；与仓库冻结 dist 同 hash）；`icon.icns`=`build/icon.icns`（`876f3488…`）；Info.plist **0.2.6** / MusicCover Studio；`--app-version`=`MusicCover Studio 0.2.6`；构建时间 `2026-12-30 16:01–16:02`。
- 本地冒烟（通过）：默认 zh（`settings.language=zh`、`<html lang>=zh-CN`、设置页 `settings-language` 值 `zh`、选项 `简体中文/English`、首启 13/13、7 路由）；设置页切 English（`settings.json language=en`）→ 同 user-data/data-dir 重启保持 EN（`<html lang>=en`、`mc.uiLang=en`、select=`en`、`Settings · MusicCover Studio`）；9 路由 EN CJK 残留=0（允许 `简体中文`/品牌/技术名/用户数据）；1280/1440 无横滚；EN 混音左列 192/197、`FX`/`EQ`/`Reset` 不重叠、滑块 -24/24/0.5/0；`test_packaging` 13/13（19.933s）；退出清理无残留。详见 `docs/ELECTRON.md` §5.6/§12 与 `docs/RELEASE_NOTES_v0.2.6.md`。
- **语言切换提示**：安装后默认简体中文；如需英文：设置 → 界面语言 → English（自动保存并刷新；重启保持）；切回 `简体中文` 同理。英文模式仅翻译界面与后端可见消息；项目名/文件名/模型名/原始日志/品牌技术名保持原样。详见 `docs/I18N.md`、`docs/I18N_BACKEND.md`。
- v0.2.6 新特性（界面英文选项）与边界见 `docs/RELEASE_NOTES_v0.2.6.md`；发布物以 Release v0.2.6 的 CI 6 附件为准（本地验证包仅历史）。

### 7.9 v0.2.7 本地验证与 CI 发布记录（已发布 2026-12-30）

> ✅ **v0.2.7 已发布（2026-12-30）**：下载/校验以 **Release v0.2.7 的 CI 6 附件**为准（https://github.com/Naiteiy/music-cover/releases/tag/v0.2.7；tag `v0.2.7`→`1bfbe2f`（annotated `ce0559d2…`）；CI run 52758659433；6 附件；2026-12-30T13:30:05Z / 本地 21:30:05；Latest / 非 draft / 非 prerelease；见 `docs/RELEASE_NOTES_v0.2.7.md`）。**v0.2.6 为上一版本**；v0.2.4 本地候选作废/历史；`release/` 本地验证包已移出至 `/tmp/mc-obsolete-release-v027/` 作废；issue #1 保持 open（`Refs #1`，不自动关闭，comments 2）。**用户侧已确认系统设置「仍要打开」并手动允许**。

```bash
# 发布前本地验证（历史；后由 lead rebase 提交为 1bfbe2f 并打 tag v0.2.7）
npm run dist:mac        # arm64：build:web → afterPack ad-hoc 深签 → zip → make_dmg(校验签名 + helper/guide)
# x64 本地：node scripts/run_electron_builder.mjs --mac zip --x64 --publish never → make_dmg x64
```

- **CI 发布**：tag `v0.2.7`→`1bfbe2f`（annotated `ce0559d2…`；父 `206f99e`，rebase 保留用户 README `xattr` 编辑）；CI run **52758659433**（Windows 13:21:17–13:25:13Z / 3m56s；macOS 13:21:21–13:28:29Z / 7m08s；Publish 13:28:43–13:30:07Z / 1m24s，全绿；**含「Verify ad-hoc code signing and DMG first-launch helpers (v0.2.7)」步骤通过**）；**Release v0.2.7**（6 附件：arm64.dmg 131,963,222/`28bfc763…`、arm64.zip 117,936,312/`c706c5ec…`、x64.dmg 139,279,094/`d1cfc72a…`、x64.zip 123,861,625/`2e67c989…`、x64-setup.exe 121,998,608/`46f53e72…`、x64-win.zip 154,081,886/`a04a68c4…`；bytes/SHA 见 `docs/RELEASE_NOTES_v0.2.7.md`）。
- **发布后 CI arm64 dmg 冒烟（本机）**：dmg sha=`28bfc763…`=digest→DMG 只读挂载（app、`Applications -> /Applications`、`Open MusicCover Studio.command` 755/6,775 B、`FIRST LAUNCH.txt` 644/3,738 B）→DMG 内 app `codesign --verify --deep --strict` PASS（`Identifier=com.naiteiy.musiccover`、`Signature=adhoc`、`Sealed Resources files=50`、`__pycache__`=0）→`--app-version`=MusicCover Studio 0.2.7；app 内 dist=`index-ECzM9i-T.js`（`361ac1dc…`）/`style-CDyPcF70.css`（`77f12dae…`）/index `501b98ff…`=仓库；包内 main/preload/backend/scripts 与 repo 逐文件同 hash；无 Python 首启 **13/13**；默认 zh→设置页切 English→重启保持 EN→**9 路由 CJK=0**→**1280/1440 无横滚**→EN 混音 5 轨（192/197、796/951、行高 122、FX/EQ/Reset、滑块 -24/24/0.5/0）；**运行真实 bridge 后 `codesign --verify` 仍 PASS、`__pycache__`=0**；helper 旧 v0.2.6→v0.2.7 替换+quarantine 清除（沙箱）；退出清理无残留；x64/win 仅 CI 构建+digest 静态（未实机）。
- **发布前本地验证（历史；通过）**：本地包 arm64.dmg 130,797,754/`ad4562f0…`、x64.dmg 139,377,042/`3430d9d2…`、arm64.zip 116,707,965/`2b64d315…`、x64.zip 123,857,148/`4d941ec5…`（21:06–21:10 第三轮最终构建；后移出 `release/` 至 `/tmp/mc-obsolete-release-v027/` 作废）；helper T1–T6（未安装复制/旧版替换/同版本不替换/运行中保护/不降级/dry-run）；`test_macos_signing.py` **18/18 OK**（11.785s）；QA §0.3j 1433/1433、41 图、quality 37/41、`test_packaging` 13/13（独占 56.414s）等见 `docs/RELEASE_NOTES_v0.2.7.md` 与 `docs/QA_REPORT.md`。
- **发布物**为 Release v0.2.7 的 CI 6 附件；详见 `docs/RELEASE_NOTES_v0.2.7.md` 与 `docs/ELECTRON.md` §5.7。

---

## 8. 代理、镜像与网络

首次安装运行环境与下载模型需要联网；国内网络可参考：

| 场景 | 做法 |
|---|---|
| 通用代理（uv/git/curl） | `export https_proxy=http://127.0.0.1:7897`（端口按你的代理改；`HTTPS_PROXY`/`https_proxy` 均识别；Windows 可在 PowerShell `$env:HTTPS_PROXY="http://127.0.0.1:7897"`）后重跑安装/重试 |
| pip/uv 源 | `PIP_INDEX_URL`（未设 `UV_DEFAULT_INDEX` 时作为默认源）或直接 `UV_DEFAULT_INDEX=https://pypi.tuna.tsinghua.edu.cn/simple` |
| Electron 下载 | `ELECTRON_MIRROR=https://npmmirror.com/mirrors/electron/`（`npm install` 前设置；本机已缓存于 `~/Library/Caches/electron/`） |
| npm 依赖 | 配置 npm registry/代理（`npm config set registry https://registry.npmmirror.com`） |
| Applio 克隆 | 设置 `HTTPS_PROXY`；或手动 `git clone https://github.com/IAHispano/Applio.git <engines>/Applio` 后重跑安装（`--skip-applio` 可跳过脚本克隆；`APPLIO_REPO` 可换镜像地址） |
| 模型下载 | 应用内下载优先走 `hf-mirror`（HuggingFace 镜像）→ 官方源/ GitHub；失败项可重试；也可手动下载放到 §6.4 位置（UVR/RVC 预训练/多人声各自 URL 可参考后端 `deps` 输出或 `docs/ELECTRON.md`/QA 报告） |
| uv 离线 | `UV_OFFLINE=1` 仅用 uv 缓存（首次安装不适用）；`UV_BIN` 可指定已有 uv；`--no-uv-install` 不自动装 uv |
| 无网络/受限 | 无法在线安装时：先在可联网机器完成安装并拷贝 `engines/`（同平台）与 `workspace/models`；或按 §6.4 手动放模型；`--with-models` 可在联网机预下载 |

- 下载/安装失败重试即可；任务/日志会给出失败原因（网络/超时/磁盘/权限/校验）。
- 模型与运行环境**可离线使用**（下载完成后不再联网；仅外链/更新需网络）。

---

## 9. 开发、调试与测试自动化

> 技术细节（RPC 协议、CLI flag 全表、安全基线、探针、日志）见 **`docs/ELECTRON.md`**；本节只列常用入口。

### 9.1 常用命令

```bash
npm run electron:dev                 # 启动（scripts/launch_electron.mjs）
npm run electron:dev -- --debug      # 打开 DevTools/调试菜单
npm run electron:dev -- --print-runtime   # 打印 runtime_info（Python/路径探测）
npm run electron:dev -- --app-version     # 打印版本
npm run electron:dev -- --data-dir /tmp/x/data --engines-dir /tmp/x/engines \
  --user-data-dir /tmp/x/ud --python /path/to/python --headless --qa \
  --test-js /tmp/check.js --test-wait 3 --screenshot /tmp/x/shots
```

- 前后端调试：`web/` 可 `bun run dev:real`（Vite）或 `npm run electron:dev -- --debug` 看 DevTools；后端日志 `<userData>/logs/python.log`；训练/任务日志 `<workspace>/logs/`；`<userData>/logs/electron.log`。
- 可用 `--headless`（隐藏窗口；截图/注入仍工作）、`--qa`（挂载 `window.__musicCoverQA = {shot(name), resize(w,h), info(), triggerZoom("in"|"out"|"reset")}`）、`--screenshot <dir>`（窗口截图）、`--test-js <file|js>`（执行 JS，支持 async/Promise，输出 `TEST_JS_RESULT:` / `TEST_JS_ERROR:`）、`--test-wait <s>`、`--test-timeout <s>`、`--window-size <w>x<h>`、`--allow-multiple-instances`、`--no-python`（模拟无 Python 首启）、`--data-dir`/`--engines-dir`/`--user-data-dir`/`--python`/`--rpc-script`、`--setup-args`（仅 QA 模式）。退出码：`0` 成功/正常退出（含第二实例被单实例锁拒绝，无输出）/ `1` test-js 失败或启动/页面加载失败 / `2` 参数错误（如非法 `--window-size`）或启动脚本找不到 Electron / `3` 缺 `web/dist/index.html`（详见 `docs/ELECTRON.md` §6.2）。
- **自动化注意事项**：单实例锁按 `userData` 生效；并行用例请用独立 `--user-data-dir`（或 `--allow-multiple-instances` 但共享 workspace 会有数据竞争）；`--test-js/--headless` 不自动绕锁——前一个实例未退出时第二个测试实例会静默退出（无 `TEST_JS_RESULT`）。详见 `docs/ELECTRON.md` §6.5。
- **MPS/重任务**：Apple Silicon 上训练/转换/试听生成/UVR 重任务**串行**（应用内 HEAVY 互斥，默认并发 1；`MUSIC_COVER_MAX_HEAVY_JOBS` 可调但不建议提高）；不要让多个 Electron/脚本实例同时做 RVC；测试与训练错开。

### 9.2 自动化测试与验收

```bash
# 后端测试（隔离 workspace；测试用 Python 需含后端依赖，如 dev 的 ../envs/uvr/bin/python 或 <engines>/app-venv/bin/python）
<test-python> tests/run_all.py --only state,import,mixer,scripts   # 轻量/不占 MPS
<test-python> tests/run_all.py                                      # 全量（真实 UVR/Applio/训练；耗时较长，串行）
# Electron UI 自动化（tests/ui_electron*；按 --test-js/--headless/--qa/--screenshot）
# 详见 tests/PLAN.md、docs/QA_REPORT.md、docs/ELECTRON.md §6
```

- 验收清单：`docs/ACCEPTANCE.md`（v0.2，含 Logic 风格/字体/缩放/通道条/导入模型/首启/回归）；PM 实测记录见 `docs/PRODUCT.md` §9；QA 独立结果见 `docs/QA_REPORT.md`；评审见 `docs/REVIEW.md`。
- 推荐验收/自动化用隔离目录：`--data-dir /tmp/.../workspace --engines-dir <本机引擎或临时> --user-data-dir /tmp/.../ud`，避免污染共享 `workspace/`。
- 本机已有引擎可复用：设置 `settings.json` 指向本机 `../envs/uvr`、`../rvc/Applio`、`../models/*`（如 §6.3），或 `bash scripts/dev_run_macos.sh`。

---

## 10. 用户视角：第一次启动 / 数据位置 / 清理与卸载

> 写给不想看命令行的普通用户；与 §5/§6/§11 一致。

### 10.1 第一次启动会看到什么

1. **打开应用**（dmg 拖入「应用程序」后右键「打开」；Windows 运行安装器）：
   - 若电脑上**还没有运行环境**：窗口仍正常打开；首页出现「运行环境尚未安装」引导，左侧「设置 → 运行环境」显示缺什么，顶栏显示未就绪；分离/转换/训练按钮会提示先安装；仍可浏览界面。
   - 按「安装/修复运行环境」→ 后台安装（约 **10–40 分钟**，看网络）；界面显示状态/日志尾部；日志 `userData/logs/setup.log`；**保持应用开启、不要关闭窗口**（关闭窗口=退出应用，会中断安装）。
   - 安装完成后应用会自动重新探测并连接后端；若仍显示未就绪，点「刷新/重新检测」或重启应用。手动/失败处理见 §5.2、§12。
2. **运行环境就绪但还没有模型**（**v0.2.3 起安装时已尝试自动下载**）：顶栏/首页显示「缺依赖」→「设置 → 缺失依赖（N 项）」→「一键下载全部（N 项）」（约 1.5 GB；可只下所需项）；或在「检测到 N 项需要处理」提示框内直接点「一键下载缺失依赖（约 X MB）」；完成后自动重检，状态变绿「全部就绪」。
3. **两步都完成**（v0.2.3 起安装运行环境会同时下载模型）：设置页可见版本（v0.2.3；上一版本 v0.2.2 历史）、Electron/Node 版本、数据/引擎/应用目录、清理入口、关于与合规；首页「新建项目」可用。
4. **安装/下载期间**：可切页浏览，任务继续；**不要关闭窗口/退出应用**；失败时看日志尾部原因（网络/磁盘/权限），可重试或按 §3.3/§4.2 手动。
5. 首次启动/环境探测可能需要几秒；若持续白屏，查看 `userData/logs/python.log`、`electron.log`、`setup.log` 并重启。

### 10.2 新建项目、工具页与模型的数据在哪里

> 安装包版 `userData`：macOS `~/Library/Application Support/MusicCover Studio/`；Windows `%APPDATA%\MusicCover Studio\`。源码/dev 默认仓库 `workspace/`、`engines/`（可用 `MUSIC_COVER_DATA`、`MUSIC_COVER_ENGINES_DIR` 覆盖）。设置页可「打开工作目录」。

| 数据 | 位置（默认） | 怎么清理 | 备注 |
|---|---|---|---|
| 项目（原曲/stems/转换轨/项目导出） | `<workspace>/projects/<项目>/`（导出在 `exports/`） | 项目列表删除项目（整目录，不可恢复） | 删除不影响模型/训练集/工具输出 |
| 工具·分离台临时结果（ephemeral） | `<workspace>/projects/<临时id>/` | 分离台「清空临时结果」；设置「清理临时工具项目」 | **不进项目列表/首页统计**；不随关闭应用自动删 |
| 工具·音色转换输出 | `<workspace>/tools/convert/convert_<ts>_<模型>.wav` | 手动删除 / 设置清理（按实现） | 不写项目 |
| 工具·混音台导出 | `<workspace>/exports/mix_<ts>.wav/.mp3` | 手动删除 / 设置清理（按实现） | 不写项目 |
| RVC 模型（训练/导入/手动放入） | `<workspace>/models/rvc/<模型名>/`（pth/index/previews/reference.wav） | 模型库删除模型（确认） | 删除不删训练集/项目转换轨/工具输出 |
| 导入的 RVC 模型 | 同上 | 同上 | 应用内「导入模型」即可；同名不可覆盖；只导入本人训练/已授权模型 |
| UVR / 多人声模型 | `<workspace>/models/uvr/`、`<workspace>/models/diarization/` | 设置依赖区/手动（一般勿删） | 删了需重新下载 |
| 训练集 | `<workspace>/datasets/<模型名>/` | 手动删除 | 删除模型**不会**自动删训练集 |
| 预览缓存 | `<workspace>/cache/audio/` | 设置「清理音频缓存」或手动 | 删后下次试听重新生成 |
| 上传/暂存 | `<workspace>/uploads/`（含 `picked_<id>/`） | 确认无运行中任务后手动清理 | 工具页只接受工作目录内文件 |
| 运行环境 | `<userData>/engines/` | 重新安装/修复；一般勿手动改 | 不随应用更新；卸载安装器不自动删 |
| 日志 | `<userData>/logs/{electron,setup,python}.log`；`<workspace>/logs/` | 反馈问题时可提供；可删除 | 日志可能含本地路径，分享前自查 |
| 设置 | `<workspace>/settings.json` | 删除可恢复默认（重启/重检） | 高级路径设置在此 |

- **导入自己的 RVC 模型**：推荐应用内「导入模型」（人声训练模型库 / 工具·音色转换 / 项目·音色阶段）；也可手动放进 `workspace/models/rvc/<模型名>/` 后刷新。文件要求：`.pth`（RVC 推理用，通常 50MB+，可多个保存点）+ 可选 `.index` + 可选参考音频；`G_*`/`D_*` 训练断点不能导入；同名不可覆盖；版权/授权提示见 README。
- **备份/搬家**：备份 `<workspace>`（项目、模型、训练集、设置）；换机后路径不同可在「设置 → 高级路径」调整或自动探测；运行环境与模型可重新安装/下载（`engines/` 不要跨平台拷贝）。
- **隐私**：数据只在本机；只有安装运行环境/下载模型/打开文档链接时联网；没有遥测；日志可能含本地路径。

### 10.3 清理与卸载

**日常清理（腾空间）**

| 想清理 | 怎么做 |
|---|---|
| 临时工具项目（分离台） | 分离台「清空临时结果」或 设置 →「清理临时工具项目」（不删项目/模型/输出） |
| 预览缓存 | 设置 →「清理音频缓存」 |
| 旧项目/导出 | 项目列表删除项目；或在 Finder/资源管理器中删除 `projects/<项目>/exports/` 里旧导出 |
| 旧模型 | 模型库删除（不删训练集/项目转换轨/工具输出） |
| 训练集 | 手动删除 `<workspace>/datasets/<模型名>/` |
| 工具输出（转换/混音） | 删除 `<workspace>/tools/convert/`、`<workspace>/exports/` 中不需要的文件（或设置清理，按实现） |
| 上传暂存 | 确认无运行中任务后清理 `<workspace>/uploads/` |
| 运行环境/模型（重装前） | 一般无需；重装见 §3.3/§4.2/§5 |

**卸载 / 重置**

- **卸载前**：先退出应用（运行中退出会清理子进程）；想保留项目/模型就先备份 `<workspace>`。
- **macOS**：退出应用 → 把 `/Applications/MusicCover Studio.app` 移到废纸篓 → 如需彻底清理，删除 `~/Library/Application Support/MusicCover Studio/`（含 `workspace/`、`engines/`、`logs/`；**不可恢复**，先备份）。只删 `.app` 可保留全部数据。
- **Windows**：设置 → 应用 → 卸载（或运行安装器卸载）；**安装器默认 `deleteAppDataOnUninstall=false`，卸载不删用户数据** → 如需彻底清理，手动删除 `%APPDATA%\MusicCover Studio\`（先备份）。
- **仅重置应用（保留数据）**：重新安装/更新应用，或源码模式重建 `web/dist`；项目/模型/设置保留在 userData。
- **仅重置数据**：退出应用后删除 `<workspace>`（先备份 `models/rvc`、`projects`）；重开应用按首次启动引导重新安装运行环境/下载模型（`engines/` 可按需保留）。
- **只卸载运行环境**：删除 `<userData>/engines/`（或 dev `engines/`）；模型仍在 `<workspace>/models/`，重装运行环境后可用。
- **升级**：安装新版本应用包即可；`<userData>`（项目/模型/设置/训练集）与 `engines/` 默认保留沿用；若探测异常到设置页刷新/重检或重装运行环境。
- **空间参考**：Electron 应用约 265 MB（解包；dmg 约 126MB、zip 约 112MB）；运行环境 + 模型约数 GB；每首歌 stems/导出约 100–500 MB；每个训练模型约 121 MB（10 轮/2 保存点）至 350 MB+（60 轮/6 保存点）；训练集按素材；工具输出/临时项目/缓存会累积，建议按上表定期清理。

> 提示：以上清理动作都不会自动删掉「你没打算删的东西」——删除项目不删模型/训练集/工具输出；删除模型不删训练集/项目转换轨/工具输出；清理临时工具项目只删分离台临时项目。若不确定，先备份 `<workspace>`。

---

## 11. 常见问题（FAQ）

**安装 / 启动**

**Q1：macOS 提示「无法验证开发者」/「已损坏」？**
未签名构建：在「应用程序」右键应用 →「打开」→ 再点「打开」；或系统设置 → 隐私与安全性 → 仍要打开；或 `xattr -dr com.apple.quarantine "/Applications/MusicCover Studio.app"`。提示已损坏多为下载/解压不完整，重新下载。

**Q2：Windows 能用吗？**
安装包/脚本/CI 已提供但**未实机验证**；自绘窗口按钮、PowerShell 脚本、CUDA/CPU、路径/杀软等可能有问题；遇问题保留 `%APPDATA%\MusicCover Studio\logs\` 反馈。首次使用可能需 `-ExecutionPolicy Bypass`。

**Q3：双击应用没新开窗口？**
单实例：第二次启动会聚焦已有窗口，不会开第二个；请切到已打开窗口。

**Q4：启动慢/白屏？**
首次启动探测环境/懒启动后端需几秒；若持续白屏看 `userData/logs/{electron,python,setup}.log` 并重启；源码模式确认 `web/dist` 已构建（`npm run build:web`）且 `npm run electron:dev` 正常；`ELECTRON_RUN_AS_NODE` 环境请用 `npm run electron:dev`/启动脚本（会自动清除）。

**Q5：能装到别的磁盘/目录吗？**
Windows 安装器可选目录；macOS 拖到「应用程序」。数据（userData）默认在用户目录，可用 `--data-dir`/`--user-data-dir`/`--engines-dir` 或环境变量改（见 §6.1）；源码版可改 `engines/`/`workspace/`。

**运行环境 / 模型**

**Q6：首页提示「运行环境尚未安装」/ Python 未找到？**
到「设置 → 运行环境」点「安装/修复运行环境」（约 10–40 分钟；保持应用开启、不要关窗；完成后自动重连；不行点刷新/重启）；日志 `userData/logs/setup.log`；仍失败看 §3.3/§4.2 手动安装。

**Q7：安装运行环境失败？**
看日志尾部：常见为网络（设代理/镜像，见 §8）、磁盘不足、权限、git clone Applio 失败、uv 下载 Python 失败（可设 `MUSIC_COVER_PYTHON_VERSION=/path/to/python3.12`）。重试或手动按 §3.3/§4.2。

**Q8：「缺失依赖」是什么？下载多久？**
UVR 分离模型、RVC 预训练、多人声离线模型等（完整约 1.5 GB）；设置 →「缺失依赖（N 项）」→「一键下载全部（N 项）」；完成后自动重检。可只下所需项。

**Q9：装完运行环境还要装模型吗？**
要。两步：运行环境（Python/引擎）与模型（资源）；都完成后状态才「全部就绪」。**v0.2.3 起「安装/修复运行环境」会自动同时下载缺失模型（约 1.5 GB）**；模型下载失败**不中止安装**（运行环境仍成功、退出码 0；状态 `未全部完成（可在应用「设置 → 缺失依赖」一键重试）`），可在「设置 → 缺失依赖」或提示框「一键下载缺失依赖（约 X MB）」重试（支持重试/断点续传/国内镜像回退；见 §5.2/§5.3、[RELEASE_NOTES_v0.2.3.md](RELEASE_NOTES_v0.2.3.md) §6）。旧版/手动命令行：安装后另点「一键下载全部」，失败看失败项重试或按 §6.4 手动放。

**Q10：下载/安装中断了？**
切页不影响；关闭应用会中断（运行任务时别关）；重开后重试；模型下载失败项可单独重试；已完成的运行环境/模型不受影响。

**Q11：FFmpeg 没装/MP3 导出失败？**
FFmpeg 不在自动安装范围；mac `brew install ffmpeg`、Windows `winget install Gyan.FFmpeg`（或手动下载并设置路径）。没有 FFmpeg 时可先导出 WAV；装好后在设置页确认 `ffmpeg` 路径。

**打包 / 分发**

**Q12：`npm run dist:mac` 报 `Unknown argument: .../electron-builder`？**
在 Electron-as-Node 环境（IDE/DSH 内置 Node）直接跑 electron-builder 会触发 yargs 问题；请用 `npm run dist:*`（已走 `scripts/run_electron_builder.mjs` 自动切换真实 Node/bun；`MUSIC_COVER_NODE` 可指定 Node）。不要直接 `npx electron-builder`。

**Q12a：`--debug` 启动报 `DEP0062: node --debug ... invalid` 并退出（code 9）？**
Electron/Node 自身把 `--debug` 当已废弃的 node 参数拒绝。用 `npm run electron:dev -- --debug` 或 `scripts/start_*.{command,bat}`/`dev_run_macos.sh`（会自动映射为 `--mc-debug`）；直接执行 Electron 二进制请用 `--mc-debug`，或设 `MUSIC_COVER_DEBUG=1`。

**Q12b：`electron-builder` 的 DMG 阶段卡住/长时间不动？**
其原生 dmg 目标会从 GitHub 下载 `dmgbuild` bundle，受限网络下可能挂住；`npm run dist:mac` 默认改为「electron-builder 出 zip + `scripts/make_dmg.sh`（hdiutil）出 dmg」，无需该下载。若只需 zip：`npm run dist:mac:zip`；已有 `.app` 时：`npm run make:dmg`。

**Q13：打包成功但找不到产物？**
看 `release/`（`MusicCover Studio-0.2.2-arm64.dmg`/`.zip`、`release/mac-arm64/MusicCover Studio.app`、`release/win-unpacked/`）；`release/` 已 gitignore。首次打包需下载 Electron（可设 `ELECTRON_MIRROR`）。GitHub Release 上的附件名为 `MusicCover.Studio-0.2.2-…`（空格→点），共 6 个。

**Q14：打包版第一次打开提示缺 Python/运行环境？**
正常：安装包不含运行环境与模型；按首页/设置引导装运行环境+下模型（写到 `<userData>/engines` 与 `<userData>/workspace`）。

**Q15：升级/重装会丢项目/模型吗？**
安装包版 `userData` 保留；覆盖安装/升级应用不会删数据。Windows 卸载不删 userData（默认）；彻底清理需手动删（§10.3）。源码版数据在仓库 `workspace/`/`engines/`（更新代码保留）。

**数据 / 清理 / 其他**

**Q16：怎么备份/迁移？**
备份 `<workspace>`（项目/模型/训练集/设置）；换机路径变化用「设置 → 高级路径」或自动探测；`engines/` 不跨平台拷（可重装）；模型可重下或拷 `workspace/models/rvc`。

**Q17：导入模型怎么放？手动放目录可以吗？**
推荐应用内「导入模型」；也可放 `<workspace>/models/rvc/<模型名>/`（推理 `.pth` + 可选 `.index`）后刷新；同名不可覆盖；`G_*`/`D_*` 不能导入；只导入本人/已授权模型。

**Q18：为什么关窗后任务/训练中断了？**
Electron 关闭窗口即退出应用（macOS 也如此），会终止 Python/UVR/Applio/安装子进程以清理资源；已完成产物/保存点保留，未完成任务需重来；运行任务时请勿关闭。详细见 ELECTRON §11。

**Q19：能同时开多个实例 / 并行训练吗？**
默认单实例（按 userData）；重复启动聚焦已有窗口。多实例/跨进程同时跑 RVC 训练/推理可能卡死（MPS 并发）；同一数据目录请只开一个，重任务串行。

**Q21：v0.2.2 的波形拖动、透亮度/干湿度在哪、怎么用？**
- **波形拖动**：在项目分轨/转换轨/结果卡片、音色转换页的源人声/转换轨、混音台通道波形与 transport 进度条上**直接按下并拖动**即可定位；预览卡片按下会暂停、松开后从落点播放（未加载则加载后播放）；混音台播放中拖动实时 seek、不停播。键盘 ←/→、Home/End 仍可用。详见 [RELEASE_NOTES_v0.2.2.md](RELEASE_NOTES_v0.2.2.md)。
- **透亮度/干湿度**：混音台每个音轨通道条（非 Master）新增两项「音色」控制——透亮度（-12…+12 dB，高架 3200 Hz）与干湿度（0–100%，确定性卷积混响）；拖动即时生效、不重启播放；「重置」同时还原音量/声像/透亮度/干湿度；导出与试听使用同一配方，旧数据默认 0（与旧版输出逐位一致）。它们是经典 DSP 音色处理，不是 AI 音质修复，建议 A/B 试听。

**Q22：从 v0.2.1 升级到 v0.2.2 要注意什么？**
直接安装 v0.2.2 覆盖应用即可；项目/模型/训练集/设置/运行环境默认保留沿用（无需迁移）。旧项目、旧工具输出、旧 API 调用（不带 `brightness_db`/`wet`）行为不变；`export_mix` 返回结构不变。详见 [RELEASE_NOTES_v0.2.2.md](RELEASE_NOTES_v0.2.2.md)「兼容性与升级」。

**Q23：v0.2.3 在哪里下载？**
**v0.2.3 曾于 2026-12-29 发布（上一版本，历史）**：从 GitHub Release v0.2.3（https://github.com/Naiteiy/music-cover/releases/tag/v0.2.3）下载 6 个 CI 附件——`MusicCover.Studio-0.2.3-arm64.dmg`、`-arm64.zip`、`-x64.dmg`、`-x64.zip`、`-x64-setup.exe`、`-x64-win.zip`（bytes/SHA-256/校验见 [RELEASE_NOTES_v0.2.3.md](RELEASE_NOTES_v0.2.3.md)「下载与校验」；x64 与 Windows 为 CI 构建、未实机）。v0.2.2 为上一版本（Release v0.2.2 历史）；旧本地候选/旧包仅作废历史。

**Q24：v0.2.5 新特性在哪看？**
见 [RELEASE_NOTES_v0.2.5.md](RELEASE_NOTES_v0.2.5.md)（已发布 v0.2.5 更新日志）与 [v0.2.3 发布说明](RELEASE_NOTES_v0.2.3.md)（已发布 v0.2.3）与 [docs/QUICKSTART.md](QUICKSTART.md)、[docs/PRODUCT.md](PRODUCT.md)、[docs/ACCEPTANCE.md](ACCEPTANCE.md) 的 v0.2.3 章节：项目页进度合并（顶部单条可点击阶段进度）、混音台 Master/主音量上移、每轨 **10 段图示均衡器**（「EQ」按钮 → 点击打开面板；10 段 32Hz–16kHz ±12 dB、RBJ peaking Q=1.41；「清晰去闷」预设 + 重置/完成）、转换「清晰人声（去闷/提亮，实验性）」`de_muffle` 与「清晰（去闷）」预设（两预设 `protect` 均为 **0.33**：RVC 官方语义 0.5=关闭保护、数值越低保护越强）、底栏摘要精简；"假"感成因与排查见 [docs/DE_FAKE.md](DE_FAKE.md)。均为确定性 DSP/参数选项，**不是 AI 音质修复或修音**，不承诺“一键变真人”。

**Q25：issue #1（安装后一直提示缺少 RVC 预训练资源）修了吗？**
已修并随 **v0.2.3** 发布（2026-12-29；**`Refs #1`，不自动关闭 issue**——issue 保持 open 待反馈者验证）。根因是旧版 `run_setup` 只装引擎不下载约 1.5 GB 模型、RVC 预训练走 HF Xet 国内易失败、提示框无直接入口、可选 `swift.onnx` 拖累必需下载。v0.2.3 起：「安装/修复运行环境」**默认同时下载缺失模型**（mac `--with-models` / win `-WithModels`；约 1.5 GB，RVC 预训练约 780 MB）；**模型下载失败不中止安装**（运行环境仍成功、退出码 0；状态 `未全部完成（可在应用「设置 → 缺失依赖」一键重试）`）；设置页提示框新增「一键下载缺失依赖（约 X MB）」；下载支持重试/断点续传/国内镜像回退。**v0.2.2 用户临时解法**：设置 → 缺失依赖 → 一键下载（或设代理后 `scripts/download_models.py`）。详见 [RELEASE_NOTES_v0.2.3.md](RELEASE_NOTES_v0.2.3.md) §6。

**Q26：安装/修复运行环境时模型下载失败怎么办？国内网络能行吗？**
不需要重装：运行环境本身已安装成功（退出码 0），日志/汇总里的「模型」状态会写「未全部完成（可在应用「设置 → 缺失依赖」一键重试）」；到「设置」页点「一键下载缺失依赖（约 X MB）」重试即可（支持重试/断点续传；RVC 预训练会按 `hf-mirror → ModelScope 国内镜像 → HuggingFace` 回退）。也可设代理（`HTTPS_PROXY`）后重跑安装或 `scripts/download_models.py`。**不承诺所有网络环境一次成功**；镜像可用性/速度随地区/时间变化。`swift.onnx` 为可选资源，不影响必需下载与 RVC 就绪。

**Q27：v0.2.7 在哪里下载？**
**v0.2.7 已发布（2026-12-30）**：从 GitHub Release v0.2.7（https://github.com/Naiteiy/music-cover/releases/tag/v0.2.7）下载 6 个 CI 附件——`MusicCover.Studio-0.2.7-arm64.dmg`、`-arm64.zip`、`-x64.dmg`、`-x64.zip`、`-x64-setup.exe`、`-x64-win.zip`（bytes/SHA-256/校验见 [RELEASE_NOTES_v0.2.7.md](RELEASE_NOTES_v0.2.7.md)「下载与校验」；x64 与 Windows 为 CI 构建、未实机）。v0.2.6 为上一版本（Release v0.2.6 历史）；v0.2.4 本地候选未单独发布/作废；旧本地验证包仅作废历史。

**Q28：为什么有的项目没有专辑封面？**
v0.2.4 起（v0.2.5 包含），导入歌曲时**只读取文件内嵌封面**（MP3 ID3v2 APIC/PIC、FLAC PICTURE、M4A/MP4 covr、NCM 解密后内嵌；可选 ffmpeg 回退；≤约 8 MB + magic 校验）。**无内嵌封面（Ogg/WAV/部分 MP3）不显示封面**（不渲染占位、不阻塞导入、不报错）；**不联网抓取**；损坏/伪造/过大忽略；历史项目（v0.2.3 及以前导入）不自动补封面；项目列表卡片本轮不强制显示封面。详见 [RELEASE_NOTES_v0.2.4.md](RELEASE_NOTES_v0.2.4.md) §1。

**Q29：音量滑块为什么变成 -24…+24 dB 了？0 dB 在哪里？**
v0.2.5 起，每轨「响度」与 Master「主音量」滑块改为对称 **-24…+24 dB**（步 0.5），**默认 0 dB、滑块位于正中**（一半负、一半正；向右推可到 +24 dB≈15.85×，向左到 -24 dB≈0.063×）；从 0 dB 中心到当前滑块位置高亮（中点填充），轨道 50% 处有 0 dB 中心刻度；旧 `-60…+6 dB` 当前文案已移除。**大幅提升（尤其接近 +24 dB）可能削波**：后端保留硬限幅 ±1 与告警；**默认 0 dB 导出仍逐位一致**；旧项目/设置中的增益按新范围 clamp 到 `-24…+24`（低于 -24 的旧负增益夹到 -24 dB）。详见 [RELEASE_NOTES_v0.2.5.md](RELEASE_NOTES_v0.2.5.md) §2。

**Q30：怎么把界面切换成英文？**
v0.2.6 起（已发布）：**设置 → 界面语言**（`settings-language`）选 **English** → 自动保存（`settings.language`）并刷新界面 → 重启后保持英文；要切回中文选 **简体中文** 即可。默认仍简体中文。英文模式只翻译界面与后端可见消息；项目名/歌名/模型名/文件名/原始日志/品牌与技术名（MusicCover Studio、UVR、RVC、Applio、rmvpe 等）保持原样；未覆盖的稀有错误可能回退中文（见 `docs/I18N_BACKEND.md` 与 QA §0.3h）。详见 [RELEASE_NOTES_v0.2.6.md](RELEASE_NOTES_v0.2.6.md) 与 [I18N.md](I18N.md)。

**Q31：下载后提示「已损坏，无法移到废纸篓」怎么办？**
v0.2.6 及更早：外层 `.app` 未完整签名，浏览器下载后 Gatekeeper 可能误报「已损坏」——先升级 **v0.2.7**（macOS ad-hoc 深度签名，正常不再出现）；如仍用旧版，可终端执行 `xattr -dr com.apple.quarantine "/Applications/MusicCover Studio.app"` 后再打开。**v0.2.7 起（当前已发布）**：首次打开若被拦截，请到 **系统设置 → 隐私与安全性 → 「仍要打开」**（管理员认证；用户侧已确认成功），或双击 DMG 内 `Open MusicCover Studio.command`（已装旧版会提示替换、保留数据）；**切勿点「移到废纸篓」**——文件并未损坏；若 v0.2.7 仍提示已损坏，先核对 Release 页 SHA-256 并重新下载（多为下载不完整）。详见 [RELEASE_NOTES_v0.2.7.md](RELEASE_NOTES_v0.2.7.md) 与 DMG 内 `FIRST LAUNCH.txt`。

**Q20：数据会上传吗？**
不会。全部本机处理；仅安装运行环境/下载模型/打开文档链接时联网；无遥测。

---

## 12. 已验证 / 未验证 / 已知限制

### 12.1 已验证（macOS Apple Silicon 实机，2026-12-27 ~ 2026-12-28）

- **v0.2.7 发布（2026-12-30；tag `v0.2.7`→`1bfbe2f`；CI run 52758659433；Release 6 附件）**：CI 产物由 GitHub Actions 在 `macos-15-intel` + `windows-latest` 构建并自动发布（https://github.com/Naiteiy/music-cover/releases/tag/v0.2.7；2026-12-30T13:30:05Z / 本地 21:30:05；Latest / 非 draft / 非 prerelease；Windows 3m56s + macOS 7m08s + Publish 1m24s；新 verify 步骤通过）；**CI arm64 dmg 冒烟**：dmg sha=`28bfc763…`=digest→挂载/helper 755+guide 644/DMG app verify PASS/首启 13/13/EN 两阶段/9 路由 CJK=0/1280+1440/混音 5 轨/**运行后 verify 仍 PASS & `__pycache__`=0**/helper 旧 0.2.6→0.2.7 替换+清 quarantine/退出清理无残留；x64/win 静态（未实机）；发布前本地验证：helper T1–T6、`test_macos_signing` 18/18（11.785s）、`test_packaging` 13/13（QA 独占 56.414s）；**旧本地验证包已移出 `release/` 至 `/tmp/mc-obsolete-release-v027/` 作废**；Issue #1 修复随 v0.2.3 保留（`Refs #1`，issue 保持 open/comments 2）；QA/REVIEW 证据：QA v0.2.7 终稿 `docs/QA_REPORT.md` §0.3j 361,351 B/21:17:14（`ui_electron_report.json` 987,832 B/21:17:20：1433/1433、0 failed/0 errors、41 图、quality 37/41；`version=0.2.7 LOCAL CANDIDATE`；`test_macos_signing` 18/18 7.708s；`test_packaging` 13/13 独占 56.414s；DMG/zip/helper/运行后 0 pyc & verify rc=0）；devmgr `docs/REVIEW.md` 第十三部分。
- **v0.2.6 发布（2026-12-30；已获用户明确授权）**：main 提交 `e72fb89` → tag `v0.2.6`（annotated `6e642d5d…`；`Refs #1`）；CI run **52712337146**（Windows 2m19s + macOS 5m20s + Publish 51s）→ **Release v0.2.6**（https://github.com/Naiteiy/music-cover/releases/tag/v0.2.6；2026-12-30T08:42:16Z / 本地 16:42:16；Latest / 非 draft / 非 prerelease；6 附件）；CI arm64 dmg 冒烟与下载校验见 `docs/RELEASE_NOTES_v0.2.6.md`；**issue #1 保持 open**（`Refs #1` 不自动关闭）；`v0.2.5` tag/Release 未动；v0.2.4 本地候选未单独发布/作废。
- **v0.2.5 发布（2026-12-30；tag `v0.2.5`→`709bd58`；CI run 52660737328；Release 6 附件）**：CI 产物由 GitHub Actions 在 `macos-15-intel` + `windows-latest` 构建并自动发布（https://github.com/Naiteiy/music-cover/releases/tag/v0.2.5；2026-12-30T02:18:47Z（本地 2026-12-30 10:18:47 +08:00）；Latest / 非 draft / 非 prerelease）；CI arm64 dmg 冒烟：本机对 CI Release 的 `MusicCover.Studio-0.2.5-arm64.dmg`（**131,837,718 B**；sha256 `da4100717d226900a576a4aeab71d864c48ced58dd4879dfb2628fbc26e4e026`，与 GitHub Release digest 一致）与 `MusicCover.Studio-0.2.5-arm64.zip`（**117,835,576 B**；sha256 `95cea69a6d73f9ff5a032d05bea458b682ae184ab0e63ffc59c61d3b90232c4c`，=digest）做了发布后冒烟：下载→校验→DMG 只读挂载成功（含 app + `/Applications` 软链）→拷出 app→`--app-version`=`MusicCover Studio 0.2.5`；Info.plist 0.2.5 / Name=DisplayName=Executable=MusicCover Studio / bundleID `com.naiteiy.musiccover`；app 内 dist=`index-By9gFPof.js`（`49bc2798…`；455,263 B）+`style-BKblF6Mf.css`（`cbd399a8…`；150,894 B）+index `bd00969d…`=仓库冻结版；zip 解压→`MusicCover Studio 0.2.5`、dist 同 hash；`icon.icns`=`build/icon.icns`（`876f3488…`）；包内 `electron/main.js`、`electron/preload.js`、`backend/covers.py`/`bridge.py`/`rpc_server.py`/`separation.py`/`config.py`、`scripts/setup_macos.sh` 与仓库**逐文件同 hash**；bundle `vol-zero-tick`=4、`vol-end`=8、`mixer-clip-hint`=1、`fill-lo`=2、`fill-hi`=2、`v0.2.5`=1、`project-cover`=1、`project_cover`=3、`master-summary`=1、`pc-del`=0、旧 `min="-60"`=0；`--print-runtime --no-python`（空 engines→`python_found:false`、app_dir 在 .app 内）；无 Python 首启 `tests/electron_firstrun.js` **13/13**、无 JS 错误；真实桥接 UI（1280×800）：7 路由无 JS 错误/无横向溢出、`get_state().version=0.2.5`、`appName/menuFirstLabel=MusicCover Studio`、`zoomFactor=1`；**真实 5 轨（庐州月副本）**：左列 `.tr-left` **192（1280 宽）/ 197（1440 宽）**、波形内容（skeleton/canvas）**786（1280 宽）/ 941（1440 宽）**（`.tr-right` 列 796/951）；5 轨行高 **122**/Master **122**；`特效` 67×26 / `EQ` 34×26 / `重置` 40×26 无重叠/无截断/`fxEdgeGap=4`；5 轨+Master 滑块 `-24/24/0.5/0`、`0.0 dB`、fill 50/50、`vol-zero-tick`×6、端点 `-24/+24`；+24→`+24.0 dB`/fill 50→100/`mixer-clip-hint` 出现（+12 无、+13 有、回 0 消失）；-24→`-24.0 dB`/fill 0→50；回 0→`0.0 dB`/50/50；`master-summary`「导出格式 WAV·参与导出 2 / 5 条 保存至 项目 exports」；无横滚；退出清理无 rpc 残留（`new_rpc_after_exit=[]`）。x64 dmg/zip / win setup/zip 仅 CI 构建与 Release 元数据静态核对（digest/bytes），**未实机运行**。；发布前本地验证：发布前本地冒烟/真实 5 轨探针通过（详见 §7.7 与 `docs/RELEASE_NOTES_v0.2.5.md`）；**旧 0.2.4/0.2.5 本地验证包已移出 `release/` 作废**（`/tmp/mc-obsolete-release-v024/`、`/tmp/mc-obsolete-release-v025/`）；Issue #1 修复随 v0.2.3 保留（`Refs #1`，issue 保持 open）；QA/REVIEW 证据：QA §0.3f 终稿（`QA_REPORT.md` 292,746 B/09:29:32；1189/1189/0 failed/35 图）+ QA §0.3g 发布验收 + devmgr 独立复核；详见 `docs/RELEASE_NOTES_v0.2.5.md` 与 `docs/QA_REPORT.md`。。
- **v0.2.5 发布前本地验证（历史；2026-12-30；本地 main 基线 `cab9275`）**：DMG 只读挂载→拷出 app→`--app-version`=`MusicCover Studio 0.2.5`；`--print-runtime --no-python`（空 engines→`python_found:false`、app_dir 在 .app 内）；zip 解压→`MusicCover Studio 0.2.5`；无 Python 首启 `tests/electron_firstrun.js` **13/13**、无 JS 错误；真实桥接 UI（1280 宽）×800：7 路由无 JS 错误/无横向溢出；`get_state().version=0.2.5`；`info()`：appName=`MusicCover Studio`、appVersion=0.2.5、packaged=true、menuFirstLabel=`MusicCover Studio`、zoomFactor=1、inner=1280×800；**包内核对**：app 内 `electron/main.js`/`preload.js`、`backend/covers.py`/`bridge.py`/`rpc_server.py`/`separation.py`/`config.py`、`scripts/setup_macos.sh` 与仓库**逐文件同 hash**；`icon.icns`=`876f3488…`；dist=`index-By9gFPof.js`（`49bc2798…`；455,263 B）+`style-BKblF6Mf.css`（`cbd399a8…`；150,894 B）+index `bd00969d…`；bundle `vol-zero-tick`=4、`vol-end`=8、`mixer-clip-hint`=1、`fill-lo`=2、`fill-hi`=2、`v0.2.5`=1、`project-cover`=1、`project_cover`=3、`master-summary`=1、`pc-del`=0、旧 `min="-60"`=0；**真实项目副本实测（庐州月 5 轨+Master；1280×900/1440×900）**：① 左列 `.tr-left` **192px（1280 宽） / 197px（1440 宽）**；波形内容（skeleton/canvas）**786px（1280 宽） / 941px（1440 宽）**（`.tr-right` 列 796/951；行宽 1005/1158；行高全 **122px**、Master **122px**）；② 操作行 `特效` 67×26 / `EQ` 34×26 / `重置` 40×26：两两**不重叠**、无截断、距列边 **4px**（`fxEdgeGap=4`）；③ 每轨与 Master 滑块：`min=-24`、`max=24`、`step=0.5`、默认 `value=0`、显示 `0.0 dB`、`--fill-lo/--fill-hi`=`50%/50%`；`vol-zero-tick`×6、端点 `-24`/`+24`；`title`/aria=`-24…+24 dB（0 dB 居中）…`；④ 交互：设 **+24** → `+24.0 dB`、fill `50%→100%`、`mixer-clip-hint` 出现（「已大幅提升（> +12 dB），可能削波…」）；**+12** 不出现、**+13** 出现；设 **-24** → `-24.0 dB`、fill `0%→50%`；回 **0** → `0.0 dB`、`50%/50%`、提示消失；⑤ `master-summary`=「导出格式 WAV·参与导出 2 / 5 条 保存至 项目 exports」；无横滚；旧 `-60/+6` 文本=0；⑥ 退出清理：带真实 Python 运行 6s 后退出→运行中 rpc PID 消失、无新增残留（`new_rpc_after_exit=[]`）。；构建：本地 `npm run dist:mac`（`2026-12-30 09:06–09:08`，dist=`index-By9gFPof.js`/`style-BKblF6Mf.css`，app 内同 hash）；本地包 dmg `131,854,069 B / 126 MiB` / sha256 `080dfe0324ac06161b973768e2ec73a0e2ffae846b1fb7498ee4fd45d27677c1`、zip `117,832,576 B / 112 MiB` / sha256 `eacfbb3f39aa6edb436f43b42c32e355c7361ba9dc9675b2cf7247deb17821c8`；**无 CI/tag/Release/下载**；当前已发布仍 v0.2.3（下载以 Release v0.2.3 CI 6 附件为准）；**旧 v0.2.4 本地候选包已移出 `release/` 作废**；新特性/边界见 `docs/RELEASE_NOTES_v0.2.5.md`；QA/REVIEW 结果：QA v0.2.5 终稿（`docs/QA_REPORT.md` §0.3f，09:23，290,872 B）：`ui_electron_report.json` **1189/1189 / 0 failed / 0 errors / 35 图 / shot_quality 31/35**；`v025` **PASS**（80.25s，8 次真实导出 + Python RMS/削波分析）；`flow`/`layout`/`interact`/`v023`/`v024`/`desktop`/`packaged` 全 PASS；`test_packaging` **13/13**（20.528s）；`test_v025_gain_indep_qa` 6/6、`test_mixer` 23/23、`test_v023_eq` 7/7、`test_covers_v024` 11/11、`v02_*`、`test_scripts` 9/9、`test_state` 5/5、`test_downloads_v023` 14/14、`v02_visual` 7/7、`test_v021_assets` 5/5；真实导出：+24 dB → `exports/mix_20261230_091054.wav`（日志 `增益 +24.0 dB`；峰值 14.139 / 14,148,959 采样削波告警，硬限幅 ±1、导出成功）、全 0 dB → `exports/mix_20261230_091057.wav`（`增益 +0.0 dB`/`主增益 +0.0 dB`；默认混音峰值 1.284 → 661 采样自然告警，既有行为）；frontend mock **70** + 真实 Electron **40** PASS；**devmgr 独立复核**：dmg 131,854,069 B/`080dfe03…`、zip 117,832,576 B/`eacfbb3f…`、dmg 挂载+zip 解压 app 内 dist=`By9gFPof`/`BKblF6Mf`/`bd00969d…`、app 内 `covers`/`bridge`/`rpc_server`/`separation`/`config`/`main`/`preload`/`setup_macos` 同 repo、plist/`--app-version` **0.2.5**、icon `876f3488…`、bundle markers（`vol-zero-tick`=4/`vol-end`=8/`mixer-clip-hint`=1/`fill-lo`=2/`fill-hi`=2/`v0.2.5`=1/`pc-del`=0/旧 `min=-60`=0）、`--print-runtime --no-python`、包内 firstrun 13/13、`test_packaging` 独立 **13/13**（23.331s）；`docs/REVIEW.md` 第十部分已签（2026-12-30 09:40，v0.2.5 本地候选、未发布 → 通过）；旧 0.2.4 本地包 `/tmp/mc-obsolete-release-v024/` 作废、`release/` 仅 0.2.5、当前已发布仍 v0.2.3。。
- **v0.2.4 本地候选（未单独发布；已并入 v0.2.5；作废/历史；2026-12-29；本地 commit 基线 `72a8386` + 工作区）**：DMG 只读挂载→拷出 app→`--app-version`=`MusicCover Studio 0.2.4`；`--print-runtime --no-python`（空 engines→`python_found:false`、app_dir 在 .app 内）；zip 解压→`MusicCover Studio 0.2.4`；无 Python 首启 `tests/electron_firstrun.js` **13/13**、无 JS 错误；真实桥接 UI（1280 宽）×800：7 路由无 JS 错误/无横向溢出；`get_state().version=0.2.4`；`info()`：appName=`MusicCover Studio`、appVersion=0.2.4、packaged=true、menuFirstLabel=`MusicCover Studio`、zoomFactor=1、inner=1280×800；**包内核对**：app 内 `electron/main.js`、`electron/preload.js`、`backend/covers.py`、`backend/bridge.py`、`backend/rpc_server.py`、`backend/separation.py`、`scripts/setup_macos.sh` 与仓库**逐文件同 hash**；`project_cover` 在 app 内 `bridge.py`/`rpc_server.py`；bundle 含 `project-cover`=1、`project_cover`=3、`master-summary`=1、`tr-ops-row`=2、`pd-actions-sep`=1、`v0.2.4`=1，**旧浮动删除 `pc-del`=0**；**真实项目副本实测（1280×800，2 个项目）**：① 有封面项目（`p_0612ef41` 庐州月；副本注入 `cover.png` + `source.cover`，走真实 `project_cover` RPC）→ 头部 `[data-testid="project-cover"]` 显示：`alt=专辑封面`、`src=data:image/png;base64,…`、natural 1024×1024、rect **84×84**（x253,y171）；与头部 4 按钮（在文件夹中显示/去混音台/导出/删除）**无重叠**（`coverOverlapsButtons=false`）；`pd-actions-sep`×1；切到分离/混音阶段封面保持；无横向溢出；② 无封面项目（`p_c01de1ca`）→ `project-cover` 数量 **0**（不渲染占位/无元素）、`pd-info` 从 x=253 起、头部按钮无重叠、无横向溢出；③ **混音台 5 轨 + Master**：5 个轨道行高 **122px**、`master-row` 高 **122px**（等高）；`tr-ops-row` 存在；首轨按钮 rect：`特效` 67×26、`EQ` 34×26、`重置` 40×26（y754–780），两两**无重叠**、文字无截断（`truncFx/Eq/Reset=false`）；`master-summary`=「导出格式 WAV·参与导出 2 / 5 条 保存至 项目 exports」；`mixer-eq-toggle` 默认折叠、无横向溢出；④ 项目列表：`pc-del`=0（无浮动删除）、卡片 2 个、底部操作行「删除」按钮保留（2）、无横向溢出；⑤ 退出清理：带真实 Python 运行 6s 后退出，运行中 rpc_server PID 消失、无新增残留（`new_rpc_after_exit=[]`）。；构建：本地 `npm run dist:mac`（`2026-12-29 23:27–23:28`，dist=`index-DVOIXPZp.js`/`style-_R7jem13.css`，app 内同 hash）；本地包 dmg `131,875,243 B / 126 MiB` / sha256 `b7855fb33c441d65abaa98405c167ff4a82afbf14526f6ef5ee594f5cbe2c2e7`、zip `117,821,123 B / 112 MiB` / sha256 `a0a0c7fdd0f2269c279edb14e1bd8ff89e1d0d96c36a8fe02c5f46ff9025f134`；**无 CI/tag/Release/下载**；当前已发布仍 v0.2.3（下载以 Release v0.2.3 CI 6 附件为准）；**旧 v0.2.3 本地验证包已移出 `release/` 作废**；新特性/边界见 `docs/RELEASE_NOTES_v0.2.4.md`；QA/REVIEW 结果：QA v0.2.4 终稿（`docs/QA_REPORT.md` §0.3e，23:42，270,457 B）：`ui_electron_report.json` **1123 checks / 0 failed / 0 errors / 34 图 / shot_quality 30**；**`packaged` PASS**（firstrun_nopy 4.43s + real_env 10.3s；`12-setup-firstrun.png` 23:41 新包重拍）+ **`test_packaging` 13/13**（19.863s；新包 dmg 131,875,243 B/`b7855fb3…`、zip 117,821,123 B/`a0a0c7fd…`；DMG 挂载/拷出、zip、`--print-runtime --no-python`、无 Python 首启、真实窗口桥接、退出无残留）；Electron：`flow` 1058/1058、`layout` 1073/1073、`interact` 77/77、`v023` 74/74、`desktop` 5/5、**`v024` 34/34**（真实 import 带封面 mp3/flac/m4a/NCM→`cover.jpg` 262,429 B == 解密 APIC；`project-cover` 84×84/alt/三阶段保持；无封面/坏封面隐藏不崩；卡片无浮动删除+操作行 gap 7；头部 4 按钮 gap 8/8/23+分隔线；5 轨行高 122/Master 122、左列 243/232、波形 895/746、展开特效 +106、EQ 浮层 880×389）；后端：`test_covers_v024` 11/11、独立 7/7、`test_v023_eq` 7/7、`test_mixer` 20/20、`v022_dsp` 8/8、`v02_*`、`test_scripts`/`state`/`downloads_v023` 全 PASS；frontend mock **96** + 真实 Electron **42** PASS；测试侧修复（非产品）：interact 旧 tool 会话→fresh userdata、desktop 休眠→唤醒重拍 13/21、v024 脚本 `vol` 键、`project_cover` 入 API 白名单（28→29）、`test_v021_assets` 版本断言 0.2.4、报告累计重建（1055+68）→ 0 failed；**截图 34 张**：新增 `33-project-cover.png`（178,878 B/23:37，专辑封面）、`34-mixer-left-spacious.png`（363,476 B/23:38，混音台左列 4 行）；重拍 01–11/13/14/16/17/21–28/30/12；沿用 15/18/19/20/29/31/32（详见 QA §0.3e.4）；**devmgr 独立复核**：后端封面 **36/36**（MP3 v2.3/v2.4 APIC、v2.2 PIC、FLAC、M4A、真实 NCM 心安之地→`cover.jpg` 262,429 B、庐州月无封面；type3 优先/type0 回退；无封面/垃圾/>8MB/截断/坏 magic→None；`save_cover` 原子/清旧扩展名；真实 import→`source.cover`+日志+回滚；`project_cover` 无封面/无效/越界/symlink/扩展名冒充/超限全空；`get_state`/`get_project` 无 base64；删项目清 cover；真实 stdio RPC 白名单实测 PNG 6349B/NCM JPEG 262,429B/无封面空/坏 magic 隐藏）；真实 Electron 1280 **44/44**；包独立复核（dmg/zip/dist/文件同 hash/plist/`--app-version` 0.2.4/icon/bundle markers/`--print-runtime --no-python`/包内 firstrun 13/13）与 `test_packaging` 独立 **13/13**（20.025s）；`test_pipeline --skip-uvr` 191；详见 `docs/REVIEW.md` 第九部分（v0.2.4 本地候选）。。
- **v0.2.3 发布（2026-12-29；tag `v0.2.3`→`34dd1f1`；CI run 52429843988；Release 6 附件）**：CI 产物由 GitHub Actions 在 `macos-15-intel` + `windows-latest` 构建并自动发布（https://github.com/Naiteiy/music-cover/releases/tag/v0.2.3）；CI arm64 dmg 冒烟：本机对 CI Release 的 `MusicCover.Studio-0.2.3-arm64.dmg`（**131,819,071 B**；sha256 `e841ff371474d1008aba2aed08301fa9f9505d6c6021407b16e42c3b39326d1f`，与 GitHub Release digest 一致）做了发布后冒烟：下载→校验→只读挂载成功（含 app + `/Applications` 软链）→拷出 app→`--app-version`=`MusicCover Studio 0.2.3`；Info.plist 0.2.3 / Name=DisplayName=Executable=MusicCover Studio / bundleID `com.naiteiy.musiccover`；app 内 dist=`index-yOEpaKbd.js`（`55995a24…`）+`style-BqPuBp_R.css`（`582ede41…`）=仓库冻结版；`icon.icns`=`build/icon.icns`（`876f3488…`）；包内 `electron/main.js`、`scripts/setup_macos.sh`/`setup_windows.ps1`、`backend/downloads.py`、`backend/rvc.py` 与仓库**逐文件同 hash**；`--print-runtime --no-python`（空 engines→`python_found:false`、app_dir 在 .app 内）；无 Python 首启 `tests/electron_firstrun.js` **13/13**、无 JS 错误；真实桥接 UI（1280 宽）×800：7 路由无 JS 错误/无横向溢出、`get_state().version=0.2.3`、`appName/menuFirstLabel=MusicCover Studio`、`zoomFactor=1`；设置页 `setup-manual-command` = `bash "…/scripts/setup_macos.sh" --engines-dir "…/engines" --with-models`（含 `--with-models`）、设置页/首页含 `约 1.5 GB` 与「安装运行环境并下载模型」、`runtime-setup-run` 存在、无横向溢出（`--no-python` 下缺项提示框不显示属预期；真实缺 contentvec config→提示框一键下载由 QA `v023c` 24/24 覆盖）；带真实 Python 运行 6s 后退出：运行中 rpc_server PID 消失、无新增残留（退出清理正常）。x64 dmg / win 为 CI 构建、**未实机运行**。；发布前本地验证：DMG 只读挂载/拷出、zip 解压、`--print-runtime --no-python`、无 Python 首启 `tests/electron_firstrun.js` **13/13**、7 路由（1280 宽）×800 无 JS 错误/无横向溢出、设置页 `setup-manual-command` 含 `--with-models`、设置页/首页 `约 1.5 GB` 文案、包内 `electron/main.js`/`scripts/*`/`backend/downloads.py`/`rvc.py` 与仓库同 hash；本地验证包 dmg 131,848,584 B/`72a86953…`、zip 117,801,744 B/`3f7ceebd…`（仅历史，下载以 CI 6 附件为准）；**旧 3 段 EQ、旧 0.2.3b 10 段包（`CwewHTdc`/`CMcwKONn`、`82d34ce3…`/`eb51ed5c…`）与旧 v0.2.2 本地包作废**；Issue #1 修复随 v0.2.3 发布（`Refs #1`，issue 保持 open）；QA/REVIEW 证据：QA §0.3c **1055/1055/0 failed/32 图** + devmgr 独立复核（详见 `docs/QA_REPORT.md`/`docs/REVIEW.md`）。
- **v0.2.2（2026-12-28，已发布；main `edee1b8`，tag `v0.2.2`→`be582dd`，tag CI run 52319847533 全绿，Release 6 附件）**：`dist:mac` 重建 `release/MusicCover Studio-0.2.2-arm64.{dmg,zip}`（dmg 131,773,121 B / 126 MiB / sha256 `fc1dcea2d874d3be…`；zip 117,764,697 B / 112 MiB / sha256 `6909d83e76ec06a0…`；完整值见 §3.1 与 `RELEASE_NOTES_v0.2.2.md`）；app 内 dist=`index-Bx6pT2zf.js`+`style-Csk8zdlT.css` 与冻结前端一致、`icon.icns` 与 `build/icon.icns` 同 hash、Info.plist 0.2.2、`--app-version`=`MusicCover Studio 0.2.2`；DMG 只读挂载/拷出启动、zip 解压启动、无 Python 首启 13/13、1280×800 新布局（新建项目/分离台/音色转换/人声训练出现 `actionbar`+`action-primary` 与子页签；7 路由无 JS 错误/无横向溢出；底栏实测 68px/主按钮 42px/次按钮 36px/单行摘要/108px 留白；横向轨道行/特效折叠由 QA/devmgr/frontend 真实 Electron 验证）、`get_state().version=0.2.2`、菜单栏/About=`MusicCover Studio`；**CI 6 个 Release 附件大小/SHA-256 与 CI arm64 dmg 本机冒烟**（`0c01ff51…`，131,744,555 B；挂载/拷出/`--app-version`=0.2.2/dist=`Bx6pT2zf`/`Csk8zdlT`/icon=`build/icon.icns`/`--print-runtime --no-python`/无 Python 首启 13/13/退出无 rpc_server 残留）见 `docs/RELEASE_NOTES_v0.2.2.md`；新特性/布局/混音 DSP 的独立验收见 `docs/QA_REPORT.md` v0.2.2 与 `docs/REVIEW.md` v0.2.2。
- Electron dev 启动、窗口/自绘顶栏/单实例/退出清理、CLI（`--app-version`/`--print-runtime`/`--no-python`/`--test-js`/`--headless`/`--screenshot`/`--qa`/`--data-dir` 等）见 `docs/ELECTRON.md` §12。
- 历史（v0.2.1）：`dist:mac:dir` / `dist:mac`（v0.2.1 最终）：`.app`（265MB）、`zip`（112 MiB / 117,732,109 B）、`dmg`（126 MiB / 131,730,666 B，hdiutil；只读挂载验证 app + Applications 软链、挂载卷内 `--app-version`=0.2.1）；新极简图标（build/icon.* 与 app icon.icns 同 hash）；应用名/菜单栏/About/Info.plist（Name/DisplayName/Executable=MusicCover Studio、版本 0.2.1）；`--app-version`=`MusicCover Studio 0.2.1`；打包 app `__musicCoverQA.info()`：`appName=MusicCover Studio`、`appVersion=0.2.1`、`menuFirstLabel=MusicCover Studio`、`menuLabels=['MusicCover Studio','编辑','窗口','帮助']`；**dev**：About 面板应用名=MusicCover Studio、自定义菜单子项含「关于 MusicCover Studio…」，但系统菜单栏标题/Dock/切换器/进程名仍为 Electron（bundle 名限制；dev 实测为 `Electron 编辑 窗口 帮助`）；**打包 app**：系统菜单栏=`MusicCover Studio 编辑 窗口 帮助`（QA 已更新 `docs/screenshots/20-menubar-appname.png`（22:57）为打包 app 菜单栏截屏），`lsappinfo`=MusicCover Studio、bundleID `com.naiteiy.musiccover`，验收以打包 app 为准。
- 安装脚本/环境探测/模型下载/复用本机引擎与独立 workspace 场景（PM/QA 实测，见 `docs/QA_REPORT.md`、`docs/PRODUCT.md` §9）。
- RVC 模型导入（三入口/import_model/试听/转换/同名与坏文件拒绝）、Logic 风格界面/字体/通道条等：最终以 `docs/QA_REPORT.md` v0.2 与 `docs/PRODUCT.md` §9.1 为准（本文档随实测同步）。

### 12.2 未验证 / 风险（如实声明）

- **Windows 实机**：外壳/脚本/NSIS/zip/CI 仅静态审查与配置；首次实机可能有问题（PowerShell/路径/编码/CUDA/CPU/`taskkill`/杀软等）。
- **打包版从零安装运行环境**：网络/耗时/权限/中文路径/安装脚本在打包版内的完整流程未在空机器全量验证；引导/`run_setup` 状态机/失败路径按实现与 QA 覆盖记录。
- **GitHub Actions**：macOS/Windows 构建与 release job 已在 Actions 实跑成功（v0.2.1、v0.2.2 tag run 52319847533 全绿）；`v0.2.2` Release 已发布、6 附件齐全（arm64/x64 dmg+zip、win setup+zip；校验见 `RELEASE_NOTES_v0.2.2.md`）。Windows 产物由 CI 构建但未实机运行验证。
- **Linux**：源码理论可运行（frame:false + 自绘按钮），无安装包、未验证。
- **Intel Mac**：`dist:mac:x64` 未验证。
- **v0.2.7（已发布 2026-12-30）**：仅 macOS arm64 实机验证；**x64 macOS 与 Windows 为 CI 构建、未实机**；**未公证（ad-hoc）**：首次打开需系统设置「仍要打开」一次（用户侧已确认成功）或 helper/`xattr`；`spctl` 仍 `rejected`（预期）；不同 macOS 版本 Gatekeeper 文案/入口略有差异；**v0.2.6 旧版下载后仍可能「已损坏」**；helper 已装旧版会提示替换（旧版运行中需先 ⌘Q；同版本/旧源不替换）；helper 自身若被 Gatekeeper 拦截需右键→打开/允许一次；Windows 无行为变化、未实机；`test_packaging` 不可并发（测试环境）；无自动更新；其余同 v0.2.6。
- **v0.2.6（已发布 2026-12-30）**：仅 macOS arm64 实机验证；**x64 macOS 与 Windows 为 CI 构建、未实机**；仅支持简体中文/English；原始日志/用户数据/品牌技术名不译；未覆盖稀有错误可能回退中文；英文文案较长（1280/1440 已验，极窄窗口非本轮范围）；v0.2.5 的 ±24 dB 削波/封面仅内嵌等边界不变；回归以 QA v0.2.6 章节为准；QA v0.2.6 终稿（`docs/QA_REPORT.md` **§0.3h 331,733 B/16:23:30 + §0.3i 发布验收 344,722 B/16:51:54**；§0.3g/§0.3f/§0.3d 保留）：`ui_electron_report.json` **955,915 B/16:51:41**（`published_version=v0.2.6`、`release_v0_2_6_published`、`ci.v0_2_6`）：**1352 checks / 0 failed / 0 errors / 41 图 / shot_quality 37/41**（v0.2.5 基线 1189 − legacy flow 68 + v0.2.6 增量 231；`published_version=v0.2.5`、`v0_2_6_local_candidate` 本地候选未发布）；`qa_timings.json` 55,944 B/16:51:41；**EN E2E（冻结 dist 重跑）`v0.2.6-*` 167/167 全 PASS、0 JS errors**；EN 扫描 35 项 0 CJK；EN 真实导出 WAV 有效（+24/master 0）；布局 1440/1280 全过；`zh_default→switch_en(reload)→en_main→switch_zh(reload)→zh_after→empty_en→setup_en` 全过；静态 12/12（UI 1604 / backend 215 + 282 rules、strict 89.2%）；language 5/5；中文回归 `v022_flow/layout/interact` + v023/v024/v025/desktop/packaged（0.2.6 包 4.33+10.31s）+ `test_packaging` 13/13（19.64s）+ 后端全套（`v02_backend` 7/7 135.7s、`test_mixer` 23/23、`test_pipeline --skip-uvr` 191 passed/7 skipped）全 PASS；`docs/I18N_BACKEND.md` 282 rules；**截图 41 张**：新增 `36`–`41`（英文界面：设置/首页/项目/混音/工具等）；重拍 `11`（含语言卡 `391,125 B/16:16`）、`12`（0.2.6 包首启 `216,957 B/16:19`）、`13`（`2,535,908 B/16:22`）、`21`（`302,973 B/16:22`）及 01–09/15–16/17–18/22–28/30；沿用 `19/20/29/31/32`（`31` 为 v0.2.5 旧图：设置页警告态未含新语言卡片；`v023c` 未重跑，详见 QA §0.3h）；`36`=427,727B/16:19、`37`=363,551B/16:20、`38`=370,624B/16:19、`39`=392,485B/16:19、`40`=404,301B/16:19、`41`=357,584B/16:21；`33`=179,121B、`34`=363,408B、`35`=389,512B/16:13、`02`=170,415B、`14`=312,341B；说明：`36–41` 中 `37/39/40` 可见真实环境横幅 `Runtime is not fully ready — Multi-vocal separation models missing (speaker segmentation model, speaker embedding model) …`（v026 工作区未 seed diarization 模型；EN 文案非残留）；devmgr 独立复核见 `docs/REVIEW.md` 第十二部分。。
- **v0.2.5（已发布 2026-12-30）**：仅 macOS arm64 实机验证；**x64 macOS 与 Windows 为 CI 构建、未实机**；**音量滑块**：-24…+24 dB 对称、0 dB 居中；大幅提升（尤其接近 +24 dB）可能削波（后端硬限幅 ±1+告警）；默认 0 dB 导出逐位一致；旧范围 `-60…+6` 项目按新范围 clamp（低于 -24 夹到 -24）；**左列宽** 192/197（1280/1440）；`≤1120` `clamp(184px,22%,204px)`、`≤900` 单列；音色名/子标题省略+`title`；v0.2.4 本地候选作废/历史（旧包 `/tmp/mc-obsolete-release-v024/`）；回归 v0.2.3/v0.2.4 功能以 QA v0.2.5 章节为准；QA v0.2.5 终稿（`docs/QA_REPORT.md` §0.3f，09:23，290,872 B）：`ui_electron_report.json` **1189/1189 / 0 failed / 0 errors / 35 图 / shot_quality 31/35**；`v025` **PASS**（80.25s，8 次真实导出 + Python RMS/削波分析）；`flow`/`layout`/`interact`/`v023`/`v024`/`desktop`/`packaged` 全 PASS；`test_packaging` **13/13**（20.528s）；`test_v025_gain_indep_qa` 6/6、`test_mixer` 23/23、`test_v023_eq` 7/7、`test_covers_v024` 11/11、`v02_*`、`test_scripts` 9/9、`test_state` 5/5、`test_downloads_v023` 14/14、`v02_visual` 7/7、`test_v021_assets` 5/5；真实导出：+24 dB → `exports/mix_20261230_091054.wav`（日志 `增益 +24.0 dB`；峰值 14.139 / 14,148,959 采样削波告警，硬限幅 ±1、导出成功）、全 0 dB → `exports/mix_20261230_091057.wav`（`增益 +0.0 dB`/`主增益 +0.0 dB`；默认混音峰值 1.284 → 661 采样自然告警，既有行为）；frontend mock **70** + 真实 Electron **40** PASS；**devmgr 独立复核**：dmg 131,854,069 B/`080dfe03…`、zip 117,832,576 B/`eacfbb3f…`、dmg 挂载+zip 解压 app 内 dist=`By9gFPof`/`BKblF6Mf`/`bd00969d…`、app 内 `covers`/`bridge`/`rpc_server`/`separation`/`config`/`main`/`preload`/`setup_macos` 同 repo、plist/`--app-version` **0.2.5**、icon `876f3488…`、bundle markers（`vol-zero-tick`=4/`vol-end`=8/`mixer-clip-hint`=1/`fill-lo`=2/`fill-hi`=2/`v0.2.5`=1/`pc-del`=0/旧 `min=-60`=0）、`--print-runtime --no-python`、包内 firstrun 13/13、`test_packaging` 独立 **13/13**（23.331s）；`docs/REVIEW.md` 第十部分已签（2026-12-30 09:40，v0.2.5 本地候选、未发布 → 通过）；旧 0.2.4 本地包 `/tmp/mc-obsolete-release-v024/` 作废、`release/` 仅 0.2.5、当前已发布仍 v0.2.3。。
- **v0.2.4 本地候选（未发布；已被 v0.2.5 取代/作废；历史）**：仅本地 macOS arm64 构建与本地验证；**无 v0.2.4 GitHub Release/CI/下载**（当前已发布仍 v0.2.3）。**专辑封面**：仅内嵌封面（不联网抓取；Ogg/WAV 等无内嵌不展示；>约 8 MB/损坏/伪造忽略；历史项目不自动补封面）；**混音台左列 4 行**：行高约 118–124px（5 轨纵向滚动、无横滚；展开特效约 +100px；EQ 浮层 880×389 不变）；项目列表卡片本轮不强制显示封面；Windows/Linux/Intel 未实机、未签名/公证、无自动更新；回归 v0.2.3 功能以 QA §0.3d/v0.2.4 章节为准；QA v0.2.4 终稿（`docs/QA_REPORT.md` §0.3e，23:42，270,457 B）：`ui_electron_report.json` **1123 checks / 0 failed / 0 errors / 34 图 / shot_quality 30**；**`packaged` PASS**（firstrun_nopy 4.43s + real_env 10.3s；`12-setup-firstrun.png` 23:41 新包重拍）+ **`test_packaging` 13/13**（19.863s；新包 dmg 131,875,243 B/`b7855fb3…`、zip 117,821,123 B/`a0a0c7fd…`；DMG 挂载/拷出、zip、`--print-runtime --no-python`、无 Python 首启、真实窗口桥接、退出无残留）；Electron：`flow` 1058/1058、`layout` 1073/1073、`interact` 77/77、`v023` 74/74、`desktop` 5/5、**`v024` 34/34**（真实 import 带封面 mp3/flac/m4a/NCM→`cover.jpg` 262,429 B == 解密 APIC；`project-cover` 84×84/alt/三阶段保持；无封面/坏封面隐藏不崩；卡片无浮动删除+操作行 gap 7；头部 4 按钮 gap 8/8/23+分隔线；5 轨行高 122/Master 122、左列 243/232、波形 895/746、展开特效 +106、EQ 浮层 880×389）；后端：`test_covers_v024` 11/11、独立 7/7、`test_v023_eq` 7/7、`test_mixer` 20/20、`v022_dsp` 8/8、`v02_*`、`test_scripts`/`state`/`downloads_v023` 全 PASS；frontend mock **96** + 真实 Electron **42** PASS；测试侧修复（非产品）：interact 旧 tool 会话→fresh userdata、desktop 休眠→唤醒重拍 13/21、v024 脚本 `vol` 键、`project_cover` 入 API 白名单（28→29）、`test_v021_assets` 版本断言 0.2.4、报告累计重建（1055+68）→ 0 failed；**截图 34 张**：新增 `33-project-cover.png`（178,878 B/23:37，专辑封面）、`34-mixer-left-spacious.png`（363,476 B/23:38，混音台左列 4 行）；重拍 01–11/13/14/16/17/21–28/30/12；沿用 15/18/19/20/29/31/32（详见 QA §0.3e.4）；**devmgr 独立复核**：后端封面 **36/36**（MP3 v2.3/v2.4 APIC、v2.2 PIC、FLAC、M4A、真实 NCM 心安之地→`cover.jpg` 262,429 B、庐州月无封面；type3 优先/type0 回退；无封面/垃圾/>8MB/截断/坏 magic→None；`save_cover` 原子/清旧扩展名；真实 import→`source.cover`+日志+回滚；`project_cover` 无封面/无效/越界/symlink/扩展名冒充/超限全空；`get_state`/`get_project` 无 base64；删项目清 cover；真实 stdio RPC 白名单实测 PNG 6349B/NCM JPEG 262,429B/无封面空/坏 magic 隐藏）；真实 Electron 1280 **44/44**；包独立复核（dmg/zip/dist/文件同 hash/plist/`--app-version` 0.2.4/icon/bundle markers/`--print-runtime --no-python`/包内 firstrun 13/13）与 `test_packaging` 独立 **13/13**（20.025s）；`test_pipeline --skip-uvr` 191；详见 `docs/REVIEW.md` 第九部分（v0.2.4 本地候选）。。
- **v0.2.3（已发布 2026-12-29）**：发布前本地候选阶段未 push/tag/CI/Release（历史）；**发布后提供 CI 6 附件**（arm64/x64 dmg+zip、x64-setup.exe+win.zip；下载/校验以 Release 为准）。**Issue #1 / 模型下载**：安装含模型后首次耗时明显变长（约 1.5 GB；视网络 5–20 分钟或更久）；**不承诺所有网络环境一次成功**——失败不致命（运行环境仍成功、退出码 0），可在「设置 → 缺失依赖」重试（重试/断点续传/国内镜像回退）；镜像可用性/速度随地区/时间变化；fcpe 回退模型非 Applio 同名逐位一致（仅兼容回退）；`swift.onnx` 可选；目标目录 `<engines>/Applio/rvc/models/...`；**Windows/Linux/Intel 实机未验证**（x64/Windows 为 CI 构建）、未签名/公证、无自动更新。10 段 EQ /「清晰去闷」/ `de_muffle` 为确定性 DSP（RBJ EQ 链），**不是 AI 音质修复/修音/降噪/去电音**；不修复劣质素材/模型机械感；**未做大规模盲测**，建议 A/B 与导出复核。进度合并后仅顶部一条阶段进度；底栏摘要 ≤3 关键项（68px 单行不变）；`docs/DE_FAKE.md` 明确“一键变真人”不可得，模型与数据第一因素。
- **v0.2.2 新特性边界**：透亮度/干湿度是确定性 DSP（高架 EQ + 卷积混响），**不是 AI 音质修复**，效果因素材/模型/设备而异、未做大规模盲测；波形拖动在极小窗口/超长音频下定位精度受波形像素密度限制（可配合时间显示/键盘）；旧 payload（不带 `brightness_db`/`wet` 或为 0）与旧输出逐位一致。
- **未签名/未公证**：Gatekeeper/SmartScreen 需手动放行；无自动更新。
- **真实对唱/多人素材质量**、**长训练/超长音频**、**多实例 MPS 并发**、**写入瞬间强杀**等：见 `docs/PRODUCT.md` §8 与 `docs/QA_REPORT.md` §10（未验证项与风险）。
- **界面（v0.2.2 布局 + v0.2.1 极简图标/Logic 风格）**：v0.2.2 重做子页签+底部固定操作栏+等高卡片（1280×800/1440×920 无横向滚动、底栏可见、无并排不等高列），以 QA 重拍的 v0.2.2 截图为准；图标已按用户反馈重做为极简（石墨 squircle + 5 根银白竖条 + 仅中间 Logic 蓝；无圆环/星芒/蓝弧/投影/发光）；应用名/菜单栏/About 已改为 MusicCover Studio（dev Dock/切换器仍受 Electron.app 限制，正式使用打包 app）；UI 皮肤/通道条/字体清晰度由 frontend 落地，最终截图由 QA 按最终 dist 重拍；字体最小 11px、固定 100% 缩放（`zoomFactor:1` + 拦截 Cmd/Ctrl +/-/0 + 禁捏合）等验收见 `docs/ACCEPTANCE.md` N12/N17–N20。
- **只读 DMG 挂载卷内直接运行**：可能出现 `shared_memory_switch.cc No rendezvous client` / `bootstrap_look_up ... Permission denied` 等 stderr 噪声（Chromium 在只读/沙箱挂载下的共享内存初始化），stdout 与功能正常；拖入 Applications 或拷出后运行不复现，属无害噪声。

### 12.3 安全与隐私提示

- 仅下载/安装可信来源的构建与模型；不要运行来源不明的安装脚本/模型文件。
- 应用本地处理音频；日志/工作目录含本地路径与作品信息，分享前自查。
- 版权/授权/合规：见 README「版权与合规」、`docs/PRODUCT.md` §8；仅处理合法拥有/已获授权的音频与声音模型；`.ncm` 仅限个人合法获得文件。

---

## 13. 相关文档与变更记录

| 文档 | 内容 |
|---|---|
| `README.md` | 总览/功能/安装启动/第一首翻唱/模型导入/FAQ/验证范围/项目结构 |
| `docs/QUICKSTART.md` | 新手教程：安装→首启运行环境→新建项目三阶段→4 工具→导入模型→FAQ |
| `docs/ELECTRON.md` | 架构、RPC、CLI/自动化、路径、安全基线、打包、实测记录（技术细节以它为准） |
| `docs/PRODUCT.md` | 产品规格/页面/限制/合规/v0.2 实测 + v0.1 历史 |
| `docs/ACCEPTANCE.md` | v0.2 可勾选验收（含 Electron/首启/导入模型/Logic 风格/字体/通道栏/回归） |
| `docs/QA_REPORT.md` | QA 独立测试结果/性能/风险（v0.2 主体 + v0.1 历史） |
| `docs/REVIEW.md` | 开发经理评审（v0.2 结论与遗留，含 v0.2.2 审核） |
| `docs/RELEASE_NOTES_v0.2.7.md` | **v0.2.7 更新日志（已发布 2026-12-30）**：修复「已损坏」（ad-hoc 深签 + Gatekeeper「仍要打开」+ DMG helper/guide + `xattr` 备选 + 运行时不写 `__pycache__` 保持签名有效）；Release URL/tag→`1bfbe2f`/CI run/6 附件表/CI 冒烟/下载校验；本地候选/旧本地包仅历史；保留 v0.2.6 全部功能 |
| `docs/RELEASE_NOTES_v0.2.6.md` | **v0.2.6 更新日志（已发布 2026-12-30）**：应用界面英文选项（i18n：设置页语言切换/持久化/重启保持、`t()`/`tm()`、6 词典分区、后端消息英译、EN 布局、checker=0、EN 冒烟）；Release URL/tag→`e72fb89`/CI run/6 附件表/CI 冒烟/下载校验；本地候选/旧本地包仅历史；保留 v0.2.5 全部功能 |
| `docs/RELEASE_NOTES_v0.2.5.md` | **v0.2.5 更新日志（已发布 2026-12-30）**：混音台左列 192/197、波形 786/941、音量滑块 ±24/0 dB 居中（中点填充/中心刻度/削波提示）、v0.2.4 特性继续、本地候选 hashes 与未发布声明、与已发布 v0.2.3 的关系、v0.2.4 本地候选作废/历史 |
| `docs/RELEASE_NOTES_v0.2.4.md` | v0.2.4 本地候选草稿（**已作废/历史**，被 v0.2.5 取代）：专辑封面（内嵌封面/`project-cover`/`project_cover` RPC）、项目页按钮布局、混音台左列 4 行、本地候选 hashes 与未发布声明、与已发布 v0.2.3 的关系 |
| `docs/RELEASE_NOTES_v0.2.3.md` | **v0.2.3 发布说明（已发布 2026-12-29）**：进度合并 / Master 上移 / **10 段图示 EQ（EQ 按钮 + 面板）** + 清晰去闷 / `de_muffle` + 预设 / 底栏精简 / **Issue #1 安装含模型 + 下载鲁棒性/国内镜像**、Release URL/CI run/6 附件 bytes+SHA-256/CI 冒烟/升级/已知限制/关联 issue #1（Refs #1，不自动关闭） |
| `docs/DE_FAKE.md` | AI 翻唱“假/电音/闷/机械”成因、缓解路径与本应用选项映射（v0.2.3；不夸大） |
| `docs/ISSUE1_FIX.md` | Issue #1 修复记录：根因、安装含模型/失败非致命、下载重试/续传、国内镜像映射与独立验证证据（v0.2.3） |
| `docs/MIXER_DSP.md` | 混音 DSP 配方与验证（透亮度/干湿度 + v0.2.3b 10 段 EQ §10 增补） |
| `docs/RELEASE_NOTES_v0.2.2.md` | v0.2.2 发布说明（上一版本历史）：新特性（波形拖动/透亮度与干湿度/布局重做）、下载、CI 产物大小/SHA-256、本机与 CI 冒烟、升级/兼容、已知限制 |
| `docs/RELEASE_NOTES_v0.2.1.md` | v0.2.1 发布说明（历史） |

| 版本 | 日期 | 变更 |
|---|---|---|
| v0.2.7（已发布 2026-12-30；tag `v0.2.7`→`1bfbe2f`；CI run 52758659433；Release 6 附件） | 2026-12-30 | **修复「已损坏，无法移到废纸篓」**（macOS ad-hoc 深度签名；DMG 内 `Open MusicCover Studio.command`/`FIRST LAUNCH.txt`；系统设置 → 隐私与安全性 → 「仍要打开」；`xattr` 备选；运行时不写 `__pycache__` 保持签名有效；helper 旧版比较/替换）；保留 v0.2.6 全部功能；版本 0.2.7；已发布（tag→`1bfbe2f`；CI 52758659433；6 附件）；本地验证包移出 `release/` 作废（`/tmp/mc-obsolete-release-v027/`） |
| v0.2.6（已发布 2026-12-30；tag `v0.2.6`→`e72fb89`；CI run 52712337146；Release 6 附件） | 2026-12-30 | **应用界面英文选项（i18n）**：默认简体中文；设置页「界面语言」（`settings-language`）切换 简体中文/English → 保存 `settings.language` → 刷新 → 重启保持；`t()`/`tm()` + `locales/en/{common,projects,voice,mixer,tools,backend}`；后端可见消息英译（精确表+规则）；`check_i18n.py`=0；9 路由 EN CJK 残留=0、1280/1440 无横滚；保留 v0.2.5 全部功能；版本 0.2.6；**已发布（2026-12-30；tag `v0.2.6`→`e72fb89`；CI run 52712337146；Release 6 附件）**；本地验证包仅历史（见 §7.8 与 `RELEASE_NOTES_v0.2.6.md`） |
| v0.2.5（已发布 2026-12-30；tag `v0.2.5`→`709bd58`；CI run 52660737328；Release 6 附件） | 2026-12-30 | **混音台左列再收窄**（`clamp(192px,17%,212px)`；1280≈192/1440≈197；波形≈786/941）；**音量滑块对称 -24…+24 dB、0 dB 居中**（默认 0；中点填充/0 dB 中心刻度/削波提示；`GAIN_MIN=-24/GAIN_MAX=24`；后端 `GAIN_LIMIT_DB=(-80,24)` 已接受 +24）；继续包含 v0.2.4（专辑封面/项目页按钮/4 行）；版本 0.2.5；**仅本地构建/验证，未 push/tag/CI/Release**（GitHub 仍 v0.2.3；v0.2.4 本地候选作废/历史）；本地包 `MusicCover Studio-0.2.5-arm64.{dmg,zip}`（见 §7.7 与 `RELEASE_NOTES_v0.2.5.md`） |
| v0.2.4（未发布 · 本地候选；**已作废/历史，并入 v0.2.5**） | 2026-12-29 | **专辑封面**（导入提取内嵌封面；`project.source.cover` + `project_cover` RPC；`ProjectDetailPage` 头部 `project-cover`；无内嵌不展示/不阻塞导入/不联网）；**项目页按钮布局**（ProjectCard 去浮动删除、徽标不重叠；`pd-actions` 分组/间距/flex-wrap）；**混音台左列 4 行**（`特效`/`EQ`/`重置` 操作行；行高约 118–124px、Master 对齐；5 轨纵滚无横滚）；版本 0.2.4；**仅本地构建/验证，未 push/tag/CI/Release**（GitHub 仍 v0.2.3）；本地包 `MusicCover Studio-0.2.4-arm64.{dmg,zip}`（见 §7.6 与 `RELEASE_NOTES_v0.2.4.md`） |
| v0.2.3（已发布 2026-12-29；tag `v0.2.3`→`34dd1f1`；CI run 52429843988；Release 6 附件） | 2026-12-28/29 | 项目页进度合并（顶部单条可点击阶段进度；删 `.pd-tabs`）；混音台 Master/主音量上移；每轨 **10 段图示均衡器（「EQ」按钮 → 弹出面板；32Hz–16kHz、±12 dB/0.5、RBJ peaking Q=1.41、`eq_bands_db` 导出 +「清晰去闷」预设）**；`de_muffle` 清晰人声（去闷/提亮，实验性）+「清晰（去闷）」预设（`protect 0.33`）+ `docs/DE_FAKE.md`；底栏摘要精简 ≤3 项（68px 单行/42/36 不变）；版本 0.2.3；**仅本地构建/验证，未 push/tag/CI/Release**（GitHub 仍 v0.2.2）；本地包 `MusicCover Studio-0.2.3-arm64.{dmg,zip}`（hashes 见 §7.5 与 `RELEASE_NOTES_v0.2.3.md`）；**Issue #1 修复**：安装/修复运行环境默认含模型（约 1.5 GB；`--with-models`/`-WithModels`）、模型下载失败非致命（退出码 0；`未全部完成（可在应用「设置 → 缺失依赖」一键重试）`/成功 `下载完成（缺失项已安装）`）、设置页提示框「一键下载缺失依赖」、下载重试+断点续传+`hf-mirror→ModelScope→HF` 回退、`swift.onnx` 可选；旧 3 段 EQ/旧 0.2.3b 中间包/旧 v0.2.2 本地包作废 |
| v0.2.2 | 2026-12-28 | 波形拖动（全部预览波形 + 混音通道/transport）、混音台透亮度（-12..+12 dB，3200Hz high-shelf）与干湿度（0–100%，确定性卷积混响；实时预览与导出同配方、旧输出逐位一致）、卡片布局重做（子页签 + 底部固定操作栏 + 等高卡片；各页 tab/底栏）、版本 0.2.2；最终包 `MusicCover Studio-0.2.2-arm64.{dmg,zip}` 与 CI Release 6 附件（大小/SHA-256 见 `docs/RELEASE_NOTES_v0.2.2.md`）；CI 状态/冒烟/已知限记录于 §7.3、§12 与 release notes |
| v0.1 | 2026-12-27 | pywebview 六页签版安装指南（已归档） |
| v0.2.1 | 2026-12-27 | 应用名修复（app.setName / macOS 自定义应用菜单首项 MusicCover Studio / About 面板 / Windows AppUserModelID；打包 `.app` Name/DisplayName/Executable 均为 MusicCover Studio）；图标重做为极简（石墨 squircle + 5 根银白竖条，仅中间 Logic 蓝；无圆环/星芒/弧/投影/发光；brand 仅符号、favicon 含 squircle）；版本 0.2.1；最终包 `MusicCover Studio-0.2.1-arm64.{dmg,zip}`（dmg 131,730,666 B / sha256 `5a567084…`；zip 117,732,109 B / sha256 `99902847…`）；`--debug` 修复（Electron 拒绝 `--debug`→启动器/脚本映射 `--mc-debug`；直启用 `--mc-debug`/`MUSIC_COVER_DEBUG=1`）；`__musicCoverQA.info()` 增加 appName/appVersion/appId/packaged/menuLabels/menuFirstLabel |
| v0.2 | 2026-12-27 | 按 Electron 外壳重写：安装包 dmg/exe/源码 dev、`npm run electron:dev`/`dist:mac|win`、`release/` 产物、run_setup 首启引导（10–40 分钟/日志/自动重探测）、userData/engines/workspace 路径、模型目录与一键下载、导入自己的 RVC 模型、代理/镜像、GitHub Actions、Gatekeeper/SmartScreen、Windows 未实机声明、CLI/自动化、用户视角首启/清理/卸载、FAQ、已验证/未验证；Logic 风格图标与截图说明（截图待 QA 重拍） |

---

*文档版本：v0.2.7 已发布（2026-12-30；tag `v0.2.7`→`1bfbe2f`；上一版本 v0.2.6；v0.2.3 历史保留）；维护：PM 主笔 + infra 审改（安装/打包/脚本命令）；如与 `scripts/`/`package.json`/`electron/main.js` 不一致，以实际代码为准并请反馈。*
