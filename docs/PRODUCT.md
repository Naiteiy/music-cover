# MusicCover Studio · 产品规格说明书（v0.2 · Electron + 项目/工具分离）

> 版本：**v0.2.7 已发布（2026-12-30，Release v0.2.7；tag `v0.2.7`→`1bfbe2f`（annotated tag object `ce0559d2…`；父 `206f99e`）；CI run 52758659433 全绿（Windows 3m56s / macOS 7m08s / Publish 1m24s；含签名/DMG helper 校验步骤）；6 个 CI 附件；Latest；非 draft/pre；publishedAt 2026-12-30T13:30:05Z / 本地 21:30:05 +08:00；issue #1 open / `Refs #1`）**：安装体验修复——完整 **ad-hoc 深度签名**修复 macOS「已损坏」+ 首次放行（系统设置 → 隐私与安全性 → 仍要打开 / DMG 内 `Open MusicCover Studio.command`（安装/升级+清 quarantine+打开）/ `FIRST LAUNCH.txt` / `xattr` 备选）+ 首启不写 `__pycache__`（保持封签）；**无 UI 功能变化**（i18n/41 截图沿用；`12-setup-firstrun` 重拍 214,986B/21:14:29）；仍 ad-hoc 未公证（首次需放行一次，非静默安装；未来可接 Developer ID+notarize）　·　**历史**：v0.2.6（2026-12-30 发布：应用页面英文选项/双语 README/41 图）记录保留；v0.2.5（2026-12-30 发布）记录保留；v0.2.4 本地候选作废/历史；v0.2.3（2026-12-29 发布）记录保留　负责人：产品经理（PM）
> **v0.2.8 已发布（2027-01-02，Release v0.2.8；tag `v0.2.8`→`e70cc62`（annotated tag object `9ed0c9ae…`）；CI run 53165595678 全绿（Windows 3m29s / macOS 8m25s / Publish 39s）；6 个 CI 附件；Latest；非 draft/pre；publishedAt 2027-01-01T16:34:03Z / 本地 2027-01-02 00:34:03 +08:00；issue #1 open / `Refs #1`）**：应用内更新（启动自动检测 / 设置 → 软件更新手动检查 / 强制升级弹窗 + 更新日志 + 一键升级：下载→SHA-256 校验→解压/版本与签名校验→替换重启）+ 修复 reveal（软链 workspace）/复制路径（原生剪贴板）；**更新自 v0.2.8 起生效**（旧版需手动装一次）；版本 `0.2.8`；dist `index-Wk12qpGC.js`（689,313B/`441100e9…`）、`style-CLF0CzpK.css`（157,957B/`0c886476…`）、`index.html`（927B/`b34e9d0c…`）；API **33 = 18 后端 + 15 原生**；**发布物=CI 6 附件**（arm64.dmg 131,985,331/`5abd018c…`；arm64.zip 117,957,797/`fe455717…`；x64.dmg 139,319,116/`11bdb949…`；x64.zip 123,883,120/`a87a40a5…`；x64-setup.exe 122,016,998/`2396b29f…`；x64-win.zip 154,103,324/`caa66c8d…`）；**QA §0.3l 定稿（`QA_REPORT.md` 401,706B/00:42:41（§0.3l L1067–L1112）；`ui_electron_report.json` 974,669B/00:41:59、1478/1478、0 failed、0 errors、43 图、shot_quality 39/43、`published_version=v0.2.8`、`version=0.2.8 PUBLISHED (2027-01-02)`；`qa_timings.json` 141,605B/00:41:59；run_updater_qa 6 组 ALL PASS、EN 弹窗 10/10 chrome 0 CJK、EN Settings 8/8 0 CJK、reveal/copy 独立 PASS、EN E2E 1449/1449、中文回归 v022_flow 1451/layout 1458/interact 1460/v023 1462/v024 1465/v025 1466、test_v028_updater 7/7、i18n static 12/12、assets 5/5、language 5/5、packaging 13/13、signing 18/18；3 个 P3）**；**QA §0.3m 发布验收定稿（`QA_REPORT.md` 401,706B/00:42:41（§0.3m L1113–L1150）；Release id 506668081/publishedAt 2027-01-01T16:34:03Z/本地 2027-01-02 00:34:03/Latest/6 附件 bytes+SHA=digest 6/6；CI 53165595678 success；tag→e70cc62；body=RN（编写时 8,402 chars/97 行=RN 13,198B 版；RN 终版 13,656B/00:40:51 回填后复核）；issue #1 OPEN/comments 2；README 165 行/43 图/6 SHA 6/6/link 0；真实 feed：手动检查「已是最新版本 v0.2.8」、模拟 0.2.7 强制弹窗真实 RN/资产 112.5MB/SHA fe455717…；真实 118MB 下载因本机 CDN 限速 ~30–43KB/s 未完成、Release 页 HTML 抓取超时（Contributors 未核）如实记录）**；REVIEW 第十四部分（本地候选 + 2027-01-02 发布通过（签署二））（QA §0.3l/§0.3m 已落盘；REVIEW 第十四部分随后落盘）；v0.2.7 已发布记录（下一行）保留为历史
>
> 技术契约：`docs/CONTRACT_V2.md`（v0.2 增量，Electron/新信息架构/新任务）＋ `docs/CONTRACT.md`（未变更的后端任务/数据模型/Job/Stem/Model 结构）。
> 读者：产品 / 前端 / Electron 外壳 / 后端 / 测试 / 文档。本文档面向**非技术用户**描述产品做什么、怎么用、边界在哪；接口与内部协议以 `docs/CONTRACT_V2.md` 为准。
> 状态：功能规格已定稿；「9.1 v0.2 实测」在 Electron 应用可运行后由 PM 亲自走查补录（含 Electron 截图与问题清单）。
> 配套：`docs/ACCEPTANCE.md`（v0.2 可勾选验收清单）、`docs/QUICKSTART.md`（傻瓜教程）、`docs/INSTALL.md`（安装/Electron/打包，infra 主笔）、`README.md`、`docs/QA_REPORT.md`、`docs/REVIEW.md`、`docs/ELECTRON.md`（技术说明）。

---

## 1. 产品定位

### 1.1 一句话定位

**MusicCover Studio 是一个本地运行、开箱即用的一站式 AI 翻唱工作台**（v0.2 起以 **Electron 桌面应用**交付）：把「导入歌曲（含网易云 `.ncm`）→ 分离人声/伴奏 → 去混响/降噪 → 多人声/合唱分轨 → RVC 音色训练与转换 → 混音实时预览与导出」串成一条完整流水线；普通用户不用碰命令行，音频也不上传任何云端。

### 1.2 要解决的问题

想用 AI 做一首翻唱，通常要拼五六个工具（`.ncm` 解密、UVR 分离、去混响、多人声分离、RVC 训练/推理、DAW 混音），每一步都有独立的安装、路径、参数和报错。v0.2 在 v0.1「一条流水线」的基础上进一步解决两类问题：

| 用户痛点 | v0.2 的答案 |
|---|---|
| 想做完整翻唱，但流程步骤多、不知道下一步 | **项目**：新建项目（必填原唱）→ 项目详情里「分离 → 音色 → 混音」三阶段串联，状态与产出都归属这首歌 |
| 只想临时分离一首歌 / 换一段人声 / 训个模型 / 混几段音频，不想为此建一个「项目」 | **独立工具**：分离台 / 音色转换 / 人声训练 / 混音台，不依赖项目、随用随走（临时会话 + 一次性结果） |
| 安装配置门槛高，缺 Python/引擎时应用直接打不开 | **Electron 桌面应用 + 运行环境引导**：找不到 Python 也能打开窗口；首页/设置引导一键安装运行环境（v0.2.3 起自动含缺失模型下载；失败/仍缺可一键重试）与下载模型；安装包双击即用（dmg/nsis） |
| 桌面窗口像「网页套壳」，标题栏/导航不统一 | **自绘顶栏工具栏**：品牌图标、面包屑、任务中心、引擎状态胶囊、新建项目；macOS 保留红绿灯、Windows/Linux 自绘窗口按钮；品牌图标贯穿 Dock/任务栏/窗口/界面 |
| 训练后每个保存点没处试听、导出与试听不一致 | 项目「音色」阶段与「音色转换」工具均支持**保存点试听 / 生成试听 / 设为当前**；混音台所见即所得（导出与监听同口径） |
| 自己已有 RVC 模型，手动放目录麻烦/不会放 | **应用内「导入模型」**：在人声训练模型列表、音色转换工具、项目音色阶段都能导入自己的 RVC 模型（`.pth` 可多个 + 可选 `.index` + 可选参考音频），导入后即可试听保存点、设为当前、用于转换。 |

### 1.3 产品形态（v0.2）

- **Electron 桌面应用**：Node 主进程创建原生窗口，内嵌 H5 界面（Vue 3）；H5 经 preload 的 `window.musicCover.api` → IPC → Python 子进程（stdio JSON-RPC）调用本机引擎。**不使用自建 Python Web 后端、无 HTTP API 端口、不用打开浏览器**。macOS 用 `hiddenInset` 保留系统红绿灯；Windows/Linux 无边框 + 自绘最小化/最大化/关闭按钮。
- **Python 只作为本地计算子进程**：Electron 主进程定位 Python 并 spawn `backend/rpc_server.py`；Python 缺失时应用仍可打开并给出引导（见 3.5）。
- **全本地**：歌曲、分离结果、模型、导出文件都在本机（dev：仓库 `workspace/`；打包版：`userData/workspace`，见 3.7）；无账号、无云端上传、无遥测；依赖/模型下载完成后可离线使用。
- **跨平台**：macOS（Apple Silicon 实机验证；Intel 未验证）与 Windows 10/11 x64（脚本/打包/静态审查；**未实机验证**）；Linux 未验证（Electron 支持，但不承诺）；不支持手机/平板。
- **单实例**：同一工作目录（userData/workspace）只允许一个实例；重复启动会**聚焦已有窗口**（不新开实例、不损坏任务/数据；`requestSingleInstanceLock` + 文件锁）。
- **语言/版本**：**v0.2.2**（v0.2.0 基线 + v0.2.1 音色命名/去电音/应用名/极简图标 + v0.2.2 波形拖动/混音透亮度与干湿度/布局重做增量），简体中文界面。
- **应用图标（v0.2.1 极简版，用户反馈重做）**：深石墨色圆角 squircle（纯色或极轻纵向明暗；**不要渐变发光、不要同心圆环、不要星芒、不要蓝色弧形装饰、不要投影**）+ 中心 **5 根等宽圆角竖条声波**（中间最高、左右对称递减；统一银白/浅灰，**仅中间一根 Logic 蓝 `#4DA3FF`**）；1024×1024 透明外缘、mac 圆角规范、边缘留白约 10%；32/64 小尺寸仍清晰。`build/icon.svg` → `icon.png`/`icon.icns`/`icon.ico`；`build/brand-icon.svg`、`web/public/brand-icon.svg`、`web/public/favicon.svg` 同一极简 mark（小尺寸可仅符号）；Dock/任务栏/关于/窗口/顶栏/侧边栏/favicon 一致；打包图标用 `build/icon.icns`（mac）/`icon.ico`（win）/`icon.png`（linux/dev）；界面顶栏/侧边栏/空状态用 `web/public/brand-icon.svg`（同款 mark，与图标同源）。
- **应用名（v0.2.1）**：**打包 app** 的菜单栏顶层、关于面板、Dock、任务栏、Info.plist、进程名均为 **MusicCover Studio**（`app.setName` + 自定义 macOS 应用菜单 + `app.setAboutPanelOptions`；`productName`/可执行名一致；实测 `lsappinfo`=MusicCover Studio、菜单栏 `MusicCover Studio 编辑 窗口 帮助`——`20-menubar-appname.png`）；窗口标题保持 MusicCover Studio / 路由页标题。**源码 dev 运行**（`npm run electron:dev`，运行 `node_modules/electron` 的 `Electron.app`）：macOS 菜单栏顶层/Dock/切换器**仍显示 Electron**（bundle 名限制，无法仅靠 setName/Menu 改；`21-menubar-dev-electron.png`），仅自定义菜单项（关于 MusicCover Studio…）与 About 面板为 MusicCover Studio——**验收以打包 `.app`/dmg 为准**（INSTALL §3.1/ELECTRON §8.1）。
- **v0.2.1 增量**：① converted 轨/转换结果以**音色名**（模型名）命名；② 可选**去电音修复（S/SH 电音，实验性）**（默认开、可关）+「自然（少电音）」预设；③ 应用名 MusicCover Studio；④ 极简图标。详见 1.4/3.9/4.4/4.6/4.8/5.2/8.3、CONTRACT_V2 §6.6–§6.7 与 `docs/DE_ELECTRIC.md`。
- **v0.2.2 增量**：① 所有预览波形支持鼠标拖动进度指针（StemCard/源声/转换轨/混音通道/transport；键盘可用）；② 混音台每轨「透亮度」(-12…+12 dB 高架 3200 Hz) 与「干湿度」(0–100%，1.2 s 确定性卷积混响；实时预览与导出同配方、尾部截断、重置)；③ 卡片布局重做：子页签 + 底部固定操作栏 + 等高卡片；④ 版本 0.2.2；⑤ **声像/电平前后端同律（P1 修复）**：前端不再用 StereoPanner，改 splitter/gainL/R/merger，与后端 `_pan_gains` 同律；后端 pan 律未变。详见 3.10/3.11/4.4/4.6/4.8/5.3/5.6、CONTRACT_V2 §8 与 `docs/MIXER_DSP.md`。⑥ **混音台改横向轨道行（用户二轮反馈）**：每轨一行（不再用竖向通道条/竖直推子）；左列=轨道名/kind/子标题 + M/S/试听/删除 + **响度水平滑块（v0.2.2 历史 -60…+6 dB，步 0.5；v0.2.5 起 -24…+24、0 dB 居中）** +「特效」按钮 + 重置；右列=**横向长波形**（高约 52px，可按住拖动）；**「特效」下拉默认折叠不展示**（展开=声像 -1…+1 / 透亮度 -12…+12 dB 步 0.5 / 干湿度 0–100% 步 1，同一时间只展开一轨）；**Master 横向行**（主音量 v0.2.2 历史 -60…+6 dB 步 0.5；v0.2.5 起 -24…+24、0 dB 居中，无特效/重置/M/S）；重置清 响度/声像/透亮度/干湿度（0/0/0/0）。**底栏定稿 68px 单行（chips，无第二行）、主按钮约 42px、次按钮约 36px**（Voice/Mix/分离/训练/新建 更多数据）；**CI Release v0.2.2 已发布（2026-12-28T15:13:57Z，6 附件；tag `v0.2.2`→`be582dd`；CI run 52319847533 全绿；CI arm64 dmg 冒烟通过）**；6 附件大小/SHA-256 见 `docs/RELEASE_NOTES_v0.2.2.md`；旧 60px/84px/第三轮包与旧 tag CI 均作废。详见 3.11/4.8/5.3/5.6。
- **v0.2.3 增量（历史；2026-12-29 Release v0.2.3；CONTRACT_V2 §9/§10）**：① **项目页进度合并**：删除下方 `.pd-tabs` 三卡，只保留顶部一条**可点击阶段进度**（导入→分离→音色[可选]→混音；连接线/done/当前/待办/计数；`stage-step-<key>`；点节点切阶段）；② **混音台 Master/主音量移到轨道列表顶部**（`master-row`/`master-volume` 保留；底部不再重复；无 FX/M/S/删除）；③ **每轨「EQ」按钮 → 10 段图示均衡器浮层面板（v0.2.3b 用户最终口径）**：`mixer-eq-toggle`（与「特效」并列；默认不展开；同一时间仅一个；`完成`/Esc/点遮罩关闭）→ `mixer-eq-panel`（`mixer-eq-overlay`+`role=dialog`）；10 段 peaking（Q=1.41）**32/64/125/250/500/1k/2k/4k/8k/16k Hz**、±12 dB 步 0.5、10 根竖直滑块 `mixer-eq-band-0..9`、实时不重启；`清晰去闷`=bands `[0, 0, -1.0, -2.0, -1.5, -0.5, +1.0, +3.0, +2.5, +2.0]` dB + 透亮度 +1.5 dB + 干湿度 12%；`重置 EQ`；整轨重置清 5 类；**「特效」面板仅 声像/透亮度/干湿度**；导出 `eq_bands_db`（10 元；缺省/全 0 逐位一致；旧 `eq_low_db/mid_db/high_db` 废弃忽略）；日志追加 `EQ 10段 …`（只列非零段）；**旧 3 段内嵌 EQ（120 Hz low-shelf/1 kHz Q1/8 kHz high-shelf、`mixer-eq-low/mid/high`、`eq_low_db/mid_db/high_db`）作废**；④ **底栏精简**（各页 ≤3 关键摘要）；⑤ AI 翻唱“假/闷”优化（`DE_FAKE.md`、`de_muffle` 清晰人声、自然/清晰预设、10 段 EQ/透亮度/干湿、排查表/训练建议/边界/未盲测）；⑥ 版本 0.2.3 本地候选、未发布（v0.2.3b 已验收：QA §0.3b 1006/1006、30 图，REVIEW 第六部分；issue #1 见 v0.2.3c：QA §0.3c 1055/1055、32 图，REVIEW 第七部分 2026-12-29 09:58 通过；旧 3 段 dist/包作废）。详见 3.12/4.4/4.6/4.8/5.2/5.3/5.6/5.7/8.3/8.4/8.5、CONTRACT_V2 §9。⑦ **issue #1 修复（v0.2.3）**：安装/修复运行环境自动含模型（约 1.5GB；RVC 预训练约 780MB；`--with-models`/`-WithModels`；失败非致命）+ 设置页提示框「一键下载缺失依赖（约 X MB）」+ 下载重试/断点续传/国内镜像（hf-mirror→ModelScope→HF）/swift 可选；详见 §3.5/§3.6/§5.5/§9.1 K、CONTRACT_V2 §10。
- **v0.2.8 增量（已发布，2027-01-02 Release v0.2.8；应用内更新 + 2 修复）**：① **应用内更新**：`electron/updater.js`（纯 Node：GitHub `releases/latest` 解析/版本比较/平台资产选择/下载进度+空闲超时 90s/SHA-256（GitHub `digest`）/解压/`stageMac`（Info.plist 版本 + `codesign --verify --deep --strict`）/`stageWin`（版本 best-effort）/helper 替换（macOS `ditto` 换 `.app` 后 `open -n`；Windows PowerShell 换安装目录）/`<userData>/logs/update.log`）；原生方法 **`update_check`/`update_download`/`update_install`**（API **33 = 18 后端 + 15 原生**；进度事件 `mc:update-progress`）；`web/src/lib/updater.ts`（启动约 1.2s 静默检测、手动检查、强制弹窗状态、升级流程、重试）、`UpdateModal.vue`（无关闭按钮、`Esc`/遮罩无效、仅「立即升级」/「退出应用」；更新日志 Markdown 安全渲染；进度百分比+已下载/总大小；无资产→「打开发布页」；失败→重试/重新检查/退出）、`markdown.ts`（标题/列表/粗体/行内代码/代码块/表格/引用/链接，先 HTML 转义，链接仅 http(s)）、`locales/en/update.ts`（44 键）；设置页「软件更新」卡（`settings-update`/`settings-check-update`；已最新绿字/toast、失败红字/toast、发现新版→强制弹窗）。② **修复**：`electron/path_guard.js`（realpath+词法双判，软链 `workspace` 下 reveal 恢复；根外仍拒绝）+ 原生 `copy_text` + `web/src/lib/clipboard.ts`（原生→`navigator.clipboard`→`execCommand` 三路回退；混音台/音色转换/运行时/设置复制按钮）；`web/dist` 重建（`index-Wk12qpGC.js` 689,313B/`441100e9…`、`style-CLF0CzpK.css` 157,957B/`0c886476…`、`index.html` 927B/`b34e9d0c…`）；`tests/unit_path_guard.js`/`unit_clipboard.test.mjs`/`electron_reveal_copy.js` 等。③ **更新器资产/规则**：macOS arm64→`-arm64.zip`、macOS x64→`-x64.zip`、Windows x64→`-x64-win.zip`（**`setup.exe` 不用于自动替换**；无匹配→无可用资产→打开发布页）；强制弹窗触发 = `latest > current` 的正式 Release（非 prerelease/draft），即使无平台资产也弹；**更新自 v0.2.8 起生效**（≤v0.2.7 需先手动安装一次）；下载/校验/安装失败可重试；离线启动静默、手动检查报错；API 未返回 `digest` 时跳过 SHA-256（`verified=false`）；无 Developer ID/公证不变；macOS 自动替换已实机验证（0.2.7→0.2.8 临时目标），Windows 自动替换仅 CI/静态验证（未实机）；Linux 不支持。④ 测试：`tests/unit_updater.js`（16 组）、`unit_markdown.test.mjs`、`unit_path_guard.js`、`unit_clipboard.test.mjs`、`tests/run_updater_qa.py`（6 组：强制弹窗/Esc/一键升级 dry；无资产；已最新；feed 500；非 dry 全流程 0.2.7→0.2.8 helper 替换；截图）、`tests/update_mock_server.py`、`electron_updater_*`；`test_packaging`/`test_v021_assets` 断言 API 33/版本 0.2.8。⑤ 文档：`RELEASE_NOTES_v0.2.8.md` **13,656B/00:40:51**、`ELECTRON.md` **176,730B/00:39:07**、`INSTALL.md` **142,819B/00:38:59**、README/README.en（165 行/CI 6 SHA 与 Release 6/6 一致/43 图）、QS/P/A、QA §0.3l/§0.3m、REVIEW 第十四部分；**已发布（**v0.2.8 已发布（2027-01-02，Release v0.2.8；tag `v0.2.8`→`e70cc62`（annotated tag object `9ed0c9ae…`）；CI run 53165595678 全绿（Windows 3m29s / macOS 8m25s / Publish 39s）；6 个 CI 附件；Latest；非 draft/pre；publishedAt 2027-01-01T16:34:03Z / 本地 2027-01-02 00:34:03 +08:00；issue #1 open / `Refs #1`）**）**；****QA §0.3l 定稿（`QA_REPORT.md` 401,706B/00:42:41（§0.3l L1067–L1112）；`ui_electron_report.json` 974,669B/00:41:59、1478/1478、0 failed、0 errors、43 图、shot_quality 39/43、`published_version=v0.2.8`、`version=0.2.8 PUBLISHED (2027-01-02)`；`qa_timings.json` 141,605B/00:41:59；run_updater_qa 6 组 ALL PASS、EN 弹窗 10/10 chrome 0 CJK、EN Settings 8/8 0 CJK、reveal/copy 独立 PASS、EN E2E 1449/1449、中文回归 v022_flow 1451/layout 1458/interact 1460/v023 1462/v024 1465/v025 1466、test_v028_updater 7/7、i18n static 12/12、assets 5/5、language 5/5、packaging 13/13、signing 18/18；3 个 P3）**；**QA §0.3m 发布验收定稿（`QA_REPORT.md` 401,706B/00:42:41（§0.3m L1113–L1150）；Release id 506668081/publishedAt 2027-01-01T16:34:03Z/本地 2027-01-02 00:34:03/Latest/6 附件 bytes+SHA=digest 6/6；CI 53165595678 success；tag→e70cc62；body=RN（编写时 8,402 chars/97 行=RN 13,198B 版；RN 终版 13,656B/00:40:51 回填后复核）；issue #1 OPEN/comments 2；README 165 行/43 图/6 SHA 6/6/link 0；真实 feed：手动检查「已是最新版本 v0.2.8」、模拟 0.2.7 强制弹窗真实 RN/资产 112.5MB/SHA fe455717…；真实 118MB 下载因本机 CDN 限速 ~30–43KB/s 未完成、Release 页 HTML 抓取超时（Contributors 未核）如实记录）****；**REVIEW 第十四部分（本地候选 + 2027-01-02 发布通过（签署二））**。

- **v0.2.7 增量（已发布，2026-12-30 Release v0.2.7；安装体验修复）**：① **macOS ad-hoc 深度签名**：electron-builder `afterPack`（`scripts/after_pack_macos_sign.cjs`，macOS）在打包后执行 `codesign --force --deep --sign - --timestamp=none` 并 `codesign --verify --deep --strict` 校验，输出 `Identifier=com.naiteiy.musiccover`、`Signature=adhoc`、`Sealed Resources`；修掉 v0.2.6 及更早外层 `.app` 未完整签名导致浏览器下载后 Gatekeeper 误报「已损坏，无法移到废纸篓」（仅提供「移到废纸篓」）。② **首次打开体验**：签名后 Gatekeeper 改为标准「无法验证开发者 / Apple 无法验证」；**系统设置 → 隐私与安全性 → 仍要打开**（一次即可；实机验证显示「已阻止 MusicCover Studio.app 以保护 Mac」+「仍要打开」）；DMG 内置 **`Open MusicCover Studio.command`**（自动安装/升级到 v0.2.7：检测已安装旧版→提示替换、旧版运行中提示先退出、数据保留；清除 `com.apple.quarantine`；打开；若脚本被拦截 → 右键 → 打开或在系统设置允许；支持 `MC_APP_PATH`/`MC_SOURCE_APP`/`MC_DRY_RUN`/`MC_SKIP_OPEN` 测试钩子）与 **`FIRST LAUNCH.txt`**（中英首次打开说明、「已损坏」排查、v0.2.6 说明）；终端备选 `xattr -dr com.apple.quarantine "/Applications/MusicCover Studio.app"`；`scripts/make_dmg.sh` 打 DMG 前校验签名并写入辅助文件。③ **构建/CI 校验**：CI 构建新增 `codesign --verify --deep --strict`、`Identifier=|Signature=|Sealed Resources` 检查，DMG 内 `test -x "Open MusicCover Studio.command"` / `test -f "FIRST LAUNCH.txt"`；`tests/test_macos_signing.py` 覆盖构建配置/脚本/辅助脚本/CI/说明/版本/深签/辅助脚本行为。④ **首启封签保持**：`electron/main.js` `childEnv()` 设 `PYTHONDONTWRITEBYTECODE=1`——修复首启时 Python 在 `Contents/Resources/app/backend` 写 `__pycache__/*.pyc` 导致封装资源失效（`codesign --verify --deep --strict` 报 `a sealed resource is missing or invalid`；QA 首启复测发现、已修；发布构件运行前验证通过）。⑤ **仍为 ad-hoc 本地签名、未做 Apple Developer ID 签名/公证**（无证书/secrets）：首次需用户放行一次，**不是静默安装**；配置 `CSC_LINK`/`CSC_NAME`/`CSC_IDENTITY` 后 afterPack 自动让位给 electron-builder 正式签名，未来可接 notarize。⑥ **无 UI 功能变化**：i18n/混音/封面/导出/英文选项与 v0.2.6 一致；41 张截图沿用（`12-setup-firstrun` 随 0.2.7 包重拍）；版本 0.2.7（package/web/config/lock；`app_version()=0.2.7`）。⑦ 文档：`RELEASE_NOTES_v0.2.7.md`（正式版已回填）、`ELECTRON.md`/`INSTALL.md`（正式版已回填）、README/README.en/QS/PRODUCT/ACC、QA §0.3j、REVIEW 第十三部分；**已发布（**v0.2.7 已发布（2026-12-30，Release v0.2.7；tag `v0.2.7`→`1bfbe2f`（annotated tag object `ce0559d2…`；父 `206f99e`）；CI run 52758659433 全绿（Windows 3m56s / macOS 7m08s / Publish 1m24s；含签名/DMG helper 校验步骤）；6 个 CI 附件；Latest；非 draft/pre；publishedAt 2026-12-30T13:30:05Z / 本地 21:30:05 +08:00；issue #1 open / `Refs #1`）**）**；**QA §0.3j 本地候选定稿（1433/1433、0 failed、41 图、quality 37/41）+ ****QA §0.3k 发布验收定稿（`QA_REPORT.md` 379,310B/21:41:15（§0.3k L1015–L1063）；`ui_electron_report.json` 1,084,234B/21:41:11、1444/1444、0 failed、0 errors、41 图、shot_quality 37/41、`published_version=v0.2.7`；`qa_timings.json` 147,180B/21:41:03；Release body=更新日志 14,367 字符/92 行（`strip()`==RN 21,193B/21:37:24 版）、Contributors 无区块/0 mention、issue #1 OPEN/comments 2；README 加官网链接后 **165 行/20,177B**（EN 165 行/20,803B；官网链接 L20/L30；QA 验收时点 162 行/19,910B/EN 20,557B，post-freeze 备注）、链接 0、41 图；QA 独立抽样 arm64 DMG 完整下载 sha=digest/挂载/首启/EN 两阶段）******；**REVIEW 第十三部分 2026-12-30 21:18 本地候选通过 + 2026-12-30 21:40 发布通过（签署二）**。
- **v0.2.6 增量（已发布，2026-12-30 Release v0.2.6

- **v0.2.6 增量（已发布，2026-12-30 Release v0.2.6；CONTRACT_V2 §13 + `docs/I18N.md`）**：① **界面语言设置**：设置页新增「界面语言」卡片（`LanguageSwitch.vue`；`settings-language-card`/`settings-language`）；选项 **简体中文（默认）/ English**（原生语言名不译）；切换经 `save_settings({language})` 写 `settings.language`（`zh`/`en`，默认 `zh`）到 `workspace/settings.json` → 写 localStorage 缓存 `mc.uiLang` → 刷新 renderer；重启保持；`<html lang>` 同步 `zh-CN`/`en`；页面/路由标题随语言；旧 `settings.json` 无 `language` 按 `zh`；`refreshState` 后 `syncLanguageFromSettings` 对齐（不一致一次性 reload，防循环）。② **全站英文**：全部应用页面与组件（首页/项目列表/新建/项目详情三阶段/工具四页/设置/任务中心/确认框/toast/空态/校验与错误/模型库/导入模型弹窗/顶栏/侧栏/底栏/进度/封面等）的可见文本与属性（`title`/`aria-label`/`placeholder`/`alt`/`<option>`）→ `t('中文源串', {vars})`；英文词典按域拆分 `locales/en/{common,projects,voice,mixer,tools,backend}.ts`。③ **后端可见消息英译**：job stage/message/error、引擎/依赖状态、setup 输出/warning、常见校验错误 → `tm()`（精确表+正则规则，未知原样回退）。④ **不译**：品牌/技术名、格式/标识、`data-testid`/CSS/URL/路径/命令、用户数据（项目/歌曲/模型/文件名/路径）、原始长日志（`job.log` 行）、语言原生名、OS 原生菜单/系统对话框（按系统语言）。⑤ **布局/回归**：英文 1280/1440 不溢出/不重叠（左列 192/197、波形 786/941、行高 122、按钮/头部/卡片/设置页/工具页/弹窗不变）；默认 zh 行为/布局/既有中文回归不变；其余沿用 v0.2.5。⑥ **测试/文档**：`scripts/check_i18n.py` 静态覆盖；英文 E2E（切 EN→刷新→重启保持→遍历页面/弹窗/toast/空态/属性无中文残留）与中文回归；截图新增 36–41（总 41 张）；QA §0.3h（本地候选）+ §0.3i（发布验收）、REVIEW 第十二部分发布通过、README 中英、`RELEASE_NOTES_v0.2.6.md`、QS/PRODUCT/ACC；已发布（Release v0.2.6；CI run 52712337146；6 个 CI 附件；Latest；publishedAt 2026-12-30T08:42:16Z / 本地 16:42:16 +08:00；tag `v0.2.6`→`e72fb89`；issue #1 open/`Refs #1`）。
- **v0.2.5 增量（已发布，2026-12-30 Release v0.2.5；CONTRACT_V2 §12）**：① **混音台左列再收窄**：`.tr-main` 第一列 `clamp(192px,17%,212px)`（**1280≈192 / 1440≈197**；`≤1120` 为 `clamp(184px,22%,204px)`；gap 10/8）→ 右列波形约 **786@1280 / 941@1440**（原 746/895）；4 行结构/行高 **122**/Master 同宽同高/按钮 26/`特效↔EQ` gap 7/`重置` 靠右不变；head 名称可省略+title、按钮不重叠、5 轨滚动无横滚。② **音量滑块对称 ±24 dB、0 dB 居中**：每轨「响度」与 Master「主音量」均 `min=-24 / max=24 / step=0.5`、**默认 0 dB 位于正中**（一半负/一半正）；**中点填充**（0→thumb 高亮，正向右/负向左；`--fill-lo/--fill-hi`）+ **中心 0 dB 刻度**（`data-testid="vol-zero-tick"` + 两端 `-24`/`+24` 标签）；显示 `0.0 dB`/`+24.0 dB`/`-24.0 dB`；`title`/aria 标 `-24…+24 dB（0 dB 居中）`；**Master > +12 dB 或任一发声轨 > +12 dB 显示警示条**（`data-testid="mixer-clip-hint"`；+12 不触发、+12.5/+24 触发、不改行高）「响度 / 主音量已大幅提升（> +12 dB），可能削波：导出时后端会硬限幅 ±1 并在日志告警；建议先试听，必要时降低推子或主音量。」；+24≈**15.85×**、-24≈**0.063×**；**大幅提升可能削波**（保留后端硬限幅 ±1 + 警告；无自动限幅/归一化）；后端 `GAIN_LIMIT(-80,24)` 接受 +24；默认 0 dB 导出仍逐位一致；旧 `-60…+6 dB` 文案移除（历史注记保留）；`mixer-engine` `GAIN_MIN=-24/GAIN_MAX=24`、电平/填充映射 `(db+24)/48`。③ **v0.2.4 本地候选（专辑封面/项目页按钮/左列 4 行）并入并保留；v0.2.4 本地候选作废/历史**；**v0.2.5 已发布（2026-12-30；Release v0.2.5；CI run 52660737328；6 个 CI 附件；Latest；更新日志=[RELEASE_NOTES_v0.2.5.md](RELEASE_NOTES_v0.2.5.md)）**；详见 §4.8/§5.3/§5.6/§8.4/§8.5/§9.1 M、QA §0.3g、REVIEW 第十一部分、CONTRACT_V2 §12、[MIXER_DSP.md](MIXER_DSP.md)。
- **v0.2.4 增量（历史；已并入 v0.2.5 本地候选阶段；CONTRACT_V2 §11）**：① **专辑封面**：导入默认读内嵌封面（MP3 ID3 `APIC`/FLAC `PICTURE`/M4A `covr`/NCM 解密后；front cover 优先；≤8MB/magic；仅内嵌、不联网；取不到/损坏/不支持→不显示不占位不报错）；成功写 `cover.<jpg|png|webp>`/`source.cover`，`project_cover` RPC 按需返回 data URL；项目流程页头部（分离/音色/混音三阶段共用）显示约 84×84 圆角封面（无封面不渲染占位；加载失败隐藏）；**项目列表卡片本轮不显示**；旧项目兼容。② **项目页按钮**：ProjectCard 移除封面右上角浮动删除（不再压 `MP3` 徽标），删除只在底部操作行（`打开项目`/`删除`/`下一步`；compact 卡无操作行/无删除）；`pd-actions` gap≥8/删除分隔/可换行，长名/1280/1440 不重叠。③ **混音台左列 4 行**：head / meta / 音量行 / 操作行（`特效`+`EQ`+`重置`；高约 26px/间距 6–8；`重置` 可右对齐）；行高约 **118–124px**；Master 同高（第 4 行导出摘要）；左列 232–243、波形 746/895 不变；展开「特效」约 +100px、EQ 浮层 880×389 不改行高；5 轨纵向滚动。详见 §4.2/§4.4/§4.8/§5.3/§5.4/§8.4/§9.1 L、CONTRACT_V2 §11。
- **视觉风格（Apple Logic Pro 风格，用户要求改版，覆盖旧“玻璃/渐变”方案）**：见 3.9 与 CONTRACT_V2 §6。

### 1.4 v0.2 相对 v0.1 的变化

| 方面 | v0.1（历史归档，仅作对比） | v0.2 |
|---|---|---|
| 桌面外壳 | pywebview（Python 窗口） | **Electron**（Node 主进程 + 预加载 + Python RPC 子进程） |
| 启动方式 | `python backend/main.py` / `.command` | `npm run electron:dev`（开发）/ 安装包 dmg/nsis / `scripts/start_*.{command,bat}` |
| 导航 | 六个平级页签（素材库/分离台/RVC 音色/人声训练/混音台/设置） | **项目**（首页/项目列表/新建项目/项目详情）+ **独立工具**（分离台/音色转换/人声训练/混音台）+ 设置 |
| 项目入口 | 素材库导入（可多选/拖拽）后自动成为当前项目，顶部项目选择器 | **新建项目**页（必须上传原唱、可选项目名/分离选项/自动开始分离）；**项目列表**管理；不再有顶部项目选择器 |
| 项目内流程 | 分散在多个页签 | **项目详情页**内「分离 → 音色 → 混音」三阶段串联，页内切换、上下文不丢 |
| 工具 | 与项目耦合（分离台/RVC/训练/混音均作用于当前项目） | 四个**独立工具页**不依赖项目（临时会话；分离用 ephemeral 项目、音色转换用 `convert_file`、训练支持多文件、混音用 files 模式） |
| 窗口/顶栏 | 系统标题栏 | **自绘顶栏**：mac 红绿灯留白 / win 自绘按钮；品牌、面包屑、任务中心、引擎胶囊、新建项目 |
| 打包/分发 | 源码运行 + 安装脚本 | electron-builder：macOS dmg/zip、Windows nsis/zip；GitHub Actions；应用图标 |
| 运行环境 | 脚本先装好 UVR/Applio/模型 | **首启引导**：无 Python 也能开窗；首页/设置可一键安装运行环境（`run_setup`；**v0.2.3 起自动下载缺失模型，约 1.5GB；失败不致命**）并查看进度；模型缺失/失败可在设置页提示框/缺失依赖区一键下载 |
| 删除/替换 | — | 移除 pywebview、`backend/main.py`、六页签、素材库页、顶部当前项目选择器、`RVC 音色`页；原能力迁移到项目详情与工具页 |
| 外部 RVC 模型 | 把模型文件夹手动放进模型目录后刷新/重启扫描 | **应用内「导入模型」**（3 个入口：人声训练模型列表/音色转换/项目音色阶段）；仍兼容手动放入模型目录 |
| 视觉风格 | 深色玻璃 + 紫青渐变 | **Apple Logic Pro 风格**：中性深灰、扁平面板、单一 Logic 蓝强调、系统字体、紧凑专业；混音台改通道条（v0.2.2 二轮再改横向轨道行，见 4.8/5.3）；无渐变/毛玻璃/霓虹；图标改石墨+银白声波/音符 |
| 转换轨/结果命名（v0.2.1） | 「人声 → 模型」长源名（`人声（已去混响/降噪）→ test01`） | **音色名（模型名，如 `test01`）**；源人声/保存点/参数在子标题或来源信息；旧 workspace 旧 label（含 `→`）取箭头后音色名，回退 `model_id`/「转换轨」；混音通道条/结果列表/选择器统一 |
| 电音处理（v0.2.1） | 仅靠参数调优（protect/index_rate/F0） | 新增可选**去电音修复（S/SH 电音，实验性）**：长 S/SH 高频用原始气声替换，默认 UI 开启、API 默认 false、可关 A/B、失败回退；+ 「自然（少电音）」预设（`protect 0.33` / `index_rate 0.5` / `rmvpe`）；**只修该类电音，模型/素材仍是第一因素** |
| 应用名/图标（v0.2.1） | 菜单栏/关于可能显示 Electron；旧图标（声波+细环+蓝弧） | **打包 app** 的菜单栏/Dock/切换器/关于/进程名=**MusicCover Studio**（dev 源码运行菜单栏顶层/Dock/切换器仍 Electron，属运行时限制；验收以打包 app 为准）；**极简石墨图标**（银白 5 栏声波 + 中间 Logic 蓝；无圆环/星弧/投影） |
| 预览波形拖动（v0.2.2） | 仅点击跳转；不能按住拖动 | **所有预览波形**（分轨/转换轨/源人声/混音通道/transport）支持**鼠标按住拖动**（pointer capture + rAF、grab 光标）+ 键盘 ←/→/Home/End；预览卡片按下先暂停、松开从落点播放；混音台播放中实时 seek；见 3.10 |
| 混音音色与干湿（v0.2.2） | 仅音量/声像/M/S/主音量 | 每轨新增**透亮度**（-12…+12 dB，3200 Hz 高架 EQ）与**干湿度**（0–100%，1.2 s 确定性卷积混响，干=1−湿）；实时预览与导出同配方、尾部截断、重置清零；**是确定性 DSP，不是 AI 音质修复**；见 5.6 |
| 卡片布局（v0.2.2） | 左右不等高卡片、下方漂移、主操作位置不固定 | **子页签**（分离设置\|结果、转换\|模型库\|结果、混音\|导出、训练设置\|模型与保存点）+ **底部固定操作栏**（摘要+主按钮）+ **等高卡片**；1280×800/1440×920 无横向滚动、主操作始终可见；见 3.11 |
| 混音台布局（v0.2.2 二轮反馈） | Logic 竖向通道条（每轨一列、竖直推子；透亮度/干湿度常显） | **横向轨道行**（每轨一行）：左列=轨道名/kind/子标题 + M/S/试听/删除 + **响度滑块**（v0.2.2 历史 -60…+6 dB 步 0.5；v0.2.5 起 ±24、0 dB 居中）+「特效」按钮+重置；右列=横向长波形（~52px，可拖）；**「特效」默认折叠**（折叠不渲染；展开=声像/透亮度/干湿度；同时只展一轨）；**Master 横向行**（主音量，无特效）；**底栏 68px/单行摘要/主按钮 42px/次按钮 36px**；无竖推子/竖向通道条；见 4.8/5.3/5.6 |
| 混音台布局（v0.2.2b） | 竖向通道条 → 横向轨道行；「特效」默认折叠不展示（含声像/透亮度/干湿度）；响度 -60…+6 dB 步 0.5（v0.2.2 历史；v0.2.5 起 ±24、0 dB 居中）；Master 横向行 | 每轨左列「特效」按钮展开；非默认显示摘要；README/QUICKSTART/FAQ 明示“默认折叠不是缺失”；Master 无特效；QA layout/interact 覆盖 |
| 声像/电平律（v0.2.2 修复 P1） | 预览用 StereoPanner；立体声轨居中 −3 dB 偏差 | 前端改 **splitter/gainL/R/merger**（mono×0.70710678 上混），与后端 `_pan_gains` 同律；立体声居中 0 dB、单声道居中 −3.01 dB、硬左/硬右只留一侧；**后端 pan 律未变**（旧输出逐位一致）；详见 5.3/5.6、CONTRACT_V2 §8.2 |

> v0.1 的核心引擎能力（UVR 分离/去混响/降噪/多人声、RVC 模型与保存点、训练一键化、混音实时预览与导出、中间产物清理、版权合规）在 v0.2 全部保留；详见第 5 节能力规格与第 9.2 节 v0.1 历史。

> **v0.2.1 增量（用户反馈）**：converted 轨以音色名命名；可选去电音（S/SH 实验性）+ 自然预设；应用名 MusicCover Studio；极简石墨图标。详见 1.3/1.4/3.9/4.4/4.6/4.8/5.2/8.3 与 `docs/DE_ELECTRIC.md`。
>
> **v0.2.2 增量（本次用户反馈）**：① 所有预览波形支持鼠标拖动进度指针（含混音通道/transport；键盘可用）；② 混音台每轨「透亮度」(-12…+12 dB，3200 Hz 高架) 与「干湿度」(0–100%，1.2 s 确定性卷积混响；实时预览与导出同配方、尾部按总时长截断、重置)；**确定性 DSP，不是 AI 音质修复**；③ 卡片布局重做：子页签 + 底部固定操作栏 + 等高卡片；④ 版本 0.2.2。详见 3.10/3.11/4.4/4.6/4.8/5.3/5.6/8.4、CONTRACT_V2 §8 与 `docs/MIXER_DSP.md`。

### 1.5 设计原则

1. **两条主线都顺**：想完整做一首歌 → 走「新建项目 → 项目详情三阶段」；只想临时用某个能力 → 走「独立工具」。不强迫用户为一次转换建项目，也不让「项目」退化成文件列表。
2. **本地优先、隐私安全**：音频不出本机；工具页临时结果和导出位置透明；清理操作可控（设置页可清理临时工具项目/缓存）。
3. **过程可见、失败可读**：所有耗时任务有阶段/进度/日志；报错说清「发生了什么 + 下一步怎么办」，不甩英文堆栈、不白屏。
4. **不丢已有成果**：长任务后台运行，切页不中断；重跑/删除等破坏性操作先二次确认；失败不清空原曲与已完成模型；训练失败保留已生成保存点（标记未完成）。
5. **所见即所得**：混音台监听与导出同口径；保存点试听与整首转换使用同一模型/保存点；工具页结果可试听、可在 Finder/资源管理器显示。
6. **自动清理中间产物**：分离/训练过程的临时文件自动清理；用户只需看到最终成品（伴奏/人声/说话人/合唱/转换/导出/模型）。
7. **桌面级体验**：自绘顶栏与品牌一致、窗口控制符合平台习惯、任务中心与引擎状态全局可见、1280×800 可用。

### 1.6 明确不做（v0.2 非目标）

- 不做在线音乐下载/搜索/曲库，不提供绕过付费或 DRM 的能力；`.ncm` 解密仅用于用户本地已合法获得的文件。
- 不做 AI 作曲/作词/自动演唱/自动修音准（Auto-Tune）/歌词对轴/MV 或视频导出。
- 不做多轨录音、实时麦克风监听、专业效果器（EQ/压缩/混响/母带）、多轨剪辑/裁切/淡入淡出、自动化包络。
- 不做账号、云同步、协作、分享社区。
- 不做移动端/网页版；不提供 Linux 官方安装包；Intel Mac 未验证。
- 不做「把同时发声的合唱拆成两人各自独立声部」（见 8.1）。
- 不承诺任意歌曲完美分轨或任意素材训出高质量音色（见第 8 节）。

---

## 2. 目标用户与典型场景

### 2.1 用户画像

| 画像 | 特征 | 最在意什么 | 主要入口 |
|---|---|---|---|
| **小满 · 翻唱爱好者**（核心） | 学生/上班族，会唱歌但不懂音频工程 | 安装简单、别让我看命令行；能不能一步步出成品；我的声音会不会被传上网 | 首页 → 新建项目 → 项目详情（分离→音色→混音） |
| **阿遥 · 二创/虚拟歌手玩家** | 常做对唱、多人和声、VOCALOID 曲 | 多人歌能不能拆 A/B 各自换音色；合唱段怎么办；混音能否分别调音量 | 新建项目 → 项目详情·分离（多人声）→ 音色 → 混音 |
| **老陈 · 音色模型玩家** | 有自己录音素材，愿意花时间训练、对比保存点 | 训练是否全自动；每个 epoch 能不能试听挑最好的；能否不建项目直接训练/转换 | 工具·人声训练 → 工具·音色转换 / 项目·音色 |
| **小林 · 快速出片/临时需求** | 只想临时分离一首歌、换一段人声或混几段音频，不想建项目 | 随用随走、结果好找、用完能清理 | 工具·分离台 / 音色转换 / 混音台 |

### 2.2 核心场景（用户故事总览）

- **S1 新手第一首翻唱**：小满打开应用 → 首页「新建项目」→ 上传网易云 `.ncm` 原唱 → 保持默认（自动开始分离）→ 到项目详情看分离进度 → 进「音色」阶段（没有模型则去「人声训练」工具训练/或放入已有模型）→ 转换 → 进「混音」阶段调平衡 → 导出 MP3。
- **S2 把对唱拆开换音色**：阿遥新建项目 → 分离阶段开启「多人声分轨」→ 得到伴奏 + 人声 A/B + 合唱/重叠 → 音色阶段分别把 A、B 换成不同模型（合唱轨保留或整体转换）→ 混音阶段平衡后导出。
- **S3 训练自己的专属音色**：老陈不建项目，直接在「工具·人声训练」上传多段干净人声（或从项目预选）→ 设名称/轮数/保存间隔 → 一键训练 → 逐个试听保存点 → 设为当前 → 在「工具·音色转换」或项目「音色」阶段使用。
- **S4 临时换一段人声**：小林在「工具·音色转换」上传一段人声 → 选模型与保存点（试听）→ 转换 → 试听/在 Finder 显示 → 清理。
- **S5 临时分离或临时混音**：小林在「工具·分离台」上传一首歌 → 立即分离 → 试听/导出/在 Finder 显示 → 清空临时结果；或在「工具·混音台」添加几段音频 → 调音量/声像 → 导出 WAV/MP3。
- **S6 首次启动/换新电脑**：用户安装 dmg/exe 后首次打开，应用提示运行环境尚未安装 → 在首页/设置点「安装/修复运行环境」→ 看进度/日志（**v0.2.3 起自动安装 Python/UVR/Applio/FFmpeg 并下载缺失模型约 1.5GB/RVC 约 780MB；模型失败不致命**）→ 若仍缺，设置页提示框「一键下载缺失依赖」/「缺失依赖」区补齐 → 开始新建项目。**已发布 v0.2.2 用户**：安装不含模型，需手动到设置页点「一键下载全部」（issue #1 临时解法）。
- **S7 多项目与继续**：从首页「最近项目」或项目列表打开上次的歌 → 项目详情保留在对应阶段继续；切到工具页处理别的素材再回来，项目上下文不丢。

---

## 3. 信息架构与全局框架（v0.2）

### 3.1 路由与导航

**侧边栏**（固定左侧；中性深灰侧栏 `#1C1C1E`/`#232326`，细发丝分隔，与内容区有清晰分隔；无玻璃/模糊；当前项用浅灰底或蓝色细描边；若存在工具页临时项目，显示「N 个临时工具项目」入口（→ 设置清理））：

```
工作区
  ├─ 首页            #/
  └─ 项目            #/projects
工具
  ├─ 分离台          #/tools/separate
  ├─ 音色转换        #/tools/voice
  ├─ 人声训练        #/tools/train
  └─ 混音台          #/tools/mixer
底部
  ├─ 运行环境状态（全部就绪 / 缺依赖 / 未安装；点击去设置）
  └─ 设置            #/settings
```

**全部路由（hash 路由）**：

| 路由 | 页面 | 类型 | 备注 |
|---|---|---|---|
| `#/` | 首页 | 工作区 | 概览/主行动/最近项目/工具入口/最近任务 |
| `#/projects` | 项目列表 | 工作区 | 项目卡片、打开/删除、新建项目 |
| `#/projects/new` | 新建项目 | 工作区 | **必须上传原唱**；创建后跳 `#/projects/<id>` |
| `#/projects/:id` | 项目详情 | 工作区 | 三阶段：分离 / 音色 / 混音；阶段可通过页内步骤或 URL（如 `?stage=separate|voice|mixer`，实现以实际为准） |
| `#/tools/separate` | 工具·分离台 | 工具 | 临时会话（ephemeral 项目） |
| `#/tools/voice` | 工具·音色转换 | 工具 | 临时会话（`convert_file`） |
| `#/tools/train` | 工具·人声训练 | 工具 | 多文件上传 + 模型列表；可选 `?from=<projectId>&stems=...` 预载 |
| `#/tools/mixer` | 工具·混音台 | 工具 | 多文件音轨 + `export_mix` files 模式 |
| `#/settings` | 设置 | 全局 | 运行环境/依赖/数据/清理/高级/关于 |

- 侧边栏当前项高亮；切换页面不重置全局状态（引擎状态/任务中心保持）。
- 不存在的路由 → 回首页或显示「页面不存在」；不存在的项目 id → 项目详情显示「项目不存在或已删除」+ 返回项目列表。
- 浏览器前进/后退与 hash 同步（Electron 内可用）。

### 3.2 顶栏工具栏（全应用固定）

高度约 **44–48px**，**深灰实色 `#2A2A2D`（无模糊/无玻璃）**，底部 1px `#3A3A3D`；整条顶栏为可拖拽区域（`-webkit-app-region: drag`），所有可点击元素为 `no-drag`。品牌名 13–14px 中等字重（不做发光渐变字）；面包屑 12px 灰色、当前项白色；右侧「新建项目」为**蓝色小按钮（非渐变）**；任务中心为图标按钮（运行中显示蓝色小圆点/数字角标）；引擎状态为小指示（绿点/黄点 + 一行小字）；非 mac 窗口按钮为细线图标（悬停 `#3A3A3D` 弱底或红色关闭）；可用分隔线把工具栏分成 2–3 区段。

| 区域 | 内容 | 规则 |
|---|---|---|
| 左端 | **macOS**：红绿灯留白（约 78px，`titleBarStyle: hiddenInset`，系统红绿灯显示在留白处）；**Windows/Linux**：品牌图标（非 mac 不放红绿灯留白） | 留白区不可放文字/按钮，避免与红绿灯重叠 |
| 品牌 | 品牌图标（`web/public/brand-icon.svg`，与 Electron 应用图标同源）+ 产品名 MusicCover Studio（可点击回首页） | 图标+名称在顶栏与侧边栏保持一致 |
| 中左 | **面包屑**（见下表） | 当前页/阶段清晰；可点击上级返回 |
| 右侧 | ① **新建项目**主按钮（仅在首页/项目列表显示）② **任务中心**（运行中任务数角标；点击弹出浮层：最近任务/进度/阶段/日志）③ **引擎状态胶囊**（全部就绪 / 缺依赖 / 运行环境未就绪；点击去设置）④ **窗口按钮**（仅 Windows/Linux：最小化 / 最大化·还原 / 关闭；macOS 不显示） | 可交互元素 `no-drag`；任务中心与引擎胶囊在全应用可见 |

**面包屑规则**：

| 当前页面 | 面包屑 |
|---|---|
| 首页 | `工作区 / 首页` |
| 项目列表 | `工作区 / 项目` |
| 新建项目 | `项目 / 新建项目` |
| 项目详情 | `项目 / <歌名> / <阶段>`（阶段=分离/音色/混音；概览时可为 `项目 / <歌名>`） |
| 工具页 | `工具 / <工具名>`（分离台 / 音色转换 / 人声训练 / 混音台） |
| 设置 | `设置`（或 `工作区 / 设置`） |

**窗口按钮行为（Windows/Linux）**：最小化 → 窗口最小化；最大化/还原 → 切换最大化并更新图标；关闭 → 关闭窗口并退出应用（**无关闭确认弹窗**；若有任务运行会被中断、子进程树被清理；界面/文档提示运行任务时勿关闭）。macOS 使用系统红绿灯，不显示自绘按钮。

**任务中心**：角标 = 运行中/排队中任务数；点击展开最近任务（任务名、所属项目/工具、状态、阶段、进度、消息、最近时间）；可展开日志；失败任务保留错误；可点击任务跳转到相关页面（若实现）。任务完成/失败通过 Toast 与角标更新反馈。同一时间重任务串行（见 6.1/6.6）。

**引擎状态胶囊**（实际文案）：`引擎就绪`（绿，UVR/RVC/多人声/FFmpeg 就绪）；`缺 N 项依赖`（黄，模型待下载）；`多人声未就绪`/`多人声不可用`（黄）；`环境未就绪`（红，未检测到 Python）；`后端未连接`（红）；`N 项待处理`（黄）；点击进入设置页；与设置页/侧边栏状态同步（侧边栏：`运行环境未就绪`/`引擎就绪`/`部分引擎未就绪`；设置页「缺失依赖」显示 `全部就绪` 或 `N 项`）。

### 3.3 应用外壳与窗口

- 默认窗口 **1440×920**，最小 **1120×720**；深色背景；窗口标题 `MusicCover Studio`；应用名/图标见 1.3/第 8 节。
- 启动：显示加载态（品牌/加载动画）→ 读取工作区状态与运行环境 → 进入界面；即使 Python 未找到也能进入（见 3.5）。
- **关闭窗口即退出应用**（macOS 也如此，不驻留 Dock）：退出前终止 Python/UVR/Applio/安装子进程树（`before-quit` 等待清理后退出）；运行中任务会被中断（见 6.1、O10）。
- 系统菜单/快捷键：以实际实现为准；至少支持常见文本输入与复制粘贴；退出会中断运行中的任务（见 6.1）。
- 单实例：重复启动同工作目录的第二个实例 → 聚焦已有窗口（不新开实例、不损坏已有任务/数据）。
- **图标**：Dock/任务栏显示应用图标；窗口内顶栏/侧边栏/空状态使用品牌图标；关于页显示版本与图标。

### 3.4 项目 vs 独立工具（两套上下文，用户心智模型）

| 维度 | 项目（工作区） | 独立工具 |
|---|---|---|
| 定位 | 一首歌的完整制作流水线（持久保存） | 一次性能力，随用随走 |
| 入口 | 新建项目 / 项目列表 / 最近项目 | 侧边栏「工具」四个页 |
| 上下文 | 绑定一首原唱；分离→音色→混音三阶段共享 | 不依赖、不选择项目；只处理你本次上传/添加的素材 |
| 产出归属 | 原曲、stems、转换轨、导出都在项目目录；项目列表可见 | 分离：临时项目（ephemeral，**不进入项目列表/首页统计**）；音色转换：`workspace/tools/convert/` 单文件；训练：模型进入模型列表（全应用可用）；混音：`workspace/exports/` |
| 生命周期 | 直到用户删除项目 | 会话内保留（页面用 `localStorage` 记住列表，切换页面/重启后回来可继续）；临时项目可在工具页或设置页清理；输出文件可手动清理或在 Finder 中处理 |
| 删除/清理 | 删除项目 = 原曲+stems+转换+项目导出（不可恢复） | 清空临时结果/移除音轨/清理临时工具项目（不删模型/不删项目）；转换/导出输出文件保留至手动删除（或随临时清理一并清，按实现） |
| 适用 | 想完整做一首翻唱、保留每一步结果 | 只想分离一首歌、只想换一段人声、只想训模型、只想混几段音频 |

**工具页临时会话规则（重要）**
1. 工具页**不显示项目选择器**，也不影响当前项目；不把临时结果写进任何项目。
2. **分离台**：通过 `import(ephemeral:true)` 建临时项目（名称可为「临时 · <原文件名>」）；不进入项目列表/首页「最近项目」/项目数统计；结果可在本页试听、在 Finder 显示、重新分离（确认清空旧临时结果）、清空临时结果；可给出「最近临时结果」列表（按时间，来自 ephemeral 项目）；设置页「清理临时工具项目」可一次清空全部。
3. **音色转换**：上传的人声经 `save_upload` 进入工作目录，`convert_file` 输出到 `workspace/tools/convert/`；不建项目、不写项目 stems；结果可试听/在 Finder 显示/继续转换；模型/保存点使用全局模型列表（含工具训练产出的模型）。
4. **人声训练**：上传多个素材文件（`save_upload` 后以 `files` 形式提交，1 个或多个）；模型进入全局模型列表（**模型是持久资产**，不随临时会话清理）；训练集保留在 `workspace/datasets/<模型名>/`，可手动清理；失败保留已生成保存点（见 5.2）。
5. **混音台**：添加的音频文件为本次临时音轨（工作目录内文件），`export_mix(files)` 输出到 `workspace/exports/`；不写项目目录；移除音轨/清空只影响本次列表，不删源文件（除非用户手动删除；以实际实现为准）。
6. **会话记忆**：页面用 `localStorage` 记住本次/上次的临时项目 id、文件路径/列表与参数，切到别的页再回来可继续；清除浏览数据/换 workspace/清理后失效并按空状态处理。
7. **清理**：工具页提供「清空当前临时结果/清理全部临时项目」；设置页提供「清理临时工具项目」（`cleanup_tool_projects`，**只删 ephemeral 项目**）与「清理音频缓存」；**`cleanup_tool_projects` 不删 `tools/convert/`、`exports/`、`uploads/`、模型、训练集、持久项目**——这些需手动清理（或设置清理缓存）；清理前二次确认（说明不会删模型/项目/用户输出）。
8. 工具页与项目页共用同一套能力组件与校验，但**项目页限定当前项目**（不能选其他项目/其他来源）。

### 3.5 首次启动与运行环境引导

> 运行环境 = Python 运行依赖 + UVR 引擎 + Applio（RVC）引擎 + 可选多人声（sherpa-onnx）。**v0.2.3（issue #1 修复）起**：「安装/修复运行环境」（`run_setup`）在装引擎的同时**自动下载缺失模型**（约 1.5 GB；RVC 预训练约 780 MB；`--with-models`/`-WithModels`）；模型下载失败**不致命**，运行环境仍可用，按提示去设置页重试即可。两者都就绪后才能跑分离/转换/训练；仅浏览项目/设置不需引擎。**已发布 v0.2.2**：安装运行环境不下载模型，需在设置页手动一键下载。

**状态与引导**：

| 状态 | 判定 | 用户看到什么 | 可做什么 |
|---|---|---|---|
| **① 运行环境未安装** | `runtime_info().python_found === false`（或 Python 可用但引擎未装，检测为引擎不可用） | 应用仍正常打开；**顶部横幅「运行环境尚未就绪…前往设置安装」+ 首页 FIRST RUN 首次启动卡**（欢迎/安装·修复本地运行环境/三步：安装运行环境→下载模型资源→开始制作/路径/手动命令/复制命令/安装·修复/重新检测/重试连接后端）；设置页同款 RUNTIME 引导；顶部胶囊 **「环境未就绪」**；新建项目/上传/转换/训练按钮禁用并提示；侧边栏工具入口仍可浏览 |
| **② 引擎就绪但缺模型/依赖** | 引擎可用，但 `deps.length > 0` 或模型/预训练缺失 | 顶部横幅/胶囊「缺依赖 / N 项待下载」（RVC 预训练详情补「（设置页可一键下载）」）；**设置页提示框「检测到 N 项需要处理」内「一键下载缺失依赖（约 X MB）」**（`settings-warning-download`；v0.2.3）+ 下方「缺失依赖（N 项）」+「一键下载全部（N 项）」；相关按钮禁用/提示 | 提示框/缺失依赖区一键下载（`download_deps`；同源）；下载中 spinner/禁用；完成后自动重检；v0.2.3 下载支持重试（4 次尝试/退避 0.5/1/2s）/断点续传（`.part`+Range）/镜像回退；失败可重试/手动下载（INSTALL） |
| **③ 全部就绪** | 引擎可用且 deps 为空 | 顶部胶囊「全部就绪」；首页状态正常；开始制作 | 全部功能 |

**首启流程（新用户）**：
1. 双击安装后的应用（或 dev 启动）→ 窗口打开。若 Python 未找到：首页/设置出现引导，不阻塞界面。
2. 点「安装/修复运行环境」→ 主进程在后台执行安装脚本到引擎目录（打包版 `userData/engines`；dev `repo/engines` 或指定 `MUSIC_COVER_ENGINES_DIR`）；**v0.2.3 起 macOS 自动追加 `--with-models`、Windows `-WithModels`**：安装 Python/UVR/Applio/FFmpeg **并下载缺失模型**（约 1.5 GB；RVC 预训练约 780 MB；典型再加 5–20 分钟，首次较久）；界面展示 `setup_status`（idle/running/done/error）与日志尾部；日志写入 `userData/logs/setup.log`；可切页但建议保持应用开启、不要关闭。
3. 安装完成 → 主进程自动重新探测 Python，并在下一次请求时惰性拉起后端（无需手动重启；若界面仍显示未就绪可点刷新/重启应用）；引擎状态变为可用。**若模型下载失败**：安装仍成功（退出码 0），`MODELS_STATE` 标明未全部完成；`run_setup` 完成且仍有缺失 → warning toast「运行环境已就绪，仍有 N 项模型未下载 / 点「一键下载全部缺失依赖」重试（约 X MB）；也可重新运行安装/修复」；不会让整个安装失败。
4. 若仍缺模型（失败/中断/只装了一部分）：到「设置」——提示框内「**一键下载缺失依赖（约 X MB）**」或「缺失依赖」区「一键下载全部（N 项）」（UVR 五类 + RVC 预训练 + 多人声离线模型，完整约 1.5 GB；可只下所需项）→ 全部就绪。
5. 首页「新建项目」开始第一首翻唱；或先看 QUICKSTART。

**规则与边界**
- Electron 应用必须**无 Python 也能打开**（不允许启动即白屏/崩溃）；错误信息可读（Python 路径/安装命令/日志位置）。
- **安装运行环境与模型下载（v0.2.3 起）**：`run_setup` 负责 Python/引擎/脚本环境（安装到引擎目录，含 app-venv、uvr-venv、Applio）**并在 `--with-models`/`-WithModels` 下自动下载缺失模型**；`download_deps` 仍负责模型资源（统一在 `workspace/models/{uvr,rvc,diarization}`；RVC 预训练在 `engines/Applio/rvc/models`）。**模型下载失败不影响运行环境安装**（非致命）；安装后仍有缺失 → 设置页提示框/缺失依赖区一键下载重试。UI 需说明两者关系（自动下载但失败可重试），不再要求用户必须手动两步。旧版 v0.2.2 安装不含模型（issue #1）。
- 安装/下载过程中切页不中断；关闭应用会中断安装/任务（提示）；安装日志 `userData/logs/setup.log`、后端 stderr `userData/logs/python.log`（dev 路径对应数据/应用目录，见 INSTALL/ELECTRON）；失败可重试。
- 手动方式：未安装/安装失败时，用户可按 `docs/INSTALL.md` 手动执行安装脚本或指定已有 Python/引擎路径（高级设置）；环境变量 `MUSIC_COVER_PYTHON` 等仍可用。**v0.2.3 手动命令含 `--with-models`（mac）/`-WithModels`（Win）**（`setupManualCommand`/复制命令自动带；设置页展示 `bash "<script>" --engines-dir "<engines>" --with-models` / `powershell -ExecutionPolicy Bypass -File "<script>" --engines-dir "<engines>" -WithModels`）。
- 打包版不包含引擎与模型（不打包 `engines/`/`workspace/`/`models/`），因此首次使用需要安装运行环境 + 下载模型并联网。
- 首次启动可展示一次性合规提示（合法音频/授权声音）；不阻塞操作。

### 3.6 任务中心与全局任务规则

- 所有耗时操作统一走后台任务：导入/新建项目、分离、转换、训练、保存点试听生成、导出混音、下载依赖、清理临时工具项目、安装运行环境（原生）。
- **任务中心**（顶栏）：角标 = 运行中/排队中数量；浮层展示最近任务（任务名、所属项目/工具、状态、阶段、进度、消息、日志可展开）；失败任务保留错误；任务完成/失败有 Toast 与角标更新。
- **重任务串行**：分离、转换、训练、保存点试听生成为重任务，全局同一时间只跑一个（其余排队，状态「排队中」）；导出/下载不占重任务槽（按实现）；模板/导入/清理为轻任务。
- **同项目互斥**：同一项目已有任务运行时，再提交作用于该项目的任务会被拒绝并提示等待；工具页互不占用项目。
- **后台运行**：切页/切项目不中断；**关闭窗口/退出应用（macOS 关闭窗口即退出）会终止运行中的 Python/UVR/Applio/安装子进程树并中断任务**（训练/分离/转换需重新开始；已完成 stems/保存点/模型保留；未完成的临时文件可能残留）；运行任务时请勿关闭应用。
- **MPS 并发**：Apple Silicon 上多个 RVC 训练/推理进程并行会卡死/极慢；应用内已串行 + 单实例；不要同时开多个实例/脚本并行 RVC（见 8.5）。
- 失败/中断处理：保留已完成产物；错误可读（原因 + 下一步）；日志保留近期任务。

### 3.7 数据与文件位置（用户可见）

**开发模式（dev，仓库内）**：`MUSIC_COVER_DATA` 默认 `repo/workspace`；引擎默认 `repo/engines`（兼容本机 `../envs/uvr`、`../rvc/Applio`、`../models/*` 自动探测，见 INSTALL/ELECTRON）。
**安装包（packaged）**：`MUSIC_COVER_DATA = <userData>/workspace`；`MUSIC_COVER_ENGINES_DIR = <userData>/engines`；`MUSIC_COVER_APP_DIR = app.getAppPath()`。macOS userData = `~/Library/Application Support/MusicCover Studio/`；Windows = `%APPDATA%\MusicCover Studio\`。设置页显示实际路径并可「打开工作目录」。

```
<userData 或 repo>/                 # mac: ~/Library/Application Support/MusicCover Studio/；win: %APPDATA%\MusicCover Studio\
├── workspace/                      # 用户数据（MUSIC_COVER_DATA）
│   ├── projects/<项目>/            # 项目（持久）：original/、stems/、exports/、project.json
│   │   └── 临时项目（ephemeral）也在此，但不进项目列表
│   ├── tools/convert/              # 工具·音色转换输出（convert_<ts>_<模型>.wav）
│   ├── exports/                    # 工具·混音台导出（mix_<ts>.wav/.mp3）
│   ├── models/{uvr,rvc,diarization}/  # 模型统一在 workspace/models（UVR/多人声/用户 RVC 模型；可被设置覆盖）
│   ├── datasets/<模型名>/          # 训练集（按模型名保留，可手动清理）
│   ├── cache/audio/                # 预览缓存（可清理）
│   ├── uploads/                    # 上传/暂存文件（拖拽/选择文件进入；可清理）
│   ├── logs/                       # 训练/任务日志
│   └── settings.json               # 路径与设置
├── engines/                        # 运行环境（run_setup 安装到此处；打包版为 userData/engines）
│   ├── app-venv/  uvr-venv/  Applio/             # Applio/rvc/models 含 RVC 预训练资源
│   └── ...（按 INSTALL/ELECTRON 实际布局）
└── logs/                           # 打包版应用日志：setup.log（运行环境安装）、python.log（后端 stderr）
```

> 说明：RVC 预训练资源（ContentVec/RMVPE/FCPE/f0G40k/f0D40k）位于 `<engines>/Applio/rvc/models`；UVR 模型、多人声离线模型、用户 RVC 模型统一在 `<workspace>/models`（以设置页/`settings.json` 实际值为准）。

- **项目导出**：`projects/<项目>/exports/mix_<时间戳>.<ext>`（项目详情·混音阶段）。
- **工具导出**：`workspace/exports/mix_<时间戳>.<ext>`；工具转换：`workspace/tools/convert/convert_<时间戳>_<模型>.wav`。
- **删除项目**：删除项目目录（原曲 + stems + 转换轨 + 项目导出），不可恢复；**不删模型/训练集/工具输出**。
- **删除模型**：删模型目录（保存点 + 试听 + 索引），不删训练集（`datasets/<模型名>/` 需手动清理），不影响项目内已转换轨与工具转换输出。
- **清理临时工具项目**（设置页）：**只删除 ephemeral 项目**（含其临时 stems）；**不删**持久项目、模型、训练集、`tools/convert/`、`exports/`、`uploads/`（工具输出/导出需手动清理；缓存用「清理音频缓存」）。
- **清理缓存**（可选）：清 `cache/audio` 预览缓存；下次试听会重新生成。
- **卸载/重置**：删除应用 + `<userData>`（或 workspace/engines）即可；保留模型可备份 `models/rvc/`。
- 数据/日志仅本机；不收集遥测；只有下载模型/运行环境安装时联网。

### 3.8 合规提示位

- **新建项目·上传原唱区**：一行小字「请仅上传你合法拥有的音频；`.ncm` 解密仅限个人合法获得的文件」。
- **工具·分离台/音色转换/人声训练/混音台**：相应提示（合法音频 / 授权声音 / 输出用途）。
- **设置·关于与合规**：完整版权与合规提示、开源组件、单实例/并发/免责声明。
- **首次启动**（可选）：一次性合规提示（确认后不再出现，若实现）。
- 详见第 8 节。

### 3.9 视觉与字体规范（Apple Logic Pro 风格，用户要求改版）

> 依据 CONTRACT_V2 §6；覆盖 v0.2 早期「深色玻璃/紫青渐变」方案。目标：像正规专业桌面音频工作站（Logic Pro），不是营销落地页。

**颜色/表面**
- 背景：`#1C1C1E`（窗口底）/ `#232326`（面板）/ `#2A2A2D`（次级面板、顶栏）/ `#303034`（悬停）/ `#3A3A3D`（分隔、1px 描边）。
- 文字：主 `#EDEDED`、次 `#C7C7CC`、弱 `#98989D`、极弱 `#6E6E73`。
- 强调：**单一 Logic 蓝 `#4DA3FF`**（主按钮/选中/焦点/播放头），悬停 `#6AB4FF`；成功 `#4CD964`、警告 `#FFB300`、错误 `#FF453A`。**不使用多色渐变按钮**。
- 卡片 = 扁平深灰 + 1px `#3A3A3D` 边框 + 极小阴影（或无阴影）；圆角 6–10px（按钮 6–8、面板 8–10）；选中态浅灰底或蓝色细描边。
- **禁止**：`linear-gradient`/`radial-gradient` 作为主背景或按钮底色；`backdrop-filter: blur()`；发光 `box-shadow`；装饰性 `transform: scale()`；闪烁/大幅入场动画（允许 120–160ms opacity/位移微动效）。

**字体与清晰度（解决字体模糊）**
- 字体栈：`-apple-system, BlinkMacSystemFont, "SF Pro Text", "SF Pro Display", "PingFang SC", "Helvetica Neue", "Segoe UI", "Microsoft YaHei", sans-serif`；数字/时间/波形参数 `font-variant-numeric: tabular-nums`；等宽 `"SF Mono", ui-monospace, Menlo, Consolas`。
- 字号：正文 12.5–13.5px；**最小 11px（禁止 10–10.5px 正文/标签）**；面板标题 14–16px；页面标题 22–26px；工具栏标签 12px；按钮 12.5–13px；行高 1.4–1.5。
- **移除** `-webkit-font-smoothing: antialiased` 与 `text-rendering: optimizeLegibility`（暗底上会让小字发虚/过细），用默认 `auto`；文字祖先不使用 `transform/scale/zoom/filter/backdrop-filter/will-change`。
- Electron（已实现，V2-24）：`webPreferences.zoomFactor: 1`；`did-finish-load`/`dom-ready`/`did-navigate`/`zoom-changed` 复位 `setZoomFactor(1)`；`setVisualZoomLevelLimits(1,1)` + `disable-pinch`；`before-input-event` 拦截 Cmd/Ctrl + `+`/`=`/`-`/`_`/`0`（含小键盘）；`--mc-debug` 下同样锁定（npm/启动脚本自动映射 `--debug`）；保持高 DPI（不设 device-scale-factor）；`viewport width=device-width, initial-scale=1`。QA 可用 `__musicCoverQA.info()`/`triggerZoom("in"|"out"|"reset")` 验证。
- 布局：**100% 缩放下 1280×800 可用且无横向滚动**；不依赖 `zoom`/`transform: scale()` 适配。

**组件风格**
- 顶栏：Logic 控制栏风格（见 3.2）；首页：仪表盘（无大号渐变 hero）；新建项目/项目详情/工具页：面板式布局 + 清晰分组小标题（11–12px 灰色）+ 紧凑按钮工具栏；图标统一细线（1.5px stroke）同色系，不用彩色 emoji 作主要图标；动效仅 120–180ms 颜色/亮度变化。
- 混音台（v0.2.2 二轮改版）：**横向轨道行**（见 4.8/5.3）——每轨一行：左列=色点+轨道名+kind/状态徽标 + M/S/试听/删除 + 子标题 + **响度水平滑块（v0.2.5 起 -24…+24 dB 步 0.5、默认 0 dB 居中；旧 -60…+6 历史）+「特效」按钮 + 重置**；右列=**横向长波形**（高约 52px，可按住拖动；静音行变暗）；**「特效」下拉默认折叠**（展开=声像/透亮度/干湿度；同一时间只展开一轨）；**Master 横向行**（色点+Master+OUT L/R + 主音量 -24…+24 dB 步 0.5、0 dB 居中 + 导出摘要；无特效/重置/M/S）；**转换轨标题=音色名（模型名）**（v0.2.1；旧数据含 `→` 取箭头后音色名，回退 `model_id`/「转换轨」；按 `created_at` 排列、顺序不固定）；transport 在底栏；波形蓝/灰、播放头白/蓝细线；**没有竖推子/竖向通道条**；不用大圆角卡片 + 紫青渐变。

**应用图标与应用名（v0.2.1）**
- 图标：极简石墨（见 1.3）：纯色/极轻纵向层次的圆角 squircle + 5 根等宽圆角竖条声波（中间最高、对称递减；银白，仅中间一根 Logic 蓝 `#4DA3FF`）；**无圆环/星芒/蓝弧/投影/发光**；1024 透明外缘；`build/icon.*`、`brand-icon.svg`、`favicon.svg` 同一 mark；32/64 清晰；**对照图 `docs/screenshots/19-new-icon.png`**（1024 + brand 512/128/64/32）。
- 应用名：**打包 app** 的菜单栏顶层/关于面板/Dock/任务栏/Info.plist/进程名/窗口标题为 **MusicCover Studio**（`20-menubar-appname.png` 实测菜单栏 `MusicCover Studio 编辑 窗口 帮助`）；**源码 dev 运行**菜单栏顶层/Dock/切换器仍显示 Electron（`21-menubar-dev-electron.png`；仅自定义菜单项/关于/`info().appName` 为 MusicCover Studio）——**验收以打包 app 为准**（INSTALL/ELECTRON §8.1）。

**验收要点**：见 ACCEPTANCE N12/N17/N18/N19/N20、A3、U10/U11（应用名/图标）与 U1–U14（v0.2.1 增量）；用户可见步骤：100% 缩放、1280×800 无横向滚动；放大/缩小快捷键无效；小字最小 11px、不模糊；无渐变/毛玻璃/霓虹；通道条混音台；新图标 32/64 清晰；转换轨显示音色名；去电音开关/预设可用。

---

### 3.10 波形拖动交互（v0.2.2）

> 依据 CONTRACT_V2 §8.1。目标：让所有带波形的试听/预览位置可以像 DAW 一样「按住拖动」定位。

- **适用范围**：项目中所有使用 `Waveform` 的预览位置——StemCard 分轨/转换轨/结果卡片、VoiceWorkbench 源人声列表与转换轨卡片、MixWorkbench 每轨波形、混音台 transport 进度条。**ModelLibrary 无波形（仅试听按钮），不在此列**；Master 行无波形。
- **指针交互**：`pointerdown` 立即把播放指针移到按下位置并 `setPointerCapture`；按住拖动时指针连续跟随（`pointermove`，rAF 节流）；`pointerup/pointercancel` 结束；也支持点击定位。`cursor: grab/grabbing`、`touch-action: none`、拖动期间禁止选中文本。
- **预览卡片（StemCard/源人声/转换轨）**：按下时若正在播放先暂停；拖动期间只移动指针（进度/时间显示立即跟随）；**松开后从新位置播放**；若此前未加载/未播放，则加载后从落点开始播放。同一时刻仍只有一个试听（audition 单例）。
- **混音台通道波形/transport**：按下与拖动**实时 seek**（播放中从新位置继续；暂停时只移动指针）；不得因拖动重启整个页面/通道；松手后继续当前播放状态。
- **键盘与 aria**：波形/进度条为 `role="slider"`、`tabindex="0"`，带 `aria-label`/`aria-valuetext`/`aria-valuenow`（及 `data-progress`/`data-dragging`）；聚焦后 `←/→`（或 `↑/↓`）±2%、`PageUp/PageDown` ±10%、`Home/End` 到开头/结尾（`End`→末尾）；保留原点击/试听按钮行为；关键元素带 `data-testid="waveform"`、`transport-progress` 等（供自动化）。
- **非目标**：拖动只改变播放/定位位置与试听起点，**不修改音频**、不改变波形数据、不触发任务。
- **精度/设备**：定位精度受波形像素密度限制（极小窗口/超长音频）；可配合时间显示与键盘微调；鼠标/触控/触控笔按 Pointer Events 处理。

### 3.11 子页签、底部固定操作栏与等高卡片（v0.2.2）

> 依据 CONTRACT_V2 §8.3。目标：消除「左右两列卡片高度不一致、下方卡片漂移、主操作找不到」。

**三条原则**
1. **不再并排使用高度不可控的不对称卡片列**；功能分区改用**子页签**（`SubTabs`，Logic 风格分段/下划线标签，带数量 badge）：一次只展示一个页签内容；页签内容为单列或**等高网格**（`align-items: stretch`、等宽等高、固定 min-height）。
2. **底部固定操作栏**（`BottomActionBar`，sticky 于内容区底部、实色 + 顶部分隔线、**高约 68px（`--actionbar-h: 68px`；用户多轮反馈定稿单行）**）：**右侧主按钮约 42px、次按钮约 36px**；**左侧单行摘要**：关键数据压缩为一排 chips（Voice：源/模型/保存点/去电音/参数/结果；Mix：transport 时间/发声轨数/主音量/格式/音色/保存；分离：结果数/选项/重分离提示；训练：素材/模型/轮数/提示；新建：原唱/项目名/自动分离/提示；工具页同构；**≤1360px 隐藏次要 chips**：Voice 预设/输出/修复提示、Mix 保存、项目分离 转换轨条数；1440 显示；关键 chips 不压缩、名称超长省略+`title`）；不遮挡内容（**内容区底部留白 108px**）；**Toast 位于底栏上方（bottom 88px）**不重叠；切页签/滚动时位置固定。
3. 卡片统一 `.card` 间距/内边距/圆角/标题层级；列表/网格行高一致；无内容时用等高 `EmptyState`，避免高度突变。

**页面规划（实现可微调，但必须达成「无不对称、下方不漂移、主操作固定」）**

> **v0.2.3 底栏精简**：下表为 v0.2.2 明细；**v0.2.3 起各页摘要为 ≤3 关键项**（Voice=源/音色/去电音+清晰人声；Mix=transport+发声/主音量/格式；新建=原唱/项目/自动分离；分离=选项/已有 N 条分轨/临时|正式项目；训练=素材/模型/N 轮；阻塞/警告 chip 仅必要时），**以 9 节与 README/QUICKSTART 的 v0.2.3 口径为准**。

| 页面 | 子页签 | 底部固定操作栏 |
|---|---|---|
| 首页 `#/` | 无（单页） | 无；统计 4 等宽卡 → 最近项目全宽等高网格 → 独立工具 4 等宽卡 → 最近任务全宽卡 |
| 项目列表 `#/projects` | 无 | 无；等高项目卡片网格 |
| 新建项目 `#/projects/new` | 无（全宽/等高分组） | v0.2.3：`原唱` · `项目` · `自动分离 开/关`（+阻塞/就绪仅必要时）+「创建项目并开始分离」 |
| 项目详情 · 分离 | `分离设置 \| 分离结果(N)` | v0.2.3：`选项 …` · `已有 N 条分轨` · `正式项目`（+警告/阻塞仅必要时）+「开始分离 / 重新分离」 |
| 项目详情 · 音色 | `转换 \| 模型库 \| 转换结果(N)` | v0.2.3：`源 N 条/未选择` · `音色 <模型> · <保存点>` · `去电音 开/关`（同项含 `清晰人声 开/关`）+ 「转换为所选音色」 |
| 项目详情 · 混音 | `混音 \| 导出` | transport（播放/暂停/停止/时间/跳转）+ v0.2.3：`发声 N/M`（如 `发声 2/3`；独奏时另显 `独奏 N 轨`） · `主音量 ±x.x dB` · `格式 WAV/MP3` +「导出混音」；通道全宽等高 |
| 工具 · 分离台 | `分离设置 \| 分离结果(N)` | v0.2.3：`选项 …` · `已有 N 条分轨` · `临时项目/待导入`（+阻塞/警告仅必要时）+「开始分离」 |
| 工具 · 音色转换 | `转换 \| 模型库 \| 转换结果(N)` | v0.2.3：`源` · `音色` · `去电音/清晰人声` +「转换为新文件」 |
| 工具 · 人声训练 | `训练设置 \| 模型与保存点` | v0.2.3：`素材 N 项` · `模型 <名>` · `N 轮`（+阻塞/提示仅必要时）+「开始训练」；任务进度置顶 |
| 工具 · 混音台 | 有音轨后 `混音 \| 导出`；**空态仅添加音频引导（无子页签/底栏）** | 有音轨时 transport + `发声` · `主音量` · `格式` +「导出混音」 |
| 设置 / 项目列表 | 无 | 无；全宽分组/等高网格，不出现并排不等高卡 |

- **响应式**：1280×800 与 1440×920 均不得横向滚动；主操作在底栏始终可见；切页签不导致布局跳动（内容区高度稳定/自然滚动）。
- **窄宽省略（P3 已知外观，v0.2.2d）**：≤1360px 自动隐藏次要 `.ab-opt` chips（Voice 预设/输出/修复提示、Mix 保存、项目分离转换轨条数）；1440 下个别次要 chip（如分离阶段 `转换轨 N 条`）仍可能被压缩为 `转… N 条`、长警告按宽度省略（`…`）；**均带 `title` 全文；关键数据在 1440/1280 均完整、不溢出、不换行、非失败**；见 `docs/UI_NOTES.md` 已知事项。
- **底栏精简（v0.2.3，CONTRACT §9）**：各页摘要压缩为 **≤3 个关键项**（文本+`·`分隔；仅阻塞/警告用轻量 chip；主操作与 transport 保留）：Voice=`源 N 条/未选择` · `音色 <模型> · <保存点>` · `去电音 开/关`（实现同一项含 `清晰人声 开/关`）；Mix=transport + `发声 N/M`（如 `发声 2/3`；独奏时另显 `独奏 N 轨`） · `主音量 ±x.x dB` · `格式 WAV/MP3`；新建=`原唱 <文件名|未选择>` · `项目 <名|自动>` · `自动分离 开/关`；分离台=`选项 …` · `已有 N 条分轨` · `临时项目`；项目分离=`选项 …` · `已有 N 条分轨` · `正式项目`；训练=`素材 N 项` · `模型 <名>` · `N 轮`；**参数摘要/结果数/输出位置/预设/修复提示/音色摘要/保存位置/转换轨条数等不再放底栏**（阻塞/就绪/重新分离警告等仅必要时追加）；底栏仍 **68px 单行、主按钮 42px、次按钮 36px**、内容留白 108px、Toast 88px。
- **自动化**：保留原有语义/aria/可见文案；新增关键 `data-testid`：容器 `subtabs`、页签 `subtab-<key>`（分离 `subtab-separate-settings`/`subtab-separate-results`；音色 `subtab-voice-convert`/`subtab-voice-models`/`subtab-voice-results`；混音 `subtab-mixer-mix`/`subtab-mixer-export`；训练 `subtab-train-settings`/`subtab-train-models`）、面板 `subtab-panel-<key>`、底栏 `actionbar`/`actionbar-summary`/`action-primary`、`waveform`、`mixer-tone-brightness`、`mixer-tone-wet`、`transport-progress`。**底栏存在页**：新建项目、项目详情三阶段、4 工具页；**无底栏页**：首页、项目列表、设置。

### 3.12 项目页单一阶段进度（v0.2.3 合并重复面板）

> 依据 CONTRACT_V2 §9.1。用户反馈项目页进度两个面板重复 → 下方三卡阶段切换删除，只保留顶部一条进度并升级为可点击阶段导航。

- **唯一进度条**：`导入（· 已完成，done 勾，不可点）→ 分离（· N 条音轨/待分离）→ 音色（可选；· N 条转换轨/可转换/需先分离）→ 混音（· 待导出/已导出/需先分离）`；每个节点同时保留/展示：**连接线**（已完成段高亮/未完成段灰色）、**状态**（done 勾 / 当前高亮 / 待办序号）、**阶段名+摘要**（`step-label` + `step-summary`）、`可选` 标记（音色）。
- **可点击导航**：点 分离/音色/混音 节点切换阶段（`aria-current="step"`、`aria-label` 如「分离阶段：5 条音轨（点击切换）」；`data-testid="stage-step-import|separate|voice|mixer"`）；导入节点不可点（disabled）；**任务运行中仍可切换阶段（后台继续）**；**音色 0 条转换轨仍可点**；**混音无分轨也可点**（显示空态）；当前阶段高亮、done 保留。
- **删除重复**：原 `.pd-tabs` 下方三卡阶段切换移除；`stage-content` 仍只渲染当前阶段；子页签/底栏与 3.11 一致；1440×920 与 1280×800 不换行/不溢出；头部其余元素（歌名/元信息/操作按钮/任务进度）不变；空态逻辑不变。

## 4. 页面规格

> 每页按「目的 → 用户故事 → 页面结构 → 主流程 → 状态设计 → 错误处理 → 规则边界 → 验收关联」描述。核心能力（分离/RVC/训练/混音）的选项、参数与算法细节见第 5 节；页面只描述承载方式与交互。验收编号对应 `docs/ACCEPTANCE.md`。

### 4.1 首页 `#/`

**目的**：应用总览与主行动入口；让用户一眼知道「下一步做什么」与「环境是否就绪」。

**用户故事**
- 作为新用户，我想第一眼知道从哪开始（新建项目/看教程），以及环境是否已经装好。
- 作为回访用户，我想快速继续最近的项目，或直接打开某个工具。
- 作为用户，我想看到最近任务是否完成/失败。

**页面结构**
- 欢迎/概览：应用名/一句引导；统计（项目数、模型数、引擎就绪状态）；运行环境未就绪时显示引导条（见 3.5）或缺失依赖提示条 → 设置。
- 主行动：**新建项目**（主按钮 → `#/projects/new`）；**快速分离**（次按钮 → `#/tools/separate`）。
- **最近项目**：最多 6 个卡片（扁平深灰卡片 + 细线图标/色点，**无渐变**；歌名、原曲信息、阶段状态、更新时间、点击打开项目详情）；首页**不用大号渐变 hero**：简洁标题 + 新建项目/快速分离按钮 + 状态条 + 最近项目 + 工具入口（低调小卡）；无项目时显示欢迎空状态（引导新建项目/看 QUICKSTART）。
- **工具快捷入口**：4 个工具卡片（分离台/音色转换/人声训练/混音台）→ 对应工具页。
- **最近任务**：最近任务列表/摘要（可展开日志、查看进度；可跳转设置/相关页面按实现）。
- 合规小字/页脚（合法音频/授权声音、本地处理）。

**主流程**
1. 打开应用 → 首页加载概览/最近项目/最近任务。
2. 点「新建项目」→ `#/projects/new`；或点最近项目 → `#/projects/<id>`；或点工具卡片 → 工具页。
3. 环境缺失时点引导条/按钮 → 设置页对应区域。

**状态设计**

| 状态 | 表现 |
|---|---|
| 加载中 | 骨架/加载提示；不白屏；读取失败可重试 |
| 空状态（无项目） | 欢迎卡 + 主按钮「新建项目」+ 次按钮「去分离台」/「看快速教程」+ 工具入口 + 合规提示；不显示空的任务/空项目列表（或显示轻量空态） |
| 运行环境未就绪 | 顶部/首页引导条（安装运行环境/查看安装说明）；按钮不阻塞浏览；状态与设置一致 |
| 缺依赖/模型 | 提示条「缺 N 项依赖（约 X MB）」→ 去设置一键下载 |
| 全部就绪 | 概览显示就绪；正常主行动 |
| 有最近任务 | 显示状态/进度/失败信息；可展开日志 |

**错误处理**：状态读取失败 → 可读错误 + 重试；点击最近项目不存在 → 回项目列表并提示；安装/下载失败 → 可读原因 + 重试/去设置。

**规则与边界**：项目数/最近项目不含临时（ephemeral）项目；模型数含全部模型；最近任务为最近 N 条；首页不自动开始任何重任务。

**验收关联**：`ACCEPTANCE.md` C1–C8、A、B、N11。

---

### 4.2 项目列表 `#/projects`

**目的**：管理所有持久项目（一首歌一个项目）；支持新建/打开/删除/查看阶段状态。

**用户故事**
- 作为用户，我想看到所有项目的阶段（已导入/已分离/已转换/已导出）与更新时间，快速找到并继续那首歌。
- 作为用户，我想安全删除不再需要的项目（原曲/结果/导出一并清理，不误删模型）。
- 作为用户，我想从这里新建项目。

**页面结构**
- 标题/说明 + 主按钮「新建项目」（→ `#/projects/new`）+ 「清理临时项目」（跳设置）。
- **顶部统计/提示**：`N 个项目`、`N 个已转换`、`N 个已导出`；若存在工具页临时项目，显示「工具页另有 N 个临时项目（不在此列表）」。
- 项目卡片网格：扁平深灰卡片 + 细线图标/色点（按名称生成，**无渐变**）；项目名；原曲文件名/格式/时长；阶段状态胶囊（已导入/已分离/已转换/已导出）；音轨数（伴奏/人声/说话人/合唱/转换等摘要）；更新时间；操作：打开（卡片/按钮）、删除（确认；运行中禁止并提示）；在文件夹中显示/导出（按实现）。
- **卡片按钮布局（v0.2.4 并入）**：**移除封面右上角浮动删除**（不再与 `MP3` 等格式徽标重叠）；删除只在底部操作行保留（`打开项目` / `删除` / `下一步`）；格式徽标与图标左右分布不重叠；按钮/文字间距 ≥6px；`compact` 卡（首页最近项目）无操作行/无浮动删除；**项目列表卡片本轮不显示专辑封面**（封面仅在流程页头部，见 4.4）；1440/1280 不重叠不溢出；删除确认/运行中禁止不变。
- 空状态：引导新建项目（+ 教程链接）。
- 可排序/搜索（按实现；非必须）。

**主流程**
1. 进入列表 → 卡片展示；点卡片/「打开」→ `#/projects/<id>`。
2. 点「新建项目」→ 新建项目页。
3. 删除：点击删除 → 二次确认（标题「删除项目《歌名》？」；说明「将同时删除原曲、分离结果、转换结果和项目内导出文件，且无法恢复」，列出项目/原曲/时长/音轨/转换等；确认按钮「删除项目」）→ 确认后删除并刷新；取消不变；有运行中任务时拒绝并提示（「有后台任务正在运行，请等待完成后再删除项目」）。

**状态设计**

| 状态 | 表现 |
|---|---|
| 空状态 | 「还没有项目」+「新建项目」+ 说明（或去工具页临时使用） |
| 加载中 | 骨架/加载提示 |
| 有项目 | 卡片网格；阶段/摘要/时间正确；当前无「当前项目」概念（v0.2 不以全局当前项目驱动页面） |
| 运行中 | 项目有任务时可在卡片/任务中心看到进度；删除按钮禁用/提示等待 |
| 删除确认 | 弹窗：`删除项目《歌名》？` + 说明 + 取消/删除项目 |
| 删除后 | 卡片消失、统计更新；若在项目详情则跳回列表/提示已删除 |

**错误处理**：删除失败 → 可读错误 + 重试；不存在的项目 → 卡片刷新移除；读取失败 → 重试。

**规则与边界**：列表不显示临时（ephemeral）项目；排序默认按更新时间（以实现为准）；阶段状态由项目实际数据推导（有 converted → 已转换；有导出记录/文件 → 已导出，若实现）；删除项目不删模型/训练集/工具输出（工具输出在 workspace/tools、workspace/exports，按实际说明）。

**验收关联**：`ACCEPTANCE.md` D1–D10、O5。

---

### 4.3 新建项目 `#/projects/new`（必须上传原唱）

**目的**：用「上传原唱 + 可选默认分离选项」快速创建一首歌的项目，并（默认）自动开始分离，直接进入项目详情。

**用户故事**
- 作为用户，我想把 `.ncm`/mp3 原唱拖进来（或选文件），起个名字（或自动用歌名），点一下就开始分离。
- 作为用户，我不想因为没有选原唱而误提交；上传失败时我想知道原因。
- 作为用户，我想在创建前就选好分离模型/去混响/降噪/多人声（也可用默认，以后再改）。

**页面结构**
1. **上传原唱（必填）**：拖拽区 + 「选择文件」按钮；支持 `.ncm / mp3 / wav / flac / m4a / aac / ogg` 及常见视频文件（mp4/mkv/mov 等自动提取音轨）；显示已选文件名/大小（NCM 可显示解密后格式/时长，导入后获取）；可重新选择/移除。未选择时创建按钮禁用并提示「请先上传或选择原唱文件（必填）」。
2. **项目名称**（可选）：留空时——NCM 用元数据**歌名**作为项目名（如「勾指起誓 (Vocaloid版伴奏)」；歌手信息保留在元数据/源文件，不拼进项目名）、其他音频取文件名（去扩展名）；可手动修改（最多 60 字）；输入框创建前不预填（占位「默认使用原唱文件名」），创建时写入项目；重名允许（项目 id 区分）或提示（按实现）。
3. **默认分离选项**（可折叠；默认 HQ3 + 去混响开 + 降噪开 + 多人声关；与分离台一致）：人声/伴奏模型（HQ3/Kim/Karaoke）、去混响、降噪、多人声分轨。说明见 5.1。
4. **创建后自动开始分离**（复选框，默认开）；若当前缺少分离所需模型资源，会在本区提示「当前缺少分离所需资源，将只导入不自动分离」，可展开选项关闭缺少模型的开关（去混响/降噪等）或去设置下载。
5. 主按钮：勾选自动分离时显示 **「创建项目并开始分离」**，未勾选/不能自动分离时显示 **「创建项目」**；下方提示「请先上传或选择原唱文件」；取消/返回。
6. 合规提示（「请仅导入你合法拥有的音频；`.ncm` 解密仅限个人合法获得的文件」）；创建成功后 Toast「项目已创建，正在自动分离…」并跳转项目页。

**主流程**
1. 从首页/项目列表/顶栏「新建项目」进入；选择/拖入原唱（或直接选择本地文件路径）。
2. （可选）改项目名、展开分离选项、取消自动分离。
3. 点「创建项目」：按钮进入创建中/disabled；先按来源处理（拖拽/上传 → `save_upload`；原生选择 → 直接 `import` 路径；NCM 解密由后端完成）→ `import` 创建项目 →（可选）`set_active_project` → 若勾选自动分离则 `submit("separate", {project_id, options})` → 跳转 `#/projects/<id>`（项目详情显示分离进度）。
4. 导入失败：停留本页（或回本页），显示中文错误（文件损坏/`.ncm` 解密失败/格式不支持/读取失败等），不产生半成品项目；可重试或换文件。
5. 未勾选自动分离：创建后跳转项目详情（分离阶段，显示「开始分离」）。

**状态设计**

| 状态 | 表现 |
|---|---|
| 初始 | 上传区高亮/拖拽提示；未选原唱 → 创建按钮禁用 + 提示 |
| 已选文件 | 显示文件名/大小/格式；可移除/重选；拖拽大文件提示（大无损文件建议「选择文件」直接读本地路径） |
| 创建中 | 按钮 loading/禁用；上传与导入进度；防重复提交 |
| 导入失败 | 中文错误 + 原因 + 建议（换文件/重新下载/客户端另存为 mp3 等）；不产生项目 |
| 自动分离已勾选 | 创建成功后跳转项目详情，分离任务在后台运行并显示进度/日志 |
| 未勾选自动分离 | 跳转项目详情，分离阶段可手动开始 |
| 运行环境未就绪 | 允许上传/填写，但创建/分离前提示先安装运行环境/下载模型（或禁用创建并说明）；不静默失败 |
| 取消/返回 | 不创建项目；已上传的临时上传文件按实现清理/忽略 |

**错误处理**：`.ncm` 解密失败（损坏/非网易云/新版本不兼容）→ 提示重下/另存为 mp3；格式不支持 → 提示支持列表；空文件/过短 → 提示检查；文件不存在/权限 → 提示；磁盘不足 → 提示清理；引擎/模型缺失 → 引导设置。大文件拖拽经浏览器/桥接传输可能慢 → 建议「选择文件」；单文件过大提示。

**规则与边界**
- **必须上传原唱**：没有原唱不能创建项目（按钮禁用 + 提示「请先上传或选择原唱文件（必填）」）；不能只填名称创建空项目。
- 运行环境未就绪时**引导优先**（实测 `--no-python`）：页面顶部/内联引导「运行环境尚未就绪…前往设置安装」；「选择原唱文件」「创建项目」均禁用（不进入上传/创建，避免白忙）；本地后端未就绪时提示重试/去设置。
- 缺少分离所需资源时允许仅导入（不自动分离），并明确提示（如「当前缺少分离所需资源，将只导入不自动分离 · UVR 引擎未就绪…」）；不静默产生残缺结果。
- 一次新建一个项目（一首歌）；多个文件请分别创建或使用工具·分离台（单次临时分离）。多选文件如实现支持可批量建项目（按实现；默认单个）。
- 项目名默认规则：NCM 优先元数据歌名（导入后回填）；其他音频取文件名去扩展名；可手改。
- 自动分离使用本页选项并记录到项目 `options`；之后在项目详情可改选项重新分离（确认清空旧结果）。
- 若运行环境/模型缺失：不启动一个必然失败的任务；提示缺失项并引导设置（或允许创建但不自动分离）。
- 拖拽以 base64 上传，超大文件（如 >200MB）建议用「选择文件」直接读本地路径。

**验收关联**：`ACCEPTANCE.md` E1–E14、A、B。

---

### 4.4 项目详情 `#/projects/:id`（三阶段串联：分离 → 音色 → 混音）

**目的**：把一首歌的完整制作流程收进一个页面：头部信息 + 阶段进度 + 页内「分离 / 音色 / 混音」三阶段，复用工具核心组件但限定当前项目；上下文不丢。

**用户故事**
- 作为用户，我想打开一首歌就看到它做到哪一步了（导入/分离/音色/混音），并直接在这里继续下一步。
- 作为用户，我想在这个页面里完成分离、选模型/保存点换声、混音导出，不用来回找页签。
- 作为用户，我还没有模型时，我想被引导去训练并把我这首歌的人声素材带过去。
- 作为用户，我想重跑分离/删除音轨前得到明确确认，避免误删。

**页面结构**
- **头部**：扁平图标/色点（按名称）、歌名、状态胶囊（已导入/已分离/已转换/已导出）、原曲信息（文件名/时长/格式/采样率）；操作：在文件夹中显示项目目录、去混音台/导出（跳混音阶段）、删除项目（确认）；**专辑封面（v0.2.4 并入）**：有内嵌封面→头部左上约 **84×84 圆角封面**（`data-testid="project-cover"`、`alt="专辑封面"`、保留格式小标，替换原渐变占位；分离/音色/混音三阶段共用；`bridge.project_cover` 按需加载）；**无封面→不渲染任何封面占位/元素**（`pd-info` 从左开始）；加载失败隐藏；不遮标题/按钮/进度；1440/1280 不重叠；**`pd-actions` 分组/间距（gap≥8px）**、删除与其它按钮以分隔线/额外间距区分、`flex-wrap` 允许窄宽换行；长项目名/1280/1440 下按钮间/与标题/进度不重叠；保留 4 按钮与 testid/title/aria；**唯一阶段进度条（v0.2.3：合并重复面板）**：`导入 → 分离 → 音色（可选）→ 混音`，保留连接线/done/当前/待办/计数与 `可选` 标记（见 3.12）；**原下方 `.pd-tabs` 三卡阶段切换已删除**。
- **阶段导航**（v0.2.3）：由顶部进度条的 分离/音色/混音 节点点击切换（`stage-step-*`、`aria-current`/`aria-label`）；默认显示「分离」；切换保留项目上下文；可写 URL 查询参数（如 `?stage=voice`，按实现）。
- **阶段一 · 分离**（核心组件限定当前项目）：
  - 分离选项（模型/去混响/降噪/多人声）默认回填项目 `options` 或默认值；主按钮「开始分离」/「重新分离」。
  - 运行中：进度/阶段/消息/日志（可展开）；可切到其他页/阶段，任务继续。
  - 完成：结果提示（中间文件已清理）+ 分轨卡片（伴奏/人声/说话人 A/B/合唱/重叠；波形、试听、时长/格式、删除[确认/级联]、转换关系 chips）；无模型/缺依赖时引导；下一步「去音色阶段」。
  - 重新分离：二次确认（清空当前全部片段含转换版本；原曲保留）；取消不变；确认后清空旧 stems（含 converted）重建。
  - 多人声降级提示（单人或模型缺失）；合唱/重叠与漏检说明（见 5.1/8.1）。
- **阶段二 · 音色**（核心组件限定当前项目）：
  - 无可用模型：右侧「模型与保存点 / 模型库」空状态显示「还没有可用的 RVC 音色模型」→ 引导「去人声训练」（`#/tools/train?from=<projectId>&stems=<vocals...>` 预选当前项目人声素材）、**「导入模型」**（导入自己的 RVC 模型）或查看模型目录；缺 RVC 引擎/预训练 → 引导设置。
  - **导入模型**（模型区/空状态均有入口）：点击 → 弹窗填模型名（可选）→ 选 `.pth`（必选，可多选）→ 可选 `.index` → 可选参考音频（用于导入后生成保存点试听）→ 提交；成功后刷新模型列表并把新模型设为当前；同名不可覆盖；导入后每个保存点可试听/设为当前/用于转换（详见 5.2「导入自己的 RVC 模型」）。
  - 选源人声：当前项目的 vocals/speaker/chorus（多选；converted 不可作为源）；显示源轨试听/信息。
  - 选模型与保存点：右侧「模型与保存点/模型库」或模型下拉（自训练/导入模型；保存点数量/索引/采样率/F0）；保存点列表；**每个保存点可试听**（`checkpoint_audio`；缺试听可「生成保存点试听」`preview_checkpoints`；可「设为当前」）；提示当前保存点。
  - 高级参数（默认折叠）：变调 pitch（-24..24，默认 0）、索引相似度 index_rate（0..1，默认 0.75）、清辅音保护 protect（0..0.5，默认 0.33；**0.5=关闭保护，越低保护越强**）、F0 算法 rmvpe/fcpe（默认 rmvpe）。
  - **去电音（v0.2.1）**：转换面板复选框「**去电音修复（S/SH 电音，实验性）**」**默认勾选**、可关（A/B）；传 `de_electric: true|false` 给 `convert`；附「**自然（少电音）**」一键预设（`rmvpe` + `index_rate 0.5` + `protect 0.33`（v0.2.3 起；官方语义 0.5=关闭保护）+ 变调 0，可再手调）；结果返回 `de_electric` / `de_electric_segments`；后处理失败保留转换结果并在结果/日志提示；边界见 8.3 与 `docs/DE_ELECTRIC.md`。
  - **清晰人声 `de_muffle`（v0.2.3，实验性）**：转换面板复选框「**清晰人声（去闷/提亮，实验性）**」**默认勾选**、可关（A/B，与去电音独立）；传 `de_muffle: true|false` 给 `convert`（API 默认 `false`）；确定性四段 EQ（70 Hz 高通 Q0.707 → 250 Hz −2.5 dB Q1.0 → 3500 Hz +3.0 dB Q0.9 → 9000 Hz +2.5 dB S=1），只作用于转换后的干声、`de_electric` 之后执行、不改语速/音高/时长；成功 `de_muffle=true`+`de_muffle_chain`；失败保留转换并回填 `de_muffle=false`+`de_muffle_error`+日志警告；结果/日志/UI 显示去闷状态；边界见 5.7/8.3 与 `docs/DE_FAKE.md`（实现/测试见 `DE_FAKE_IMPL.md`）。
  - **转换预设（v0.2.3）**：保留「**自然（少电音）**」（protect 0.33 / index_rate 0.5 / rmvpe / 原调 / 去电音开）；新增「**清晰（去闷）**」（protect 0.33 / index_rate 0.6 / rmvpe / 原调 / 去电音开 / 清晰人声开）；两者均可继续手调。
  - 主按钮「转换为所选音色（N 条）」；进度/日志；完成 → 转换结果列表（**标签=音色名（模型名，如 `test01`）**；来源模型/保存点/时长、是否去电音/修复片段数、试听、去混音阶段）；替换预提示（同一源+同一模型仅保留最新一次；不同模型可并存）；重复转换替换、不同模型并存、当前选择已转换提示。
  - 失败：可读错误 + 日志；原 stems 不受影响；可重试。
- **阶段三 · 混音**（内嵌项目混音台）：
  - 自动载入当前项目全部 stems（伴奏/人声/说话人/合唱/转换轨）；默认互斥规则：有转换轨时默认启用伴奏 + 最新转换轨、静音源人声并提示；多转换轨默认只启用最新；无转换轨启用全部。
  - **Master/主音量上移（v0.2.3）**：顶部 Master 条（色点+Master+「主音量」滑块 **-24…+24 dB 步 0.5、默认 0 dB 居中（v0.2.5）**+dB 值+导出摘要；无 FX/M/S/删除）位于轨道行列表上方；底部不再重复 Master 行。
  - **每轨一行（横向轨道行）**：左列=色点+轨道名+kind/状态徽标 + **M/S/试听/删除** + 子标题 + **响度水平滑块（v0.2.5 起 -24…+24 dB 步 0.5、0 dB 居中；右侧 dB 数值）+「EQ」按钮（`mixer-eq-toggle`；打开 10 段图示均衡器浮层面板；默认不展开）+「特效」按钮 + 重置**；右列=**横向长波形**（约 52px，高；可按住拖动 seek，静音行变暗）；**「特效」默认折叠不展示**（展开=声像/透亮度/干湿度；同一时间只展一轨；非默认时按钮显示小圆点与摘要；**v0.2.3b：「特效」面板仅声像/透亮度/干湿度，EQ 非零时摘要也并入 `EQ 10段 …`**）；**「EQ」面板**（`mixer-eq-panel`；浮层 `mixer-eq-overlay`+`role=dialog`；同一时间仅一个；`完成`/Esc/点遮罩/再点「EQ」/切轨/切页签/开「特效」/整轨重置 均关闭；10 根竖直滑块 `mixer-eq-band-0..9`、实时不重启；`清晰去闷`/`重置 EQ`；非默认时「EQ」按钮小圆点与摘要含非零段）；**转换轨轨道名=音色名（模型名，如 `test01`）**，源人声/保存点信息在子标题（旧数据含 `→` 取箭头后音色名/回退 `model_id`）；**Master 横向行**（色点+Master+OUT L/R、主音量水平滑块 -24…+24 dB 步 0.5、0 dB 居中 + 数值、右侧导出摘要/提示；无特效/重置/M/S）；transport 在底栏；播放头；实时预览（详见 4.8/5.3）。
  - 导出：WAV/MP3；导出按钮、进度、结果（文件名/路径/相对路径/时长/在 Finder 显示/继续调整）；导出遵循 mute/solo/gain/pan/master + 透亮度/干湿度/`eq_bands_db`（10 段，v0.2.3b）；solo 时非 solo 轨按静音导出；全静音拦截；导出位置项目内 `exports/`。
  - 空状态（未分离）→ 引导去分离阶段；全静音/无轨 → 拦截并说明。
- **上下文保持**：阶段切换/切到工具页再回来，项目 id 不丢；从工具页返回项目继续；任务在后台继续。

- **布局与交互（v0.2.2）**：子页签 `转换 | 模型库 | 转换结果(N)` + 底部固定操作栏（当前源/模型/保存点/去电音状态摘要 +「转换为所选音色」）；源人声与转换轨卡片波形可**按住拖动**定位试听（见 3.10）；卡片等高、无左右不对称列（见 3.11）。

**主流程**
1. 从首页/项目列表/新建项目跳转进入；读取项目/模型/引擎状态。
2. 分离阶段：默认/上次选项 → 开始/重新分离 → 等待 → 试听/管理分轨。
3. 音色阶段：选源 → 选模型/保存点（试听/设当前）→（可选）参数 → 转换 → 试听结果。
4. 混音阶段：默认互斥 → 调音量/声像/静音/独奏 → 播放检查 → 导出 → 在 Finder 显示。
5. 任意时刻可切阶段、切侧边栏/工具页；任务继续；返回继续。

**状态设计**

| 状态 | 表现 |
|---|---|
| 加载中 | 骨架/加载；读取失败可重试 |
| 项目不存在/已删除 | 头部「项目不存在或已被删除」+「找不到项目「<id>」。它可能已被删除，或当前工作区不是创建它时的工作区。」+ 返回项目列表/新建项目；不白屏（注：此时面包屑当前显示 `项目 / 项目详情 / 分离`，见 PM-V2-01 小建议） |
| 未分离 | 分离阶段显示开始按钮；音色/混音阶段显示空状态引导先分离 |
| 分离中 | 进度/阶段/日志；按钮禁用；可切页；重新分离仅空闲可用 |
| 已分离未转换 | 阶段进度到「分离」；音色阶段可选源/模型；混音阶段可用（伴奏+人声） |
| 已转换 | 音色阶段显示转换结果；混音阶段默认互斥 |
| 已导出 | 状态/导出记录（若实现）；混音阶段显示结果卡 |
| 无模型 | 音色阶段空状态 + 去训练（带项目/素材）；训练完成回来可选新模型 |
| 缺引擎/依赖 | 顶部胶囊/横幅 + 阶段内提示与禁用；引导设置 |
| 运行中任务 | 任务中心可见；删除项目/重跑被拒或确认；同项目互斥 |
| 删除项目 | 确认弹窗（说明含原曲/结果/导出）；确认后跳项目列表/提示 |

**错误处理**：项目不存在；音频文件丢失（提示重新分离/重新转换）；模型/保存点不存在；引擎/模型缺失；分离失败（原曲保留、旧结果可能已清/可重试，按实际）；转换失败（原 stems 保留）；导出失败（磁盘/FFmpeg/全静音）；删除失败；任务被中断。均需可读原因 + 下一步 + 日志。

**规则与边界**
- 项目内所有操作限定当前项目；不能在此选择其他项目/其他来源。
- 重新分离清空全部旧 stems（含 converted）→ 强确认；删除源人声级联删除其 converted；删除项目删项目目录。
- 混音导出到项目 `exports/`；工具混音导出到 `workspace/exports/`（见 4.8/5.3）。
- 无模型时引导训练，不提供「无模型转换」；模型导入/放置规则见 5.2。
- 项目页三阶段共享状态；页面切换不丢项目上下文；任务后台继续。
- 训练完成回项目：模型列表刷新后可在音色阶段选择；若训练页带 `?from` 预选，仅作素材预填，不自动建项目/不自动训练。

**验收关联**：`ACCEPTANCE.md` F1–F10（分离）、G1–G18（音色）、H1–H14（混音）、D、O。

---

### 4.5 工具 · 分离台 `#/tools/separate`

**目的**：不建项目，临时把一首歌分离成伴奏/人声（可选去混响/降噪/多人声），试听后可直接在 Finder 查看或清理。

**用户故事**
- 作为用户，我只想快速把一首歌拆出伴奏和人声，不想先建项目、记着删项目。
- 作为用户，我想改模型/去混响/降噪/多人声试效果，并重新分离。
- 作为用户，我想清空临时结果，不想让它们留在项目列表里。

**页面结构**
- 标题/说明「临时分离，不创建项目；结果不进入项目列表」。
- 上传原曲（选择文件/拖拽；单选）；显示文件名/时长/格式；可更换/移除。
- 分离选项（同 5.1；默认 HQ3 + 去混响 + 降噪；多人声默认关）。
- 主按钮「开始分离」/「重新分离」；运行中进度/阶段/日志；完成结果卡（伴奏/人声/说话人/合唱；波形/试听/时长/在 Finder 显示）；操作：重新分离（确认清空临时结果）、清空临时结果、去音色转换/去混音台（按实现，可选：把结果带到工具或项目？默认不强制）。
- 最近临时结果（ephemeral 项目按时间；可切换查看/继续/清理；可折叠）。
- 空状态/引导；合规提示。

**主流程**
1. 进入工具页；上传原曲（或从最近临时结果继续）。
2. 选选项 → 开始分离 →（首次会 `import(ephemeral:true)` 建临时项目）→ 后台运行 → 结果展示。
3. 试听；在 Finder 显示（定位临时 stems/项目目录）；可重新分离/清空。
4. 离开页面再回来：从 localStorage + 临时项目恢复列表/当前结果（若存在）。

**状态设计**

| 状态 | 表现 |
|---|---|
| 空状态 | 上传区 + 说明（临时、不进项目列表）+ 最近临时结果（如有） |
| 已选文件 | 文件名/大小/格式；可换/移除；未选时按钮禁用 |
| 分离中 | 进度/阶段/日志；按钮禁用；可切页任务继续 |
| 完成 | 结果卡（波形/试听/在 Finder 显示/时长）；重新分离/清空 |
| 重新分离确认 | 弹窗说明将清空该临时结果（原曲保留，或需重新上传）；取消不变 |
| 清空确认 | 弹窗说明删除临时项目/结果（不影响项目/模型）；确认后清理 |
| 运行环境/模型缺失 | 提示缺什么 → 设置；不静默失败 |
| 临时项目丢失/已清理 | 回空状态并提示重新上传 |
| 降级（单人/缺多人声模型） | 提示已按单人声处理 |

**错误处理**：NCM 解密/格式/音频读取失败（同 4.3）；分离失败（保留原曲/临时文件清理、可重试）；清理失败；临时项目不存在。

**规则与边界**
- 只支持单选原曲；多首请分别操作或建项目；每次开始新建/复用临时项目（重新分离复用同一临时项目并确认清空旧结果）。
- 临时项目 `ephemeral:true`：不进项目列表/首页/统计；文件仍在 `workspace/projects/<临时id>/`，可在 Finder 查看；设置页可一键清理全部临时项目。
- 临时分离结果不自动进入项目/模型；若要长期保存，请用「新建项目」。
- 临时结果保留至用户清理/设置清理（不随关闭应用自动删；按实现可能提示）。
- 不占用/不改变任何项目的「当前项目」概念。

**验收关联**：`ACCEPTANCE.md` I1–I12、O2、O8、O13。

---

### 4.6 工具 · 音色转换 `#/tools/voice`

**目的**：不建项目，上传一段人声，用任意 RVC 模型/保存点转换为新音频文件；同时补齐 v0.1 的「保存点试听入口」。

**用户故事**
- 作为用户，我手里有一段人声，想直接换成某个音色并试听/保存，不想建项目。
- 作为用户，我想在转换前试听不同保存点、把满意的设为当前，再转换整段。
- 作为用户，我想生成完能在 Finder 里找到文件，或继续换别的模型对比。

**页面结构**
- 上传人声（选择文件/拖拽；单选；支持常见音频；显示文件名/大小/时长/可试听）；说明「临时转换，不创建项目；输出为独立 wav 文件」。
- 右侧「模型库」：模型列表（自训练/导入模型；保存点数量/索引/采样率/F0）；**保存点：每个可试听（`checkpoint_audio`）、无试听可「生成保存点试听」（`preview_checkpoints`）、「设为当前」**；当前保存点标记；无模型空状态 → 去「人声训练」/查看模型目录/**「导入模型」**。
- **「导入模型」入口**：弹窗填写模型名（可选）→ 选 `.pth`（必选，可多个）+ 可选 `.index` + 可选参考音频 → 导入成功刷新模型列表并设为当前；同名不可覆盖；可用参考音频自动生成保存点试听，否则用当前上传的人声/生成试听。
- 参数（同 5.2）：变调/索引相似度/清辅音保护/F0（rmvpe/fcpe）；**去电音修复（S/SH 电音，实验性）复选框（默认开启、可关 A/B）**；「**自然（少电音）**」一键预设（`rmvpe` / `index_rate 0.5` / `protect 0.33`（v0.2.3 起）/ 变调 0）；v0.2.3 新增「清晰（去闷）」与「清晰人声」复选。
- 主按钮「转换为新文件」；进度/日志；结果区「转换结果 N 个文件」：结果卡「本次转换完成 · 新文件」（新文件徽标、时长、**标签=音色名（模型名，如 `test01`）**、去电音结果/修复片段数、绝对路径/复制路径、试听、在 Finder 显示、「再转换一份（覆盖同路径）」、「收起」）；「清空结果列表」；换模型/保存点再转生成新文件便于对比（输出按时间戳命名，同秒冲突 `_2`）；不写项目。
- 模型列表/保存点试听入口（可选：在页面下方展示全部模型与保存点，便于试听/设为当前）。
- 合规提示（仅使用本人/已授权声音）。

- **布局与交互（v0.2.2）**：子页签 `转换 | 模型库 | 转换结果(N)` + 底部操作栏（摘要 +「转换为新文件」）；上传人声/转换结果波形可**按住拖动**定位试听（见 3.10）；模型库全宽等高（见 3.11）。

**主流程**
1. 上传人声（或从最近一次结果继续）。
2. 选模型（含已有/自训练/外部放入/刚导入的）→ 试听保存点（或生成试听）→ 设为当前/选定保存点；没有模型可点「导入模型」导入自己的 RVC 模型。
3. （可选）调高级参数 / 点「自然（少电音）」或「清晰（去闷）」预设 / 确认「去电音修复」「清晰人声（去闷/提亮）」勾选（默认开启）→ 点「转换为新文件」。
4. 等待完成 → 结果可试听/在 Finder 显示；换模型或保存点再转对比。
5. 切页/返回：会话记住已上传人声与结果列表（localStorage）；关闭后文件仍在 `workspace/tools/convert/`。

**状态设计**

| 状态 | 表现 |
|---|---|
| 空状态（未上传） | 上传区 + 说明 + 模型/保存点入口（可先试听模型） |
| 未上传但已有模型 | 可试听保存点；转换按钮禁用并提示先上传人声 |
| 无模型 | 引导去「人声训练」或查看模型目录（同 5.2） |
| 转换中 | 进度/阶段/日志；按钮禁用；可切页任务继续 |
| 完成 | 结果卡：试听/在 Finder 显示/时长/路径；可继续转换 |
| 失败 | 可读原因（模型/保存点/音频/路径/内存）+ 日志；可重试 |
| 保存点无试听 | 「生成试听」按钮/进度；失败给原因 |
| 运行环境未就绪 | 引导安装/下载；不静默失败 |

**错误处理**：模型不存在/无保存点/保存点文件损坏；人声文件读取失败/过短/静音；参数越界（UI 限制）；路径无效；引擎/依赖缺失；转换失败（保留源文件/已有输出）；超时。

**规则与边界**
- 不创建项目、不写项目 stems；使用 `convert_file` 输出到 `workspace/tools/convert/convert_<时间戳>_<模型>.wav`（44.1 kHz WAV）；源文件须在工作目录内（上传后自动在 workspace/uploads 等）；输出可试听/在 Finder 显示。
- 同一源+同一模型重复转换：工具页允许保留多次结果或按时间戳新文件（不要求替换；以实际实现为准）；与项目内「同源+同模型替换」规则不同，文案需说明。
- 保存点的试听/生成/设为当前使用全局模型状态；设为当前影响所有页面默认保存点。
- 模型导入/放置规则见 5.2；模型名/保存点显示与项目页一致。
- 输出文件不自动清理（保留至手动删除/设置清理，若实现）；提示路径与清理方式。
- **命名（v0.2.1）**：`convert_file` 返回/结果卡标签=**音色名（模型名）**（如 `test01`），不再含「人声 →」前缀；`model_id`/`checkpoint_id`/`model_label` 保留；旧数据含 `→` 取箭头后音色名/回退 `model_id`。
- **去电音（v0.2.1）**：`convert_file` 支持 `de_electric: bool`（默认 false；界面默认勾选传 true）；结果含 `de_electric`/`de_electric_segments`；失败保留输出并提示（`de_electric=false`/`de_electric_error`）；详见 5.2/8.3 与 `docs/DE_ELECTRIC.md`。
- **清晰人声 `de_muffle` / 预设（v0.2.3）**：`convert_file` 支持 `de_muffle: bool`（默认 false；界面默认勾选传 true）；预设「自然（少电音）」「清晰（去闷）」同项目页；结果含 `de_muffle`/`de_muffle_error`；失败保留输出并提示；详见 5.7/8.3 与 `docs/DE_FAKE.md`。

**验收关联**：`ACCEPTANCE.md` J1–J14、S1–S16（导入模型）、O13。

---

### 4.7 工具 · 人声训练 `#/tools/train`

**目的**：不建项目，直接用多段人声素材训练 RVC 音色；一键训练并逐个保存点试听、设为当前；模型全局可用。

**用户故事**
- 作为老陈，我想把几段干净人声拖进来，起名/设轮数，点一下训练，完成后逐个试听保存点，挑最好的设为当前。
- 作为用户，我也可以从项目里把已分离的人声带过来训练（加分/按实现）。
- 作为用户，我想在训练页管理模型（试听、设为当前、删除）。

**页面结构**
- 素材区：多文件上传（拖拽/选择文件；显示已选列表：文件名/时长/大小；可移除；建议 10–30 分钟干净人声；时长提示/警告 <3 分钟；合计时长）；从项目预载（`?from=<projectId>&stems=...` 或页面选择项目人声作为素材，按实现；预载后作为素材文件列表）；合规提示（本人/授权声音）。
- 训练设置（实际控件）：模型名称（必填；默认「我的音色 YYYY-MM-DD」；重名规则：已完成模型重名阻止，未完成模型同名重试覆盖；非法字符校验）；采样率下拉固定 40000（「40000 Hz · 40k（推荐）」；提示固定 40k）；轮数（默认 60；快捷 20/60/100/200；建议 100–300）；批大小下拉（默认 4 · 默认）；保存间隔（默认 10；预计保存点数）；F0（rmvpe 默认 / fcpe）；「试听参考音频」可选·仅项目人声；「从项目添加人声」；训练集/磁盘提示；模型库在右侧。
- 主按钮「一键训练」；进度/阶段（准备/预处理/提取/训练第 x/y 轮/索引/试听）与日志；训练中提示可切页、勿关闭应用/休眠。
- 模型列表（模型库）：全部模型（自训练 / 导入模型）；每个模型：名称/来源（「自训练」/「导入模型」）/保存点数量/当前保存点/采样率/F0/时间/「无可用保存点」提示（incomplete/无推理权重）；保存点：`第 N 轮 · step M` 或文件名主干、试听/生成保存点试听、设为当前；操作：**导入模型**（弹窗导入自己的 RVC 模型）、删除模型（确认文案：删除保存点/索引/试听，已转换到项目/工具结果的音频不受影响）、去音色转换（跳工具·音色转换并选中模型，或按实现）；模型列表与项目音色阶段/音色转换共享。
- 训练结果引导：完成后提示「N 个保存点，逐个试听并设为当前」+「去音色转换」；失败提示（保留保存点/incomplete/清理规则）。

**主流程**
1. 进入工具页；上传多个素材文件（或从项目预载）。
2. 填名称/参数（默认即可）；点「一键训练」。
3. 等待；可切页；完成后模型出现在列表，保存点自动带试听。
4. 逐个试听 → 「设为当前」；可去「音色转换」或回项目音色阶段使用。
5. 训练失败按提示处理（保留/重试/覆盖）。

**状态设计**

| 状态 | 表现 |
|---|---|
| 无素材 | 引导上传多个人声素材（或从项目带入）+ 说明（10–30 分钟干净人声） |
| 已选素材 | 列表/合计时长/警告；可移除；未填名称或重名 → 校验提示 |
| 训练中 | 进度/阶段/轮次/已保存保存点数；按钮禁用；可切页；提示勿关闭应用/休眠 |
| 收尾中（索引/试听生成） | 建议显示「生成索引/试听中」；期间模型/操作受保护（见 9.2 PM-16） |
| 训练完成 | 模型在列表；≥2 保存点带试听（按轮数/间隔）；可试听/设当前/删除/去转换 |
| 训练失败但保留保存点 | 模型出现在列表（`incomplete`，建议未完成徽标）；可试听/用于转换；同名重试覆盖 |
| 训练失败无保存点 | 自动清理本次临时产物；可直接重试 |
| 无模型（列表空） | 引导上传素材开始训练；可查看模型目录/放外部模型 |
| 运行环境/预训练缺失 | 开始前拦截/说明；引导设置安装/下载 |

**错误处理**：内存不足（建议降 batch/减素材/关其他任务）；缺预训练资源；素材过短/静音/无法解码；重名；训练中断（关闭应用/断电）；试听生成失败；磁盘不足；缺引擎。均需可读 + 下一步 + 日志。

**规则与边界**
- 采样率固定 40000；F0 仅 rmvpe/fcpe（v1/v0.2 同）；32k/48k、swift/crepe 训练列入后续规划。
- 一键化：预处理→提取→训练→索引→每个保存点试听全自动；Applio 默认每轮保存（无需额外 flag）。
- 保存点：数量≈floor(epochs/save_every)（含最后一轮按实际）；每个保存点可推理并生成 12s 试听；无试听可生成。
- 失败保留：已生成保存点/索引/试听/参考/训练集保留，模型标记未完成（incomplete）；同名重试覆盖未完成模型；已完成模型重名阻止；无保存点则清理本次模型目录/训练集。
- 训练集保留 `workspace/datasets/<模型名>/`（可手动清理）；模型目录约 350MB+（60 轮/6 保存点）；中间产物与 G_/D_ 清理；详见 5.2。
- 工具训练产出模型全局可用（项目音色阶段/音色转换）；不依赖项目；`?from` 预载仅素材预填，不自动训练。
- 训练是重任务：全局串行；不与其他重任务并发；MPS 并发风险见 8.5。

**验收关联**：`ACCEPTANCE.md` K1–K18、S1–S16（导入模型）、Q7、O13。

---

### 4.8 工具 · 混音台 `#/tools/mixer`

**目的**：不建项目，添加若干音频文件（多选），实时试听并调平衡，导出 WAV/MP3。

**用户故事**
- 作为小林，我想把伴奏和几个人声拖进来，调音量/声像/静音/独奏，试听满意后导出，不用先建项目。
- 作为用户，我想移除/清空不需要的音轨，导出后在 Finder 中看到文件。
- 作为用户，我想点击波形跳转、播放/暂停/停止，实时听到调整。

**页面结构**
- 音频源区：添加音频文件（多选：选择文件或拖拽；支持常见音频；上传后形成音轨；显示文件名/时长/加载状态）；「清空音轨」（确认）；说明「临时混音，不写项目；导出到 workspace/exports」。**音轨标题（v0.2.1）**：普通上传音频显示文件名；若音频来自转换结果并带音色信息，优先显示**音色名（模型名）**（旧数据回退原名；按实现）；**通道条中转换轨顺序按 `created_at` 排列、不固定**（以音色名标题区分不同模型）。
- **传输控制条（Logic transport 风格）**：置于混音区上方（深灰/黑底、圆角小按钮、等宽数字）；播放/暂停、停止、当前时间/总时长、播放位置/跳转条、主音量（dB）；点击轨道波形跳转；播放头/时间推进；播放时显示状态。
- **横向轨道行混音区（v0.2.2 二轮改版）**：每轨一行（`.channels.track-list` 纵向堆叠，非并排；**行高约 88px（v0.2.2 展开特效约 194px；v0.2.3 内嵌 3 段 EQ 时约 297px 为历史；v0.2.3b：FX 展开仅三控件→**194px**、EQ 面板为浮层 880×389 不改行高，PM 实测；QA §0.3b 复核）；行宽约 1020px@1280 / 1180px@1440**；可纵向滚动，行完整不挤压；1280×800/1440×920 无横向滚动）——**左列约 232–268px（实测 1280=232 / 1440=243，第 4 轮由 320–370px 压缩）**：行1 色点+轨道名+kind/状态徽标 + 右侧 **M / S / 试听 / 删除**；行2 子标题（源人声/保存点等）；行3 音量行：**「响度」水平滑块（v0.2.5 起 -24…+24 dB 步 0.5、默认 0 dB 居中，右侧 dB 数值；中点填充/中心 0 刻度）+「特效」按钮 +「EQ」+「重置」**；右列：**横向长波形**（高约 52px；**实测 1280≈746 / 1440≈895**；可按住拖动 seek；静音行变暗）。**「特效」默认折叠**（折叠时面板不渲染/不展示滑块）；点击在行下方展开（`mixer-fx-panel`），含 **声像 Pan（-1…+1，步 0.05，默认居中；显示 居中/左 x%/右 x%）/ 透亮度（-12…+12 dB 步 0.5）/ 干湿度（0–100% 步 1）** 三个水平滑块 + 数值，**同一时间只展开一轨**（开另一轨自动收起；再点关闭；切导出页签/切项目/删轨自动收起）；**FX 按钮精简为 icon +「特效」+ caret**；非默认时显示**小圆点**，摘要放 `title`/`aria` 与展开面板（不再在按钮内联长摘要）；**重置**紧凑并清 响度/声像/透亮度/干湿度（0/0/0/0）。**Master 横向行**：色点+「Master」+OUT L/R+副标题；主音量水平滑块（v0.2.5 起 -24…+24 dB 步 0.5、默认 0 dB 居中，`master-volume`）+ 数值；右侧导出摘要（格式/参与导出条数/保存位置）与提示；无音色/干湿/声像控制。波形蓝/灰、播放头白/蓝细线；**无竖推子/竖向通道条、无大圆角卡片+紫青渐变**；轨道加载失败不阻塞其他轨。
- **混音台左列再收窄 + 音量滑块 ±24 / 0 dB 居中（v0.2.5）**：`.tr-main` 第一列 `clamp(192px,17%,212px)`（**1280≈192 / 1440≈197**；≤1120 `clamp(184px,22%,204px)`，1100 视口实测 187；≤900 单列；gap 10/8）→ 波形内容约 **786×52@1280 / 941×52@1440**（`.tr-right` 列 796/951；原 746/895）；4 行/行高 **122**/Master 同宽同高/按钮 26/`特效↔EQ` gap **7**/`EQ↔重置` **41@1440 / 36@1280**/`重置` 靠右（距右缘 **4px**；按钮距列边 ≥4px）不变；head（色点+名可省略+title+M/S/试听 22px+删除 20px）/meta（子标题省略+徽标）/音量行（`响度`+range flex+dB）/操作行（`特效`+`EQ`+`重置`）在 192px 内不溢出/不换行/不裁关键值；按钮 rect 不重叠、距列边 ≥4px；5 轨纵向滚动、无横滚；1440/1280 无溢出。**滑块**：每轨「响度」与 Master「主音量」`min=-24 / max=24 / step=0.5`、**默认 0 dB 居中**（一半负/一半正）；`data-testid=mixer-volume`/`master-volume` 同步；`mixer-engine` `GAIN_MIN=-24/GAIN_MAX=24`、`gainFill`/电平映射 `(db+24)/48`；**中点填充**（0→thumb 高亮，正向右/负向左）+ **中心 0 dB 刻度**；显示 `0.0/+24.0/-24.0 dB`；`title`/aria `-24…+24 dB（0 dB 居中）`；+24≈**15.85×**、-24≈**0.063×**；**大幅提升可能削波**（硬限幅 ±1 + 警告；无自动限幅/归一化）；默认 0 dB 导出逐位一致；重置/整轨重置归 0；旧 `-60…+6 dB` 文案移除（历史注记保留）。
- 导出区：格式 WAV/MP3；参与导出数量；主音量/导出时长；保存位置说明（`workspace/exports`）；导出按钮；进度；结果卡（文件名、绝对路径、相对路径、时长、在 Finder 显示、继续调整）；全静音/无轨拦截；提示「每次导出新文件不覆盖」。
- 空状态：未添加音轨 → 引导添加音频（+ 说明）；全静音/加载中 → 导出禁用并说明。
- 合规提示（仅处理合法音频）。

- **v0.2.2 布局与控件**：**空态（无音轨）仅显示添加音频引导，不显示子页签/transport/底栏**；添加音轨后显示子页签 `混音 | 导出` + 底部固定操作栏（transport 播放/暂停/停止/时间/跳转 +「导出混音」；**高约 68px、单行摘要（chips）、主按钮约 42px、次按钮约 36px**）；**横向轨道行**（每轨一行；左侧响度 + 「特效」下拉默认折叠，展开后声像/透亮度/干湿度）；**Master 横向行**（主音量）；每轨透亮度/干湿度实时预览与导出同配方、尾部截断、重置同时清零（详见 5.6）；轨道行波形与 transport 进度条支持**按住拖动实时 seek**（见 3.10）。

- **v0.2.3b**：**Master/主音量条移到轨道行列表顶部**（`master-row`/`master-volume` 位置调整；底部不再重复；无 FX/M/S/删除）；每轨左侧新增紧凑 **「EQ」按钮**（`mixer-eq-toggle`）→ 点击打开 **10 段图示均衡器浮层面板**（`mixer-eq-panel`；32…16k Hz、每段 peaking Q=1.41、±12 dB 步 0.5、10 根竖直滑块 `mixer-eq-band-0..9`；`mixer-eq-preset`「清晰去闷」= bands `[0, 0, -1, -2, -1.5, -0.5, +1, +3, +2.5, +2]` + 透亮度 +1.5 + 干湿度 12%；`mixer-eq-reset`；`mixer-eq-close`「完成」；`完成`/Esc/点遮罩关闭；默认不展开；同一时间仅一个）；**「特效」面板仅 声像/透亮度/干湿度**（旧 3 段 EQ 区块移除）；导出字段 `eq_bands_db`（10 元；旧 `eq_low_db/mid_db/high_db` 作废）；底栏摘要精简为 ≤3；旧 3 段滑块/字段作废。

**主流程**
1. 添加音频（多选）→ 上传（save_upload）→ 音轨加载/波形显示。
2. 播放/调整（音量/声像/静音/独奏/主音量/波形跳转）→ 实时预览。
3. 选 WAV/MP3 → 导出（`export_mix` files 模式）→ 进度 → 结果卡 → 在 Finder 显示。
4. 可继续调整再导出（新文件）；或移除/清空音轨。
5. 切页/返回：会话记住音轨列表（localStorage）；源文件仍在 workspace/uploads；音轨丢失/文件不存在 → 错误提示/可重试/移除。

**状态设计**

| 状态 | 表现 |
|---|---|
| 空状态 | 添加音频引导 + 说明（临时混音、不建项目）+ 合规提示 |
| 加载中 | 音轨骨架/加载指示；播放按钮在至少一轨就绪前禁用/提示 |
| 就绪 | 波形与默认参数（音量 0 dB/声像居中/未静音）；播放可用 |
| 播放中 | 播放头/时间推进、暂停按钮；切页/关闭停止并释放（按实现） |
| 导出中 | 按钮禁用/进度；结果卡完成后出现 |
| 导出完成 | 文件名/路径/相对 workspace 路径/时长/在 Finder 显示/继续调整 |
| 全静音/无有效轨 | 导出按钮禁用 + 原因（「所有音轨都处于静音状态…」） |
| 文件缺失/解码失败 | 单轨错误标记 + 重试/移除；其他轨可播；导出前提示（按实现） |
| 导出失败 | 可读原因（磁盘/FFmpeg/全静音/无轨）+ 重试；不丢当前参数 |
| 运行环境/FFmpeg 缺失 | MP3 不可用提示（可先导出 WAV）；导出前校验/错误可读 |

**错误处理**：上传失败/文件不支持；音轨文件丢失；解码失败；全静音/无轨；MP3 编码缺 FFmpeg；磁盘不足；导出超时；运行环境未就绪。

**规则与边界**
- 工具混音使用 `export_mix` 的 **files 模式**：`tracks` 与 `files` 二选一；输出 `workspace/exports/mix_<时间戳>.<ext>`，结果 `{rel(相对 workspace), path, duration}`；不写项目目录；与项目混音（tracks 模式，输出项目 `exports/`）区分。
- 每个 files 条目：`{path, gain_db, pan, muted}`；路径必须位于 WORKSPACE 内（否则中文报错「路径无效」）；solo 由前端换算为非 solo 轨 muted 传给后端（与 v0.1 口径一致）。
- 混音算法/单声道 -3dB 上混/削波/所见即所得同 5.3；WAV 44.1kHz/16-bit/立体声；MP3 320kbps。
- 删除/移除音轨不删源文件（上传文件保留在 workspace/uploads；设置清理/手动删除，按实现）；清空音轨仅清列表。
- 不提供项目音轨自动载入（项目混音在项目详情·混音阶段）；不显示项目选择器。
- 临时列表 localStorage 记忆；源文件被外部删除 → 加载失败提示。

**验收关联**：`ACCEPTANCE.md` L1–L14、O2、O13。

---

### 4.9 设置 `#/settings`

**目的**：让用户看懂运行环境/依赖是否就绪、怎么一键补齐；管理数据/路径/清理；了解版权与合规。

**用户故事**
- 作为新用户，我想知道还缺什么，点一下按钮装好运行环境/下载模型，而不是去命令行折腾。
- 作为用户，我想知道歌曲、模型、工具输出保存在哪，并能一键打开工作目录。
- 作为用户，我想清理临时工具项目和缓存，释放空间。
- 作为进阶用户，我想手动指定 Python/UVR/RVC/模型/FFmpeg 路径。
- 作为用户，我想了解版本/许可/合规/单实例并发说明。

**页面结构**
1. **运行环境/应用信息**（实际分区：本地引擎 / 缺失依赖 / 工作区与清理 / 关于与合规 / 高级路径设置）：应用名/版本/Electron/Chrome/Node 版本（`window.musicCover.versions`）、平台、Python 解释器/应用目录/数据目录(workspace)/引擎目录(engines)/安装脚本路径（`runtime_info`）；「安装/修复运行环境」（**v0.2.3 起含自动下载缺失模型**；手动命令带 `--with-models`/`-WithModels`）「重新检测」「重试连接后端」「手动安装命令/复制命令」「刷新检测」「打开工作区」。
2. **本地引擎**（Electron 原生）：
   - 状态：UVR 人声分离（模型/去混响/降噪）、RVC 音色转换/训练（Applio/ContentVec/rmvpe/fcpe/40k 预训练）、多人声分轨（sherpa-onnx；可选）、FFmpeg 音频工具（**可选**：未就绪不影响「引擎就绪」，仅影响 MP3 导出等）。
   - 未安装/未就绪：显示原因 + 安装命令示例 + 「安装运行环境/修复运行环境」按钮（`run_setup`）+ 安装状态/日志尾部（`setup_status`: idle/running/done/error；轮询/刷新）；失败处理；安装后重新检测/重启提示。
   - 运行环境安装 vs 模型下载的说明（两个步骤）。
3. **缺失依赖（模型/资源）**：**顶部提示框「检测到 N 项需要处理」内主按钮「一键下载缺失依赖（约 X MB）」（`settings-warning-download`；N=issues+taskErrors，二者为 0 时取缺失依赖数；X=全部缺失依赖大小合计四舍五入；真实缺 contentvec config→约 1 MB；v0.2.3；下载中 spinner/禁用；无缺失不显示；说明含 RVC 预训练约 780MB 与「安装/修复运行环境」自动下载提示）**；下方 `缺失依赖（N 项）`、每项名称/模块/大小、总大小、「一键下载全部（N 项）」（`download_deps`）、进度/日志、自动重检、失败重试/手动下载指引（INSTALL）；全部就绪显示「缺失依赖 · 全部就绪」。
4. **工作区与清理**：
   - 路径显示（workspace、engines、UVR/RVC 模型目录、FFmpeg 等）+ 复制/打开工作目录（`open_workspace`）。
   - 「清理临时工具项目」（`cleanup_tool_projects`；确认；返回删除数量；不删项目/模型/用户输出，按实现说明）。
   - 「清理音频缓存」（可选；清 `cache/audio`）。
   - 清理提示/占用说明（临时结果、训练集、模型目录、导出文件）。
5. **高级路径设置**（默认折叠）：uvr_python、rvc_dir、rvc_python、uvr_models_dir、rvc_models_dir、ffmpeg；保存后重检；无效路径可读错误；说明默认自动探测、一般无需修改。
6. **关于与合规**：开源组件与许可（Applio/audio-separator/sherpa-onnx/ncmdump/Electron/Vue/FFmpeg 等）；版权与合规提示（合法音频、授权声音、发布标注、免责）；单实例与 MPS 并发风险说明；隐私（本地处理、仅下载时联网）；文档链接（QUICKSTART/INSTALL/README/PRODUCT/ACCEPTANCE）。
7. 可刷新/重新检测按钮。

**主流程**
1. 从侧边栏/顶栏胶囊/横幅进入 → 查看运行环境。
2. 未安装 → 点「安装运行环境」→ 看状态/日志 → done 后重新检测/重启；缺模型 → 一键下载全部 → 完成后就绪。
3. 需要找文件/清理 → 打开工作目录/清理临时工具项目/清理缓存。
4. 进阶改路径 → 保存 → 重检。
5. 查看关于/合规。

**状态设计**

| 状态 | 表现 |
|---|---|
| 加载中 | 状态加载提示；失败可重试 |
| 运行环境未安装 | 明确原因+安装命令+安装按钮；安装中（running）/完成（done，重新检测/重启引导）/失败（error，日志尾部+重试） |
| 部分缺失 | 缺失列表+一键下载；总大小；提示影响的功能；失败可重试 |
| 全部就绪 | 各引擎就绪；依赖「全部就绪/可以开始制作」；胶囊绿 |
| 下载中 | 进度/当前项/日志；按钮禁用；可切页；完成后自动重检 |
| 清理临时项目 | 确认（说明范围/数量）→ 进度/结果（删除 N 个）；取消不变 |
| 清理缓存 | 确认/结果（可选） |
| 保存路径 | 成功提示+重检；无效路径具体错误；不静默失败 |
| 重复启动/单实例 | 说明单实例规则；第二实例提示已在运行 |

**错误处理**：无网络/超时（安装或下载）→ 原因+重试/手动；**模型下载失败（v0.2.3）→ 非致命：运行环境仍完成、`MODELS_STATE` 标未全部完成、warning toast 提示「运行环境已就绪，仍有 N 项模型未下载」，设置页提示框/缺失依赖区一键重试；单个必需项全部 URL 失败仍继续其余并汇总失败项**；磁盘不足；目录不可写；路径填错；引擎探测超时；run_setup 不可用（非 Electron/脚本缺失）→ 显示手动命令/INSTALL；setup 失败→日志尾部+重试；清理失败→原因。

**规则与边界**
- 模型下载只补模型/预训练/离线模型；Python/引擎/FFmpeg 由「安装/修复运行环境」（打包版）或安装脚本/INSTALL 负责。**v0.2.3 起安装脚本会自动下载缺失模型**（`--with-models`/`-WithModels`），下载失败不影响运行环境；界面需说明「自动下载 + 失败可一键重试」；旧版 v0.2.2 仍需手动两步（issue #1）。
- 安装运行环境可能耗时较长（下载 Python/依赖/Applio + 缺失模型约 1.5GB；首次较久），需网络；日志写入日志文件；关闭应用会中断；完成后可能需要重启应用让主进程重新定位 Python（以实际实现为准，UI 明确提示）。
- 清理临时工具项目只删 ephemeral 项目；不删持久项目/模型/训练集/用户手动保留的输出（按实现）；清理缓存后可重新生成。
- 路径默认自动探测（dev/engines/userData）；手动设置持久化到 workspace/settings.json 并优先；变更后重检。
- 隐私：不收集遥测；只有安装/下载/用户点击外链时联网。
- 关于/合规内容见第 8 节。

**验收关联**：`ACCEPTANCE.md` M1–M16、B1–B12、O8、R3。

---

## 5. 核心能力规格（项目页与工具页共用）

> 页面承载不同（项目页限定项目/工具页临时会话），但选项、参数、算法与结果规则一致。

### 5.1 分离与多人声

**选项**

| 选项 | 默认 | 说明 |
|---|---|---|
| 人声/伴奏模型 | `MDX HQ3`（推荐） | 通用均衡、速度快、稳定；`Kim Vocal 2` 人声更干净（流行/欧美常更好，伴奏可能略逊）；`HP-Karaoke` 偏卡拉 OK/伴奏优先 |
| 去混响（Dereverb） | 开 | 去除人声房间混响/回声，让声音更干；对录音素材有用；可能损失音质 |
| 降噪（Denoise） | 开 | 压低人声底噪/电流声；原曲干净时可关 |
| 多人声分轨（Multi-singer） | 关 | 按「谁在唱」拆对唱/多人歌为人声 A/B…，同时发声的重叠段进「合唱/重叠」轨；需离线多人声模型；仅 1 人或模型不可用自动退回单人声 |

**流程**：准备音频（→WAV 44.1k）→ UVR 人声/伴奏 →（可选）去混响 →（可选）降噪 →（可选）多人声分轨 → 整理输出（只保留最终 stems：`instrumental` + `vocals` 或 `speaker`×N + 可选 `chorus`）→ 清理中间产物。**只保留最终产物**；UVR 原始输出/去混响/降噪中间文件/临时 wav 自动清理。

**多人声/合唱轨（技术事实 + 产品方案，同 v0.1）**
- 同时发声的两个人声**无法**被完全拆成两条各自独立干净声部；UVR 分不出人数，说话人分离只能判断「当前谁在唱」。
- 产品方案：A 独唱→人声 A；B 独唱→人声 B；同时发声→合唱/重叠轨（A/B 该段静音）；各轨时间轴对齐、长度一致；检测到的独唱段与重叠段互斥、**不重复计权**；未检测到/非演唱段保持静音（重叠/和声可能漏检，**不会重复计入**）。
- 默认聚类阈值已按演唱声纹调优（0.75，避免 2 人拆成 4 人），但**人数与分段不保证完全准确**；重叠段召回有限：实测合成双人 100s（30s 重叠）检出 9.47s；真实重叠 20s（8s）仅 0.64s；rvc 同类约 10s/30s——**合唱/重叠为实验性/辅助能力**。
- 降级：多人声模型缺失/未安装/只检测到 1 人 → 单人声 + 提示；不阻塞。
- 建议：对唱/轮流唱收益最大；副歌齐唱/整首齐唱建议关多人声按单人声处理；合唱轨可保留原声或整体换成一个音色。
- **项目页与工具·分离台**均支持多人声；工具页为临时项目，清理规则见 3.4/4.5。

**重跑**：重新分离会清空当前项目（或临时项目）全部旧 stems（含 converted），**先二次确认**；取消不变；确认后重建；原曲保留。

**中间产物清理**：分离完成/正常失败路径自动清理；进程被强杀（SIGKILL/断电）可能残留 `.tmp_sep`，下次分离开始时清理（v0.1 实测；建议启动时也清理孤儿临时目录）。

**错误/降级**：UVR 引擎/模型缺失 → 开始前拦截并引导；去混响/降噪模型缺失 → 提示；多人声模型缺失 → 降级/引导；纯音乐/无人声 → 提示；引擎崩溃/内存不足/磁盘满 → 可读错误 + 日志 + 原曲保留；重试。

### 5.2 RVC 模型、转换与训练

**模型与保存点**
- 模型来源：自训练（工具·人声训练产出，来源显示「自训练」）与导入模型（应用内「导入模型」，或手动把模型文件夹放入 RVC 模型目录；目录名=模型名；内含推理 `.pth`（`<名字>_<轮>e_<步>s.pth` 或任意推理 pth）；可选 `.index`；`G_*/D_*` 不列出；`preview_rel`；`params`；`incomplete`；来源显示「导入模型」）。
- 模型目录可在设置页查看/打开；放入后刷新/重开应用自动扫描；模型 ID=目录名。
- 保存点：`第 N 轮 · step M`；每个保存点可试听（12s 试听；`checkpoint_audio`），无试听可「生成试听」（`preview_checkpoints`；参考优先当前项目/工具人声，否则模型 reference/已有试听）；「设为当前」持久化（`rvc_state`）并影响默认保存点。
- 模型列表（工具·人声训练与音色转换/项目音色共用）：名称、来源、保存点数量、当前保存点、采样率/F0、时间、incomplete（建议未完成徽标）；支持删除（确认；删模型目录+试听；不删训练集/项目转换轨/工具输出）。

**导入自己的 RVC 模型（v0.2 用户补充需求）**
- **入口（3 个）**：① 工具·人声训练 → 模型列表；② 工具·音色转换页；③ 项目详情「音色」阶段。均可点「导入模型」打开同一导入弹窗。
- **流程**：点击「导入模型」→ 弹窗：模型名（可选；自定义名走与训练一致校验——**非法字符/越界/`G_` 或 `D_` 前缀/保留名/`.pth` 后缀直接中文拒绝，不做替换**；留空默认取第一个 `.pth` 文件名主干并剥离 `_e_...s` 后缀，如 `my_voice_4e_12s.pth`→`my_voice`）→ 选择 `.pth`（**必选，可多选**；同一模型多个保存点可一次导入）→ 选择 `.index`（可选；一个）→ 选择参考音频（可选）→ 提交 `submit("import_model", {...})`（HEAVY_TASKS 串行）→ 成功刷新 state/模型列表并把新模型设为当前；失败显示可读错误（如「模型已存在」「不是有效的 RVC 模型」「路径无效」）。
- **文件要求**：RVC 推理用 `.pth`（通常 50MB+，需与 Applio 推理格式兼容，如 RVC v2 40k）；`.index` 可选（与模型配套的检索索引，保留文件名并识别为 `index_rel`）；参考音频可选（一段干净人声，用于给保存点生成 12s 试听；没有则导入后用「生成试听」+ 当前人声/源轨生成）；不支持把训练断点 `G_*`/`D_*` 当推理模型导入（会被拒绝/忽略）。
- **导入后**：模型立即出现在模型下拉/模型列表（来源显示「导入模型」，内部 `source="imported"`、`incomplete=false`）；每个 `.pth` 成为保存点（任意推理 `.pth` 用文件名主干作 label；`*_e_*s.pth` 保留「第 N 轮 · step M」旧规则；排除 `G_*`/`D_*`）；元数据默认 40k/rmvpe。**参考音频行为（rvc 最终口径）**：给了 `reference_path` → 默认导入任务内为每个保存点自动生成 12s 试听（在 HEAVY_TASKS 串行；显式 `auto_preview:false` 则只保存 `reference.wav`，由前端链式 `preview_checkpoints {model_id, path}`，若已自动生成则幂等快速返回）；**无参考音频不推理、无试听**（之后用当前人声/源轨生成）。可逐点试听/设为当前；可在项目「音色」阶段 `convert` 与工具「音色转换」`convert_file` 中使用；可删除（`delete_model`，删模型库目录/保存点/试听；不删训练集/项目转换轨/工具输出）。**导入需要 RVC 模型目录可用**（应用运行环境已就绪；生成试听还需 RVC 推理环境；不修改原文件）。
- **同名规则**：**不允许覆盖**——若模型名已存在（含自训练/已导入），弹窗/提交报错「已存在同名模型 / 模型已存在」；请改名或先删除旧模型（弹窗提示「同名模型不会被覆盖」）。
- **文件暂存**：选择 `.pth`/`.index`/参考音频通过 `pick_files("model")`（Electron 复制到 `workspace/uploads/picked_<id>/` 后返回工作区内路径），后端 `import_model` 仅接受 workspace 内路径。
- **兼容手动放置**：仍可把模型文件夹放进 RVC 模型目录后刷新/重开扫描（README「手动放入」小节）；但推荐使用应用内导入。
- **版权/授权**：仅导入**你自己训练的模型**或**已获明确授权**的 RVC 模型；不要导入来源不明/他人未授权的音色模型；导入与使用须遵守第 8 节版权/合规与 Applio 使用条款。

**转换参数**

| 参数 | 默认 | 范围/说明 |
|---|---|---|
| 变调（Pitch） | 0 | -24..+24 半音；男→女可试 +12，女→男 -12；过大失真/电音；逐步微调 |
| 索引相似度（Index Rate） | 0.75 | 0..1；越高越像目标音色但可能带杂音/咬字不清；杂音时降 0.5；无索引时无效 |
| 清辅音保护（Protect） | 0.33 | 0..0.5；**官方语义：0.5=关闭保护，数值越低保护越强**（更保留原声清辅音/气息；相似度可能略降）；常用 0.3–0.5 按素材 A/B；**自然/清晰预设均为 0.33**（0.5=关闭保护、越低保护越强；详见 `DE_FAKE.md`） |
| 音高提取（F0） | rmvpe | `rmvpe`（稳）/`fcpe`（更快）；v0.2 界面仅这两种（crepe/swift 不开放） |
| 去电音修复（`de_electric`，v0.2.1） | 界面默认开启；API 默认 false | 传 `true` 时转换后做 S/SH 电音修复（见下）；可关 A/B；失败回退不影响换声 |
| 自然（少电音）预设（v0.2.1；v0.2.3 起 protect 0.33） | 一键 | `rmvpe` + `index_rate 0.5` + `protect 0.33` + 变调 0 + 去电音开（v0.2.3 起清晰人声关）；应用后可再手调 |
| 清晰（去闷）预设（v0.2.3） | 一键 | `rmvpe` + `index_rate 0.6` + `protect 0.33` + 变调 0 + 去电音开 + **清晰人声开**；应用后可再手调 |
| 清晰人声（`de_muffle`，v0.2.3） | 界面默认开启；API 默认 false | 传 `true` 时转换后（`de_electric` 之后）做 70 Hz 高通/250 −2.5/3500 +3.0/9000 +2.5 四段 EQ；不改语速/音高/时长；失败回退 `false`+`de_muffle_error` |

**转换规则**
- 只改音色，不改歌词/语言/旋律/节奏/时长；输出与源等长对齐。
- 源：`vocals`/`speaker`/`chorus`（项目页）；工具页为上传的人声文件。`converted`/`instrumental` 不可作源。
- **项目内**：同一源 + 同一模型（无论保存点/参数）只保留最新一次转换结果（替换旧文件与旧轨）；不同模型可并存；替换前提示；`converted` 与源人声在混音默认互斥。
- **工具·音色转换**：`convert_file` 输出到 `workspace/tools/convert/convert_<ts>_<model_slug>.wav`（44.1k 单声道 16-bit；`<model_slug>` 为 ASCII 安全 slug，中文模型名如「文件训练小模型」→ `m<hash6>`；同秒冲突自动 `_2` 后缀）；返回 `{path(abs), rel(相对 workspace), duration, label:<音色名/model_label>, model_id, checkpoint_id, model_label, de_electric, de_electric_segments?}`（v0.2.1 起 label=音色名，不再含「人声 →」）；不写项目；同一源多次/多模型产生多个文件便于对比；不改项目状态。
- 试听是 12s 片段，最终以整首转换试听为准。
- **输出命名（v0.2.1）**：`convert`/`convert_file` 的 converted 结果 **label=音色名（模型名，如 `test01`）**，不再拼接源人声前缀/箭头；保留 `source_stem_id`/`model_label` 等字段；UI 优先 `model_label`；旧 workspace 数据（旧 label 含 `→`）自动取箭头后的音色名，无 `model_label` 时回退 `model_id`/「转换轨」（`convertedToneName`）；项目混音通道条、转换结果列表、选择器统一。同一源+同一模型替换、不同模型并存（以不同音色名区分）。
- **去电音（v0.2.1，可选/实验性）**：`de_electric` 默认 false；项目与工具 UI 复选框默认勾选并传 true。原理：原始输入人声检测长 S/SH 擦音（≥80ms、频谱质心 ≥6kHz）→ 把 RVC 输出在这些片段 **1.5kHz 以上**的高频替换为原始真实气声（平滑交叉、音量跟随转换后语音、按模型带宽限带）；其余保持，时长/采样率不变。成功 result `de_electric=true`、`de_electric_segments=n`；失败保留转换结果并在日志/结果提示（`de_electric=false`、`de_electric_error`），不阻断换声；无 S/SH 不检出时 segments=0。项目 `convert` 结果字段：`{converted_stem_ids, de_electric, de_electric_segments?, de_electric_error?}`；`convert_file` 结果：`{path, rel, duration, label:音色名, model_id, checkpoint_id, model_label, de_electric, de_electric_segments?, de_electric_error?}`。界面文案：已修复→「去电音修复：已修复 N 个 S/SH 电音片段」；未检出→「未检测到长 S/SH 片段（模型与素材质量仍是第一因素）」；关闭→「去电音修复已关闭（A/B 对比）」；失败→「去电音修复失败，已保留转换结果：…」+ warning toast。归属：RVC_natural sibilant transplant（MIT，`third_party/RVC_natural-LICENSE`）；调研/使用/A-B/局限见 `docs/DE_ELECTRIC.md` 与 8.3。

**训练参数（工具·人声训练）**

| 参数 | 默认 | 说明 |
|---|---|---|
| 模型名称 | 我的音色 YYYY-MM-DD | 必填；非法字符/重名校验；已完成重名阻止；未完成同名重试覆盖 |
| 采样率 | 40000（固定） | v1/v0.2 固定 40k（32k/48k 后续规划） |
| 训练轮数 epochs | 60（快速试训；正式 100–300） | 范围 1–10000（UI 校验） |
| 批大小 batch | 4（1–50；16G 可 2–4；OOM 降 2/1） | 越大越快、占用越高 |
| 保存间隔 save_every | 10（每 N 轮保存保存点+试听；60 轮→约 6 个） | ≤ 轮数；预计保存点数提示 |
| 音高提取 F0 | rmvpe（或 fcpe） | v0.2 仅两种 |
| 试听参考 | 自动/可选 | 默认取最长素材前 12s（可为文件来源）；建议用未参与训练的歌更客观；`preview_checkpoints` 支持 `path` 指定参考 |

**训练流程**：素材（`files` 上传文件与 `sources` 项目人声可混用，至少一个；文件来源在日志/`preview_source.label` 用文件名、`params.source_files` 记录文件数；非法/越界路径报「路径无效」）→ 准备训练集（44.1k mono wav，存放 `workspace/datasets/<模型名>/`）→ 预处理切片 → 提取特征 → 训练（每轮保存可推理权重；Applio 默认每轮保存，**不要传 `--save-every-weights`**）→ 索引 → 为每个保存点生成 12s 试听 → 清理中间产物与 G_/D_；保留 pth/index/previews/reference/训练集。
**进度**：准备/预处理/提取特征/训练中第 x/y 轮（已保存 N 个保存点）/索引/试听；完成后 100%。训练结束到试听齐全约 10–15s 收尾（期间建议显示「收尾中」；见 PM-16）。
**失败/中断**：
- 失败且已生成保存点：保留保存点/索引（如有）/试听（如有）/reference/训练集；模型标记 `incomplete=true`；可继续试听/用于转换；**同名重试覆盖未完成模型**；无保存点则清理本次模型目录与训练集。
- 中断（关闭应用/断电）：任务不恢复；已落盘保存点可被扫描（标记未完成）；不提供断点续训；写入瞬间被杀的截断 pth 由完整性校验跳过。
- 重名：已完成模型重名阻止；未完成同名重试覆盖。
- 训练集 `workspace/datasets/<模型名>/` 保留，可手动清理；删除模型不自动删训练集。
- 训练模型目录约 121MB（10 轮/2 保存点）/350MB+（60 轮/6 保存点）；训练期间临时 D/G 可达 1.3GB（结束清理）；建议预留磁盘。
- 限制：素材建议 10–30 分钟干净人声；训练效果不保证；`?from` 预载仅素材预填。

### 5.3 混音与导出

> **v0.2.3b**：Master/主音量移到轨道列表顶部；每轨新增「EQ」按钮 → **10 段图示均衡器浮层面板**（32…16k Hz、每段 peaking Q=1.41、±12 dB 步 0.5、「清晰去闷」= bands `[0,0,-1,-2,-1.5,-0.5,+1,+3,+2.5,+2]` + 透亮 +1.5 + 干湿 12%、「重置 EQ」、「完成」）；**「特效」面板仅 声像/透亮度/干湿度**；导出 `tracks[]`/`files[]` 新增可选 **`eq_bands_db`**（长度必须 10 的数组；缺省/`null`→全 0；每项 clamp ±12；缺省/全 0 逐位一致）并**废弃 `eq_low_db`/`eq_mid_db`/`eq_high_db`**（忽略；不再输出）；日志 `EQ 10段 …` 只列非零段；底栏摘要精简为 ≤3；其余导出/试听同口径不变。

> **v0.2.4 本地候选（混音台左列 4 行）**：左列宽保持 `clamp(232px,21%,268px)`（1280=232 / 1440=243；波形 746/895 不变），由 3 行改 **4 行**：① head（色点+音色名+M/S/试听/删除）② meta（子标题+kind/状态徽标）③ 音量行（`响度`+range+dB，**不放按钮**）④ 操作行（`特效`+`EQ`+`重置`，高约 26px、字号 11px、内边距 8–10px、间距 6–8px、`重置` 可右对齐；不换行/不溢出/不裁切）。行高约 **118–124px**；**Master 同高**（第 1–3 行同结构，第 4 行导出摘要 `导出格式 WAV · 参与导出 N/M 条 · 保存至 …`，右侧只留提示）；展开「特效」约 +100px（`fx-panel` 不变）；EQ 浮层仍 880×389 不改行高；5 轨纵向滚动、无横滚；保留 `mixer-volume`/`mixer-volume-value`/`mixer-fx-toggle`/`mixer-eq-toggle`/`channel-reset`/`master-row`/`master-volume`/`channel` 等 testid 与全部交互/导出。

> **v0.2.5（左列再收窄 + 音量滑块 ±24 / 0 dB 居中；已发布 2026-12-30）**：左列 `clamp(192px,17%,212px)`（**1280≈192 / 1440≈197**；≤1120 `clamp(184px,22%,204px)`）→ 波形约 **786@1280 / 941@1440**（原 746/895）；4 行/行高 122/Master 同宽同高/按钮 26/`特效↔EQ` gap 7/`重置` 靠右不变；**每轨「响度」与 Master「主音量」**：`min=-24 / max=24 / step=0.5`、默认 **0 dB 居中**；**中点填充** + **中心 0 dB 刻度**；+24≈**15.85×**、-24≈**0.063×**；**大幅提升可能削波**（硬限幅 ±1 + 警告日志；无自动限幅/归一化）；后端 `GAIN_LIMIT(-80,24)` 接受 +24（clamp +30→+24、-100→-80；-24 不夹取）；默认 0 dB/`"0"` 导出逐位一致；旧 `-60…+6 dB` 文案移除（历史注记保留）；v0.2.4 的 4 行/封面/按钮/10 段 EQ/FX 不变；**后端实测**：+24=15.848453×、-24=0.063080×、轨+主同时 +24≈251.19×；结果无 `peak`/`clipped` 字段（仅日志）；`test_mixer` 23/23（82.0s）；详见 [MIXER_DSP.md](MIXER_DSP.md) §11。

**实时预览**：Web Audio 多轨同步；混音台为 **Logic 风格横向轨道行**（每轨一行：左侧响度滑块 **-24…+24 dB 步 0.5、默认 0 dB 居中（v0.2.5；旧 -60…+6 历史）** + 「特效」下拉默认折叠（展开=声像/透亮度/干湿度）+ M/S/试听/删除 + 子标题；右侧横向长波形；Master 横向行（主音量 -24…+24 dB 步 0.5、0 dB 居中）；transport 在底栏；波形蓝/灰、播放头白/蓝细线）；每轨响度（dB，10^(dB/20)，范围 -24…+24 dB 步 0.5；+24≈15.85×、-24≈0.063×）、声像（**v0.2.2 起与后端同律**：`θ=(pan+1)·π/4`、`gl/gr=min(1,√2cosθ/√2sinθ)`；居中 0→双声道 1.0（0 dB）、硬左/硬右仅留对应声道 1.0；单声道轨先 `×0.70710678` 等功率上混（中心 −3.01 dB）再声像；**不再用 StereoPanner**，旧 StereoPanner 立体声中心 −3 dB 差异已消除）、静音、独奏、试听；主音量；播放/暂停/停止；点击波形跳转；播放头/时间；切页/切换停止并释放（播放中切页行为以实际为准）。
**默认互斥（项目混音）**：有转换轨时默认保留最新转换轨 + 静音源人声；多转换轨仅默认启用最新；无转换轨启用全部；提示条说明；可手动取消静音/独奏对比；同时开启提示「与转换版本叠加」。
**导出**：
- 项目混音（tracks 模式）：输出 `projects/<项目>/exports/mix_<时间戳>.<ext>`；`tracks: [{stem_id, gain_db, pan, muted}]` + master；solo 由前端换算为非 solo 轨 muted；muted 跳过；长度取参与轨最长；WAV 44.1k/16-bit/立体声；MP3 320kbps；每次新文件不覆盖（同秒冲突加后缀）。
- 工具混音（files 模式）：`files: [{path, gain_db, pan, muted}]`；输出 `workspace/exports/mix_<时间戳>.<ext>`；其余算法/格式/规则同上；路径须在 workspace 内（否则中文报错）。工具混音页默认导出到 workspace/exports，结果卡可见路径/在 Finder 显示；「清空音轨」确认说明只移除列表、不删工作区源文件。
- 结果：`{rel, path, duration}`；项目模式 rel 相对项目目录，工具模式 rel 相对 workspace；UI 显示绝对路径/相对路径/时长/在 Finder 显示/继续调整。
- **单声道轨电平约定**：converted/speaker/chorus 为单声道；预览与导出均按 ffmpeg mono→stereo 等功率上混（每声道 -3 dB）；导出 ≈ 伴奏 + 0.707×转换轨；预览 mp3 同为 -3 dB 立体声；二者一致（所见即所得）。「0 dB」=上混后电平；想更响可 +3 dB。
- **声像/电平律前后端同律（v0.2.2 修复 P1）**：前端 `mono×0.70710678 上混 → ChannelSplitter(2)→GainL/GainR→ChannelMerger(2)`，`θ=(pan+1)·π/4`、`gl/gr=min(1,√2cosθ/√2sinθ)`，与后端 `_pan_gains` 完全同律；不再用 `StereoPanner`；旧 `StereoPanner` 立体声中心 −3.01 dB 差异已消除（立体声居中 L/R=0 dB、单声道居中 −3.01 dB，与 ffmpeg `-ac 2` 一致）；**后端 pan 律未变**（缺省/旧参数输出逐位一致）。
- **削波（v0.2.5 更新）**：多轨硬求和后裁剪/硬限幅到 [-1,1]，**无自动限幅/归一化**；滑块范围 -24…+24 dB（**+24≈15.85×**）；大幅提升（尤其 +24）容易削波，UI 小贴士/提示要求留 1–3 dB 余量；导出不崩、日志/告警正常；旧 -60…+6 为历史。
- 全静音/无有效轨：导出拦截并说明；时长取最长；短轨按静音补齐；导出失败可读（磁盘/FFmpeg/超时）。
- 空/异常：未分离/无轨引导；单轨加载失败不阻塞其他轨（可重试/移除）；文件丢失提示重分离/重新选择。

### 5.4 导入与格式

- 支持：`.ncm`（网易云加密；自动解密为 mp3/flac，写标题/歌手/专辑/封面标签；仅合法获得文件）、mp3、wav、flac、m4a、aac、ogg 等常见音频；常见视频（mp4/mkv/mov 等）会自动提取音轨（以界面提示/实际实现为准）；工具/新建项目选择文件过滤音频+ncm。
- `.ncm` 元数据：导入后项目名可回填歌名（NCM 元数据优先）；其他音频取文件名去扩展名；可手改（新建项目页）。
- **专辑封面（v0.2.4 并入；默认内嵌）**：导入时提取歌曲内嵌封面——MP3 ID3v2 `APIC`/`PIC`（front cover type 3 优先）、FLAC `PICTURE`（type 3 优先）、M4A/MP4 `covr`；`.ncm` 解密后的文件内嵌封面（ncmdump 已嵌入）；可选 ffmpeg 回退（仅纯解析未取到且系统 ffmpeg 可用）；上限约 **8MB**、magic 校验 JPEG/PNG/WebP；不支持/损坏/无封面 → 忽略（不报错、不阻塞导入；Ogg/WAV 等无内嵌 → 不展示）。存储：`workspace/projects/<pid>/cover.<jpg|png|webp>`（项目根，不进 `original/`/`stems/`；原子写、失败无残留）；成功时 `project.source.cover = "cover.jpg"`（相对项目目录纯文件名；**仅成功时写入该键；无封面时 `source` 没有 `cover` 键，不是 `null`**）；删除项目/清理临时项目随目录清理；旧项目无字段兼容（即使磁盘有 `cover.jpg` 但无 `source.cover` 也不返回）。API：`bridge.project_cover(project_id)` → 成功 `{data_url: "data:image/<jpeg|png|webp>;base64,...", mime: "image/...", size: <bytes>}`；**无封面/项目不存在/无效 id/越界/超限/坏图/读取失败一律 `{data_url: null, mime: "", size: 0}`，永不抛错**；按需加载（`get_state`/`get_project` 不含 base64/data URL，仅 `source.cover` 文件名）；校验项目存在/封面在项目目录内/mime 合法/≤**8 MiB（8,388,608 字节；+1 拒绝）**；RPC 方法名 `project_cover`；错误可忽略（不弹错）。**安全**：magic 仅 JPEG/PNG/WebP（GIF/BMP/文本拒）；front 无效时回退下一合法图；截断/伪造/损坏忽略；`source.cover` 被篡改为 `../`/绝对路径/子目录/`cover.gif`/symlink 逃逸/扩展名-内容不一致 → null；封面字节**原样保留（不转码；ffmpeg 回退 `-c:v copy` 同字节）**。技术记录见 [COVER_IMPL.md](COVER_IMPL.md)。**仅内嵌、不联网抓取/无网络请求；项目列表卡片本轮不显示；旧项目无 cover 不显示**。
- 拖拽：base64 上传（save_upload）；大文件提示用「选择文件」；多文件支持（工具训练/工具混音多选；新建项目单文件为主）。
- 错误：`.ncm` 解密失败（损坏/非网易云/新版本不兼容）→ 重下/另存标准格式；格式不支持；空/过短；读取/权限；磁盘不足；导入失败不产生半成品项目。
- 命名/安全：项目名称/模型名称做非法字符与路径安全校验；路径必须位于 WORKSPACE 内（audio_file/convert_file/train files/export files）。

### 5.5 依赖与运行环境

- **运行环境**（Python + 引擎）：Electron 主进程检测 Python（`MUSIC_COVER_PYTHON` → engines/app-venv → engines/uvr-venv → app_dir/engines → dev fallback）；Python 缺失仍可开窗；`runtime_info`；`run_setup` 安装/修复（**v0.2.3 起 mac `--with-models`/win `-WithModels`：自动下载缺失模型；模型失败非致命、退出码 0、`MODELS_STATE` 标明未全部完成/下载完成**）；`setup_status` 进度/日志；`setupManualCommand` 含 `--with-models`/`-WithModels`；详见 3.5/4.9。
- **引擎检测**：UVR（audio-separator + 5 类模型 + 索引）；RVC（Applio + ContentVec/RMVPE/FCPE/f0G40k/f0D40k；**`swift.onnx` 标记 optional**：状态保留但不参与必需下载/失败清单）；多人声（sherpa-onnx + 离线模型）；FFmpeg。状态/缺失原因/修复建议展示于设置与引擎胶囊。
- **模型依赖下载**：设置页提示框「一键下载缺失依赖（约 X MB）」（`settings-warning-download`，v0.2.3）+ 下方 `缺失依赖（N 项）` + `一键下载全部（N 项）`（`download_deps`，两处同源）；已存在跳过；解压；失败项原因+重试；完成后自动重检；完整约 1.5GB（UVR ≈580MB + RVC 预训练 ≈780MB + 多人声 ≈35MB；以页面显示为准）；下载完成后可离线。
  - **v0.2.3 下载鲁棒性（issue #1）**：`_download_to` 默认 **4 次尝试（首次+3 次重试；退避 0.5/1/2s；单次超时 60s）**；**断点续传**：`.part` + `.part.json`（url/total），同 URL 发 `Range: bytes=<已有>-`（206 追加并校验 Content-Range；200 忽略 Range 则覆盖重下；跨 URL 丢弃旧 `.part` 防不同源混拼）；Content-Length/最终大小校验；失败保留 `.part` 供下次续传，成功 `os.replace` 并清理；HTTP 错误/断连/超时/大小不符/416 均重试；日志记录重试/来源。`download_missing` 每项按 **hf-mirror（1 次尝试）→ ModelScope（2 次）→ HuggingFace（2 次）** 回退；某必需项全部 URL 失败仍继续其余，最后汇总 `RuntimeError("以下依赖下载失败，请检查网络或代理后重试：<labels>")`；`swift` 跳过（日志 `跳过可选资源`）。
  - **RVC 预训练国内镜像（ModelScope；已验证）**：目标 `<rvc_dir>/rvc/models/<rel>`（即 `<engines>/Applio/rvc/models/{embedders,predictors,pretraineds}/...`）。contentvec `embedders/contentvec/pytorch_model.bin`（官方 378MB / 镜像 189MB，HubertModel 输出等价；config `2ddde063…` 同 SHA）；`predictors/rmvpe.pt`（SHA `6d62215f…` 逐位一致）；`predictors/fcpe.pt`（`licyks/rvc-model` torchfcpe 兼容、非逐位一致、仅最后回退）；`f0G40k.pth`（`3b2c4403…`）、`f0D40k.pth`（`6b6ab091…`）逐位一致；`swift.onnx` optional 不参与必需下载。日志/结果注明来源（`hf-mirror`/`modelscope`/`huggingface`）。
- **FFmpeg**：音频解码/预览/导出 MP3/部分处理需要；缺失可导 WAV；安装指引见 INSTALL。

---

### 5.6 混音台音色、10 段图示均衡器 与干湿（v0.2.2–v0.2.3 DSP 规格）

> 依据 CONTRACT_V2 §8.2；实现/配方向量与验证详见 `docs/MIXER_DSP.md`。**这是确定性 DSP（高架 EQ + 卷积混响），不是 AI 音质修复**，不承诺把劣质录音/模型电音变好。

**每轨两个新控制（非 Master；默认 0）**

| 控制 | 字段 | 范围 | 默认/步进 | 语义 |
|---|---|---|---|---|
| 透亮度 | `brightness_db` | **-12 … +12 dB** | 0 / 0.5 dB | 高架滤波（high-shelf）：中心 3200 Hz、`Q=0.7071`（RBJ shelf S=1）；正值提亮/更透，负值更闷；0 dB 恒等 |
| 干湿度 | `wet` | **0 … 1**（UI 0–100%） | 0 / 1% | 线性干湿比：`dry = 1 - wet`、`wet = wet`；混响为 1.2 s 确定性立体声卷积混响（配方见下） |

- **UI（v0.2.2b 横向轨道行 + 特效下拉）**：**每轨一行**；「特效」按钮（`mixer-fx-toggle`，`aria-expanded`；**icon+「特效」+caret**，非默认小圆点；摘要 `title`/`aria` 与展开面板）位于左列「响度」行，**默认折叠、折叠时面板不渲染**（不展示滑块）；展开后（`mixer-fx-panel`）为 **声像 `mixer-pan`（-1…+1，步 0.05，默认居中；显示 居中/左 x%/右 x%）/ 透亮度 `mixer-tone-brightness`（-12…+12 dB，步 0.5）/ 干湿度 `mixer-tone-wet`（0–100%，步 1）** 三个水平滑块 + 数值（`-value`）；标签/`aria-label` 明确（如「透亮度（dB）」「干湿度（%）」）；**同一时间只展开一轨**（开另一轨自动收起；再点关闭；切导出页签/切项目/删轨自动收起）；非默认时显示小圆点、摘要放 `title`/`aria` 与展开面板；**重置**同时还原**响度/声像/透亮度/干湿度**（0/0/0/0）；**Master 横向行不参与**（无特效/重置/M/S，仅主音量与导出摘要）。`mixer-tone-*`/`mixer-pan` 仅在展开时在 DOM；新增 `mixer-volume`(+`-value`)、`master-row`（内层 `channel-master`）/`master-volume`(+`-value`)、`mixer-fx-toggle`/`mixer-fx-panel`、`actionbar-summary`；保留 `channel`/`.channel-strip`/`.ch-name`/`.ch-sub`/`channel-reset`/`waveform`/`transport*`/`subtab-mixer-*`/`action-primary`。
- **实时预览**：`mixer-engine` 每轨 Web Audio 链：`BufferSource → BiquadFilter(highshelf 3200Hz, Q=0.7071, gain=brightness_db) → GainNode(推子) → 上混/声像（mono×0.70710678 上混、stereo×1；ChannelSplitter(2)→GainL(gl)/GainR(gr)→ChannelMerger(2)；θ=(pan+1)·π/4、gl=min(1,√2cosθ)、gr=min(1,√2sinθ)，与后端 `_pan_gains` 同律；**不再用 StereoPanner**）→ 分支：dry Gain(1-wet) → master；wet → Convolver(IR, normalize=false) → wet Gain(wet) → master`。拖滑块用 `setTargetAtTime` 实时生效（**不重启播放**）；静音/独奏/推子/声像语义不变；导出仅统计发声轨。**声像/电平律与后端同律（v0.2.2 修复 P1）**：旧 StereoPanner 立体声中心 −3 dB 差异已消除（立体声居中 0 dB、单声道居中 −3.01 dB，与 ffmpeg `-ac 2` 一致）；后端 pan 律未变（旧输出/缺省逐位一致）。
- **导出（后端 `export_mix`）**：`tracks[]` 与 `files[]` 每项新增可选 `brightness_db`（默认 0，clamp [-12,12]）、`wet`（默认 0，clamp [0,1]）；`master_gain_db` 不变；缺省/0 时**跳过处理、与旧输出逐位一致**；非法数值给中文可读错误；日志记录每条「透亮度 ±x dB，干湿度 n%」；返回结构不变（`rel/path/duration`）。
- **DSP 配方（前后端一致）**：
  - 高架：Web Audio `highshelf` 3200 Hz / Q 0.7071 / gain dB；Python 用 RBJ 高架（S=1, fc=3200, A=10^(dB/40)），可经 FFT/OLA 施加；0 dB 恒等。
  - 混响 IR：**总长 1.2 s（含 20 ms 预延迟零段）**；噪声段 `N=52038`（44.1k 下 1.18 s）；xorshift32，左种子 `0x4D435631`、右种子 `0x4D435632`；均匀噪声 `[-1,1)`；包络 `exp(-6.9078*k/N)`；前 5 ms 线性淡入；一阶低通 `y[n]=y[n-1]+0.5*(x[n]-y[n-1])`；每声道按 `sum(y²)=1` 归一化。JS `ConvolverNode.normalize=false` 载入同配方 IR；Python 用同配方 IR 做卷积（高架用 RBJ S=1 的 4096 采样 FIR + OLA FFT，与递归 biquad 误差 <1e-15；**后端** pan 律沿用 v0.1，缺省/旧参数逐位不变）。
  - 顺序：**先高架 → 推子/声像（等功率）→ 干湿混合（wet 取 pan 之后信号）→ 汇总**；**混响尾部按总时长截断**（不延长导出；短轨湿声响到 `total_len`、与预览一致；等长轨等价于按轨截断）；输出时长/采样率/声道不变。
  - **参数边界/兼容（MIXER_DSP 口径）**：`null` 视同缺省 0；数字字符串接受、`bool`/NaN/Inf/非数字报中文错；`muted` 轨仍校验新字段但不参与混音/日志；`wet` 为线性干湿比（非等功率）；IR 固定不可调（不提供混响类型/衰减/预延迟调节）。`export_mix` 两模式（tracks/files）同源同参输出 SHA 相同；返回结构仍 `{rel,path,duration}`。**声像/电平同律实测**：devmgr 用 OfflineAudioContext 对 mono/stereo × pan{0,±0.6,±1} 与后端 `_pan_gains`+ffmpeg 上混逐值一致（后端 stereo 居中 L/R=0 dB、mono 居中 −3.01 dB、pan−0.6 L/R=0/−7.19 dB）。
**v0.2.3b 10 段图示均衡器（每轨「EQ」按钮 → 浮层面板；默认不展开；默认全 0）**

- **入口/面板**：每轨左侧紧凑 **「EQ」按钮**（`mixer-eq-toggle`，与「特效」并列；`aria-expanded`/`aria-controls`；非默认显示小圆点；左列 `clamp(232px,21%,268px)` 不溢出）→ 点击打开该轨 **EQ 面板**（`mixer-eq-panel`；浮层 `mixer-eq-overlay` + `role="dialog"`/`aria-modal`；**同一时间仅一个**；**默认不渲染/不展开**）；面板标题 `均衡器 · 轨名`、标尺 `+12/+6/0/-6/-12`、`EQ 已调整`/`全 0 dB` badge、右上 X（`关闭均衡器`）；`完成`（`mixer-eq-close`）/Esc/X/点遮罩（`mixer-eq-overlay` click.self）/再点「EQ」/切轨/切页签/开「特效」/删轨/整轨重置 均关闭；`EQ` 按钮 `aria-controls="eq-panel"`、title/aria 形如 `均衡器 轨名（EQ 10段 …）`/`（10 段图示 EQ，全 0 dB）`；Master 无 EQ。
- **10 段**：中心频率固定 `[32, 64, 125, 250, 500, 1000, 2000, 4000, 8000, 16000] Hz`；每段 **RBJ peaking（Q=1.41，约 1 倍频程）**；每段 **±12 dB、步 0.5、默认 0**；10 根**竖直滑块** `mixer-eq-band-0..9`（`-value` 显示如 `+3.0 dB`/`0.0 dB`；aria「32 Hz 频段（dB）」等；`type=range` min -12 max 12 step 0.5）；实时生效（播放不重启）。
- **预设/重置**：`mixer-eq-preset`「**清晰去闷**」= bands `[0, 0, -1.0, -2.0, -1.5, -0.5, +1.0, +3.0, +2.5, +2.0]` dB（即 125 Hz −1.0 / 250 Hz −2.0 / 500 Hz −1.5 / 1 kHz −0.5 / 2 kHz +1.0 / 4 kHz +3.0 / 8 kHz +2.5 / 16 kHz +2.0；32/64 Hz 为 0）+ 透亮度 **+1.5 dB** + 干湿度 **12%**（声像/响度不变；可继续手调）；`mixer-eq-reset`「重置 EQ」仅清 10 段；整轨「重置」清 响度/声像/透亮度/干湿度/10 段 EQ 并关面板；**「特效」面板仅 声像/透亮度/干湿度**（旧 3 段 EQ 区块移除）。
- **DSP 顺序（前后端一致）**：`EQ band0..9（peaking 32…16k Q1.41）→ 透亮度(3200 shelf) → 增益 → 等功率声像 → 干湿（wet 取 pan 之后信号）→ 汇总 → Master`；每个 0 dB 段跳过；默认/全 0/缺省走旧路径逐位一致。Web Audio：在 3200 shelf 前串联 10 个 `BiquadFilterNode('peaking', freq, Q=1.41, gain=band)`；实时更新 `gain`（`setTargetAtTime`）不重启。
- **导出/兼容/日志**：`tracks[]`/`files[]` 可选 **`eq_bands_db`**（长度必须 10 的数值数组；缺省/整字段 `null` → 全 0；每项 clamp [-12,12]；数字字符串接受；`bool`/非数字/NaN/Inf/非数组/长度≠10/元素 `null` → 中文错误：`参数无效：第 N 条音轨 eq_bands_db 必须是长度为 10 的数组（收到 …）` / `… 第 K 项必须是数字（收到 …）` / `… 第 K 项必须是有限数字`；错误不落盘；muted 轨仍校验）；**旧 `eq_low_db`/`eq_mid_db`/`eq_high_db` 废弃、完全忽略**（只传旧字段=未传 EQ→旧路径逐位一致；与 `eq_bands_db` 同传只用后者）；tracks/files 同源同参 SHA 相同；`export_mix` 结果仍 `{rel,path,duration}`；日志保留 `透亮度 ±x.x dB，干湿度 n%` 子串，任一 EQ 段非零时追加 `，EQ 10段 {label} {v:+.1f}/… dB`（只列非零段、频率升序、标签 `32Hz/64Hz/125Hz/250Hz/500Hz/1kHz/2kHz/4kHz/8kHz/16kHz`、clamp 后、1 位小数带符号；全 0 不追加）；示例 `…，透亮度 +6.0 dB，干湿度 50%，EQ 10段 32Hz +2.0/125Hz -1.5/4kHz +3.0 dB`。
- **v0.2.3b 验证（pipeline + QA §0.3b + REVIEW 第六部分；v0.2.3b 已并入 v0.2.3 发布）**：**pipeline 已实测（`MIXER_DSP.md` §10，388 行；2026-12-29；QA §0.3b/REVIEW 已落盘）**：`tests/test_mixer.py` **20/20 OK（66.5s）**（旧 6+DSP 7 未改 + 重写 `MixerEqTest` 7；单独 7/7、24.2s）；pipeline 执行 QA 脚本：**`test_v023_eq.py`（10 段重写）7/7 OK（26.7s）**、**`test_v022_dsp.py` 8/8 OK（42.9s）**；10 段中心 +12 实测全部 **+12.00 dB**（单段 +12：32/125/1k/4k/16k 目标带 +12.00 dB、远端 ≤0.01 dB、corr 1.000000；vs 独立 RBJ peaking Q1.41 参考 ≤0.5 dB；1 倍频程邻段 ≈+2.53、2 倍频程 ≈+0.54 dB）；缺省/`[0]*10`/`[0.0]*10`/`["0"]*10`/`null` 与旧参考 WAV **SHA 相同**（352800 PCM bytes）；旧 3 段字段单独传/同传均被忽略（前者=旧字节；后者=仅 `eq_bands_db`）；全 0 + 透亮/wet 非零 == 不传 EQ 字节；tracks/files **SHA 相同**；组合链（10 段 `[3,-2,0.4,4,1,0,-3,2.5,0,5]`+透亮 +6+wet 0.5+gain −2+pan −0.3）独立参考 **maxerr 3.15e-5 / corr 1.000000**；预设（仅 10 段）dry deltas 32 −0.06/64 −0.28/125 −1.42/250 −2.46/500 −1.93/1k −0.55/2k +1.44/4k +3.52/8k +3.06/16k +2.16 dB；完整预设（+透亮 +1.5+wet 12%）15s 真实项目 tracks==files **PCM 逐位相同**（d125 −2.76/d250 −3.11/d1k −1.51/d4k +3.41/d8k +3.29 dB）；错误文案实测（非数组 `…必须是长度为 10 的数组（收到 x）`、长度 `（收到 9 项）`、元素 `…第 K 项必须是数字（收到 loud/True/None/[1]）`、`…必须是有限数字`；muted 仍校验、失败不落盘）；clamp 99→12/−99→−12 逐位一致；数字字符串=数字；日志 `EQ 10段 32Hz +2.0/125Hz -1.5/4kHz +3.0 dB`（只列非零）；3min 立体声全 10 段+透亮 +6+wet 40% 总导出 **1.01–1.81s**（DSP 0.7–1.4s；QA 场景 1.24s）；devmgr 独立复核 **21/21**（worst maxdiff 2.9e-5、中心 |Δ|≤0.122 dB、组合 maxdiff 2.1e-5/corr 0.99999999）；rvc 只读复核 de_muffle 未受 10 段改动影响（chain types/freqs/gains/Q/`DE_MUFFLE_SPECS` kernel/频响不变）。 QA 终稿 §0.3b（09:29，210,449B）：合并 1006/1006、0 failed、0 JS error、30 图；`flow` 43/43、`layout` 229/229、`interact` 76/76、`v023` 73/73、`desktop`/`packaged` PASS、`test_packaging` 13/13；`test_v023_eq`（10 段）7/7（29.911s）；`test_v023_demuffle` 沿用 v0.2.3（`test_01`+helper PASS、`test_02–05` 内存 SIGKILL 非断言失败，rvc/devmgr/flow 交叉）；REVIEW 第六部分通过；截图 30 张（重拍 25+沿用 5 张（15/18/19/20/29））；`test_v022_dsp` 复跑结果以 pipeline/QA 最终为准；**v0.2.3 3 段基线（`test_mixer` 20/20 旧版、`test_v023_eq` 7/7、REVIEW EQ 16/16）仅作历史**。
- **A/B 与限制**：建议先在 0 基线试听，再小步加透亮度（±2–4 dB）与干湿度（15–40% 起步）；100% 湿可能盖过人声细节；0 dB/0% 与旧版完全一致。**不能修复劣质录音、爆音、跑调或模型电音**（去电音见 `docs/DE_ELECTRIC.md`）；效果主观、因素材/曲风而异，以试听为准；未做听感盲测时文档不写「明显变好」等绝对结论。

### 5.7 清晰人声 de_muffle 与“假/闷”优化（v0.2.3）

> 依据 CONTRACT_V2 §9.4；成因、引用与局限见 **`docs/DE_FAKE.md`**，DSP 实现与验证见 `docs/MIXER_DSP.md`、`QA_REPORT.md`（v0.2.3）与 `tests/test_v023_demuffle.py`。**后处理只改善听感，不修音色身份、不修跑调、不修复劣质素材，不是 AI 音质修复**；未做盲听。

- **API**：`convert` / `convert_file` 新增可选 `de_muffle?: bool`，默认 `false`；项目页与工具页 UI 复选框「**清晰人声（去闷/提亮，实验性）**」**默认勾选**、可关 A/B，与「去电音修复」独立开关。
- **DSP（确定性，只作用于转换后的干声；`de_electric` 之后执行；不改语速/音高/时长）**：
  1. 高通透 **70 Hz** highpass（Q0.707）；
  2. 去浑浊 **250 Hz −2.5 dB** peaking（Q1.0）；
  3. 临场感 **3500 Hz +3.0 dB** peaking（Q0.9）；
  4. 空气感 **9000 Hz +2.5 dB** high-shelf（S=1）。
  0/未启用**不调用该处理、不读写转换 WAV**（转换输出不被改写；注：两次独立 RVC 推理本身存在非确定性 corr≈0.94；QA 记录未启用时频段差≈0、无 chain/error/日志，确认未处理——不是“两次推理逐位相同”）；成功 `de_muffle=true`，时长/采样率/声道保持；失败保留转换结果并回填 `de_muffle=false`+`de_muffle_error`+日志警告；结果/字段/日志/UI（**rvc 最终口径**）：默认/`false` → `de_muffle:false`（无 `de_muffle_chain`/`de_muffle_error`，不调用 DSP、不触碰 WAV）；成功 → `de_muffle:true` + `de_muffle_chain`（`type`=`highpass`/`peaking`/`peaking`/`highshelf`；`freq_hz`=`70/250/3500/9000`；`gains`=`0.0/−2.5/+3.0/+2.5`）；失败 → 保留原转换 + `de_muffle:false` + `de_muffle_error`（`去闷失败：…`）+ `de_muffle_chain`，任务仍 done；项目多 stem 部分失败：成功 stem 保留去闷、失败 stem 保留上一阶段、顶层 false、error 列失败 stem。UI 成功「清晰人声（去闷/提亮）：已应用（…）」、关闭「已关闭（A/B 对比）」、失败「清晰人声（去闷/提亮）失败，已保留转换结果：…」；job 日志成功 `清晰人声（去闷/提亮）：已应用（70Hz 高通 / 250Hz -2.5dB / 3500Hz +3.0dB / 9000Hz +2.5dB，实验性 DSP，耗时 xs）— {name}`、失败 `警告：清晰人声（去闷/提亮）失败，已保留原转换结果：{err}（{name}）`、未请求不打印；实现/测试细节与 RVC 跨 run 非确定性见 `DE_FAKE_IMPL.md` §6。
- **转换预设**：保留「**自然（少电音）**」（protect 0.33 / index 0.5 / rmvpe / 原调 / 去电音开 / 清晰人声关）；新增「**清晰（去闷）**」（protect 0.33 / index 0.6 / rmvpe / 原调 / 去电音开 / 清晰人声开）；两者均可继续手调；toast 文案「已应用「自然（少电音）」预设」/「已应用「清晰（去闷）」预设」。
- **混音阶段组合**：10 段图示均衡器（5.6）+「清晰去闷」预设 + 透亮度 + 少量干湿度（8–15% 起步）；可配合 `de_muffle` 与去电音。
- **“假感”逐项排查表（摘要；完整版见 `DE_FAKE.md` §4 对照表、§5 推荐流程与 A/B、§6 选项范围/默认/副作用、§8 边界）**：电音 → 去电音/自然预设/参数（`index_rate`≈0.5、`protect` 0.3–0.5 按素材 A/B，0.5=关闭保护；F0/变调）；闷/糊 → 清晰人声/清晰预设/10 段 EQ 高频段（4k/8k/16k）+、中低段（125–500Hz）略减 + 透亮度 +（**别用干湿救闷**）；干瘪/假空间 → 干湿 8–15% 起步/太湿则降；过亮/刺 → 降高频段（4k–16k）/透亮度、可关清晰人声；机械/音色不像 → 模型素材/训练数据/换保存点（第一因素）；响度糊/削波 → 推子/主音量留余量（0 dBFS 硬削波告警，无自动限幅/压缩/归一）；音准/咬字/情感 → 模型与训练数据（后处理不修）。
- **训练建议**：10–30 分钟干净人声、少混响/伴奏、覆盖音域；多保存点试听；训练数据与模型仍是第一因素（详见 8.3 与 `DE_FAKE.md`）。
- **边界**：不改变音色身份、不修跑调/错词/节奏、不修复劣质素材、不消除模型整体机械感；不承诺“一键变真人”；效果主观、未盲测；高增益/高湿组合可能削波（0 dBFS 硬削波、日志警告）。
- **发布**：v0.2.3 已发布（2026-12-29，Release v0.2.3；tag `v0.2.3`→`34dd1f1`；CI run 52429843988；6 个 CI 附件）；**issue #1 修复随 v0.2.3 发布，issue 保持 open 待反馈（Refs #1，不自动关闭）**；v0.2.2 为历史基线（见 8.5/9.5）。

## 6. 跨页签通用规则

### 6.1 任务与进度

- 所有耗时操作走后台任务：导入/新建项目、分离、转换（含工具）、训练、保存点试听生成、导出混音、下载依赖、清理临时工具项目、安装运行环境（原生）。
- 任务中心/页面展示状态（排队/运行中/完成/失败）、阶段、百分比、消息、日志（可折叠/展开，失败保留）。
- 后台运行：切页/切项目不中断；关闭应用会中断运行中任务（已完成产物保留；训练保存点可扫描）。
- **重任务串行**：分离/转换/训练/试听生成全局同一时间只执行一个（默认并发 1）；后提交进入排队（「排队中」）；导出/下载不占重任务槽（按实现）；同一项目互斥；工具页不占用项目。
- 任务完成后自动刷新相关状态（项目/模型/任务中心/胶囊）；完成/失败 Toast 与角标更新。
- **MPS 串行**：不要在 Apple Silicon 上并行多个 RVC 训练/推理进程（包括多实例/脚本）；应用内串行+单实例；训练期间不要同时分离/转换。
- 失败任务保留近期记录；不因一次失败白屏/卡死。

### 6.2 项目上下文

- v0.2 不再有全局「当前项目」选择器；项目页/项目详情通过路由 `:id` 与项目数据驱动；工具页独立。
- 阶段切换/切到工具页再回来：项目 id 不丢；返回继续；任务后台继续。
- 删除项目后：项目列表移除；若在详情页 → 提示已删除并回列表；不残留空项目。
- 重启应用：恢复项目/模型/设置/模型 active 保存点/工具会话（localStorage）；不恢复未完成任务与播放状态。

### 6.3 工具临时会话

- 工具页不显示项目选择器；不写任何项目；临时项目（ephemeral）不进项目列表/首页/统计；`localStorage` 记忆本次/上次列表与参数；切页/重启可继续（若临时文件仍在）。
- 清理：工具页清空/移除；设置页「清理临时工具项目」；清理前确认；不误删模型/项目/用户输出（按实现说明）。
- 临时输出：分离结果在临时项目目录；转换输出 `workspace/tools/convert/`；混音输出 `workspace/exports/`；训练模型持久、训练集保留；工具结果可在 Finder 显示。

### 6.4 破坏性操作与数据安全

| 操作 | 二次确认 | 影响 | 可恢复 |
|---|---|---|---|
| 重新分离（项目/临时） | 是（已有结果时） | 清空当前项目/临时项目旧 stems（含 converted）后重建；原曲保留 | 否 |
| 删除项目 | 是 | 删除项目目录：原曲/stems/converted/项目导出 | 否 |
| 删除单条 stem（若提供） | 是 | 删该轨；删源人声级联删 converted | 否 |
| 删除模型 | 是 | 删模型目录（保存点/试听/索引）；不删训练集/项目内转换轨/工具输出 | 否 |
| 清空临时结果/清理临时工具项目 | 是 | 删 ephemeral 项目（含临时 stems）；不删项目/模型/用户输出（按实现） | 否 |
| 清空音轨/移除轨道（工具混音） | 按实现（清空建议确认） | 仅清列表，不删源文件（按实现） | 列表需重加 |
| 清理音频缓存 | 确认（可选） | 删预览缓存，下次重新生成 | 可重建 |
| 删除导出/工具输出 | 在 Finder 手动 | 删文件 | 否（可重新导出） |

- 删除均不经回收站（直接删除）；确认文案说明后果；运行中禁止/提示等待。
- 应用不自动删除项目/模型/训练集/导出；自动清理仅限分离/训练中间产物。
- 覆盖：项目内重复转换替换同源同模型旧结果；重复导出新文件；工具转换按实现（时间戳新文件）。

### 6.5 反馈与文案规范

- 错误三要素：发生了什么 + 为什么（可读）+ 怎么办（可操作按钮/建议）；技术堆栈仅日志折叠区。
- 提交类按钮进行中禁用/loading，防重复；不可用条件有说明。
- 空状态说明「为什么空 + 下一步」+ 跳转按钮。
- 成功反馈：新建项目/分离/转换/训练/导出/安装/下载完成给结果与下一步入口。
- 统一用词：保存点、分离、人声 A/B、合唱/重叠、转换轨、设为当前、工具页、项目、临时结果/临时会话、运行环境、缺失依赖。
- 全中文；单位统一（mm:ss、MB/GB、dB、半音）。

### 6.6 单实例与并发

- 同一工作目录（workspace/userData）仅一个实例；重复启动聚焦已有窗口（不新开实例、不损坏任务/数据）；不同 workspace 可并存但 MPS 并发风险自负（不建议）。
- 应用内重任务全局串行 + 同项目互斥；跨实例/多进程 RVC 并发可能挂死（实测）；文档/界面提示。
- 关闭应用中断任务；窗口按钮/退出行为按平台（Windows 自绘按钮；mac 红绿灯）。

---

## 7. 关键流程速查

| 用户操作 | 预期结果 | 失败/异常时 |
|---|---|---|
| 首次启动（无 Python） | 应用正常打开；首页/设置显示运行环境引导；胶囊「未就绪」 | 安装失败：日志尾部+手动命令+重试 |
| 安装运行环境 | 进度/日志；完成后重检/重启提示；引擎可用 | 网络/磁盘/脚本失败可读；可重试/手动 |
| 一键下载模型 | 缺失项逐个下载/解压；完成后全部就绪、胶囊变绿 | 失败项原因+重试/手动下载 |
| 新建项目（上传原唱） | 创建项目 →（默认）自动分离 → 跳项目详情显示进度；项目列表可见 | 未选原唱禁用；NCM/格式/读取失败可读；不产生半成品 |
| 项目详情·分离 | 伴奏+人声（或 A/B+合唱）；可试听/管理；中间清理 | 引擎/模型缺失引导；失败原曲保留；重跑先确认 |
| 项目详情·音色 | 选源→模型/保存点（试听/设当前）→转换→结果可试听 | 无模型引导训练；失败原 stems 保留；重复替换提示 |
| 项目详情·混音 | 默认互斥；实时调音；导出 WAV/MP3；Finder 显示 | 全静音拦截；加载失败单轨隔离；导出失败可重试 |
| 工具·分离台 | 上传→分离→结果试听/reveal；不进项目列表；可重跑/清空 | 临时项目丢失/失败提示；清理确认 |
| 工具·音色转换 | 上传→选模型/保存点（试听）→转换→新 wav 可试听/reveal | 无模型引导；路径/模型/音频错误可读 |
| 工具·人声训练 | 多文件上传→一键训练→保存点试听/设当前→模型全局可用 | 失败保留/incomplete；重名规则；清理说明 |
| 工具·混音台 | 添加多文件→实时调音→导出到 workspace/exports | 全静音拦截；单轨失败隔离；FFmpeg/磁盘错误 |
| 设置清理 | 清理临时工具项目/缓存，确认+结果；项目/模型不受影响 | 清理失败可读 |
| 重复启动 | 提示已在运行并退出 | 原实例不受影响 |

---

## 8. 限制与边界（技术事实 + 产品方案）

### 8.1 同时发声的合唱无法完全拆分（重点）

- **技术事实**：UVR 只能分「人声/伴奏」；说话人分离只能按时间轴判断「谁在唱」；同时叠在一起的两人声无法拆成两条独立干净声部，也无法区分主唱/和声。
- **产品方案：合唱/重叠轨**：开启多人声后，A 独唱→人声 A；B 独唱→人声 B；同时发声→合唱/重叠（A/B 该段静音）；各轨等长对齐、不重复计权；未检出/非演唱段静音（重叠/和声可能漏检）。
- **用户可做**：合唱轨保留原声；或整体换成一个音色；A/B 分别换不同音色；混音台分别调音量/静音/独奏；合唱轨转换=整段重叠人声变同一音色。
- **预期管理**：对唱/轮流唱收益最大；副歌齐唱/整首齐唱建议关多人声；说唱快嘴/和声多可能误判；**重叠召回有限**（合成 100s/30s 重叠→9.47s；真实 20s/8s 重叠→0.64s；rvc 约 10s/30s）；人数由聚类决定（默认 0.75）可能多/少；缺模型或 1 人自动降级单人声。
- **验收口径**：不验收「同时发声两人完美拆成两条独立声部」；验收机制（2 位说话人 + 合唱轨；对齐、不重复计权；无重叠/单人降级）；重叠召回只记录不要求 100%；真实对唱质量待真实素材验证。

### 8.2 分离/音频边界

| 限制 | 说明 | 兜底 |
|---|---|---|
| 分离是估计非无损 | 伴奏可能残留人声/和声，人声可能残留乐器/底鼓 | 多模型切换、试听、重跑 |
| 现场/强混响/失真/嘈杂 | 分离质量下降；去混响改善但可能损失音质 | 去混响开关、建议换音源 |
| 去混响/降噪非万能 | 可能吞音/金属感；干净人声可不加 | 默认开但可关；对比试听 |
| 纯音乐/无人声/念白 | 人声轨近乎静音或误分离 | 提示；纯音乐无需换声 |
| 超长/大文件 | >10 分钟耗时长、占内存；拖拽慢 | 建议 3–5 分钟；用「选择文件」；超长可能失败 |
| 预览有损 | 预览 mp3；导出以 wav 为准；MP3 再压缩 | 追求音质导 WAV |
| 不支持的输入 | 网络链接/流媒体/其他 DRM/文件夹（目录） | 先下载/解密到本地；逐个选文件 |
| 视频 | 以音频为目标；若支持提取音轨则用，否则先提取 | 提示/文档 |

### 8.3 RVC 转换与训练边界

| 限制 | 说明 | 兜底 |
|---|---|---|
| 只改音色 | 不改歌词/语言/旋律/节奏/口音；不修复跑调 | 说明；后期处理 |
| 变调/相似度/保护 | 过大失真/电音/咬字不清 | 建议值/逐步试听 |
| 质量取决于模型 | 素材差/短/有伴奏混响→差 | 10–30 分钟干净人声；多保存点试听 |
| 电音/机械感（v0.2.1 去电音边界；v0.2.3 补充 protect 语义） | 多因叠加：**模型/训练素材（第一因素）**、F0 错误、`protect` 偏高/关闭保护（接近 0.5；官方语义 0.5=关闭保护、越低保护越强）/`index_rate` 高、长 S/SH 高频重建、其余伪影；**去电音只修长 S/SH 高频**，不能消除模型/素材造成的整体机械感；无 S/SH 片段无影响；方言/特殊唱法可能不检出；效果因歌/模型而异，以主观试听为准；大幅变调放大伪影；`test01` 为 TTS 合成训练示例，不代表正常模型效果 | 「自然（少电音）」预设；去电音开关默认开（可关 A/B）；干净干声重训；A/B 步骤与限制详见 `docs/DE_ELECTRIC.md` 与 `docs/DE_FAKE.md`；UI 标注「实验性」；不夸大 |
| 训练不是零样本 | 需素材；<3 分钟不稳定 | 时长提示/试训 |
| 训练耗时/资源 | 取决于轮数/素材/硬件；M4 实测 90s/10 轮≈3′25″（每轮≈16s）；Windows CPU 更慢；16G batch 4 可能吃紧 | 默认 60 轮/保存间隔 10；batch 2/1；一次一个重任务 |
| 参数范围（v0.2） | 训练/转换采样率固定 40k；F0 仅 rmvpe/fcpe | 界面只给可用项；非法参数可读拒绝 |
| 断点/失败保留 | 不支持断点续训/中途改参；失败保留已生成保存点（incomplete，清理 G_/D_ 与中间产物）；同名重试覆盖未完成模型；已完成重名阻止；无保存点则清理 | 失败提示说明保留数量；incomplete 标记（建议 UI 徽标）；文档 |
| 每保存点试听仅 12s | 不代表整首/高音/长音 | 说明；未参与训练的参考；整首转换试听 |
| 外部模型 | 支持应用内「导入模型」（`.pth` 可多个 + 可选 `.index` + 可选参考音频；同名不可覆盖；仅接受工作区内路径；自定义名非法/`G_`/`D_` 前缀/保留名/`.pth` 后缀直接拒绝；需与 Applio 推理格式兼容）与手动放入模型目录；不做模型格式转换（非 RVC/旧版可能无法加载）；`G_*`/`D_*` 断点不作推理模型；有参考音频会自动生成试听（占重任务串行） | 导入弹窗校验与可读错误；参考音频可选用当前人声；保存点可试听/生成试听；设置页查看模型目录；版权提示 |
| 导入模型版权/授权 | 仅可导入自己训练或已获明确授权的 RVC 模型；不得导入/使用他人未授权音色模型；导入不改变模型原有权利归属 | 导入弹窗/README/QUICKSTART/设置合规提示；违规后果自负 |
| 工具转换输出 | 新文件可保留多次/多模型结果；不写项目 | 路径/清理说明；Finder 显示 |
| 转换轨命名（v0.2.1） | converted 结果 label=音色名（模型名）；旧 workspace 旧 label（含 `→`）取箭头后音色名，回退 `model_id`/「转换轨」；源/保存点在子标题 | 项目通道条/结果列表/选择器统一；旧数据兼容；文档/FAQ |
| 合唱轨转换 | 整段重叠变同一音色、不拆声部 | 见 8.1 |
| 清晰人声 `de_muffle`（v0.2.3） | 确定性四段 EQ（70/250/3500/9000），只作用于转换后干声，不改语速/音高/时长、不改变音色身份、不修跑调；**不是 AI 音质修复**；对模型/素材导致的机械/电音/音准问题仅能缓解听感；未盲测 | 默认开/可关 A/B；失败回退 `de_muffle=false`+`de_muffle_error`+日志；边界写入 README/QS/PRODUCT/`DE_FAKE.md`；不夸大 |
| “假感”综合归因（v0.2.3） | 电音/闷/干瘪/过亮/机械/假空间/音准咬字多因叠加；后处理只能改善听感，**模型与训练数据是第一因素**；不承诺“一键去假/变真人”；效果因歌/模型/监听而异 | `DE_FAKE.md` 成因/排查表/引用/局限；自然/清晰预设、EQ、透亮度、干湿、训练建议；未盲测如实声明 |
| 声音克隆伦理/法律 | 禁止未授权克隆/冒充/诈骗/色情/虚假信息 | 应用内合规提示；第 9 节 |

### 8.4 混音/导出边界

| 限制 | 说明 | 兜底 |
|---|---|---|
| 功能范围 | 音量/声像/静音/独奏/主音量/导出 + **每轨透亮度与干湿度（v0.2.2）** + **10 段图示均衡器（32…16k Hz、每段 peaking Q=1.41；「EQ」按钮 → 浮层面板，v0.2.3b）**；无压缩/修音/淡入淡出/裁切 | 明确边界；导出 WAV 到 DAW 继续处理 |
| 混音 DSP 性质（v0.2.2–v0.2.3b） | 透亮度=3200 Hz 高架；干湿度=1.2 s 确定性卷积混响；10 段 EQ=32…16k Hz 十段 peaking（Q=1.41，由「EQ」按钮浮层面板调节）；**不是 AI 音质修复/降噪/修音/去电音**；不能修复劣质录音或模型机械感；IR 固定（仅湿比可调）；未做听感盲测 | UI/README/QUICKSTART/`docs/MIXER_DSP.md` 明示；不夸大；A/B 试听建议；仅客观指标（能量/尾音/干湿比/时长）作自动验证 |
| 混响尾部/时长 | 混响尾音**按总时长截断**，不延长导出（短轨湿声响到总时长，与预览一致）；时长/采样率/声道不变 | 导出与预览一致；`MIXER_DSP.md` 记录；测试验证（1.0s 短轨 wet=1 + 2.0s 长轨 → 2.0s，1–2s 有短轨混响尾） |
| 新控件默认/兼容 | 缺省或 0 时与旧版输出**逐位一致**（含 `eq_bands_db`）；越界 clamp；非法数值中文报错；旧项目/旧工具输出/旧 API 不带新字段行为不变；`de_muffle` 默认 false、未启用不调用处理（不读写转换 WAV；RVC 推理本身非确定性） | 自动化回归（默认逐位一致）；CONTRACT_V2 §8.2/§8.4/§9.3/§9.4 |
| 混音台左列再收窄/波形（v0.2.5） | 左列 `clamp(192px,17%,212px)`（**1280≈192 / 1440≈197**；≤1120 `clamp(184px,22%,204px)`）→ 波形约 **786@1280 / 941@1440**（原 746/895；±4px 实测为准）；4 行/行高 122/Master 同宽同高/按钮 26/`特效↔EQ` gap 7/`重置` 靠右不变；head 名称可省略+title、按钮不重叠、5 轨滚动无横滚 | QA §0.3f；`MIXER_DSP.md`；PRODUCT 4.8/5.3；截图 34/35 | 窄列下极长音色名省略（title 兜底）；波形宽为实测近似（±4px） |
| 音量滑块 ±24 / 0 dB 居中（v0.2.5） | 每轨响度与 Master 主音量 `min=-24/max=24/step=0.5`、默认 0 dB 居中（一半负/一半正）；中点填充（0→thumb 高亮）+ 中心 0 dB 刻度；+24≈15.85×、-24≈0.063×；大幅提升可能削波（后端硬限幅 ±1 + 警告；无自动限幅/归一化）；后端 `GAIN_LIMIT(-80,24)` 接受 +24；默认 0 dB 逐位一致；旧 -60…+6 文案移除（历史注记保留） | QA §0.3f；`MIXER_DSP.md`；PRODUCT 4.8/5.3/5.6；截图 35 | 不自动归一化/限幅；+24 易削波需留余量；-24 近静音；v0.2.5 已发布（2026-12-30） |
| v0.2.5 发布状态/纪律（已发布 2026-12-30） | **v0.2.5 已发布（2026-12-30，Release v0.2.5；tag `v0.2.5`→`709bd58`；CI run 52660737328 全绿（Windows 2m52s / macOS 5m48s / Publish 1m12s）；6 个 CI 附件；Latest；非 draft/pre；publishedAt 2026-12-30T02:18:47Z / 本地 10:18:47 +08:00；issue #1 open / `Refs #1`）**；v0.2.4 本地候选作废/历史；旧 v0.2.5 本地验证包/旧 v0.2.4 本地包作废历史（不作下载）；更新日志=`RELEASE_NOTES_v0.2.5.md` | QA §0.3g；REVIEW 第十一部分；README（145 行/16,773B）/RELEASE_NOTES_v0.2.5 | x64/win 为 CI 构建未实机验证；未签名/公证；真实完整 `run_setup` 未跑；本地包仅历史 |
| 应用内更新 / 强制升级（v0.2.8，已发布；QA §0.3l/§0.3m 通过） | **启动静默检测**（约 1.2s；已最新/失败不打扰）；**设置 → 软件更新** 手动检查（`settings-update`/`settings-check-update`；已最新绿字/toast、失败红字/toast、发现新版→强制弹窗）；**强制升级弹窗**（`update-modal`；无关闭/Esc 无效；仅立即升级/退出；更新日志 Markdown 安全渲染；进度%/已下载/总大小；无资产→打开发布页；失败→重试/重新检查/退出）；**一键升级**：下载平台 zip（macOS arm64 `-arm64.zip`/x64 `-x64.zip`；Windows x64 `-x64-win.zip`；`setup.exe` 不用于自动替换）→ SHA-256（GitHub `digest`；缺失则跳过 `verified=false`）→ 解压 → macOS `Info.plist`+`codesign --verify --deep --strict`（Windows 版本 best-effort）→ helper 等旧 PID 退出后替换并重启；日志 `<userData>/logs/update.log`；**更新自 v0.2.8 起生效** | `electron/updater.js`、`electron/main.js`（`update_check`/`update_download`/`update_install`；API 33=18+15）、`electron/preload.js`、`web/src/lib/updater.ts`/`markdown.ts`、`UpdateModal.vue`、`SettingsPage.vue`、`locales/en/update.ts`；`tests/unit_updater.js`（16 组）、`unit_markdown.test.mjs`、`run_updater_qa.py`（6 组）、`update_mock_server.py`、`electron_updater_*`；`ELECTRON.md` §5.8、`INSTALL.md` §5.5；macOS 自动替换已实机（0.2.7→0.2.8 临时目标）、Windows 仅 CI/静态（未实机）、Linux 不支持 |

| 签名/首次打开（v0.2.7，已发布；QA §0.3j/§0.3k 通过） | **ad-hoc 深度签名**（发布构件 DMG/zip 内 app 运行前 `codesign --verify --deep --strict` 通过；`PYTHONDONTWRITEBYTECODE=1` 防首启 `__pycache__` 破封；`Identifier=com.naiteiy.musiccover`、`Signature=adhoc`、Sealed Resources）修复「已损坏」；首次提示「无法验证开发者/Apple 无法验证」→ **系统设置 → 隐私与安全性 → 仍要打开**；DMG 内 `Open MusicCover Studio.command`（复制/清 quarantine/打开）与 `FIRST LAUNCH.txt`；`xattr` 备选；**未做 Developer ID/公证**（首次需放行一次，非静默安装；未来可接） | `RELEASE_NOTES_v0.2.7.md`、`ELECTRON.md`、`INSTALL.md`、QA §0.3j、REVIEW 第十三部分；v0.2.6 及更早未完整签名（`xattr` 或升级 v0.2.7） |

| 界面语言 i18n（v0.2.6，已发布；QA §0.3h/§0.3i 通过） | 默认简体中文；设置 → 界面语言可选 English；`settings.language`（`zh`/`en`，默认 `zh`；保存前归一化：仅 `en`→`en`，其余/非法→`zh`；其他设置 patch 不清）经 `save_settings` 写 `workspace/settings.json`；`mc.uiLang`（localStorage）仅首屏缓存；`<html lang>` 同步 `zh-CN`/`en`；切换保存并刷新界面、重启保持；全站页面/组件 + 后端可见消息 `tm()`（215 精确键 + 282 规则；未知回退） | `docs/I18N.md` + CONTRACT_V2 §13；QA §0.3h；覆盖/残留/英文布局以 QA §0.3h 为准；保留中文/不译：① raw `job.log`/setup 输出/tail；② 复合错误内层罕见项；③ 极少数低频内部错误；④ 用户数据/品牌·技术名；⑤ macOS 原生应用菜单（本次范围=应用页面；系统对话框/文件选择器按系统语言）；⑥ 英文长文案部分区域增高（EQ 浮层 406 vs 389）；⑦ `≤1120`/`≤900` mock 覆盖、x64/Windows 未实机 |
| 专辑封面（v0.2.4 并入 v0.2.5） | 仅读取歌曲文件内嵌封面（MP3 ID3v2.2 `PIC`/v2.3&2.4 `APIC`、FLAC `PICTURE`、M4A/MP4 `covr`、NCM 解密后；front cover 优先；≤**8 MiB = 8,388,608 字节**；JPEG/PNG/WebP）；不联网抓取/不补图；取不到/损坏/不支持/Ogg/WAV→不显示、不占位、不破图（`source` 不写 `cover` 键）；**项目列表卡片本轮不显示**；旧项目无封面不显示；加载失败隐藏；越界/伪造/扩展名不符→null | 文档/FAQ Q10c；`COVER_IMPL.md`；QA §0.3e；不承诺任意文件都有封面（无内嵌即无） |
| 混音台左列 4 行/行高（v0.2.4 历史；已并入 v0.2.5，左列/波形/滑块由 v0.2.5 更新） | 左列 232–243、波形 746/895（v0.2.5 改为 192/197、786/941）；行高 122；按钮 26/间距 7；Master 同高 + 导出摘要；FX 展开 +106；EQ 浮层 880×389 不改行高；5 轨滚动无横滚 | QA §0.3e（历史）；PRODUCT 4.8/5.3；UI_NOTES；截图 34（v0.2.5 重拍） |
| 项目页按钮（v0.2.4 并入 v0.2.5） | ProjectCard 浮动删除移除→删除仅底部操作行（compact 无）；`pd-actions` gap≥8/分隔/可换行；长名/1280/1440 不重叠；功能/确认弹窗不变 | QA §0.3e；PRODUCT 4.2/4.4；截图 02/33 |
| 安装含模型/下载（v0.2.3 issue #1） | 安装运行环境自动带 `--with-models`/`-WithModels` 下载缺失模型（约 1.5GB；RVC 约 780MB）；模型失败不致命（运行环境成功、`MODELS_STATE` 未全部完成、warning toast）；设置页提示框一键下载；下载重试/续传/镜像回退；**依赖网络/代理/第三方镜像与磁盘，不承诺所有环境一次成功**；Windows 未实机；v0.2.3 本地候选未发布（v0.2.2 用户手动一键下载） | **QA §0.3c 通过（v023c 24/24、test_downloads 14/14+indep 5/5、真实缺 config→UI 恢复）；REVIEW 第七部分通过；残余见 V23c.5/§0.3c.5**；INSTALL/RELEASE_NOTES/FAQ Q10b；失败可重试/续传/手动放文件 |
| 国内镜像/第三方源（v0.2.3） | 使用 hf-mirror、ModelScope、HuggingFace；ModelScope 为第三方社区镜像（contentvec 189MB 输出等价、rmvpe/f0G40k/f0D40k 逐位一致、fcpe 兼容回退、swift optional）；镜像可用性/版本可能变化；hash/输出等价以 ISSUE1_FIX/测试记录为准 | **QA §0.3c + devmgr 独立复核（镜像 7/7、contentvec 输出 bit-identical、fcpe 兼容）**；日志来源标注；失败回退/重试；文档不夸大；不承诺所有网络成功 |
| 10 段图示均衡器 边界（v0.2.3b） | 10 段 peaking（Q=1.41）32…16k Hz，±12 dB 步 0.5；「清晰去闷」是起点（bands `[0, 0, -1, -2, -1.5, -0.5, +1, +3, +2.5, +2]`/透亮 +1.5/干湿 12%），不是“一键去假”；高增益组合可能削波（0 dBFS 硬削波，日志警告）；非零 EQ 日志追加 `EQ 10段 …`（只列非零段）；旧 3 段字段/控件作废；不改变时长/声道 | QA §0.3b/REVIEW 已通过；`MIXER_DSP.md` 明示；默认/全 0 逐位一致；A/B 试听；UI/README/QS/`MIXER_DSP.md` 明示；默认/全 0 逐位一致；A/B 试听 |
| 听感主观 | 提亮/空间感效果因曲风/素材/监听设备而异；100% 湿可能盖过人声细节 | 建议 15–40% 起步、A/B；以主观试听为准；不做「AI 修复」承诺 |
| 导出格式 | WAV 44.1k/16-bit/立体声；MP3 320kbps；不导 FLAC/分轨 | 说明；参数一致 |
| 削波（v0.2.5 更新） | 硬求和后硬限幅/裁剪 [-1,1]；无自动限幅/归一化；滑块 ±24 dB（**+24≈15.85×**；-24≈0.063×） | 小贴士；大幅提升（尤其 +24）易削波，建议留 1–3 dB 余量；UI/导出告警正常；旧 -60…+6 历史 |
| 单声道上混 | converted/speaker/chorus -3 dB（预览与导出同律：mono×0.70710678 上混，居中 −3.01 dB；v0.2.2 修复旧 StereoPanner 立体声中心 −3 dB 差异） | 文档/FAQ；+3 dB 按需；H6/L6 回归 |
| 声像/电平律（v0.2.2 修复 P1） | 前端不再用 StereoPanner；与后端 `_pan_gains` 同律（θ=(pan+1)π/4、gl/gr=min(1,√2cos/sinθ)；mono×0.7071 上混；stereo 居中 0 dB）；后端 pan 律未变、旧输出逐位一致 | devmgr 实测 mono/stereo×pan{0,±0.6,±1} 逐值一致；`MIXER_DSP.md`/CONTRACT_V2 §8.2；回归 H6/L6 |
| 实时 vs 导出 | 预览 mp3 解码；导出原始 wav；细节略差 | 说明；以导出为准 |
| 长音频/多轨 | 内存/卡顿随轨数时长增长 | 建议 3–5 分钟、≤8 轨 |
| 工具混音 | 不自动载入项目音轨；源文件删除后失败 | 说明；重加/重试 |
| 切换页签/窗口 | 播放停止（按实现）；音频资源释放 | 不残留播放/爆音 |

### 8.5 Electron、平台、打包与性能

> **v0.2.8 已发布（2027-01-02；应用内更新 + 2 修复）**：版本 `0.2.8`；dist `index-Wk12qpGC.js`（689,313B/`441100e9…`）/`style-CLF0CzpK.css`（157,957B/`0c886476…`）/`index.html`（927B/`b34e9d0c…`）；新增 `electron/updater.js`（纯 Node：feed/版本/资产/下载进度/SHA-256/解压/校验/helper/日志）、`web/src/lib/updater.ts`、`UpdateModal.vue`、`markdown.ts`、`locales/en/update.ts`；原生 API **33 = 18 后端 + 15 原生**（`update_check`/`update_download`/`update_install`；进度事件 `mc:update-progress`）；`run_updater_qa.py` 6 组 PASS；`unit_updater`（16 组）/`unit_markdown`/`unit_path_guard`/`unit_clipboard` PASS；**发布物=CI 6 附件**（arm64.dmg 131,985,331/`5abd018c…`；arm64.zip 117,957,797/`fe455717…`；x64.dmg 139,319,116/`11bdb949…`；x64.zip 123,883,120/`a87a40a5…`；x64-setup.exe 122,016,998/`2396b29f…`；x64-win.zip 154,103,324/`caa66c8d…`；与 Release digest 一致）；本地候选包仅本地记录/已作废（不进下载表）；`RELEASE_NOTES_v0.2.8.md` 正式更新日志 **13,656B/00:40:51**、`ELECTRON.md` **176,730B/00:39:07**、`INSTALL.md` **142,819B/00:38:59**；QA §0.3l/§0.3m 已落盘；REVIEW 第十四部分随后落盘；**更新自 v0.2.8 起生效**；v0.2.7 已发布记录保留。

> **v0.2.7 已发布（2026-12-30；安装体验修复）**：版本 `0.2.7`；dist `index-ECzM9i-T.js`（671,069B，sha256 `361ac1dc3983bf078ecf3298c231e2eddf59970bc8649993846ea5bc1b497708`）/`style-CDyPcF70.css`（151,419B，`77f12daeb2a16118d744fba60c665c196949e7a17c2a5e32307b0f6817b4ac01`）/`index.html`（927B，`501b98ff47f8fc2eb7066cfc3ea836373f1e5880d5e2d2cbc480686275bf450b`）；**发布物=CI 6 附件**：arm64.dmg **131,963,222B**/`28bfc763…`、arm64.zip **117,936,312B**/`c706c5ec…`、x64.dmg **139,279,094B**/`d1cfc72a…`、x64.zip **123,861,625B**/`2e67c989…`、x64-setup.exe **121,998,608B**/`46f53e72…`、x64-win.zip **154,081,886B**/`a04a68c4…`（与 Release digest 一致）；本地候选包（`ad4562f0…`/`3430d9d2…`/`2b64d315…`/`4d941ec5…`）仅本地记录/已作废（`/tmp/mc-obsolete-release-v027/`；不进下载表）；**ad-hoc 深度签名**（`codesign --verify --deep --strict` 通过；`Identifier=com.naiteiy.musiccover`、`Signature=adhoc`、Sealed Resources）；CI 含「Verify ad-hoc code signing and DMG first-launch helpers (v0.2.7)」；**未公证**（无 Developer ID）；无 UI 变化/41 图（`12-setup-firstrun` 重拍 **214,986B/21:14:29**）；`RELEASE_NOTES_v0.2.7.md` 21,193B/21:37:24、`ELECTRON.md` 170,566B/21:38:00、`INSTALL.md` 140,549B/21:38:04；QA §0.3j 本地候选（361,351B/21:17:14；1433/1433、41 图、quality 37/41）+ **QA §0.3k 发布验收定稿（`QA_REPORT.md` 379,310B/21:41:15（§0.3k L1015–L1063）；`ui_electron_report.json` 1,084,234B/21:41:11、1444/1444、0 failed、0 errors、41 图、shot_quality 37/41、`published_version=v0.2.7`；`qa_timings.json` 147,180B/21:41:03；Release body=更新日志 14,367 字符/92 行（`strip()`==RN 21,193B/21:37:24 版）、Contributors 无区块/0 mention、issue #1 OPEN/comments 2；README 加官网链接后 **165 行/20,177B**（EN 165 行/20,803B；官网链接 L20/L30；QA 验收时点 162 行/19,910B/EN 20,557B，post-freeze 备注）、链接 0、41 图；QA 独立抽样 arm64 DMG 完整下载 sha=digest/挂载/首启/EN 两阶段）**；REVIEW 第十三部分 21:18 本地候选通过 + 发布通过（待签署二）；**v0.2.7 已发布（2026-12-30，Release v0.2.7；tag `v0.2.7`→`1bfbe2f`（annotated tag object `ce0559d2…`；父 `206f99e`）；CI run 52758659433 全绿（Windows 3m56s / macOS 7m08s / Publish 1m24s；含签名/DMG helper 校验步骤）；6 个 CI 附件；Latest；非 draft/pre；publishedAt 2026-12-30T13:30:05Z / 本地 21:30:05 +08:00；issue #1 open / `Refs #1`）**；v0.2.6 历史保留。

> **v0.2.6 已发布（2026-12-30；CONTRACT_V2 §13 + `docs/I18N.md`；QA §0.3h 通过）**：版本 `0.2.6`；dist 冻结 **16:01:35**（`index-DdwVSkUr.js` 671,069B / `style-CUjGkHIW.css` 151,419B / `index.html` 927B）；**发布物=CI 6 个附件**（arm64.dmg 131,939,829/`a915c4fd…`；arm64.zip 117,905,936/`547b9c2f…`；x64.dmg 137,461,360/`12e06dd0…`；x64.zip 122,058,039/`785b2972…`；x64-setup.exe 121,992,471/`6a1a82cb…`；x64-win.zip 154,073,838/`2f7d245e…`）；本地候选包 dmg 131,912,344B/`675a95b4…`、zip 117,897,519B/`8a25f041…` 已移出作废（`/tmp/mc-obsolete-release-v026/`；仅历史，不下载）；**v0.2.6 已发布（2026-12-30，Release v0.2.6；tag `v0.2.6`→`e72fb89`（annotated tag object `6e642d5d…`）；CI run 52712337146 全绿（Windows 2m19s / macOS 5m20s（排队约 5min）/ Publish 51s）；6 个 CI 附件；Latest；非 draft/pre；publishedAt 2026-12-30T08:42:16Z / 本地 16:42:16 +08:00；issue #1 open / `Refs #1`）**；`RELEASE_NOTES_v0.2.6.md` 正式更新日志（Release body）；`ELECTRON.md`/`INSTALL.md` 已发布版；QA §0.3h 本地候选（331,733B/16:23:30；1352/1352、41 图、quality 37/41）；**QA §0.3i 发布验收定稿（`QA_REPORT.md` 344,722B/16:51:54（§0.3i L889–L935）；`ui_electron_report.json` 955,915B/16:51:41、1352/1352、0 failed、0 errors、41 图、shot_quality 37/41、`published_version=v0.2.6`；`qa_timings.json` 55,944B/16:51:41；Release body=更新日志 13,720 字符/89 行（`strip()`==RN 21,548B/16:52:48 版）、Contributors 无区块/0 mention、issue #1 OPEN/comments 2；README 165 行/18,554B、链接 39/缺失 0、41 图；QA 独立抽样 arm64 dmg+zip sha=digest/挂载/`--app-version`=MusicCover Studio 0.2.6）**；REVIEW 第十二部分 2026-12-30 16:26 本地候选通过 + 2026-12-30 16:56 发布通过（签署二）；v0.2.5 历史保留；v0.2.4 本地候选作废/历史；v0.2.3 记录保留。
>
> **v0.2.5 已发布（2026-12-30，Release v0.2.5；tag `v0.2.5`→`709bd58`；CI run 52660737328 全绿（Windows 2m52s / macOS 5m48s / Publish 1m12s）；6 个 CI 附件；Latest；非 draft/pre；publishedAt 2026-12-30T02:18:47Z / 本地 10:18:47 +08:00；issue #1 open / `Refs #1`）**：版本 `0.2.5`（package/web/config/lock；`get_state().version="0.2.5"`）；**Release** <https://github.com/Naiteiy/music-cover/releases/tag/v0.2.5>（标题 `MusicCover Studio v0.2.5`；publishedAt 2026-12-30T02:18:47Z / 本地 10:18:47 +08:00；Latest；非 draft/pre；**6 个 CI 附件**，GitHub 文件名以点代空格：arm64.dmg **131,837,718 B**/`da410071…`、arm64.zip **117,835,576 B**/`95cea69a…`、x64.dmg **137,371,369 B**/`8c3b0416…`、x64.zip **121,987,679 B**/`c38d35d4…`、x64-setup.exe **121,948,626 B**/`fc897893…`、x64-win.zip **154,003,555 B**/`9e117efc…`；完整 bytes/SHA-256 见 [RELEASE_NOTES_v0.2.5.md](RELEASE_NOTES_v0.2.5.md) 与 README）；**更新日志 = `RELEASE_NOTES_v0.2.5.md`**（Release body；含新增/改进/修复/兼容/下载校验/已知限制；无数字 @mention、无 Fixes/Closes #1）；**CI** run 52660737328 全绿；tag `v0.2.5`→`709bd58`（annotated tag object `091d15ea…`）；main `709bd58`；v0.2.4 本地候选作废/历史；旧 v0.2.5 本地验证包（dmg 131,854,069/`080dfe03…`、zip 117,832,576/`eacfbb3f…`）与旧 v0.2.4 本地包仅历史/作废（与 CI 附件 hash 不同，不作下载）；**QA §0.3g / REVIEW 第十一部分**；详见 [RELEASE_NOTES_v0.2.5.md](RELEASE_NOTES_v0.2.5.md) 与 §9.1 M。
>
> **v0.2.4 本地候选（历史；已作废/并入 v0.2.5；未发布）**：版本 bump `0.2.4`（package/web/config/lock）；**仅本地实现/构建/验证**，**不 push/tag/Release/gh**；GitHub 发布物仍 v0.2.3（CI 6 附件不变）；**新 dist** `index-DVOIXPZp.js`（453,021 B，`f40c2864…`）/ `style-_R7jem13.css`（149,524 B，`90ca35e5…`）/ `index.html`（`0a6775ed…`，23:27）（版本/侧栏 0.2.4；旧 `yOEpaKbd`/`BqPuBp_R` 作废）；**新本地包** dmg **131,875,243 B**（sha256 `b7855fb33c441d65abaa98405c167ff4a82afbf14526f6ef5ee594f5cbe2c2e7`）/ zip **117,821,123 B**（sha256 `a0a0c7fdd0f2269c279edb14e1bd8ff89e1d0d96c36a8fe02c5f46ff9025f134`）（构建 23:27–23:28；app 内同 dist；`--app-version`/Info.plist 0.2.4）；**旧 v0.2.3 本地包（dmg 131,848,584/zip 117,801,744）已移出 `release/` 作废**；本机冒烟通过（DMG/zip/无 Python 首启 13/13/7 路由无错误无横滚/`state.version=0.2.4`/`project-cover`/4 行左列探针）；**QA §0.3e 定稿（270,457B/23:42；1123/1123、0 failed、34 图）+ REVIEW 第九部分通过（2026-12-29 23:50 签署）**；`RELEASE_NOTES_v0.2.4.md` 18,058B/23:43:31、`ELECTRON.md` 128,309B、`INSTALL.md` 103,456B；详见 [RELEASE_NOTES_v0.2.4.md](RELEASE_NOTES_v0.2.4.md) 与 §9.1 L。
>
> **v0.2.3 已发布（2026-12-29，Release v0.2.3；= v0.2.3b 10 段 EQ + issue #1 修复）**：版本 label `0.2.3`；tag `v0.2.3`→`34dd1f1`；CI run 52429843988；**6 个 CI 附件（下载/校验见 README/RELEASE_NOTES_v0.2.3）**；v0.2.2 为历史基线；**新 dist（issue #1，09:43 冻结）`index-yOEpaKbd.js`（452,518B，sha256 `55995a244ddd82665f1eb4d7582524064771a8db338bd5c0760ead44caa38dd7`）/`style-BqPuBp_R.css`（148,972B，sha256 `582ede4108e661499e1471cfd285fe7e371e95d7618eab057e7e93ef84bb1438`）/`index.html`（`bff8579072640f3bc0657a2244f39872e54e7fcb3ea6d46b230c5b3f6db92aa3`）；新本地包（09:44 构建）：dmg **131,848,584 B**（sha256 `72a86953ce03ab2de475585516ea7e0ec34bcf7508f90e95a944a7395371a44d`）/ zip **117,801,744 B**（sha256 `3f7ceebd1067b3d4547b0355df5a8adbd98c474838d90603c0e2dcbbca81b426`）；app 内 dist 同 hash；冒烟通过（DMG 只读挂载→拷出 app→`--app-version`=MusicCover Studio 0.2.3；`--print-runtime --no-python`= `python_found:false`/app_dir 在 .app 内；zip 解压 0.2.3；无 Python 首启 13/13；7 路由@1280×800 无 JS 错误/无横向溢出；`state.version=0.2.3`；包内 main.js/scripts/backend 与仓库同 hash；设置页/首页含「自动下载缺失模型/约 1.5 GB」；`setup-manual-command` 含 `--with-models`；`settings-warning-download` 无缺项时不显示）**；**旧 `CwewHTdc`/`CMcwKONn`、dmg 131,831,214B/zip 117,791,146B 为 v0.2.3b 中间版，已作废**；旧 `C9rf-quE`/`BJVYUMVb`/dmg 131,821,533B/zip 117,785,528B 已作废；**v0.2.3 已发布（2026-12-29，Release v0.2.3；CI 6 附件；见 README 下载与校验）**。

- **v0.2.3 发布记录（2026-12-29）**：**Release v0.2.3**（2026-12-29T02:09:51Z / 本地 10:09:51 +08:00；https://github.com/Naiteiy/music-cover/releases/tag/v0.2.3；6 个 CI 附件，非 prerelease）；tag `v0.2.3`→`34dd1f1`；**CI run 52429843988（全绿；macOS + Windows + Publish）**；**CI arm64 dmg 冒烟通过**（CI dmg 下载→SHA-256 `e841ff37…` 与 GitHub digest 一致→只读挂载→拷出 app→`--app-version`=MusicCover Studio 0.2.3；Info.plist 0.2.3；app 内 dist=`index-yOEpaKbd.js`/`style-BqPuBp_R.css`（=仓库）、icon `876f3488…`；包内 main.js/scripts/downloads/rvc 与 repo 同 hash；`--print-runtime --no-python`；无 Python 首启 13/13；7 路由@1280×800 无 JS 错误/无横向溢出；`state.version=0.2.3`；设置页 `setup-manual-command` 含 `--with-models`、设置页/首页 `约 1.5 GB` 文案、`runtime-setup-run` 存在；真实 Python 运行 6s 退出无 rpc 残留）；6 附件：`MusicCover.Studio-0.2.3-arm64.dmg` **131,819,071 B**（`e841ff371474d1008aba2aed08301fa9f9505d6c6021407b16e42c3b39326d1f`）；`MusicCover.Studio-0.2.3-arm64.zip` **117,807,539 B**（`dad76dd705b57c895a5a58b7ac2fad798851b14d48a4d2abda30789251aabc9d`）；`MusicCover.Studio-0.2.3-x64.dmg` **137,322,093 B**（`49901eb66919f1e3eead916225cbe09335ee750326fa765a6c3f068a078210c9`）；`MusicCover.Studio-0.2.3-x64.zip` **121,959,642 B**（`03b2507e3cb0dc45fb2595d32d6031613a473f6139df844babeaf40f561b0039`）；`MusicCover.Studio-0.2.3-x64-setup.exe` **121,928,049 B**（`043bd2f5207c7722d56ed09ac3f55423f22097d6700e79034c70c7cf873bb5e3`）；`MusicCover.Studio-0.2.3-x64-win.zip` **153,975,446 B**（`75ed8ffa8a5fc00f95cc0a3a4b86b7074b18de466a9d760de7d5b174ad1794ff`）；下载/校验见 README 与 [RELEASE_NOTES_v0.2.3.md](RELEASE_NOTES_v0.2.3.md)；**issue #1 修复随 v0.2.3 发布，issue 保持 open 待反馈（Refs #1，不自动关闭）**；旧本地候选/中间包仅历史/作废；v0.2.2 为历史基线；QA 发布记录见 `QA_REPORT.md` §0.3d（10:12，246,965B；issue #1 OPEN/`Refs #1`/未关闭）；**REVIEW 第八部分 · v0.2.3 发布附录（devmgr 2026-12-29 10:17 签署）：发布记录核对通过**。
- **macOS**：Apple Silicon（M1–M4）为验证平台；M4/16G 实测；Intel 未验证。`hiddenInset` 红绿灯；Dock 图标；dmg/zip（arm64；x64 可选，按打包配置）。**v0.2.1 应用名/图标**：`app.setName('MusicCover Studio')` + 自定义应用菜单 + 关于面板；**打包 app** `productName`/Info.plist/Dock/任务栏/进程名/菜单栏顶层=MusicCover Studio（`20-menubar-appname.png`、`lsappinfo`）；dev 源码运行菜单栏顶层/Dock/切换器仍 Electron（`21-menubar-dev-electron.png`，见 ELECTRON §8.1；验收以打包 app 为准）；极简石墨图标（银白 5 栏声波 + 中间 Logic 蓝；无圆环/星弧/投影；`19-new-icon.png`）；`build/icon.*`、`brand-icon.svg`、`favicon.svg` 同 mark（详见 1.3/3.9 与 U10/U11）。
- **Windows 10/11 x64**：Electron 窗口无边框 + 自绘最小化/最大化/关闭；nsis/zip 构建配置与脚本静态审查；**本轮未在 Windows 实机验证**（窗口控制/路径/CUDA/WebView 等风险见 QA/INSTALL 声明）；如有 CUDA 可选（Applio 安装时选择）；无 GPU CPU 可用但慢。
- **Linux**：Electron 源码可运行（`frame:false` + 自绘按钮），无安装包、未验证、不承诺。
- **测试/验收入口（`electron/main.js`）**：`--test-js <file|js>`、`--test-wait <s>`、`--test-timeout <s>`、`--headless`、`--screenshot <dir>`（窗口截图）、`--qa`（启用 `window.__musicCoverQA = {shot(name), resize(w,h), info(), triggerZoom("in"|"out"|"reset")}`）、`--window-size <w>x<h>`、`--data-dir`、`--engines-dir`、`--user-data-dir`、`--python`、`--rpc-script`、`--no-python`（模拟无 Python 首启）、`--allow-multiple-instances`、`--print-runtime`、`--app-version`、`--mc-debug`（`--debug` 由启动器自动映射；Electron 自身拒绝 `--debug`）、`--setup-args`；输出 `TEST_JS_RESULT:`/`TEST_JS_ERROR:`/`TEST_SCREENSHOT:`；**退出码：0 成功/正常退出（第二实例被单实例锁拒绝也退出 0 且无输出）；1 test-js 失败/启动或页面加载失败；2 参数错误（如非法 `--window-size`）或启动脚本找不到 Electron；3 缺 `web/dist/index.html`；4 当前未使用**；可用于独立 workspace 验收与截图（详见 ELECTRON/QA_REPORT）。
- **打包与运行环境**：安装包不包含 Python/引擎/模型（不打包 engines/workspace/models）；首次使用需安装运行环境（`run_setup`/INSTALL，约 10–40 分钟）并下载模型；打包版数据在 `userData/workspace`、引擎在 `userData/engines`、日志在 `userData/logs`；dev 用仓库 `workspace`/`engines`。macOS 实机已产出并验证 `.app`（约 265MB）、zip（约 113MB）、dmg（约 126MB，`scripts/make_dmg.sh`+`hdiutil` 生成并挂载验证；electron-builder 原生 dmg 在受限网络会卡 `dmgbuild`，`dist:mac` 改用 zip+make_dmg.sh，`dist:mac:eb-dmg` 保留可选；CI 同方案；**v0.2.0 基线已按 dist `index-BiTXgRsq.js` 重建**：dmg 132,567,935B（126 MiB，sha256 `0848c0f2…`）、zip 118,524,965B（113 MiB，sha256 `6829f84d…`）、app≈265MB；**v0.2.1 最终 dist `index-C8uay1ls.js` / `style-D20E0S05.css`（22:52，frontend 冻结）；最终产物（`release/` 仅 0.2.1）：dmg 131,730,666B / 126 MiB（sha256 `5a567084…c982`）、zip 117,732,109B / 112 MiB（sha256 `99902847…3d51`）；完整值见 INSTALL §3.1/ELECTRON；实测 DMG 挂载/zip 解压/无 Python 首启 13/13/7 路由/打包 `lsappinfo`=MusicCover Studio**）；Windows 构建配置+CI（nsis/zip），**未实机**；未签名产物首次打开可能被 Gatekeeper 拦截（按 INSTALL/QUICKSTART 指引右键打开）。
- **开发/启动**（`package.json`，Node ≥ 22.12 + bun 1.4.2）：`npm install` → `npm run install:web`（`cd web && bun install --frozen-lockfile`）→ `npm run build:web`（`cd web && bun run build`）→ `npm run electron:dev`；`scripts/start_macos.command` 会检查 Electron 与 `web/dist` 并启动（缺依赖给指引）；打包（输出 `release/`，`build/icon.*` 为图标资源）：`npm run dist:mac` → `release/MusicCover Studio-0.2.0-arm64.dmg` + `MusicCover Studio-0.2.0-arm64.zip`（另有 `dist:mac:x64`/`dist:mac:all`）；`npm run dist:win` → `release/MusicCover Studio-0.2.0-x64-setup.exe` + `MusicCover Studio-0.2.0-x64-win.zip`（在 Windows/CI 构建，本机 mac 不产）；`npm run dist:mac:dir`/`dist:win:dir` 可出未打包目录；GitHub Actions 可构建；打包版未签名（`identity:null`）、macOS 最低 12.0。详见 INSTALL/ELECTRON。
- **单实例**：同 workspace 仅一个实例；重复启动聚焦已有窗口；不同 workspace 并存不推荐（MPS 并发）。
- **MPS 并发**：两个独立进程同时训练/推理会挂死/极慢（实测两次）；应用内 HEAVY 串行 + 单实例；跨实例/多进程请勿并行 RVC；训练时不同时分离/转换。
- **性能参考（M4/16G，v0.1 实测沿用；v0.2 以 QA_REPORT 为准）**：4′40″ 全曲默认分离 170.6s；4′40″ 转换 96s（test01）；90s 转换 17.5s（自训练）；训练 90s/10 轮≈3′25″（每轮≈16s）；12s 试听首次约 24.5s/点、缓存后 0.3s；导出 0.1–0.5s；工具 convert/export 以 QA v0.2 为准。
- **磁盘**：建议 ≥10GB；模型约 1.5GB；每首歌 stems/导出数百 MB；模型目录约 121MB（10 轮/2 保存点）至 350MB+（60 轮/6 保存点）；训练集按素材；训练临时 D/G 可达 1.3GB（结束清理）；临时工具结果/转换输出/导出会累积，建议定期清理。
- **内存**：16G 建议；一次一个重任务；Electron 自身内存 + 后端子进程；并发重任务可能 OOM。
- **性能/体验**：首屏状态探测受机器负载影响（几秒）；引擎探测/运行环境安装耗时；训练/转换时勿关闭应用。
- **网络**：首次安装运行环境 + 下载模型需联网；之后可离线；国内镜像/代理见 INSTALL。
- **隐私**：本地处理；无遥测；仅安装/下载/外链联网；日志可能含本地路径；分享前自查。
- **v0.2.2 最终构建（第 4 轮：68px 单行底栏 + 横向轨道行 + 紧凑左列/长波形）**：**最终冻结 dist `index-Bx6pT2zf.js`（439,495B，sha256 `83508af5…`）/`style-Csk8zdlT.css`（144,742B，sha256 `0d0547cc…`）/`index.html`（`37e30979…`）；main `dbc3c0d`（docs；tag `v0.2.2`→`be582dd`）；tag CI run 52319847533 全绿；Release v0.2.2 已发布（2026-12-28T15:13:57Z，6 附件；CI arm64 dmg 冒烟通过）**；**本地验证包（22:52）**：dmg **131,773,121 B / 126 MiB**（sha256 `fc1dcea2d874d3be991bdddfebc08a1499661582f16f024f8ba9c276fec0a445`）、zip **117,764,697 B / 112 MiB**（sha256 `6909d83e76ec06a05a0b5ef7663e21fa67f62293c0076c1d71b658128a266382`）；CI arm64 dmg 冒烟通过（SHA 与 Release digest 一致；挂载/拷出/`--app-version`=MusicCover Studio 0.2.2/内 dist `Bx6pT2zf`+`Csk8zdlT`/icon=`876f3488…`/无 Python 首启 13/13/桥接 7 路由/退出无残留）；**6 附件大小/SHA-256 见 `docs/RELEASE_NOTES_v0.2.2.md`**（旧 60px/84px/第三轮 `0ukKQ5gD` 中间构建与旧 tag CI 均作废）；Windows/Intel 未实机、未签名/未公证。

### 8.6 数据/清理

- 项目/模型/训练集/工具输出/临时项目/缓存/日志位置见 3.7；删除规则见 6.4；清理工具见 4.9/3.4。
- 卸载：删除应用 + `<userData>`（mac `~/Library/Application Support/MusicCover Studio/`；win `%APPDATA%\MusicCover Studio\`；或 dev workspace/engines）；保留模型可备份 `workspace/models/rvc`；训练集/工具输出在 workspace 内需自行清理；Windows 安装器默认 `deleteAppDataOnUninstall=false`（卸载不删 userData，需手动清理）。
- 数据迁移/备份：备份 workspace（项目/模型/数据集/settings）即可；不同机器路径不同需改设置（高级）或重探测。

---

## 9. 实测记录与问题建议

> 说明：v0.1 的完整实测与问题清单保留在本节 9.2（精简）；v0.2 的实测（Electron 新建项目→项目详情三阶段→4 工具页→设置、截图、问题）见 9.1（**v0.2.0 基线**）。**v0.2.1 增量**（音色命名/去电音/应用名/极简图标）已由 QA 在最终 dist `index-C8uay1ls.js` / `style-D20E0S05.css`（22:52，frontend 冻结）上验收完成：`docs/QA_REPORT.md`（127,148B/22:57:54/0 占位）§0.1 结论 **PASS**、§0.1.6 最终截图清单（01–21）、合并 UI 报告 **517/517**；v0.2 长回归链沿用基线、rvc full selftest 由 rvc 另报、去电音未做听感盲测、About 面板未截图（§0.1.7）；`docs/REVIEW.md` v0.2.1 与 `docs/UI_NOTES.md` v0.2.1 为配套依据。
> 证据位置：v0.1 `/tmp/pm-evidence/`；v0.2 `/tmp/pm-v02-evidence/`；QA 截图 `docs/screenshots/`；QA 报告 `docs/QA_REPORT.md`；开发经理评审 `docs/REVIEW.md`。

### 9.1 v0.2 实测（PM 独立走查，2026-12-27）

**环境**：macOS arm64；Electron 45.8.2 / Chrome 156 / Node 24.24（内置）/ app 0.2.0；PM 独立数据 `--data-dir /tmp/music-cover-pm-v02/workspace`、`--user-data-dir /tmp/music-cover-pm-v02/ud`、`--engines-dir <repo>/engines`、`--python /Users/music/tool/envs/uvr/bin/python`；`--headless --qa --screenshot /tmp/pm-v02-evidence/shots --test-js ...`；复用本机引擎（UVR/RVC/多人声 ok、deps=0）；模型 `test01`（2 保存点）；`web/dist` 21:06 构建（Logic 皮肤）；证据 `/tmp/pm-v02-evidence/`（`tour2.log`、`probe1280.log`、`fontaudit.log`、`shots/pm-*.png`）。QA 独立验证见 `docs/QA_REPORT.md`（v0.2 主体）。

**A. 只读页面走查（21:05–21:07，12 张 Electron 窗口截图）**

| 页面 | 实测结果 |
|---|---|
| 启动/桥接 | `window.musicCover` = {isElectron, platform, versions, api}；api 29 键（后端 + 原生 + pick_files/pick_folder 等）；`get_state` version=0.2.0、workspace 正确、models=[test01(2 保存点)]、deps=0、engines uvr/rvc/diarization 均 ok；`runtime_info` python_found=true；`__musicCoverQA={shot,resize,info,triggerZoom}` 可用；**无 JS/控制台 error** |
| 首页 `#/` | 面包屑 `工作区 / 首页`；欢迎标题「晚上好，开始你的下一首翻唱」；统计 0 项目 / 1 RVC 音色模型 / 3/3 引擎就绪 / 0 最近任务；主按钮 新建项目/快速分离；最近项目空态（「还没有项目」+ 新建项目/快速分离）；独立工具 4 卡片；最近任务空态（暂无任务记录）；顶栏「新建项目/任务/引擎就绪」；侧边栏 工作区（首页/项目）+ 工具（4）+ 设置 + 引擎就绪（UVR·RVC·多人声） |
| 项目列表 `#/projects` | 面包屑 `工作区 / 项目`；空态「还没有项目，从第一首歌开始吧」+ 新建项目/先试试独立分离台/检查运行环境；顶部「清理临时项目」「新建项目」；合规提示 |
| 新建项目 `#/projects/new` | 面包屑 `项目 / 新建项目`；「上传原唱（必填）」区（支持 `.ncm`/mp3/wav/flac/m4a/aac/ogg + mp4/mkv 视频提取音轨；拖拽与选择文件；合规提示）；未选原唱时主按钮禁用并提示「请先上传或选择原唱文件」；主按钮文案 **「创建项目并开始分离」**（勾选自动分离时）；自动分离默认勾选；名称可选（占位「默认使用原唱文件名」，提示最多 60 字、NCM 自动回填歌名/歌手）；默认分离选项折叠（HQ3·去混响·降噪·单人声）+ 可展开；右侧「创建后会发生什么」步骤 |
| 项目不存在 `#/projects/p_not_exist` | 头部「项目不存在或已被删除 / 找不到项目「p_not_exist」。它可能已被删除，或当前工作区不是创建它时的工作区。」+ 返回项目列表/新建项目；不白屏（面包屑显示 `项目 / 项目详情 / 分离`，见 PM-V2-01） |
| 工具·分离台 | 面包屑 `工具 / 分离台`；说明「结果保存在临时项目，不会进入项目列表」；上传区（选择原曲文件/拖拽）；「展开修改」选项；未上传时「开始分离」禁用；「新建正式项目」入口 |
| 工具·音色转换 | 面包屑 `工具 / 音色转换`；STEP 1 人声文件 / STEP 2 音色与保存点 / STEP 3 参数与转换；未上传时「转换为新文件」禁用；模型库显示 test01「1 个可用模型 2 个保存点」、保存点「第 1 轮 · step 6」「第 2 轮 · step 12（当前）」+ 试听 / 设为当前 / 已设为当前；**「导入模型」**按钮；变调/索引相似度/清辅音保护/F0（rmvpe/fcpe）；**保存点试听在工具页可用（v0.1 PM-04 已解决）** |
| 导入模型弹窗 | 标题「导入 RVC 模型」；字段：模型名称（可选，默认取首个 `.pth`、去 `_e_...s` 后缀；同名不覆盖）、模型权重（必选 `.pth` 可多选；普通推理权重或 `*_e_*s.pth`，`G_`/`D_` 断点忽略）、索引文件（可选，`.index`）、参考音频（可选，用于生成保存点试听）；提示「仅导入你拥有合法授权的 RVC 模型；模型仅保存在本机工作区」；未选 pth 时提交禁用；取消/关闭正常 |
| 工具·人声训练 | 面包屑 `工具 / 人声训练`；多文件上传 + 「从项目添加人声」；模型名称默认「我的音色 2026-12-27」；训练轮数 60（快捷 20/60/100/200）、保存间隔 10（预计 6 个保存点）、批大小 4·默认、采样率 40000 Hz·40k（固定）、F0 rmvpe/fcpe、试听参考音频（可选·仅项目人声）；未选素材时「一键训练 · 60 轮」禁用；模型库（导入模型/试听/设为当前/去转换音色/删除） |
| 工具·混音台 | 面包屑 `工具 / 混音台`；「添加音频文件」/拖拽（可多选、最多 16 轨）；说明「不需要先建项目」「导出到工作区 exports」「文件复制到 uploads」；空态引导 |
| 设置 | 面包屑 `工作区 / 设置`；本地运行环境已就绪（Python/应用/数据/引擎/安装脚本路径 + 复制）；「安装/修复运行环境」「重新检测」「重试连接后端」「手动安装命令/复制命令」；本地引擎 UVR/RVC/多人声 就绪 + FFmpeg「未就绪（可选）」；缺失依赖「全部就绪」；工作区与清理（清理/清理缓存/打开）；关于与合规；高级路径设置 |
| 任务中心浮层 | 点击顶栏任务按钮 → 浮层「任务中心 空闲 / 暂无任务记录 / 离开页面后任务仍在后台运行…」；可刷新/关闭；不遮挡关键操作（浮层位于右上） |

**B. 字体/清晰度与缩放审计（用户反馈重点，1280×800，9 个页面）**

- 字体：9 页面计算字号 **最小 11px**、**无 <11px**（分布 11/11.5/12/12.5/13/13.5/14/20/24/25）；系统字体栈（`-apple-system, "SF Pro Text", "PingFang SC", "Segoe UI", "Microsoft YaHei"…`）；`webkitFontSmoothing=auto`、`textRendering=auto`（已移除 antialiased/optimizeLegibility）；可见文本元素无 `transform/filter/backdrop-filter/zoom`；CSS 无 `backdrop-filter`、无 `font-smoothing`、无 `text-rendering`、无 10/10.5px 字号；仅滑块填充用 `linear-gradient`、等式动画 `scaleY(.45)`（功能性，非主背景/文字/装饰）。
- 1280×800：`--window-size 1280x800` 下 9 页面 `overflowX=false`、越界元素=0、无文字/按钮裁切；首页内容完整（**QA 最终入库图 `14-1280x800.png`**；PM 过程图在 `/tmp/pm-v02-evidence/shots/`，不入库）。
- 缩放锁定（V2-24）：`__musicCoverQA.info()` → `zoomFactor=1, visualScale=1, dpr=1`；`triggerZoom("in"/"out"/"reset")` 后 `zoomFactor` 恒 1、`zoomBlockedCount` 0→1→2→3、`lastZoomInput` 依次 `=/Equal`、`-/Minus`、`0/Digit0`；窗口尺寸不变。
- **QA 另发现**：真实项目详情页封面 MP3 徽标 `.pd-cover-fmt` 计算字号 8.5px（<11px）→ 已报 frontend 修复，修后重建 dist 并重拍全部截图复核（记 QA-V2-01）。

**C. 观察到的小问题（记录，不阻塞主流程）**

| 编号 | 级别 | 问题 | 状态/建议 |
|---|---|---|---|
| PM-V2-01 | P2 | 不存在的项目：头部「项目不存在或已被删除」，但面包屑显示 `项目 / 项目详情 / 分离`（应更贴近实际状态） | 建议 `项目 / 项目不存在` 或仅 `项目`；不影响功能；后续可评估 |
| PM-V2-02 | P2 | 顶栏胶囊「引擎就绪」的 title 写「UVR / RVC / 多人声 / FFmpeg 均已就绪」，而 FFmpeg 可显示「未就绪（可选）」 | 建议 title 说明 FFmpeg 可选；不影响功能 |
| PM-V2-03 | P2/测试注意 | 无头窗口 `resize(1280,800)` 后立即 `shot()` 偶发内容区空白帧（DOM/延迟后/直接 `--window-size 1280x800` 正常；PM 过程图在 /tmp/pm-v02-evidence/shots，不入库） | 非用户可见缺陷；QA 截图建议直接 `--window-size 1280x800` 或 resize 后等 ≥1s；`14-1280x800.png` 已由 QA 以 1280×800 实拍 |
| PM-V2-04（devmgr V2-28） | P2（文档） | README/QUICKSTART 曾写「请等任务完成再关闭（或留意确认提示）」，但当前**无关闭确认弹窗**：红绿灯/Cmd+Q/`window_close` 直接退出并清理子进程 | **已改文档**：改为「直接退出并终止子进程；当前无关闭确认弹窗；请等任务完成再关闭」；PRODUCT 3.2 同步；不建议为文档改实现（由 lead 定） |
| QA-V2-01 | P1（字体规范） | 项目详情封面 MP3 徽标 `.pd-cover-fmt` 8.5px（<11px）；QA 发现并报 frontend | **已修复并复核**：PM 轻量流程实测真实项目详情 `.pd-cover-fmt` = 11px（21:10）；QA 在最终 dist 重拍的截图已含项目详情页（05/06 等）→ 已确认（N17/R9） |

**D. 轻量真实流程（不占 MPS/UVR，21:10–21:13）**

| 流程 | 实测结果 |
|---|---|
| 新建项目（拖拽 MP3，取消自动分离） | 拖入 `drop_test_10s.mp3` → 已选文件/禁用解除；取消自动分离后主按钮变 **「创建项目」**；命名「PM-v02-轻量测试」→ 创建成功（`p_2072fbd3`，state=imported）；项目详情：面包屑 `项目 / PM-v02-轻量测试 / 分离`；头部「MP3 / 名称 / 待分离 / 原文件 / 0:10 / 44.1 kHz·立体声 / 0 条音轨」+ 在文件夹中显示/去混音台/导出/导入(禁用)/删除项目；阶段条 导入→分离→音色可选→混音；三 tab 分离（待分离）/音色（需先分离）/混音（需先分离）；分离选项可见；「开始分离」可用；音色空态「先把这首歌分离成人声和伴奏…去分离阶段」；混音空态「还没有可混合的音轨…去分离阶段/去音色阶段」；**`.pd-cover-fmt` 计算字号 11px（QA-V2-01 已修并复核）**；删除弹窗「删除项目《PM-v02-轻量测试》？/ 将同时删除原曲、分离结果、转换结果和项目内导出文件，且无法恢复…/ 取消 / 删除项目」→ 确认后回 `#/projects`、空态、`get_state` 无项目；无 JS 错误 |
| 新建项目（拖拽真实 `.ncm`，取消自动分离） | 7.0MB `洛天依Official,ilem - 勾指起誓 (Vocaloid版伴奏).ncm` → 拖入/识别 → 创建 → 项目名**自动取 NCM 元数据歌名「勾指起誓 (Vocaloid版伴奏)」**；原文件保留 `.ncm`、解密为 mp3、时长 **3:04（183.5s）**、48.0 kHz 立体声；封面徽标 MP3（11px）；删除正常；无 JS 错误 |
| 导入模型后端（`submit('import_model')` + 轮询 job；API 级） | 坏 pth →「不是有效的 RVC 模型文件（.pth）：bad_model.pth（文件过小、已损坏或不是 RVC 推理模型）」；`G_*` →「G_2333333.pth 是训练断点文件（G_/D_），不是推理模型，请选择推理保存点导入」；`D_*` 同；非 pth →「模型文件必须是 .pth 格式：notes.txt（第 1 个文件）」；越界 `/etc/hosts` →「路径无效：模型文件必须位于工作区内」；**多 pth + index 成功**：model_id=`PM导入测试`、source=`imported`、2 保存点「第 5 轮 · step 30」「第 10 轮 · step 60」（文件名保留）；模型目录含 2 pth + `PM导入测试.index`；`rvc_state` 含 `index_rel`/`imported_from`/`incomplete=false`；**同名** →「模型已存在：PM导入测试，请先删除旧模型或更换名称」且旧模型完好（仍 2 保存点）；**默认命名**：`PMDefault_2e_20s.pth` → `PMDefault`（自动去 `_2e_20s`）；删除该默认模型成功；对导入模型「设为当前」成功并持久化；无 JS 错误 |
| 导入模型接口口径 | `import_model` 是 **`submit` 任务**（`submit('import_model', {paths, index_path, name, reference_path})`；preload/RPC 白名单 17 方法不含它；已纳入 `HEAVY_TASKS` 串行）；前端 `ImportModelModal` 走同一任务；QA 已覆盖「导入后 UI 刷新/保存点试听」；原生文件选择器无法自动点选（弹窗字段/禁用态 + 任务/暂存路径 + 导入后刷新组合验证） |
| 数据/清理核对（轻量） | 创建/删除项目后 `get_state` 一致、无孤儿；`rvc_state`/模型目录与 UI 一致；NCM 解密后原文件与项目文件分离（original 保留 `.ncm`、解密 mp3 为可播放源）；无残留临时文件 |

**D2. 项目全流程前两段（真实 UI + 自动分离 + RVC 转换；21:22–21:23，因与 QA 最终 flow 串行协调中止于混音前）**

- 步骤：新建项目（拖拽 10s `pm_full_10s.mp3`，保持自动分离，命名「PM-v02全流程」）→ 自动跳项目详情 → 等待分离（UVR + 去混响 + 降噪）→ 切「音色」→ 全选源人声、选 `test01` 第 2 轮（step 12）→ 点「转换为所选音色（1 条）」→ 转换完成后（我按 QA 协调在进入混音前中止进程，未做导出；H2/H3 亦未跑）。
- 实测数据：项目 `p_7b9d2ab8`（state=separated，options: hq3+dereverb+denoise+multi=false）；原曲写入 21:22:29 → instrumental 21:22:39 → vocals 21:22:49（**分离任务 UI 显示「已完成 100% · 用时 20 秒」「整理输出·完成，共 2 个 stem（20.2s）」**、日志 44 行、toast「分离完成，已生成 2 个音频片段 · 中间文件已自动清理」）；`stems/` 仅 3 个最终文件（伴奏 10.0s/2ch、人声（已去混响/降噪）9.99s/2ch、转换轨 `converted_s_8d10e9e0_test01_c2fb26a8.wav` 9.98s/44.1k/**单声道**/RMS 0.0878 非静音）；转换轨 21:23:10 写入（约 21s，含模型加载；同时 QA flow 起跑有轻度竞争）；无 `.tmp_sep`/中间文件残留；无 JS 错误。
- 截图：**入库最终图** `04-project-separate.png`（项目详情·已分离）与 `05-project-voice.png`（音色阶段：源人声/模型库/保存点试听/设为当前/转换）——QA 在最终 dist 上重拍；**PM 过程图** `pm-50-project-separated.png`、`pm-51-voice-ready.png` 在 `/tmp/pm-v02-evidence/shots/`（不入库），仅作过程佐证（PM 已分离 10s 项目显示分离任务 100%·用时 20 秒、中间文件已清理、模型库含 `PM导入测试` 与 `test01`、底部「本次使用 test01 第 2 轮 · step 12 当前保存点」）。
- 说明：完整项目流程（含混音通道条与导出）与 4 工具/import_model UI/清理/退出由 **QA 最终 `--mode flow`** 与 **devmgr 独立真实 UI 全链路**（`/tmp/mc-devmgr-flow/shots/`，新项目→自动分离→音色试听/设当前/转换→混音导出→工具 convert_file，0 JS error）覆盖；PM H1 作为独立交叉证据（前两段真实 UI + 文件/时序核对），不把未完成的混音/导出计为 PM 实测。QA 最终 flow 截图见 `docs/screenshots/06/15/16/18` 与 `ui_electron_report.json`。

**D3. QA 最终 `--mode flow`（21:26:42 报告；最终 dist `index-BiTXgRsq.js` / `style-Bw2FAmVa.css`，21:22）**

- `docs/screenshots/ui_electron_report.json`（最终合并报告，最终 dist `BiTXgRsq`）：**434/434 checks PASS、0 error、18 张最终截图**（其中 flow `rc=0`、**170.92s**：4 工具 + 项目全流程 + 导入模型自动试听/UI + 清理 + 退出无残留；另有 probe/display/firstrun/lock/desktop/packaged 与 `test_packaging` 13/13、`v02_visual` 7/7）；`docs/QA_REPORT.md`（v0.2，110,593B，0 占位符）§0 结论 **PASS**、§2 结果总览、§11.1 最终截图索引；**v0.1 回归模块全部复跑 PASS**：`v02_backend 7/7`（164.9s）、`v02_import_model 4/4`（49.0s）、`convert 6/6`（31.7s）、`training 4/4`（334.8s）、`mixer 6/6`（19.7s）、`robustness 12/12`（70.9s）、`separate 5/5`（207.6s，首轮 3 FAIL 为旧测试断言 `allowed_top` 未含 `workspace/tools`，修正后通过，非产品回归）；回归链 745.8s；v0.2 未重跑的长场景（全曲 279.6s 分离、真实对唱 100s、10–30 分钟训练、rvc 独立 selftest）沿用 v0.1/上游证据（QA 报告 §7/§10）；覆盖：4 工具真实流程（分离台 ephemeral / 音色转换 convert_file / 训练 files 1 epoch+预览 / 混音 files 导出）+ 项目全流程（自动分离→试听/设当前/转换→混音导出）+ 三轮「导入模型」弹窗 + `submit("import_model")` 自动试听/UI 刷新/试听 + 设置清理临时项目 + 任务中心 + 退出无残留；artifact 校验（project mix WAV 44.1k/2ch、converted WAV 44.1k、tool mix WAV）通过；无 JS error。
- 截图证据：`01-home`、`02-projects`、`03-new-project`、`04-project-separate`、`05-project-voice`、`06-project-mixer`（Logic 通道条：伴奏/人声/转换轨/Master + M/S/Pan/竖直推子/电平条 + transport + 导出区，默认互斥 2/3 发声）、`07-tool-separate`、`08-tool-voice`、`09-tool-train`、`10-tool-mixer`、`11-settings`、`12-setup-firstrun`（打包版无 Python）、`13-window-desktop`、`14-1280x800`、`15-task-center`、`16-tool-voice-result`（新文件/路径/在 Finder 显示/再转换一份）、`17-import-model-dialog`、`18-import-model-result`（模型库出现 qa_ui_imported「导入模型」、自动试听 12s、已设为当前、import_model 完成 toast）。
- QA 全量回归**全部 PASS**：`v02_backend 7/7`（164.9s）、`v02_import_model 4/4`（49.0s）、`convert 6/6`（31.7s）、`training 4/4`（334.8s）、`mixer 6/6`（19.7s）、`robustness 12/12`（70.9s）、`separate 5/5`（207.6s；首轮 3 FAIL 为旧测试断言 `allowed_top` 未含 `workspace/tools`，修正后通过，非产品回归）；回归链 745.8s；`docs/QA_REPORT.md` v0.2（**110,593B，21:39:35，0 占位符**）已定稿；v0.2 未重跑长场景（全曲 279.6s 分离/真实对唱 100s/10–30 分钟训练/rvc 独立 selftest）沿用 v0.1/上游证据（QA 报告 §7/§10）；devmgr 独立真实 UI 全链路（`/tmp/mc-devmgr-flow/shots/`）与 infra 打包实测（DMG 挂载/zip 解压/无 Python 首启 13/13/真实 UI 7 路由/run_setup/退出无残留/静态 `test_packaging` 7/7）交叉印证。

**E. 首启引导（`--no-python` + 空 data/engines，21:14 轻量验证；不占 MPS）**

- `runtime_info()`：`python_found=false`、python 空、data/engines 为隔离目录、`setup_script=<app>/scripts/setup_macos.sh`；bridge 正常、app 0.2.0；**应用正常开窗，无崩溃/白屏、无 JS 错误**。
- 首页：顶栏胶囊 **「环境未就绪」**；顶部横幅「运行环境尚未就绪 / 未检测到本地 Python 运行环境；分离、音色转换、训练与导出暂不可用。可在设置页一键安装/修复，或按安装命令手动执行。/ 前往设置安装」；空项目欢迎态 + **FIRST RUN 首次启动**卡：`安装 / 修复本地运行环境`（说明调用安装脚本需网络、完成后自动重新检测）、Python 解释器「未检测到可用的 Python 环境」、应用/数据/引擎/安装脚本路径、「安装 / 修复运行环境」「重新检测」「重试连接后端（禁用）」「复制命令」、手动命令 `bash ".../setup_macos.sh" --engines-dir ".../engines"`、三步指引（安装运行环境 → 下载模型资源 → 开始制作）；工具入口仍可点。
- 设置：同一 RUNTIME 引导 + 手动命令 + 「检测到 3 项需要处理 · UVR/RVC/多人声：运行环境未就绪」；按钮「刷新检测/安装·修复运行环境/重新检测/重试连接后端(禁用)/复制命令」；无缺失依赖假数据。
- 新建项目：内联 callout「运行环境尚未就绪，暂时无法创建项目…」+「前往设置安装」；「选择原唱文件」「创建项目」禁用；另有「当前缺少分离所需资源，将只导入不自动分离 · UVR 引擎未就绪…」提示。
- 工具·音色转换：顶部横幅同上，页面可浏览；无 JS 错误。**QA 最终入库图 `12-setup-firstrun.png`**（最终打包 app 重拍）；PM 过程图 `pm-40..43-firstrun-*.png` 在 `/tmp/pm-v02-evidence/shots/`（不入库）。
- 结论：B1/B2/B8/B12（引导）/C7/E11 的「无 Python 首启引导」路径实测通过；`run_setup` 真正执行安装未在 PM 侧跑（耗时/网络；由 infra/QA/INSTALL 覆盖，PM 仅验证引导与按钮/禁用态）。

**F. 未由 PM 独立复核（由 QA / devmgr / infra 覆盖）**

- ~~新建项目→自动分离→三阶段完整流程 / 4 工具 / 训练 H3 / import_model UI / 清理 / 退出~~：因 QA 最终 flow 与全量回归（**已全部 PASS**）需独占 MPS/UVR，PM 按协调**不再并行重任务**；上述由 **QA 最终 flow（4 工具真实流程 + 项目全流程 + import_model 自动试听/UI 刷新/试听 + 清理 + 任务中心 + 退出无残留）与全量回归（v02_backend/import_model/separate/convert/training/mixer/robustness）** 及 **devmgr 独立真实 UI 全链路** 覆盖；PM 保留：轻量流程（MP3/NCM 建项目→项目详情→删除）、首启 `--no-python`、import_model API 9 项、H1 前两段（自动分离+转换）、字体/缩放/1280×800 审计；最终结果以 `docs/QA_REPORT.md` 与 `docs/REVIEW.md` 为准。
- 未由 PM 独立复核：H2（工具·分离台/音色转换/混音台 files/设置清理 UI，QA flow 覆盖）、H3（90s/10 轮训练 UI，QA flow 训练 1 epoch + 回归 training；PM 的 v0.1 训练 UI 证据见 §9.2）、单实例/退出清理/打包产物（QA/devmgr/infra 覆盖）。
- 说明：原生文件选择对话框无法自动点选（QA/PM 以弹窗字段 + `import_model`/暂存路径 + 导入后 UI 刷新验证；真实点击由人工/桌面截图覆盖）。

**G. v0.2.1 增量验收（QA_REPORT §0.1，22:42–23:00；最终 dist `index-C8uay1ls.js` / `style-D20E0S05.css`，22:52）**

- **结论**：`docs/QA_REPORT.md`（127,148B/22:57:54/0 占位）§0.1 **PASS**；合并 UI 报告 **517/517**（0 failed/0 JS error、21 图：v0.2 基线 434 + v0.2.1 增量 83）。
- **命名**：后端 `convert`/`convert_file` label=音色名（`test01`；`test_v021` 5/5）；UI 项目音色结果/混音通道条/工具结果标题=`test01`（`v021_flow` 60/60/74.06s）；旧数据（含 `→`）回退=`test01`（`final_shots` 124/124；`14-1280x800` 通道条/Master 完整、无 `→`）。
- **去电音**：默认 false 与旧输出一致；true 时 44.1k/时长 14.98→14.98s/样本一致、`diff_rms=0.05366`、`de_electric_segments=1`；**segments=0 合法**（12s 片段无长 S/SH，UI 显示「未检测到长 S/SH 片段（模型与素材质量仍是第一因素）」，非失败）；失败注入→输出保留、`de_electric=false`、`de_electric_error`、日志 warning、不阻断；UI 复选框默认勾选/可关 A/B；自然预设 `protect 0.5/index_rate 0.5/rmvpe/pitch 0`（v0.2.1 历史记录；**v0.2.3 起自然预设 protect=0.33**，0.5=关闭保护）（PASS）；`backend/de_electric.py` 适配 `third_party/RVC_natural-sibilant_transplant.py`（MIT，LICENSE 保留）。
- **应用名**：打包 app 菜单栏=`MusicCover Studio 编辑 窗口 帮助`（`20-menubar-appname.png`，打包实测）、`lsappinfo`=MusicCover Studio、Info.plist 0.2.1；dev 源码运行=Electron（`21-menubar-dev-electron.png`，bundle 名限制；自定义菜单子项/About/`info().appName`=MusicCover Studio）——验收以打包 app 为准。
- **图标**：`test_v021_assets` 5/5（5 根等宽圆角竖条、中心最高/对称、仅中心 `#4DA3FF`、深石墨极轻纵向明暗；`brand-icon`/`favicon` 同 mark；`19-new-icon.png` 目视 32/64 清晰）。
- **回归/打包**：`test_packaging` 13/13、`v02_import_model` 4/4、`v02_visual` 7/7、rvc 定向 test_12（54.2s）/test_03+09（73.8s）PASS；打包（最终 0.2.1 app/DMG/缺 Python 首启 13/13/真实桥接）250/250、`static` 261/261、`desktop` 131/131、`mixer_shot` 265/265。
- **残留/未覆盖**（QA §0.1.7）：v0.2 长回归链未在 v0.2.1 窗口重跑（后端未改路径，沿用基线）；rvc full selftest 报告定稿时运行中（rvc 另报）；去电音效果主观/素材相关、未做听感盲测；About 面板未截图（字段/配置已核验）；`03/04/07/09/10/15/18` 沿用 v0.2.0 图（页脚 v0.2.0）。
- **证据**：`docs/QA_REPORT.md` §0.1、`docs/screenshots/ui_electron_report.json`（517/517、21 图）、`/tmp/music-cover-qa/logs/v021.log`、`/tmp/rvc_v021_t12b.log` 等；`docs/UI_NOTES.md` v0.2.1 增量章节（选择器/文案/mock hooks）。
- **v0.2.8 已发布截图（已发布 2027-01-02；总 43 张）**：新增 `42-update-modal.png`（**221,203B/00:40:08**；sha `9c6945fd…`）与 `43-settings-update.png`（**173,139B/00:40:08**；`25a0e735…`）；重拍 `11-settings`（**391,149B/00:33:03**；`9809c223…`）、`37-settings-en`（**363,713B/00:29:01**；`573b275e…`）、`12-setup-firstrun`（**216,957B/00:37:42**；`d02a397a…`；0.2.8 包首启）；其余沿用 v0.2.7；QA §0.3l 定稿后以 QA 终值为准。
- **v0.2.7 已发布截图（已发布 2026-12-30；总 41 张沿用 v0.2.6）**：`12-setup-firstrun.png` 随 0.2.7 包重拍 **214,986B/21:14:29**（录制；sha `83e4b23b…`；rebase 后文件 mtime 21:20:58；0.2.7 首启）；其余 40 张沿用 v0.2.6 终值；UI 未变。

- **v0.2.6 已发布截图（已发布 2026-12-30；总 41 张；QA §0.3h 终值）**：新增 `36-settings-language` 427,727B/16:19、`37-settings-en` 363,551B/16:20、`38-home-en` 370,624B/16:19、`39-project-en` 392,485B/16:19、`40-mixer-en` 404,301B/16:19、`41-tools-en` 357,584B/16:21；重拍 `11-settings` 391,125B/16:16、`12-setup-firstrun` 216,957B/16:19、`13-window-desktop` 2,535,908B/16:22（1× 宿主机 1584×1022，非黑屏）、`21-menubar-dev-electron` 302,973B/16:22、`35` 389,512B/16:13、`33` 179,121B/16:11、`34` 363,408B/16:11、`02` 170,415B/16:15、`14` 312,341B/16:16、`01–09/15–16/17–18/22–28/30` 16:05–16:17 重拍；沿用 `19/20/29/31/32`（**`31` 为 v0.2.5 旧图**：警告态未含新语言卡片；`v023c` 未重跑，已在 §0.3h 注明）；README 20 缩略图 5×4（36/38/39/40）；EN 实拍说明：37/39/40 的 `Runtime is not fully ready — Multi-vocal …` 为真实环境状态横幅（英文），非残留。
- **v0.2.5 已发布截图（历史；35 张 01–35；QA §0.3f 本地候选阶段定稿 292,746B/09:29、report 774,436B/09:29、1189/1189、0 failed、0 errors、35 图、shot_quality 31/35；v0.2.6 重拍后以 v0.2.6 清单为准）**：新增 `35-mixer-volume-center.png`（389,968B/09:21；1440 真实 5 轨：Master 0 dB 居中 + `伴奏 +24.0 dB`/`人声 -24.0 dB`/`test01 +12.0 dB` + `mixer-clip-hint`；展示 0 居中/中点填充/中心 0 刻度/±24/±12）；重拍 `33`（178,923B/09:14）、`34`（364,013B/09:15；5 轨+Master 全 0 dB 居中、新左列 197/波形 941）、`02`（361,284B/09:14）、`12`（216,920B/09:19）、`13`（907,372B/09:15）、`21`（151,874B/09:16）、`14`（279,035B/09:14；1280 左列 192/波形 786）、`28`（364,566B/09:13）、`06`（357,090B/09:12）、`10`（408,980B/09:12）、`22/23/24/25/27/30/01–09/11/16/17/26`；沿用 `15/18/19/20/29/31/32`；**v0.2.4 本地候选 34 张作废/历史**。
- **v0.2.4 本地候选截图（历史；34 张 01–34；QA §0.3e 定稿 270,457B/23:42、report 696,208B、1123/1123、34 图）**：新增 `33-project-cover.png`（178,878B/23:37；项目流程页头部封面）与 `34-mixer-left-spacious.png`（363,476B/23:38；混音台左列 4 行）；重拍 `01–11/13/14/16/17/21–28/30/12`（`02`=361,032B/23:37、`12`=新包首启 216,916B/23:41）；沿用 `15/18/19/20/29/31/32`。
- **v0.2.3（issue #1）截图（已发布；**30 → 32 张**：新增 `31-settings-warning-download.png`（真实缺 1 项小文件 contentvec `config.json`：提示框「检测到 1 项需要处理」+ 主按钮「一键下载缺失依赖（约 1 MB）」+ 下方「缺失依赖」区）与 `32-home-banner-rvc-missing.png`（首页缺失态 Banner：`RVC 预训练资源（缺少 contentvec（设置页可一键下载））；1 项依赖待下载（约 1 MB）`）；`11-settings` 正常无缺失态重拍；`12-setup-firstrun` 新包首启含「自动下载缺失模型（约 1.5 GB…）」；`01-home` 重拍（缺依赖时 SystemBanner 详情补「可在设置页一键下载」）；其余按新 dist/包重拍；**当前磁盘仍为 v0.2.3b 30 张，QA 落盘后校准清单**）**。v0.2.3b 历史（30 张，重拍 25+沿用 5）：**28-mixer-master-eq** =「Master 置顶 + **EQ 10 段面板打开**（标题「均衡器 · test01」；10 滑块预设值 0/0/-1.0/-2.0/-1.5/-0.5/+1.0/+3.0/+2.5/+2.0 dB；清晰去闷/重置 EQ/完成；Master 顶在遮罩后）」；**14-1280x800** =「1280×800 下 EQ 面板打开（完整不溢出）+ Master 顶/底栏精简」；22=「特效」仅声像/透亮度/干湿度（无 EQ）；06/10=默认（Master 顶 + 各轨「EQ」按钮，无面板）；27=单一可点击进度合并、30=Voice 底栏精简；**29 沿用（de_muffle 未改，12-28 23:55；与 16 同页：16 为工具结果页重拍 09:19）**；沿用 15/18/19/20；**30 张最终 mtime 见 QA §0.3b（重拍 25 张 01–14/16/17/21–28/30 + 29 沿用 + 4 沿用）**。v0.2.3 历史（30 张，重拍 22 + 新增 27–30 + 沿用 4）保留作基线。
- **v0.2.2 最终截图（01–26，含 68px 单行底栏 + 横向轨道行重拍）**：重拍 `01`–`14`、`16`、`17`、`21`–`26`；`22`–`26` 为新增（`22-mixer-tone-brightness-wet`=横向轨道行「特效」展开：声像/透亮度/干湿度 + 设值 + 播放中；`23-waveform-drag`=轨道波形拖动；`24-subtabs-actionbar`=子页签+68px 单行底栏；`25-voice-subtabs`；`26-1280x800-voice`）；`15`/`18`–`20` 沿用 v0.2.1 环境/图标/应用名图；均取自最终包；以 `docs/screenshots/` 与 `QA_REPORT.md` v0.2.2 为准。

**H. v0.2.2 混音 DSP 实测（pipeline/task-24 后端；已通过）**

- **默认/向后兼容**：缺省、显式 0、`null`、重复运行 → 与旧公式参考 WAV **SHA 相同（逐位一致）**；默认轨日志仍打印 `透亮度 +0.0 dB，干湿度 0%`；`brightness_db=0` 且 `wet=0` 的轨走原始路径、不进入 DSP。
- **透亮度**（200 Hz + 8 kHz 测试音）：8 kHz 能量比 +12→≈14.9×（+11.73 dB）、+6→≈3.9×、-6→≈0.26×、-12→≈0.067×；200 Hz 带内变化 <3%（±0.01 dB）；独立 RBJ 参考链误差 <1e-3；QA 实测 9 kHz +12→+11.85 dB。
- **干湿度**：`wet=0.5` 脉冲 → 干脉冲 0.25（=(1−0.5)×0.5）、20 ms 预延迟内无湿声、湿尾能量 0.0625（=wet²×0.5²）、`0.5*dry+0.5*wet == wet0.5`（线性）；`wet=1` 尾能量≈2×wet0.5；尾部衰减、不延长时长（末采样脉冲尾部被截断）；**不等长轨**：1.0 s 短轨(wet=1)+2.0 s 长轨(干) → 2.0 s，1.0–2.0 s 有短轨混响尾（与参考一致）。
- **clamp/非法**：99/-99 → ±12 逐位一致、5/-3 → 1/0 逐位一致；`"loud"`/`"abc"`/`true`/`NaN`/`Inf` → 中文 `参数无效：第 N 条音轨 brightness_db 必须是数字/有限数字`；数字字符串接受；`null`=缺省 0；muted 轨仍校验参数但不参与混音/日志。
- **tracks+files**：两模式同源同参输出 **SHA 相同**；tracks 写 `<project>/exports`、files 写 `WORKSPACE/exports`；mp3 输入/输出可用；源文件/stems 未改；结果仍 `{rel,path,duration}`。
- **日志格式**：`[混音] 音轨「label」：2.00s，增益 +0.0 dB，声像 +0.00，透亮度 +6.0 dB，干湿度 50%`（每条参与混音轨一行；默认也打印；clamp 后有效值）；启用 DSP 时另有 `[混音] DSP：…` 与 `[混音] DSP 音轨「…」用时 x.xxs`。
- **前后端同配方**（Electron 45.8.2 Web Audio `OfflineAudioContext` 对照）：`BiquadFilter(highshelf 3200, Q 0.7071, gain)` vs Python RBJ S=1 相对误差 ≤1.4e-7；`ConvolverNode(normalize=false)` 脉冲输出==IR（2e-9）；仅左输入→右输出 0；JS 生成 IR 与 Python IR 在 float32 内一致。
- **声像/电平同律（v0.2.2 修复 P1）**：前端改为 `mono×0.70710678 上混 → ChannelSplitter(2)→GainL/GainR→ChannelMerger(2)`，`θ=(pan+1)π/4`、`gl/gr=min(1,√2cos/sinθ)`，与后端 `_pan_gains` 同律；devmgr OfflineAudioContext 实测 mono/stereo × pan{0,±0.6,±1} 与后端+ffmpeg 上混逐值一致（stereo 居中 L/R=0 dB、mono 居中 −3.01 dB、pan−0.6 → L/R=0/−7.19 dB）；旧 `StereoPanner` 立体声中心 −3 dB 差异已消除；**后端 pan 律未变**（缺省/旧输出逐位一致）。
- **回归（pipeline 实跑）**：`tests/test_mixer.py` **13/13**（旧 6 + 新 DSP 7，38.9 s）；`tests/test_v022_dsp.py` **8/8**（19.3 s）；`tests/test_v02_backend.py` **7/7**（185.8 s）；`tests/test_pipeline.py --skip-uvr` **191 passed / 0 failed**。
- **性能**：3 分钟立体声 +6 dB/wet 40% 导出总耗时 **1.03 s**（含解码+写文件；DSP 0.66 s）；多轨顺序处理内存数百 MB 级；IR 固定、`wet` 线性干湿比（非等功率）、pan 律沿用 v0.1；极短素材/极端低采样率需复核 kernel。
- **详细配方/参考代码/证据**：`docs/MIXER_DSP.md`；测试 `tests/test_mixer.py::MixerDspTest`、`tests/test_v022_dsp.py`。

**I. v0.2.2 前端/布局/QA 验收（底栏 68px 单行 + 混音台横向轨道行）**

> 说明：底栏经用户多轮反馈最终定稿 **68px 单行**（`--actionbar-h: 68px`；关键数据一排 chips、无第二行；主按钮约 42px、次按钮约 36px；内容底部留白 108px、Toast 88px）；混音台改**横向轨道行**（左响度 + 「特效」下拉默认折叠 + Master 横向行）；旧 60px/84px 中间构建与旧 tag CI 均作废。以下区分早期 60px 竖向通道条基线证据与最终 68px 单行/横向轨道行复测。

- **PM 独立轻量核对（第 4 轮最终冻结 dist `index-Bx6pT2zf.js`/`style-Csk8zdlT.css`，22:48–22:49；复制 15s 三轨项目、无重任务；证据 `/tmp/pm-v22-evidence5/`）**：**左列 243@1440 / 232@1280；右列波形 895@1440 / 746@1280（高 52；PM 容器 .ch-wave 905/756；lead 目标 ≈900/≈760 差 5–14px 按“≈”接受）；行 1180×88@1440、1020×88@1280（展开 194）；重置宽 33；FX 按钮文本恒「特效」+caret（折叠时 dot=false；非默认 dot=true，title `特效 · 声像 左 30% · 透亮 +6.0 dB · 干湿 30% —— …`，aria `特效 伴奏（声像 左 30%，透亮 +6.0 dB，干湿 30%）`）；导出 payload `tracks[0]={gain_db:3, pan:-0.3, muted:false, brightness_db:6, wet:0.3}`；底栏 68/42/单行；1280 无横滚；无 JS error**。早期 60px/竖向通道条（`CcA_vGJH`，`/tmp/pm-v22-evidence/`）与第 3 轮宽左列（`0ukKQ5gD`，`/tmp/pm-v22-evidence4/`）为历史基线。
  - **底栏**：`actionbar` rect 高 **68px**、`bottom=920=innerHeight`、`position: fixed`；主按钮高 **42px**（「导出混音（WAV）」）；**单行摘要**（无第二行）：`0:00.0 / 0:15.0 发声 2/3 主音量 0.0 dB 格式 WAV 音色 透亮度/干湿度 0（与旧输出一致） 保存 项目 exports`；导出/切音色后摘要更新（`音色 伴奏 透亮 +6.0 dB / 干湿 30%`）；1280×800 时 rect 高 68、`bottom=800`、`docSW=1280=innerW`、`mainSW=1068=mainCW`（无横向滚动；≤1360px 隐藏次要 chips、1440 显示、关键 chips 不压缩）。
  - **横向轨道行**：3 行 `track-row channel-strip`（伴奏/人声（已去混响/降噪）/test01），每行高 **88px**、宽 **1180px**（1440）；左列响度 range **-60…+6 dB、步 0.5、默认 0（`0.0 dB`；v0.2.2 历史；v0.2.5 起 ±24）**、aria「伴奏 响度（dB）」；「特效」按钮 `aria-expanded=false`、**折叠时 `mixer-fx-panel`/`mixer-pan`/`mixer-tone-*` 均不在 DOM（tone 计数 0）**；右列横向波形 `role=slider`、`tabindex=0`、高 **52px**；重置/M/S/试听/删除存在；**Master 横向行** `master-row`（高 88/宽 1180）：主音量 range -60…+6 dB 步 0.5、aria「主音量（dB）」、**无音色/声像/重置/M/S（toneCount 0）**，显示导出格式 WAV/参与导出 2/3 条/保存至项目 `exports`/「响度在每轨左侧调整；声像/透亮度/干湿度在「特效」中按需展开（默认折叠）」。
  - **特效下拉**：3 个 `mixer-fx-toggle`；点开第 1 轨 → 仅 1 个 `mixer-fx-panel`、tone 控件 3 个（`mixer-pan` -1…+1 步 0.05 / `mixer-tone-brightness` -12…+12 步 0.5 / `mixer-tone-wet` 0–100 步 1），行高 88→**194px**；再点第 2 轨 → 第 1 轨自动收起、仅第 2 轨展开（**同一时间一轨**）；再点关闭 → 面板 0、tone 0。设第 1 轨：响度 +3 dB、声像 -0.3、透亮度 +6 dB、干湿度 30% → 显示 `+3.0 dB`/`左 30%`/`+6.0 dB`/`30%`（第 3 轮按钮内联摘要；第 4 轮改为小圆点 + 摘要 `title`/`aria` 与展开面板）。
  - **波形拖动**（第 1 轨横向波形，真实 PointerEvent）：`0.000 → pointerdown 0.250 (dragging=true) → pointermove 0.600 → pointerup 0.600 (dragging=false)`；`aria-valuenow=60`。
  - **导出（真实 UI→后端）**：`__mcLastExport.payload.tracks` 第 1 轨 `gain_db=3, pan=-0.3, muted=false, brightness_db=6, wet=0.3`；第 2 轨（人声静音）`muted=true` 且 0/0/0/0；第 3 轨 `muted=false` 0/0/0/0；`format=wav, master_gain_db=0`；job `done`；文件 15.0s/44.1k/2ch/2,646,044B 写入项目 `exports/`；结果卡/Toast 正常；**无 JS error**。
  - **1280×800**：底栏 68px/主按钮 42px/单行摘要；页面/main 无横向滚动；导出页仍可操作（`mainScrollHeight=1048`、滚动到底无遮挡）。
- **QA 验收（最终包）**：**第 4 轮新 dist：QA flow 563/563、layout 816/816、interact 910/910（0 failed / 0 errors）、desktop 912/912；合并报告 912 checks / 0 fails / 32 modes、26 图**；`test_packaging` 13/13；**`QA_REPORT.md` v0.2.2 定稿 23:24（159,975B，含 §0.2.9 CI/Release 回填）**；截图 **22 重拍（01–14、16、17、21–26）+ 4 沿用（15/18/19/20）**；CI/Release 见下。QA 在最终 68px 单行 + 横向轨道行包上重跑 flow/layout/interact/desktop/packaged + 合并报告、截图 01–26（重拍 01–14/16/17/21 + 新增 22–26；06=默认折叠横排、22=展开特效+设值+播放中、10=工具混音默认折叠、23=轨道波形拖动）、残留项见 `docs/QA_REPORT.md` v0.2.2；`ui_electron_report.json` 为合并机器报告。
- **REVIEW v0.2.2（四轮）**：第一轮（60px 竖向通道条）通过（附条件，F08）→ 暂缓；第二轮 F09（84px 两行，作废）/F11（混音台横向轨道行+特效默认折叠）；**第三轮终稿 F12（68px 单行/主按钮 42/次按钮 36/chips 一排/内容留白 108/Toast 88）+ F11**；**第 4 轮 devmgr 独立复核（冻结 dist `Bx6pT2zf`/`Csk8zdlT`，22:48）**：左列 **243@1440 / 232@1280**、波形 **895@1440 / 746@1280**（QA 阈值 ≥840/≥720；lead 目标 ≈900/≈760 差 5/14px 按“≈”接受并披露）、行 1180×88/1020×88、无 overflow/无横滚；FX 按钮默认 innerText 仅「特效」、无 dot、aria=默认关闭、title 含默认折叠+声像/透亮度/干湿度；非默认 dot 出现、文本仍「特效」、aria/title 含摘要；展开唯一面板；底栏 68/42/36/单行回归 **1440 97/97 + 1280 97/97 + 可见窗口 8/8**；5 轨 tool-mixer 1280 5/5；**REVIEW 第四轮最终签署（devmgr，22:56，v0.2.2 最终轮）：通过**（`docs/REVIEW.md` 第四轮结论/遗留）；**第四轮最终签署（devmgr，22:56，v0.2.2 最终轮）：通过**；**QA_REPORT v0.2.2 定稿 23:24（159,975B，§0.2.9 CI/Release 回填）；CI run 52319847533 全绿、Release v0.2.2 已发布（2026-12-28T15:13:57Z，6 附件；CI arm64 dmg 冒烟通过）；main `dbc3c0d`**；无未闭环 P0/P1。
- **PM 独立轻量核对（历史：60px 底栏 + 竖向通道条构建，dist `CcA_vGJH`，22:10–22:11；已作废，仅作回归基线）**：首页 10 卡 12 对等高 `maxDiff=0`；新建/分离/音色/混音/工具/设置 `actionbar h=60, bottom=920=innerHeight`（首页/项目列表/设置无底栏，符合 3.11）；子页签 keys/labels/badge：`分离设置|分离结果(3)`、`转换|模型库(1)|转换结果(1)`、`混音(3)|导出`、`训练设置|模型与保存点(1)`；各页内容正常（音色 3 卡/源卡 1；工具音色/训练有 dropzone；设置 6 卡 2520 字）；1280×800 首页等高、音色页内容+底栏摘要、设置内容正常；**无 JS error**。**波形拖动**（源人声真实 PointerEvent）：0.000→down 0.200(dragging=true)→move 0.650→up 0.649(dragging=false)；`role=slider`、`tabindex=0`、`aria-valuenow=65`、`aria-valuetext="0:09 / 0:14（65%）"`。**混音控件**：3 轨均 min=-12/max=12/step=0.5/value=0/aria「透亮度（dB）」、0..100/step=1/aria「干湿度（%）」、重置；Master 无音色控件（显示「音色/干湿 在各轨道调节」）；设第 1 轨 +6 dB/30% → 显示 `+6.0 dB`/`30%`，其余不变；transport/通道波形 `role=slider, tabindex=0`。**导出**（真实 UI→后端）：15.0s/44.1k/立体声/2,646,044B 写入 `exports/`；带 +6 dB/30% 的 RMS 0.14439（默认基线 0.15829），时长/大小不变（尾部不延长）；结果卡/Toast 正常。**空态**：工具·混音台无音轨只显示添加音频引导（无子页签/底栏），加轨后出现 `混音|导出`+底栏。
- **观察（已闭环/非阻断）**：① QA 早期布局图 `05/08/09/11/17` 空白/重复帧经 PM 延时等待后同页正常，确认 resize/导航后立即 `shot()` 的时序（QA 重拍后已恢复）；② 项目头部「已导出」徽标出现两次（P2 视觉/语义，已记录，不阻塞）；③ 工具混音台空态无子页签/底栏（设计如此，已写入 3.11/4.8/README/QUICKSTART）；④ 中间态 60px（竖向通道条）、84px 两行（底栏）已按用户反馈作废，最终以 68px 单行 + 横向轨道行/特效折叠为准。

**J. v0.2.3b（10 段 EQ，已并入 v0.2.3 发布）验证**

> 说明：v0.2.3（历史，2026-12-29 发布，Release v0.2.3；见 8.5）；以下为发布前验证记录。**v0.2.3b 的 10 段 EQ 已实现并随 v0.2.3 发布；PM 探针/pipeline/devmgr/QA §0.3b/REVIEW 第六部分均已通过。issue #1 修复（并入 v0.2.3 本地候选最终口径）见 §9.1 K；本地候选、未发布。**

- **构建/版本**：`package.json`/`web/package.json`/`backend/config.py` `app_version()` = `0.2.3`；**新 dist（issue #1，09:43 冻结）`index-yOEpaKbd.js`（452,518B，`55995a24…`）/`style-BqPuBp_R.css`（148,972B，`582ede41…`）/`index.html`（`bff85790…`）；新本地包（09:44）：dmg **131,848,584 B**（sha256 `72a86953ce03ab2de475585516ea7e0ec34bcf7508f90e95a944a7395371a44d`）/ zip **117,801,744 B**（sha256 `3f7ceebd1067b3d4547b0355df5a8adbd98c474838d90603c0e2dcbbca81b426`）；app 内 dist 同 hash、`--app-version`/Info.plist 0.2.3；冒烟通过（DMG 只读挂载→拷出→`--app-version`=MusicCover Studio 0.2.3；`--print-runtime --no-python`；zip 解压；无 Python 首启 13/13；7 路由@1280×800 无错误/无溢出；`state.version=0.2.3`；包内 main.js/scripts/backend 与仓库同 hash；设置页/首页含自动下载文案；`setup-manual-command` 含 `--with-models`）**；**旧 `CwewHTdc`/`CMcwKONn`、dmg 131,831,214B/zip 117,791,146B 为 v0.2.3b 中间版，已作废**；旧 `C9rf-quE`/`BJVYUMVb`/dmg 131,821,533B/zip 117,785,528B 已作废；**v0.2.3 已发布（2026-12-29，Release v0.2.3；CI run 52429843988；6 个 CI 附件）**（v0.2.2 记录保留为历史）。
- **相对 v0.2.3（3 段内嵌 EQ）的变化**：旧 3 段/`mixer-eq-low/mid/high`/`eq_low_db/mid_db/high_db` 作废；每轨「EQ」按钮 → 10 段图示均衡器浮层面板（32…16k Hz、peaking Q=1.41、±12 dB 步 0.5、10 根竖直滑块、实时不重启；`完成`/Esc/点遮罩关闭；默认不展开；同一时间仅一个）；「特效」仅声像/透亮度/干湿度；`清晰去闷`=bands `[0, 0, -1.0, -2.0, -1.5, -0.5, +1.0, +3.0, +2.5, +2.0]` + 透亮 +1.5 + 干湿 12%；`重置 EQ`；整轨重置清 5 类；导出 `eq_bands_db`（10 元；旧字段忽略、不出现）；日志 `EQ 10段 …`（只列非零段）。
- **验证现状**：
  - **devmgr 后端独立验证 21/21 通过**（10 段 RBJ Q1.41 频响、组合链、默认逐位一致、旧字段忽略、日志只列非零段、tracks==files、3min、DE_MUFFLE 不变；2026-12-29；QA §0.3b/REVIEW 对账通过）。
  - **pipeline 已实测（`MIXER_DSP.md` §10，388 行；2026-12-29；QA §0.3b/REVIEW 已落盘）**：`test_mixer.py` **20/20 OK（66.5s）**（旧 6+DSP 7 + 重写 `MixerEqTest` 7；单独 7/7、24.2s）；pipeline 执行 QA 脚本 `test_v023_eq` **7/7（26.7s）**、`test_v022_dsp` **8/8（42.9s）**；10 段中心 +12 全部 +12.00 dB（单段 32/125/1k/4k/16k +12.00、远端 ≤0.01、corr 1.000000；邻段 1oct ≈+2.53、2oct ≈+0.54）；默认/`[0]*10`/`[0.0]*10`/`["0"]*10`/`null` 与旧参考 WAV SHA 相同（352800 PCM bytes）；旧 3 段字段忽略；组合链 maxerr 3.15e-5/corr 1.000000；预设（仅 10 段）dry deltas 32 −0.06/64 −0.28/125 −1.42/250 −2.46/500 −1.93/1k −0.55/2k +1.44/4k +3.52/8k +3.06/16k +2.16 dB；完整预设（+透亮 1.5+wet 12%）15s tracks==files PCM 逐位相同（d125 −2.76/d250 −3.11/d1k −1.51/d4k +3.41/d8k +3.29 dB）；错误文案/10 类非法无残留；3min 全 10 段+透亮+wet 40% 总导出 1.01–1.81s（QA 预设场景 1.24s）；devmgr 独立复核 **21/21**（worst maxdiff 2.9e-5、组合 maxdiff 2.1e-5/corr 0.99999999）；rvc 只读复核 de_muffle 未受 10 段改动影响。
  - **评审**：**`REVIEW.md` 第六部分 · v0.2.3b 修订附录（devmgr 09:22 签署）：通过（v0.2.3b 历史阶段；已随 v0.2.3 发布）**——独立实测 10 段 RBJ/组合/预设/导出/面板交互、F23b 清单（F23b-07 QA 脚本 TDZ 已修、F23b-08 旧 3 段包作废、F23b-09 既有观察）；第五部分（v0.2.3 3 段版）保留为历史；**V23b.3 QA 数据已由 devmgr 回填复核（QA §0.3b 09:29；devmgr 09:32 签署并 complete）**。
  - **QA 终稿**：**`QA_REPORT.md` §0.3b（09:29，210,449B；`ui_electron_report.json` 595,637B/09:29:13）**：合并 **1006/1006 checks、0 failed、0 JS error、30 图**（基线 517 + v0.2.3b 净增 489）；`flow` **43/43**（88.76s）、`layout` **229/229**（90.12s）、`interact` **76/76**（52.54s）、`v023` **73/73**（95.58s；10 段按钮/面板/滑块/实时/预设/重置/关闭/整轨重置/FX/导出/日志/28/14/27/30；1440+1280）、`desktop` PASS、`packaged` PASS（firstrun_nopy 4.43s + real_env 10.36s，12 重拍）、`test_packaging` **13/13**（20.169s）；`test_v023_eq`（10 段）**7/7**（29.911s）、`test_v022_dsp` 8/8、`v02_backend` 7/7、`v02_rpc` 6/6、`v02_import_model` 4/4、`v02_visual` 7/7、`v021_assets` 5/5、`test_mixer` **20/20**（66.513s）；`test_v023_demuffle` 沿用 v0.2.3（`test_01`+helper 参考 PASS；`test_02–05` 本机内存 SIGKILL 非断言失败；rvc `test_13`/devmgr/frontend/flow 交叉）；**结论：v0.2.3b 增量验收 PASS（本地候选、未发布）**；截图 30 张（重拍 25 张 `01`–`14`/`16`/`17`/`21`–`28`/`30` + `29` 沿用（de_muffle 未改，12-28 23:55；与 16 同页）+ 沿用 `15`/`18`/`19`/`20`）。
  - **REVIEW**：**`REVIEW.md` 第六部分 · v0.2.3b 修订附录（devmgr 09:22 签署）：通过（v0.2.3b 历史阶段；已随 v0.2.3 发布）**——独立实测 10 段 RBJ/组合/预设/导出/面板交互、F23b 清单（F23b-07 QA 脚本 TDZ 已修、F23b-08 旧 3 段包作废、F23b-09 既有观察）；第五部分（v0.2.3 3 段版）保留为历史；**V23b.3 QA 数据已由 devmgr 回填复核（QA §0.3b 09:29；devmgr 09:32 签署）**。
  - **v0.2.3（3 段 EQ 版）历史基线（已被取代，仅历史）**：`QA_REPORT.md` §0.3 定稿 23:56（189,348B；合并 999/999、0 failed、0 JS error、30 图；`test_v023_eq` 7/7、`test_mixer` 20/20、`test_v022_dsp` 8/8、`layout` 229/229、`interact` 76/76、`v023` 59/59、`flow` 43/43、`test_packaging` 13/13）；`REVIEW.md` v0.2.3 通过（EQ 16/16、Web Audio vs RBJ 0.000 dB 等，均针对 3 段版）。
  - **`de_muffle`（v0.2.3 已验收；v0.2.3b 不变，回归 QA §0.3b 通过）**：rvc `test_13` PASS 144.6s、回归 5/5、devmgr 7/7+16/16+对齐 5/5；QA `test_v023_demuffle`：`test_01` PASS（+helper 参考 PASS）、`test_02–05` 本机内存 SIGKILL（EXIT=137，非断言失败，如实记录）；**不写“已全过”**。
- **PM 独立探针（v0.2.3b 新 dist `CwewHTdc`/`CMcwKONn`，09:18；证据 `/tmp/pm-v23b-evidence/`；无 JS error）**：默认 3 轨均为 `mixer-eq-toggle`（`aria-controls="eq-panel"`；title/aria「均衡器 …（10 段图示 EQ，全 0 dB）」；无小圆点）、无 `mixer-eq-panel`/overlay/band/preset/reset/close/旧 `mixer-eq-low/mid/high`；Master 顶（370–458）在首轨（466）上；行高 88；**「特效」展开仅 3 控件（pan/透亮度/干湿度）且无 EQ 节点、行高约 193–194px（QA 实测 193、PM 探针 194；收起 88；v0.2.3 内嵌 3 段 297 为历史）**；点 test01「EQ」→ 浮层 `mixer-eq-overlay`（1440×920）+ `mixer-eq-panel`（880×389，`role=dialog`/`aria-modal`；标题「均衡器 · test01」「全 0 dB」）；10 滑块 `mixer-eq-band-0..9`（range -12…12 步 0.5，值 0，aria「32 Hz…16 kHz 频段（dB）」）、`-value` 均 `0.0 dB`、频标 32Hz…16kHz；`清晰去闷`/`重置 EQ`（初 disabled）/`完成`；**播放中（0:00.9→0:02.0）开面板/调 EQ 后仍继续（0:03.0→0:04.0，不重启）**；点「清晰去闷」→ bands `[0,0,-1,-2,-1.5,-0.5,1,3,2.5,2]`、值 `-1.0/-2.0/-1.5/-0.5/+1.0/+3.0/+2.5/+2.0 dB`；`完成`关面板后开「特效」→ 透亮度 `+1.5 dB`、干湿度 `12%`；重开面板值保留；`重置 EQ` → 10 段全 0 且按钮 disabled；Esc/点遮罩/再点「EQ」/点另一轨 EQ（仅 1 个面板、标题变「均衡器 · 伴奏」）均按预期关闭/切换；**整轨重置**（面板开着）→ 面板与遮罩消失、响度 0.0 dB/声像居中/透亮度 0.0 dB/干湿度 0%/10 段全 0；手动 `[2,0,-1.5,0,0,0,0,3,0,0]` 显示 `+2.0 dB`/`-1.5 dB`/`+3.0 dB`；**1280×800**：面板 880×389 落在视口内（top 205–595）、overlay 1280×800、10 滑块完整、`docSW=1280=innerW` 无横滚、底栏 68/42/3 项；**导出 payload** 3 轨均含 `eq_bands_db`（各 10 元；test01=`[2,0,-1.5,0,0,0,0,3,0,0]`、其余两轨 `[0×10]`；`keys` 无旧 `eq_low_db/mid_db/high_db`）、`master_gain_db:2`、无导出错误。
- **v0.2.3（3 段）探针**（`/tmp/pm-v23-evidence2/`）仅历史。
- **边界与未验证**：DSP 为确定性后处理，非 AI 修复/修音；未盲测；Windows/Linux 实机未验证；v0.2.3b 阶段未跑发布 CI（v0.2.3 发布 CI 见 8.5）；RVC 推理跨 run 非确定性（corr≈0.93–0.95，既有行为）；`test_v023_demuffle` `test_02–05` 本机内存 SIGKILL（非断言失败）；**v0.2.3 已发布（2026-12-29，Release v0.2.3）**。

**K. v0.2.3（issue #1）安装含模型 / 一键下载 / 国内镜像 修复验证（随 v0.2.3 发布；issue 保持 open 待反馈）**

> 应用 dist `yOEpaKbd`/`BqPuBp_R`（与本地验证包 09:44 同内容）；**v0.2.3 已发布（2026-12-29，Release v0.2.3；下载/校验以 CI 6 附件为准）**；**QA §0.3c+§0.3d 已定稿（10:12，246,965B；§0.3c 测试 09:52：1055/1055、0 failed、0 errors、32 图；§0.3d 发布记录）；REVIEW 第七部分（devmgr 2026-12-29 09:58 签署）通过；issue #1 修复随 v0.2.3 发布，issue 保持 open 待反馈（Refs #1）**；本段已校准。

- **修复范围**：① 安装含模型（`--with-models`/`-WithModels`；模型失败非致命、退出码 0、`MODELS_STATE`；手动命令）；② 设置页提示框 `settings-warning` 内「一键下载缺失依赖（约 X MB）」（`settings-warning-download`；下载中禁用；无缺失不显示；与「缺失依赖」区同源）+ `runSetup` 完成仍有缺失 warning toast；③ 下载重试（默认 4 次尝试=首次+3 次重试/退避 0.5/1/2s/超时 60s）+ 断点续传（`.part`+`.part.json`/Range；同 URL；跨 URL 丢弃）+ 镜像回退（hf-mirror 1 次→ModelScope 2 次→HF 2 次）+ `swift.onnx` optional；RVC 预训练 ModelScope 回退（contentvec 189MB 输出等价 + config 同 SHA；rmvpe/f0G40k/f0D40k 逐位一致；fcpe 兼容回退）；④ FAQ Q10b；**版本 0.2.3 已发布（2026-12-29，Release v0.2.3）**。
- **已落盘实测（各 owner）+ QA §0.3c + REVIEW 第七部分通过**：
  - **rvc（后端）**：`tests/test_downloads_v023.py` **14/14 PASS（4.18s）**；`test_rvc.py::test_08` PASS（缺失数 7→6、swift 不在 deps、ModelScope 顺序）；`test_state` 5/5、`test_scripts` 9/9；`scripts/download_models.py --list` 真实工作区 0 缺失；真实缺 contentvec `config.json` → `--list` 报 1 项 → CLI（带代理）1s 经 hf-mirror 下载 → SHA `2ddde063…` 与备份逐字节一致 → 恢复；镜像实测：rmvpe `6d62215f…`/f0G40k `3b2c4403…`/f0D40k `6b6ab091…` 逐位一致；contentvec 189MB（`ffb0dc37…`）vs 官方 378MB（`d8dd400e…`）HubertModel 固定输入输出 **maxdiff=0.0**；config `2ddde063…` 同 SHA；fcpe `b9aeaeb6…` 可加载+推理（220Hz→中位 219.97Hz；非逐位、仅最后回退）；swift 仅缺时 engine `ok=true`/`message=""`；`docs/ISSUE1_FIX.md`（86 行）落盘。
  - **devmgr 独立复核（issue #1；QA §0.3c 复核；REVIEW 第七部分通过）**：后端下载 12/12、RVC 镜像 7/7、contentvec 输出逐位一致（bit-identical）、fcpe 兼容、真实 Electron 缺 contentvec `config.json` 一键下载恢复 15/15、v0.2.3b 回归 1440/1280 各 33/33。
  - **frontend（UI）**：mock E2E **73 断言全 PASS**（242/782MB 场景、runSetup warning 2/5 项+success、首启 onboarding、1440/1280、真实 download_deps 点击/下载中/完成刷新）；真实 Electron（最终 dist+真实后端、工作区 deps=0）**21 断言全 PASS**（无缺失无按钮/全部就绪/新文案/真实命令/无横滚/无 Banner/回归进度合并+10 段 EQ 面板+Master 首行）；真实 `run_setup`/真实缺 config 端到端由 QA 验收。
  - **PM 探针（新 dist `yOEpaKbd`/`BqPuBp_R`，09:45；`/tmp/pm-v023c-evidence/`；无 JS error）**：设置页（真实 engines、deps=0）无警告框/无下载按钮、badge「全部就绪」；`runtime-setup-run` 文案「安装 / 修复运行环境」、title「安装 Python / UVR / Applio / FFmpeg 并自动下载缺失模型（约 1.5 GB；RVC 预训练约 780 MB）」；`setup-manual-command` = `bash "…/scripts/setup_macos.sh" --engines-dir "…/engines" --with-models`；正文含「自动下载缺失模型」新文案、无旧两步表述、无旧 EQ 字段；**警告框/缺失态由 QA 真实缺 contentvec `config.json` 场景验证**（31/32 图）。
- **QA 终稿（`QA_REPORT.md` §0.3c+§0.3d，10:12，246,965B（§0.3c 测试 09:52；§0.3d 发布记录）；`ui_electron_report.json` 619,841B（1055/1055、0 failed、0 errors、32 图）；`qa_timings.json` 27,486B）**：合并 **1055/1055、0 failed、0 errors、0 JS error、32 图**（v0.2.3b 1006 + issue #1 净增 49）；`flow` 1008/1008、`layout` 1017/1017、`interact` 1022/1022、`v023` 1023/1023、`v023c` **24/24**（真实缺 contentvec `config.json`→Banner/提示框/一键下载 `j_f9083c7b`→恢复 SHA 一致）、`desktop`/`packaged` PASS、`test_packaging` **13/13**；`test_downloads_v023` **14/14**（4.19s）、`test_downloads_indep_qa` **5/5**、`test_scripts` 9/9、`test_state` 5/5、`test_v023_eq` 7/7、`test_mixer` 20/20、`v022_dsp` 8/8、`test_rvc test_08` PASS（5.014s）；QA mock 35/35；frontend mock 73 + 真实 Electron 21；devmgr 独立复核（下载 12/12、镜像 7/7、contentvec 输出逐位一致、fcpe 兼容、真实缺 config UI 恢复 15/15、v0.2.3b 回归 1440/1280 各 33/33）；**结论：v0.2.3（issue #1）验收 PASS；随 v0.2.3 发布（2026-12-29）**；截图 32 张（01–32：重拍 27 张 `01`–`14`/`16`/`17`/`21`–`28`/`30`/`31`/`32` + 沿用 5 张 `15`/`18`/`19`/`20`/`29`；31=466,424B/09:51、32=329,628B/09:51）。
  - **评审**：**REVIEW 第七部分（Issue #1 修复附录，devmgr 2026-12-29 09:58 签署）：通过（v0.2.3 最终口径 [v0.2.3b 10 段 EQ + issue #1 修复]；v0.2.3 已发布）**——独立复核：下载 12/12、镜像 7/7、contentvec 输出 bit-identical、fcpe 兼容、真实 Electron 缺 contentvec config 一键下载恢复 15/15、v0.2.3b 回归 1440/1280 各 33/33；F23c 问题清单（真实 run_setup 未端到端放行、网络/镜像边界、Windows/Linux 等）；第六部分（v0.2.3b）继续有效；第五部分（3 段版）为历史；签署 2026-12-29 09:58。
- **残余（QA §0.3c.5 + REVIEW V23c.5，如实）**：真实完整 `run_setup` 未端到端触发（参数/失败非致命/`MODELS_STATE` 由 `test_scripts` 9/9 + `bash -n` + main.js 检查 + 沙箱脚本验证；warning toast 由 mock 注入；真实缺 contentvec config→UI 一键下载→恢复 v023c 24/24 已验；REVIEW 放行）；不同网络/代理下 hf-mirror 1 次超时（60s）后回退 ModelScope（设计如此）；contentvec MS 189MB 非逐位（HubertModel 固定输入输出 maxdiff=0.0）、fcpe 兼容回退（非逐位）；Windows/Linux 实机未验证；`test_v023_demuffle` 沿用 v0.2.3；`18`/`29` 沿用；v0.2 长回归链/rvc 全量未重跑；**REVIEW 第七部分（v0.2.3c）已通过（2026-12-29 09:58 以 `REVIEW.md` 最新为准）**。
- **发布**：v0.2.3 已发布（2026-12-29T02:09:51Z / 本地 10:09:51 +08:00，Release v0.2.3；https://github.com/Naiteiy/music-cover/releases/tag/v0.2.3；CI run 52429843988 全绿；6 个 CI 附件，SHA-256 见 README/`RELEASE_NOTES_v0.2.3.md`；**REVIEW 第八部分 v0.2.3 发布附录 2026-12-29 10:17 签署通过**）；**issue #1 修复随 v0.2.3 发布，issue 保持 open 待反馈（Refs #1，不自动关闭）**。
- **边界**：不承诺所有网络/代理/镜像环境一次成功；镜像为第三方源（可用性/版本可能变化）；Windows/Linux 未实机；**v0.2.3 已发布（2026-12-29）；issue #1 修复随 v0.2.3 发布，issue 保持 open 待反馈；旧 v0.2.2 用户请升级或手动点设置页「一键下载全部」（历史临时解法）**；fcpe 镜像仅兼容回退；`swift.onnx` 可选且本应用未用；本地 09:44 验证包仅历史。

**L. v0.2.4 本地候选（专辑封面 / 项目页按钮 / 混音台左列；已并入 v0.2.5；历史）验证**

> **验收结论：v0.2.4 本地候选 PASS（未发布；当时已发布 v0.2.3（历史））**——**QA §0.3e 定稿**（`QA_REPORT.md` 270,457B/23:42；`ui_electron_report.json` 696,208B/23:41:54；**1123/1123、0 failed、0 errors、34 图**；基线 1055 + v0.2.4 增量 68）+ **REVIEW 第九部分通过（devmgr 2026-12-29 23:50 签署；v0.2.4 本地候选、未发布）**；不 push/tag/Release/gh；GitHub 发布物仍 v0.2.3。

- **后端（pipeline 落盘；QA §0.3e 复核）**：`tests/test_covers_v024.py` **11/11 OK（4.304s）**；QA 独立 `test_covers_indep_qa` **7/7（4.170s）**（mutagen 双图 front 优先、手写 WebP、恰 8,388,608B 边界、真实 NCM 心安之地 262,429B == 解密 APIC / 庐州月无封面）；ffmpeg 夹具 mp3(JPEG 3515B)/flac(PNG 867B)/m4a(JPEG 3515B) 字节一致；安全（traversal/symlink/扩展名不符/坏 magic/截断/超限/旧项目 stray→null）；`get_state`/`get_project` 无 base64；`project_cover` 白名单（electron_probe 28→29）；`test_pipeline --skip-uvr` 191 passed、`v02_backend` 7/7、`v02_import_model` 4/4；`docs/COVER_IMPL.md`（125 行）。**PM 后端探针**：真实项目「心安之地」`project_cover_payload` image/jpeg 262,429B（magic `ffd8ffe0`）；「庐州月」/伪造 cover/旧项目 stray→空；篡改 `../`/绝对路径/`cover.gif`/`sub/cover.jpg`/`cover.png`→全部拒绝。
- **前端/Electron（QA §0.3e + frontend 自测 + PM 探针）**：Electron **v024 34/34（86.27s）**（真实 import 带封面 MP3/FLAC/M4A/NCM→84×84 圆角/alt=专辑封面/小标 MP3·FLAC·M4A·NCM→MP3/三阶段同 data URL；无封面/NCM 无封面→0 元素、`pd-info` x=253；坏封面隐藏不崩；`get_state` 无 base64；真实 IPC `project_cover`）；卡片 `.pc-del`=0、10 卡操作行 gap **7**；头部 4 按钮 gaps **8/8/23**、`.pd-actions-sep` 1×18、长名 1440/1280 不重叠；5 轨行高全 **122**、Master **122**、左列 **243/232**、波形 **895/746**、ops 按钮 67×26/34×26/40×26、gap **7/95@1440·84@1280**、重置右对齐距右缘 0、Master 摘要 `导出格式 WAV·参与导出 2 / 5 条`/`保存至 项目 exports`、FX **+106**、EQ **880×389** 不改行高、5 轨滚动无横滚；frontend mock 96 + 真实 Electron 42；**PM 独立探针**（`/tmp/pm-v024/`；真实封面项目心安之地 84×84/三阶段/无封面与坏封面隐藏/卡片/6 行 122/按钮/1280 无溢出；无 JS error）。
- **回归/测试（QA §0.3e）**：flow **1058/1058**、layout **1073/1073**、interact **77/77**、v023 **74/74**、desktop **5/5**、packaged **PASS**（4.43+10.3s）、`test_packaging` **13/13**（19.86s）；`test_v023_eq` 7/7、`test_mixer` 20/20、`v022_dsp` 8/8、`v02_rpc` 6/6、`v02_backend` 7/7、`v02_import_model` 4/4、`v02_visual` 7/7、`v021_assets` 5/5、`test_scripts` 9/9、`test_state` 5/5、`test_downloads_v023` 14/14；devmgr 独立：后端封面 **36/36**、真实 Electron **1440 44/44 + 1280 44/44**、包/首启 **13/13**、`test_packaging` **13/13**。
- **构建/包/截图**：dist `index-DVOIXPZp.js`（453,021B，`f40c2864…`）/`style-_R7jem13.css`（149,524B，`90ca35e5…`）/`index.html`（`0a6775ed…`，23:27）；本地包 dmg **131,875,243B**（`b7855fb3…`）/zip **117,821,123B**（`a0a0c7fd…`），构建 23:27–23:28；app 0.2.4；冒烟通过；旧 v0.2.3 本地包作废；截图 **34 张（01–34）**：新增 `33-project-cover.png`（178,878B/23:37）、`34-mixer-left-spacious.png`（363,476B/23:38）；重拍 `01–11/13/14/16/17/21–28/30/12`（`02`=361,032B/23:37、`12`=新包首启 216,916B/23:41）；沿用 `15/18/19/20/29/31/32`；`RELEASE_NOTES_v0.2.4.md` 18,058B/23:43:31、`ELECTRON.md` 128,309B、`INSTALL.md` 103,456B（23:43:31）。
- **测试侧修复（非产品；QA §0.3e.5）**：interact 旧 tool 会话（4 fail）→清 key+fresh userdata+恰好 2 行断言→77/77；desktop 屏幕休眠（2 fail）→唤醒重拍→5/5；v024 QA 脚本 `vol` 键 bug→34/34；`project_cover` 入 API 白名单（electron_probe 28→29、`test_packaging` 13/13）；`test_v021_assets` 版本断言 0.2.4；报告累计重建（1055+68=1123）→0 failed。
- **残余（QA §0.3e.6）**：v0.2.4 未发布（无 push/tag/CI/Release/gh；当时已发布 v0.2.3（历史）；旧 v0.2.3 本地包作废；`release/` 仅 v0.2.4 本地包）；x64/win 未本地构建；真实完整 `run_setup` 未跑；封面限制（Ogg/WAV 不显示；GIF/BMP 不支持；>8MiB 忽略；ffmpeg 回退可选；NCM 依赖内嵌；项目列表卡片本轮不显示）；5 轨=保留工程+3 真实模型；`31/32` 与 `15/18/19/20/29` 沿用；`test_v023_demuffle` 沿用；本地包仅本机验证。

**M. v0.2.5（左列再收窄 192/197 + 音量滑块 ±24 / 0 dB 居中；已发布 2026-12-30；历史）验证**

> **验收结论：v0.2.5 已发布（2026-12-30，Release v0.2.5）PASS**——**QA §0.3f 本地候选阶段定稿（历史）**（`QA_REPORT.md` 292,746 B/09:29；`ui_electron_report.json` 774,436 B/09:29、**1189/1189、0 failed、0 errors、35 图、shot_quality 31/35**；基线 1113 保留 + v0.2.5 增量 76；`qa_timings.json` 38,562 B/09:29）+ **QA §0.3g 定稿（`QA_REPORT.md` 309,394B/10:26:47；`ui_electron_report.json` 783,430B/10:26:44、1189/1189、0 failed、0 errors、35 图、shot_quality 31/35、version `0.2.5 PUBLISHED (2026-12-30)`；`qa_timings.json` 42,995B/10:26:44）**（CI run 52660737328 全绿；Release id 503315231 `MusicCover Studio v0.2.5`（Latest/非 draft-pre/publishedAt 2026-12-30T02:18:47Z）；6 个 CI 附件与 Release digest 一致；Release body=更新日志 12,857 字符/92 行（`strip()` 与源文件相等；源 RN 19,884B/93 行）（`RELEASE_NOTES_v0.2.5.md` 19,884B/93 行；head「MusicCover Studio v0.2.5 更新日志（2026-12-30）」）；Contributors 0/无 1280·1440；issue #1 **OPEN**（2 条评论不变）/`Refs #1`（无实际 Fixes/Closes）；QA 独立下载抽样 arm64.dmg 131,837,718B sha=digest→只读挂载→拷出→`--app-version`=`MusicCover Studio 0.2.5`；README 发布版 **145 行/16,773B**（链接 38/缺失 0；16 精选缩略图 4×4 + 全部 35 张在盘）；x64/Windows 仅 CI 构建未实机；**devmgr T73 独立复核**：CI 包 `test_packaging` **13/13（23.335s）**、CI-app 回归 **54/54**、dmg/zip sha=digest、首启 **13/13**）+ **REVIEW 第十部分（本地候选 2026-12-30 09:40 通过）+ 第十一部分（v0.2.5 发布，2026-12-30 10:45 发布记录核对通过）**；**v0.2.4 本地候选作废/历史；v0.2.3（2026-12-29）历史记录保留**；Release/CI/6 附件/Latest 见上。

- **左列/波形（QA §0.3f 定稿 + PM/infra 探针）**：左列 **197@1440 / 192@1280**（±3）；clamp `192–212`（≤1120 `184–204`，1100 视口实测 187；≤900 单列）；波形 **941@1440 / 786@1280**（±4；`.tr-right`/`.ch-wave` 列 951/796）；行宽 1180/1020；4 行/行高全 **122**/Master 122（差 0）；head/meta/volume/ops 不溢出/不换行/不裁关键；按钮 67/34/40×26、rect 不重叠、距边 4、`特效↔EQ` 7、`EQ↔重置` 41@1440/36@1280、重置靠右（距右缘 4px）；5 轨纵向滚动、无横滚；EQ 880×389 / FX +106 不变。
- **PM 独立探针（v0.2.5 dist `By9gFPof`/`BKblF6Mf`，09:07；`/tmp/pm-v025/`；无 JS error）**：左列 **197@1440 / 192@1280**（Master 同宽）；Master+5 轨 **6 行全 122**；`.ch-wave` 容器 **951@1440 / 796@1280**（波形内区约 941/786）；按钮 特效 67×26 / EQ 34×26 / 重置 40×26；`特效↔EQ` **7**、`EQ↔重置` **41@1440 / 36@1280**、`特效`/`重置` 距列边 **4**、无重叠；滑块 `min=-24/max=24/step=0.5/value=0`、`data-min/-max`、aria「…响度/主音量（-24…+24 dB，0 dB 居中）」、title「-24…+24 dB（0 dB 居中）；大幅提升可能削波（导出时硬限幅 ±1 保护）」；`--fill-lo/--fill-hi`：0 dB=50/50、+12=50/75、+24=50/100、-24=0/50；**中心 0 刻度** `vol-zero-tick`（1×11，中心偏差 **0px@1440 / 1px@1280**）+ 两端 `-24`/`+24`；`> +12 dB` **警示条**（+24 轨/主均出现、+12 不出现）；dB 显示 `+24.0/-24.0/0.0 dB`；1440/1280 无横滚、无溢出。
- **前端/Electron（frontend 自测 + QA §0.3f）**：**frontend 自测**：mock E2E **70 断言** + 真实 Electron **40 断言** PASS；真实中心点击→value 0/`0.0 dB`，mock 点 75%→13.5、25%→-13.5；`≤1120`（1100 视口）实测左列 **187**（clamp 184–204）；`≤900` 单列；波形 **786×52@1280 / 941×52@1440**；`EQ↔重置` 36@1280 / 41@1440；`特效`/`重置` 距列边 4px（`.tr-left` padding 0 4px；v0.2.4 为 0）；`-12`→fill 25/50；整轨重置→响度 0/填充 50/50/提示消失；Master 无独立重置（回 0 用滑块/点中心）；`mixer-clip-hint` 条件：**Master > +12 dB 或任一发声轨 > +12 dB**（+12 不触发、+12.5/+24 触发、0 不显示、不改行高；muted +24 不触发）；日志 `增益 +X.X dB`/`主增益 +X.X dB` + 告警（真实 +24：峰值 14.139/+23.01 dBFS/14,148,959 采样；默认全 0 混音自身峰值 1.284→自然告警 661 采样为既有行为）；`UI_NOTES.md` 171,410B（v0.2.5 章节）。
- **滑块（pipeline 后端 + QA 独立 + devmgr 独立 + QA §0.3f 定稿）**：后端实测（pipeline T69）：+24=**15.848453×**（理论 15.848932）、+12=3.980958×、-12=0.251171×、-24=**0.063080×**（理论 0.063096）；轨+24 与主+24 同时≈**251.19×**（10^(48/20)）；clamp `[-80,+24]`（+30/+24.5/+100→+24；-100/-81/-80.5→-80；-24 不夹取）；默认/显式 0/`"0"` 与旧输出逐位一致（SHA 相同）；**不做自动增益/归一化/软限幅**，写出时硬限幅 ±1（PCM16 ±32767）+ 警告日志（如峰值 7.924/+17.98 dBFS、162240 采样将被削波），不报错/不崩；结果仍 `{rel,path,duration}`、**无 `peak`/`clipped`/`clipped_samples` 字段**（仅日志）；0.05 幅度 +24 不削波、0.5 幅度 +24 削波；tracks/files 同源同参 SHA 相同；`tests/test_mixer.py` 新增 `MixerGainRangeTest` 3 项 → 全文件 **23/23 OK（82.0s）**；`MIXER_DSP.md` 463 行（新增 §11）。UI 侧 `mixer-volume`/`master-volume` min=-24/max=24/step=0.5/value=0、thumb 居中、中点填充/中心 0 刻度、±24/±12/0 显示/重置/实时/旧 -60…+6 文案清零由 QA §0.3f 验收。
- **回归/截图/包（QA §0.3f 定稿）**：flow PASS（217.97s；并发；正常~103s）、layout PASS（91.2s）、interact PASS（53.06s）、v023 PASS（95.8s）、v024 PASS（86.3s）、**v025 PASS（80.25s；26/26 检查；8 次真实导出+Python RMS/削波分析；35 图）**、desktop PASS、packaged PASS（新 0.2.5 包；4.51+10.35s）；`test_packaging` 13/13（20.528s）；`test_v025_gain_indep_qa` 6/6（4.588s）、`test_mixer` 23/23（pipeline 82.0s / QA 80.507s）、`test_v023_eq` 7/7（26.0s）、`test_covers_v024` 11/11（4.3s）、`v02_rpc` 6/6（27.1s）、`v02_backend` 7/7（170.754s）、`v02_import_model` 4/4（57.2s）、`test_scripts` 9/9、`test_state` 5/5（0.859s）、`test_downloads_v023` 14/14、`v02_visual` 7/7（0.242s）、`test_v021_assets` 5/5（0.029s）、`test_pipeline --skip-uvr` 191 passed / 7 skipped；**截图 35 张（01–35）**：新增 `35-mixer-volume-center.png`（389,968B/09:21；1440 真实 5 轨：Master 0 dB 居中 + 伴奏 +24.0/人声 -24.0/test01 +12.0 dB + `mixer-clip-hint`）；重拍 `34`（364,013B/09:15）、`33`（178,923B/09:14）、`28/14/06/10/22/23/24/25/27/30/01–09/11/13/16/17/21/26/02/12`；沿用 `15/18/19/20/29/31/32`；`shot_quality` 31/35；本地 v0.2.5 dist/包已落盘（见上）；**devmgr 独立复核**：UI 1440/1280 各 **54/54**、gain **15/15**、后端 **17/17**；默认 0 与 v0.2.4 老包逐位同 SHA `4b9cfe46…`；+24/-24=15.84843/0.06321；削波峰 0.999969+告警；包/首启 13/13、`test_packaging` 13/13。**v0.2.4 本地候选 34 张作废/历史**。
- **版本/发布纪律**：**v0.2.5 已发布（2026-12-30，Release v0.2.5；tag `v0.2.5`→`709bd58`；CI run 52660737328 全绿；6 个 CI 附件；Latest；非 draft/pre；publishedAt 2026-12-30T02:18:47Z / 本地 10:18:47 +08:00；issue #1 open / `Refs #1`）**；v0.2.4 本地候选作废/历史；旧 v0.2.5 本地验证包/旧 v0.2.4 本地包作废历史（不作下载）；issue #1 open/`Refs #1`（不自动关闭；发布说明无 `Fixes/Closes`）；更新日志=`RELEASE_NOTES_v0.2.5.md`（Release body）；README 发布版 **145 行/16,773B**（link 0、35 图、CI 6 附件 SHA）；不越权（仅已授权发布操作）。
- **测试侧修复（非产品；QA §0.3f.5）**：旧断言按 v0.2.5 更新（左列 185–215、波形 ≥900/≥760、滑块 -24..24 等）；新增 `tests/test_v025_gain_indep_qa.py`（6 项）与 `tests/electron_v025.js`/`mode_v025`；报告基线 v0.2.4 1113 保留 + v0.2.5 增量 76 = 1189；v0.2.5 首轮 QA 脚本问题（key `+0`/切 tab DOM 重建/缺 `_logArr`/`shotWait`/默认静音轨等）修复后全过；**后端/静态回归测试侧修复**：`test_state` 先重置 active（5/5，0.859s）、`test_v02_backend` 固定名残留预清理（7/7，170.754s）、`test_v02_visual` bipolar 渐变白名单（7/7，0.242s）、`test_v021_assets` 版本断言 0.2.5（5/5，0.029s）；`test_mixer` 无改动（pipeline T69 增 3 项）；`test_pipeline --skip-uvr` 191 passed/7 skipped。
- **残余（QA §0.3f.6 + 发布）**：x64/Windows 为 CI 构建**未实机验证**；安装包未签名/未公证；真实完整 `run_setup` 未跑；+24 dB 易削波（硬限幅 ±1+告警，无自动限幅/归一化；导出结果无 `peak`/`clipped` 字段）；UI 范围 -24..+24、后端 clamp -80..+24；`≤1120`（187）/`≤900` 单列由 mock 覆盖；Master 无独立重置；`formatDb` ≤-59.9 显示 `-∞`（范围外）；沿用 `15/18/19/20/29/31/32`；`test_v023_demuffle`/`v023c` 沿用；5 轨=保留工程+3 真实模型；旧本地验证包仅历史/作废。

**N. v0.2.6（界面英文选项；已发布 2026-12-30）验证**

> **验收结论：v0.2.6 已发布（2026-12-30，Release v0.2.6）PASS**——**QA §0.3h 本地候选定稿（`QA_REPORT.md` 331,733B/16:23:30；`ui_electron_report.json` 943,490B/16:23:01、1352/1352、0 failed、0 errors、41 图、shot_quality 37/41；EN E2E 167/167、35 项 EN 扫描 0 CJK；`qa_timings.json` 47,669B/16:23:04）+ **QA §0.3i 发布验收定稿（`QA_REPORT.md` 344,722B/16:51:54（§0.3i L889–L935）；`ui_electron_report.json` 955,915B/16:51:41、1352/1352、0 failed、0 errors、41 图、shot_quality 37/41、`published_version=v0.2.6`；`qa_timings.json` 55,944B/16:51:41；Release body=更新日志 13,720 字符/89 行（`strip()`==RN 21,548B/16:52:48 版）、Contributors 无区块/0 mention、issue #1 OPEN/comments 2；README 165 行/18,554B、链接 39/缺失 0、41 图；QA 独立抽样 arm64 dmg+zip sha=digest/挂载/`--app-version`=MusicCover Studio 0.2.6）**+ REVIEW 第十二部分（2026-12-30 16:26 本地候选通过 + 2026-12-30 16:56 发布通过（签署二））+ Release v0.2.6（CI run 52712337146 全绿；6 个 CI 附件；Latest；publishedAt 2026-12-30T08:42:16Z / 本地 16:42:16 +08:00；tag `v0.2.6`→`e72fb89`；issue #1 open/`Refs #1`）**；**v0.2.4 本地候选作废/历史；v0.2.5（2026-12-30 发布）历史记录保留**。范围：界面语言设置、全站英文覆盖、后端可见消息 `tm()`、默认中文零回归、英文 1280/1440 布局、截图 36–41（总 41 张）、文档（中英 README/RN/QS/P/A）。

- **语言切换与持久化（QA §0.3h 通过）**：`settings-language` 选 English → `save_settings({language:'en'})` → `settings.language='en'` 写 `settings.json` → `mc.uiLang` 缓存 → reload；重启保持；切回 zh 恢复；旧设置无 `language` → default `zh`；保存前归一化（仅 `en`（忽略大小写/首尾空白）→ `en`，其余/非法值 → `zh`）；其他路径设置 patch 不清 `language`；`get_state().settings.language` 恒 `zh`/`en`；`<html lang>` zh-CN/en；`syncLanguageFromSettings` 防循环；`tests/test_state.py` **6/6 OK（1.2s；含 `test_04b_settings_language_persisted_and_patch_safe`）**、`tests/test_v02_backend.py` **7/7 OK（157.4s）**。
- **覆盖与术语（QA §0.3h 通过）**：`check_i18n.py` 未包裹中文**=0**；`locales/en/{common,projects,voice,mixer,tools,backend}.ts` 键=中文源串、无空值/冲突（UI 跨文件冲突 0）；后端 `backend.ts` **215 精确键 + 282 规则**，QA 静态 `strict(stage/error/report) 288/323=89.2%`（门槛 75%；all 288/622=46.3%；raw `job.log` 64/95 不要求；UI 1604/backend 215）；工具页 `ToolSeparatePage` 127 键、`ToolTrainPage` 148 键、`tools.ts` 258 条；`vue-tsc --noEmit` 0 errors；EN 布局静态审计通过（flex-wrap/省略/自动换行；最长说明 242–291 字符仅增高；最终以 QA Electron 1280/1440 实测为准）；`tm()` 精确表→UI 词典→正则（变量保留；未知回退中文）；术语按 `docs/I18N.md` 术语表。
- **英文 E2E 与中文回归（QA §0.3h 通过）**：**EN E2E 167/167、35 项 EN 扫描 0 CJK**（真实 Electron 7 阶段：zh_default→切 EN→重启保持→en_main 遍历/交互→切回 zh→zh_after→empty_en→setup_en；真实 EN 流程：导入英文歌→自动分离→转换 test01→混音 +24 dB + 英文削波提示→导出有效 WAV（payload `gain_db=24`/`master_gain_db=0`）→删除确认→任务中心 stage/message 经 `tm()`、raw `job.log` 保留中文）；**中文回归全 PASS**：v022_flow 79.7s、v022_layout 90.5s、v022_interact 52.5s、v023 95.5s、v024 86.2s、v025 79.9s、desktop、packaged（0.2.6 包 4.33+10.31s）、`test_packaging` 13/13 19.636s；静态 12/12、language 5/5、后端全套（`test_mixer` 23/23 71.6s、`test_v023_eq` 7/7 22.4s、`test_covers_v024` 11/11 4.2s、`v02_rpc` 6/6 22.1s、`v02_import_model` 4/4 43.8s、`test_scripts` 9/9、`test_state` 6/6、`test_downloads_v023` 14/14、`v02_visual` 7/7、`test_v021_assets` 5/5、`test_v02_backend` 7/7 135.7s、`test_pipeline` 191 passed/7 skipped）；legacy `mode_flow`（v0.2.1/v0.2.2 旧驱动）不纳入本轮（68 项已从合并报告剔除；由 v022_flow/layout/interact 取代）。
- **布局（frontend 混音 EN 实测 + QA §0.3h 通过）**：英文 1440/1280 不溢出/不重叠/不破版（左列 192/197、波形 786/941、行高 122、Master 同宽同高）；**英文混音台**：`FX` 59×26 / `EQ` 34×26 / `Reset` 48×26、距列边 4/4、FX↔EQ 7、EQ↔Reset 36@1280/41@1440、Reset 靠右；`FX` 行高 228；EQ 浮层 **880×406**（中文 389；仍在 1280×800 内）；Master 摘要 `Export WAV · 2 / 4 tracks`/`Saved to Project exports`；底栏 `Audible 2/4`/`Master volume 0.0 dB`/`Format WAV`；+24 削波条英文完整换行；EN EQ 预设 `Clear (de-muffle)`/`Reset EQ`/`Done`；导出面板 `WAV Lossless`/`MP3 Small`/`Included 2 / 4 tracks`/`Save location Project exports folder`/空态 `No exported files yet`/`Export mix (WAV)`；删除确认 `Delete track “伴奏”? …`；ToolMixerPage `TOOL · STANDALONE`/`Mixer`/`Back to Home`/`Clear tracks`/`Add audio files`/`Drop audio files here, or click to choose (multiple allowed)`/`Live multi-track preview`/`Export to workspace exports`/`Session auto-save`/`Clear all mixer tracks?`/`Failed to load`/`Retry`；**中文布局/文案与 v0.2.5 完全一致**；超长以省略+`title`。
- **已知限制/残留（最终清单；与 QA §0.3h.6 对齐）**：① 原始 `job.log` 长日志与 setup 脚本输出/tail 保留中文；② 复合错误外层已译、内层罕见未覆盖错误可能留中文；③ 极少数低频内部错误回退中文；④ 用户数据（项目名/曲名/文件名/模型名/路径/自定义标签、`临时 · ` 前缀）与品牌/技术名/格式/命令原样不译；⑤ macOS 原生应用菜单保持中文（本次范围=应用页面；系统对话框/文件选择器按系统语言）；⑥ 英文长文案使部分区域高度略增（EQ 浮层 880×406 vs 中文 389；行高/按钮 26 不变；`FX` 59 / `Reset` 48 略宽；192/197 左列内长标签省略，`title`/`aria` 全称、Master 摘要完整 189/189）；⑦ `≤1120`/`≤900` 视口仅 mock 覆盖、x64/Windows 未实机验证；另 `31-settings-warning-download` 沿用 v0.2.5 旧图（未含语言卡片；`v023c` 未重跑）、`13` 为 1× 宿主机截图（1584×1022，非黑屏）。切换刷新会重置未提交的临时输入/展开状态。
- **文档/版本**：中英 README（**165 行/18,554B**、**165 行/19,087B**；≤165 行/≤21KB；20 缩略图 5×4 + 全部 41 张；link 0）、`RELEASE_NOTES_v0.2.6.md` 正式更新日志（**21,548B/16:52:48**；Release body）、QS（v0.2.6 变化/9.4/FAQ Q36–Q37/截图 36–41）、PRODUCT（本节/§8.4/§8.5/§10.1–10.3）、ACC（V45–V48 ☑）；版本 0.2.6；**dist 冻结（16:01:35：`index-DdwVSkUr.js` 671,069B / `style-CUjGkHIW.css` 151,419B / `index.html` 927B）**；`ELECTRON.md` **155,900B/16:52:48**、`INSTALL.md` **132,230B/16:52:48**；`I18N_BACKEND.md` 13,746B、`UI_NOTES.md` 178,484B；**已发布（Release v0.2.6；CI 52712337146；6 附件；Latest；publishedAt 2026-12-30T08:42:16Z）**。

**O. v0.2.7（安装体验修复：macOS ad-hoc 深度签名 + 首次打开；已发布 2026-12-30）验证**

> **验收结论：v0.2.7 已发布（2026-12-30，Release v0.2.7）PASS**——**QA §0.3j 定稿（`QA_REPORT.md` 361,351B/21:17:14（§0.3j L941–L1010）；`ui_electron_report.json` 987,832B/21:17:20、1433/1433、0 failed、0 errors、41 图、shot_quality 37/41；`qa_timings.json` 66,457B/21:17:14；`test_macos_signing` 18/18 7.708s、`test_packaging` 13/13 56.414s；clean zip 运行后 0 pyc/verify rc=0）**；******QA §0.3k 发布验收定稿（`QA_REPORT.md` 379,310B/21:41:15（§0.3k L1015–L1063）；`ui_electron_report.json` 1,084,234B/21:41:11、1444/1444、0 failed、0 errors、41 图、shot_quality 37/41、`published_version=v0.2.7`；`qa_timings.json` 147,180B/21:41:03；Release body=更新日志 14,367 字符/92 行（`strip()`==RN 21,193B/21:37:24 版）、Contributors 无区块/0 mention、issue #1 OPEN/comments 2；README 加官网链接后 **165 行/20,177B**（EN 165 行/20,803B；官网链接 L20/L30；QA 验收时点 162 行/19,910B/EN 20,557B，post-freeze 备注）、链接 0、41 图；QA 独立抽样 arm64 DMG 完整下载 sha=digest/挂载/首启/EN 两阶段）******；**REVIEW 第十三部分 2026-12-30 21:18 本地候选通过 + 2026-12-30 21:40 发布通过（签署二）**；**Release v0.2.7（CI run 52758659433 全绿；6 个 CI 附件；Latest；publishedAt 2026-12-30T13:30:05Z / 本地 21:30:05 +08:00；tag `v0.2.7`→`1bfbe2f`；issue #1 open / `Refs #1`）**；**v0.2.4 本地候选作废/历史；v0.2.6（2026-12-30 发布）历史记录保留**。范围：ad-hoc 深度签名修复「已损坏」、首次放行（系统设置 → 隐私与安全性 → 仍要打开 / DMG 内 `Open MusicCover Studio.command` / `FIRST LAUNCH.txt` / `xattr`）、CI/make_dmg 签名校验、`test_macos_signing.py`、版本 0.2.7、无 UI 变化与 41 图（`12` 重拍 214,986B/21:14:29）、文档与发布验收。

- **签名（QA §0.3j 通过）**：`afterPack`（`scripts/after_pack_macos_sign.cjs`）`codesign --force --deep --sign - --timestamp=none` + `--verify --deep --strict`；**发布构件（DMG/zip 内 app，运行前）与清理后的本地 app 验证通过**：`Identifier=com.naiteiy.musiccover`、`Format=app bundle with Mach-O thin (arm64)`、`Signature=adhoc`、`TeamIdentifier=not set`、`Sealed Resources version=2 rules=13 files=50`；有 `CSC_LINK`/`CSC_NAME`/`CSC_IDENTITY` 时自动跳过（正式签名接管）；`MC_ADHOC_SIGN=0` 仅实验；**首启封签保持**：`electron/main.js` `childEnv()` 设 `PYTHONDONTWRITEBYTECODE=1`，避免首启 Python 写 `__pycache__` 使封签失效（QA 首启复测发现 `a sealed resource is missing or invalid`、已修；清 pycache 可恢复；以 QA §0.3j 复测/重打包终值为准）。
- **首次打开/辅助（QA §0.3j 通过）**：lead 实机验证——签名后模拟浏览器 quarantine：不再「已损坏」，系统设置显示「已阻止 MusicCover Studio.app 以保护 Mac」+「仍要打开」；`Open MusicCover Studio.command`：复制到 Applications（缺则从 DMG 同目录 `ditto`）、`xattr -dr com.apple.quarantine`、打开；被拦截可右键 → 打开；`FIRST LAUNCH.txt` 中英（安装/方式 A/B/C/已损坏排查/说明/未来 Developer ID）；`xattr` 终端备选。
- **构建/CI（QA §0.3j 通过）**：make_dmg 打 DMG 前 `codesign --verify --deep --strict` 校验并放入辅助文件；CI 对 `release/mac*/MusicCover Studio.app` 与 `release/*.dmg` 校验签名 + `test -x` 脚本 + `test -f` 说明；`tests/test_macos_signing.py`（构建配置/脚本/辅助脚本/CI/说明/版本/深签/辅助脚本行为）。
- **回归/无 UI 变化（QA §0.3j 通过）**：版本 0.2.7（package/web/config/lock、`app_version()`）；i18n 词典/英文选项/混音/封面/导出不变；41 张截图沿用（`12-setup-firstrun` 随 0.2.7 包重拍 **214,986B/21:14:29**、1440×920、var 1905.35；其余 40 沿用）；`test_macos_signing` 18/18 7.708s、`test_packaging` 13/13 56.414s、i18n static 12/12、language 5/5、assets 5/5；沿用 v0.2.6 全量回归证据（167/167 EN、1352/1352）；report 合并 **1433/1433、0 failed、0 errors、41 图、quality 37/41**（v0.2.6 基线 1352−2+2+v0.2.7 增量 81）。
- **仍为 ad-hoc 签名、未公证**：无 Apple Developer ID 证书/secrets；首次需用户放行一次（非静默安装）；未来可接 Developer ID + notarize；v0.2.6 及更早外层 `.app` 未完整签名（`xattr` 或升级 v0.2.7）。
- **文档/版本**：`RELEASE_NOTES_v0.2.7.md` **21,193B/21:37:24**、`ELECTRON.md` **170,566B/21:38:00**、`INSTALL.md` **140,549B/21:38:04**、`I18N_BACKEND.md` 13,746B、`UI_NOTES.md` 178,484B、`QA_REPORT.md` **361,351B/21:17:14**（§0.3j；§0.3k 发布验收定稿 379,310B/21:41:15）、report **987,832B/21:17:20**（1433/1433、41 图、quality 37/41）、timings **66,457B/21:17:14**、`REVIEW.md`（第十三部分 21:18 本地候选通过 + 发布通过待签署二）；README/README.en（**165 行；20,177B/20,803B**；含官网链接 L20/L30；20 缩略图+41 图；link 0；QA 验收时点 162 行/19,910B，post-freeze 备注）、QS（Q38/Q39/1.1 首次打开说明）、PRODUCT（本节/§8.4/§8.5/§10.x）、ACC（V49 ☑）；**已发布（**v0.2.7 已发布（2026-12-30，Release v0.2.7；tag `v0.2.7`→`1bfbe2f`（annotated tag object `ce0559d2…`；父 `206f99e`）；CI run 52758659433 全绿（Windows 3m56s / macOS 7m08s / Publish 1m24s；含签名/DMG helper 校验步骤）；6 个 CI 附件；Latest；非 draft/pre；publishedAt 2026-12-30T13:30:05Z / 本地 21:30:05 +08:00；issue #1 open / `Refs #1`）**）**；**发布页（GitHub Pages）<https://naiteiy.github.io/music-cover/> 200**（`docs/index.html`+`docs/site/*`；线上验收：首页 57,512B、`site/site.css`/`site/site.js`/`site/icon.png`/`site/favicon.svg`/12 精选截图 200、0 控制台错误、无 404 资源；API 配额耗尽时下载按钮回退 `releases/latest`→Release v0.2.7；配额可用时注入 6 附件直链/SHA；官网链接 README.md L20/L30、README.en.md L20/L30）；**main=`8789abd`**；**main run 52765086397 success**（Windows 2m46s / macOS 8m36s；Publish skipped；tag/Release 未动）；发布后 docs 待 lead 统一 commit/push。

**P. v0.2.8（应用内更新/强制升级 + reveal/剪贴板修复；已发布 2027-01-02）验证**

> **验收结论：v0.2.8 已发布（2027-01-02，Release v0.2.8）PASS**——****QA §0.3l 定稿（`QA_REPORT.md` 401,706B/00:42:41（§0.3l L1067–L1112）；`ui_electron_report.json` 974,669B/00:41:59、1478/1478、0 failed、0 errors、43 图、shot_quality 39/43、`published_version=v0.2.8`、`version=0.2.8 PUBLISHED (2027-01-02)`；`qa_timings.json` 141,605B/00:41:59；run_updater_qa 6 组 ALL PASS、EN 弹窗 10/10 chrome 0 CJK、EN Settings 8/8 0 CJK、reveal/copy 独立 PASS、EN E2E 1449/1449、中文回归 v022_flow 1451/layout 1458/interact 1460/v023 1462/v024 1465/v025 1466、test_v028_updater 7/7、i18n static 12/12、assets 5/5、language 5/5、packaging 13/13、signing 18/18；3 个 P3）**；**QA §0.3m 发布验收定稿（`QA_REPORT.md` 401,706B/00:42:41（§0.3m L1113–L1150）；Release id 506668081/publishedAt 2027-01-01T16:34:03Z/本地 2027-01-02 00:34:03/Latest/6 附件 bytes+SHA=digest 6/6；CI 53165595678 success；tag→e70cc62；body=RN（编写时 8,402 chars/97 行=RN 13,198B 版；RN 终版 13,656B/00:40:51 回填后复核）；issue #1 OPEN/comments 2；README 165 行/43 图/6 SHA 6/6/link 0；真实 feed：手动检查「已是最新版本 v0.2.8」、模拟 0.2.7 强制弹窗真实 RN/资产 112.5MB/SHA fe455717…；真实 118MB 下载因本机 CDN 限速 ~30–43KB/s 未完成、Release 页 HTML 抓取超时（Contributors 未核）如实记录）**；REVIEW 第十四部分（本地候选 + 2027-01-02 发布通过（签署二））；Release v0.2.8（CI run 53165595678 全绿；6 个 CI 附件；Latest；publishedAt 2027-01-01T16:34:03Z / 本地 2027-01-02 00:34:03 +08:00；tag `v0.2.8`→`e70cc62`；issue #1 open / `Refs #1`）**；**v0.2.7（2026-12-30 发布）历史记录保留；v0.2.4 本地候选作废/历史**。范围：应用内更新（启动自动静默检测 / 设置「软件更新」手动检查 / 强制升级弹窗 / 更新日志 Markdown / 一键升级：下载→SHA-256→解压→版本+签名校验→helper 替换重启 / 无资产→打开发布页 / 失败重试 / 离线静默）；reveal（软链 workspace）+ copy_path（原生剪贴板三路回退）；版本 0.2.8；API 33=18+15；dist；回归与文档/发布。

- **更新器实现（QA §0.3l 通过）**：`electron/updater.js` 纯 Node 可单测；版本比较/资产选择/URL 白名单（api.github.com、github.com、objects.githubusercontent.com、release-assets.githubusercontent.com）/下载进度+空闲超时 90s/feed 超时 20s/SHA-256（GitHub `digest`）/macOS `ditto`+`Info.plist`+`codesign`/Windows 版本 best-effort/helper；日志 `<userData>/logs/update.log`；QA `run_updater_qa.py` 6 组 ALL PASS（含非 dry 全流程 0.2.7→0.2.8 helper 替换）；`unit_updater.js` 16 组 PASS。
- **UI/交互（QA §0.3l 通过）**：`UpdateModal.vue`（`update-modal`/`update-notes`/`update-error`/`update-primary`；不可关闭/Esc 无效；仅立即升级/退出应用；无资产→打开发布页；失败→重试/重新检查/退出）；设置「软件更新」卡（`settings-update`/`settings-check-update`；已最新/失败/发现新版状态）；`markdown.ts` 安全渲染（XSS 转义、仅 http(s) 链接）；EN 词典 `update.ts` 44 键（补 `下载更新包`/`安装更新` 2 键后 i18n static 12/12、0 unwrapped）。
- **修复（QA §0.3l 通过）**：`path_guard.js` realpath+词法双判（软链 workspace reveal=true、根外 false）；原生 `copy_text` + `clipboard.ts` 三路回退（复制路径/剪贴板一致）；`unit_path_guard`/`unit_clipboard`/`electron_reveal_copy` PASS。
- **版本/API（QA §0.3l 通过）**：0.2.8（package/web/config/lock/fallbacks/tests）；API **33 = 18 后端 + 15 原生**（`test_packaging`/`test_v021_assets` 5/5）；`test_macos_signing` 18 项（0.2.8 dmg/zip 待打包）；EN E2E/中文回归/`test_packaging` 0.2.8 包以 QA §0.3l 为准。
- **限制**：更新自 v0.2.8 起生效（旧版需手动装一次）；`setup.exe` 不用于自动替换；Linux 不支持；macOS 自动替换已实机（0.2.7→0.2.8 临时目标），Windows 仅 CI/静态（未实机）；离线/API 限流→启动静默、手动报错；无 `digest` 时跳过 SHA-256（`verified=false`）；强制弹窗不可跳过（退出后下次再弹）；仍 ad-hoc 未公证；**非阻塞小项（REVIEW V28a.6，不重建）**：EN 无桥接预览回退值仍显示 v0.2.7、`verified=false` 未显式提示、`run_updater_qa` case3 偶发时序。
- **文档/版本**：`RELEASE_NOTES_v0.2.8.md` **13,656B/00:40:51**、`ELECTRON.md` **176,730B/00:39:07**、`INSTALL.md` **142,819B/00:38:59**、README/README.en（**165 行/20,4xxB·20,8xxB**；CI 6 SHA 与 Release 6/6 一致；43 图；link 0）、QS（v0.2.8 变化/Q40–Q41/§12）、PRODUCT（本节/§8.4/§8.5/§10.x）、ACC（V50 ☑/V51 ☑ 发布验收）、`QA_REPORT.md`（`**QA §0.3l 定稿（`QA_REPORT.md` 401,706B/00:42:41（§0.3l L1067–L1112）；`ui_electron_report.json` 974,669B/00:41:59、1478/1478、0 failed、0 errors、43 图、shot_quality 39/43、`published_version=v0.2.8`、`version=0.2.8 PUBLISHED (2027-01-02)`；`qa_timings.json` 141,605B/00:41:59；run_updater_qa 6 组 ALL PASS、EN 弹窗 10/10 chrome 0 CJK、EN Settings 8/8 0 CJK、reveal/copy 独立 PASS、EN E2E 1449/1449、中文回归 v022_flow 1451/layout 1458/interact 1460/v023 1462/v024 1465/v025 1466、test_v028_updater 7/7、i18n static 12/12、assets 5/5、language 5/5、packaging 13/13、signing 18/18；3 个 P3）**；**QA §0.3m 发布验收定稿（`QA_REPORT.md` 401,706B/00:42:41（§0.3m L1113–L1150）；Release id 506668081/publishedAt 2027-01-01T16:34:03Z/本地 2027-01-02 00:34:03/Latest/6 附件 bytes+SHA=digest 6/6；CI 53165595678 success；tag→e70cc62；body=RN（编写时 8,402 chars/97 行=RN 13,198B 版；RN 终版 13,656B/00:40:51 回填后复核）；issue #1 OPEN/comments 2；README 165 行/43 图/6 SHA 6/6/link 0；真实 feed：手动检查「已是最新版本 v0.2.8」、模拟 0.2.7 强制弹窗真实 RN/资产 112.5MB/SHA fe455717…；真实 118MB 下载因本机 CDN 限速 ~30–43KB/s 未完成、Release 页 HTML 抓取超时（Contributors 未核）如实记录）**`）、`REVIEW.md`（`REVIEW 第十四部分（本地候选 + 2027-01-02 发布通过（签署二））`）；**已发布（**v0.2.8 已发布（2027-01-02，Release v0.2.8；tag `v0.2.8`→`e70cc62`（annotated tag object `9ed0c9ae…`）；CI run 53165595678 全绿（Windows 3m29s / macOS 8m25s / Publish 39s）；6 个 CI 附件；Latest；非 draft/pre；publishedAt 2027-01-01T16:34:03Z / 本地 2027-01-02 00:34:03 +08:00；issue #1 open / `Refs #1`）**）**；发布后 docs 待 lead/infra 统一 commit/push。



### 9.2 v0.1 历史与已修复问题（精简）

**v0.1 结论**：QA 独立测试全模块 PASS（A 5/5、B 5/5、C 5/5、D 6/6、E 4/4、F 6/6、G 12/12、I 6/6；UI 52/52 + 19 步流程 + 12 截图）；未见遗留 P0/P1；PM 实测覆盖导入/分离/多人声/混音/RVC/训练/设置/启动竞态等（详见 v0.1 `docs/PRODUCT.md` 备份与 `docs/QA_REPORT.md` v0.1 历史基线）。

**已修复的关键问题（v0.1 期间，已在 v0.2 沿用/回归）**

| 编号 | 级别 | 问题 | 处置 |
|---|---|---|---|
| PM-01 / Q-03 | P1 | 启动竞态：桥接 API 未注入完成即调 `get_state` → 首屏「无法读取工作区状态/重试读取」 | 前端检查方法就绪 + 等桥接事件 + 兜底；v0.2 Electron 桥接需保证同场景（`window.musicCover.api` 就绪/后端未连接时加载态/重试） |
| PM-02 | P1 | 多人声聚类默认阈值 0.5 把 2 位歌手拆成 4 个说话人 | 默认阈值调为 0.75；合成 100s 复测 2 speakers + chorus（9.47s/30s）；重叠召回有限写入限制 |
| PM-03 / Q-08 | P1（环境） | Apple Silicon 上两个独立进程并行 RVC 训练/推理会挂死；并发下转换/试听明显变慢 | 应用内 HEAVY 串行 + 单实例；文档/界面约束；跨实例并发风险保留 |
| Q-02 | P0（测试期） | Applio `--save-every-weights` 是 `default=True` flag，显式传参反变 False → 无每轮保存点 | 训练不传该 flag（默认每轮保存）；10 epochs→5e/10e 保存点复测 |
| Q-01 / PM-08 | P2 | `engines.diarization.ok` 仅看 sherpa 导入，模型缺失仍 true | 改为 `is_available()` + 原因；与 deps/UI 一致 |
| Q-04 / Q-05 / Q-06 | P1 | 路径穿越/运行中删除、上传文件名/缓存陈旧、下载失败被当成功 | 校验/containment/运行中拒绝/缓存按 mtime-size-inode/失败抛错；QA 复测 |
| PM-10 | P2 | 训练失败保留保存点时 `incomplete` 前端未展示徽标 | 后端已透出 `incomplete`；v0.2 模型列表建议显示「未完成」徽标（未完成项） |
| PM-04 | P2 | v0.1 RVC 页无保存点试听入口（需去训练页） | **v0.2 已解决**：项目「音色」阶段与工具「音色转换」均提供保存点试听/生成/设为当前（PM 只读走查 + QA flow 140/140） |
| PM-16 | P2 | 训练收尾（索引/试听生成）约 10–15s 缺「收尾中」提示，期间点「设为当前」被 busy 守卫拒绝 | v0.2：ModelLibrary 对无可用保存点模型有「无可用保存点」提示；训练收尾细粒度提示未单测（QA 训练/回归通过）；沿用建议（P2） |
| PM-17 | P2 | 训练前未展示预计磁盘占用 | 建议训练设置区显示预计占用（约 350MB+ 模型 + 训练集） |
| 其他 P2 | — | mp3 未用 ID3 命名、删除当前项目不自动切下一个、Swift 预留资源、训练集保留/手动清理、单声道 -3 dB 上混约定、导出限幅/削波提示、时长显示精度 | 已写入 v0.1 文档并沿用；部分在 v0.2 继续跟踪 |

**v0.1 保留的有价值结论（v0.2 沿用）**：全曲 4′40″ 默认分离 170.6s；4′40″ 转换 96s、90s 转换 17.5s；训练 90s/10 轮≈3′25″（每轮≈16s）；导出 0.1–0.5s；混音导出 = 伴奏 + 0.707×转换轨（误差 0.0002，预览同口径）；中间产物清理与数据集保留策略；多人声合成/拼接实测（见 8.1）；版权/合规口径。

### 9.3 后续建议（v0.2 及以后）

- **P1（v0.2 实测后确认）**：Electron 桥接就绪/后端未连接/后端崩溃恢复的加载与重试（对照 v0.1 PM-01）；运行环境安装完成后重新连接 Python/重启提示；首启引导可读性；工具页临时会话清理范围与文案；保存点试听/设为当前在项目页与工具页的联动；Windows 自绘窗口按钮；真实对唱素材验证多人声。
- **P2（v0.2 实测新增）**：PM-V2-01 不存在项目面包屑；PM-V2-02 「引擎就绪」title 与 FFmpeg 可选文案；PM-V2-03 无头 resize 截图时序（测试注意）；PM-V2-04 关窗确认提示措辞（已改文档）；QA-V2-01 `.pd-cover-fmt` 字号（已修复并复核 11px）；另保留：`incomplete` 徽标、训练收尾提示、预计磁盘、导出峰值提示、mp3 标签命名、工具页最近结果管理。
- **v0.2.1 已验收/残留（记录）**：QA_REPORT §0.1 **PASS**（517/517、21 图；`test_v021` 5/5、`test_v021_assets` 5/5、`v021_flow` 60/60、`test_packaging` 13/13、`v02_import_model` 4/4、`v02_visual` 7/7、rvc 定向 PASS）；残留：v0.2 长回归链未在 v0.2.1 重跑（沿用基线）、rvc full selftest 另报、去电音主观/未盲测、About 面板未截图、`03/04/07/09/10/15/18` 沿用 v0.2.0 图（页脚）、dev 菜单栏/Dock 仍 Electron（打包 app 为 MusicCover Studio，已文档化）+ 后续去电音增强（`uv-mel-residual-repair`，见 DE_ELECTRIC §3）等。
- **v0.2.2 记录（已实现与验证；详见 §9.1 H/I、`QA_REPORT.md` v0.2.2 与 `REVIEW.md` v0.2.2；底栏 68px 单行 + 横向轨道行后重打包/重拍）**：波形拖动（拖动语义/键盘/aria/单例/混音 seek）；透亮度/干湿度（范围/默认/步进/重置/实时与导出同配方/尾部截断/默认逐位一致/非 AI 修复的边界与主观性）；布局重做（子页签/底栏/等高卡片/1280×800 与 1440×920/无横向滚动）；声像/电平同律修复（P1）；截图 01–26 已按最终 dist 重拍/新增；v0.2 长回归链与 rvc full selftest 若未在 v0.2.2 窗口重跑则沿用基线/另报；性能（湿混响/高架：3 分钟立体声导出 1.03 s，DSP 0.66 s）。
- **v0.2.3 已发布（2026-12-29，Release v0.2.3；v0.2.3b = 10 段 EQ 按钮/面板 + issue #1 修复；详见 `QA_REPORT.md` §0.3/§0.3b/§0.3c、`REVIEW.md` 第六/七部分、`DE_FAKE.md`、`MIXER_DSP.md` §10、`ISSUE1_FIX.md`）**：项目页进度合并（单一可点击阶段进度、删除三卡）；Master/主音量上移；**每轨「EQ」按钮 → 10 段图示均衡器浮层面板**（32…16k Hz、peaking Q=1.41、±12 dB 步 0.5、清晰去闷 bands `[0,0,-1,-2,-1.5,-0.5,+1,+3,+2.5,+2]`+透亮 +1.5+干湿 12%、重置 EQ、完成/关闭、`eq_bands_db`、日志 `EQ 10段`；旧 3 段作废）；「特效」仅声像/透亮度/干湿度；底栏精简（≤3）；`de_muffle` 清晰人声与自然/清晰预设、假感排查表/训练建议/边界；版本 0.2.3 本地候选、未发布；不 push/tag/Release。
- **后续规划**：训练 32k/48k 与 swift/crepe；真实合唱声部拆分（若技术可行）；多轨剪辑/效果器；去电音后续可选增强（如 uv-mel-residual-repair，见 DE_ELECTRIC §3）；Linux 官方支持；自动更新。

---

## 10. 附录

### 10.1 术语表

| 术语 | 含义 |
|---|---|
| 项目（Project） | 一首歌的持久制作单元：原曲、stems、转换轨、项目导出、project.json |
| 临时项目（ephemeral） | 工具·分离台内部承载临时分离结果的项目；不进项目列表；设置页可清理 |
| 独立工具 | 不依赖项目的四个页面：分离台/音色转换/人声训练/混音台 |
| 工具会话 | 工具页的临时状态（localStorage 记忆 + workspace 内临时文件/输出） |
| 运行环境 | Python 依赖 + UVR + Applio +（可选）sherpa-onnx + FFmpeg；由 `run_setup`/安装脚本安装（v0.2.3 起同时自动下载缺失模型；模型失败非致命） |
| 缺失依赖 | 模型/预训练/离线模型等资源（`deps`；约 1.5GB；RVC 预训练约 780MB）；设置页提示框「一键下载缺失依赖（约 X MB）」/「缺失依赖」区一键下载；v0.2.3 支持重试/断点续传/国内镜像 |
| 一键下载缺失依赖（约 X MB） | 设置页提示框 `settings-warning` 内主按钮（`settings-warning-download`；v0.2.3）；X=全部缺失合计；与「缺失依赖」区同源；下载中禁用；无缺失不显示 |
| 专辑封面（v0.2.4 并入 v0.2.5 本地候选阶段） | 仅从歌曲内嵌读取（MP3 ID3 APIC/FLAC PICTURE/M4A covr；NCM 解密后）；front cover 优先；≤8MB；JPEG/PNG/WebP；不联网抓取；无/损坏→不显示不占位；项目流程页头部约 84×84；列表卡片本轮不显示 |
| 混音台左列 4 行（v0.2.4 并入；v0.2.5 更新） | head / meta / 音量行 / 操作行（特效+EQ+重置）；行高 122；按钮 26/gap 7；**v0.2.5：左列 192/197（clamp 192–212；≤1120 184–204）、波形 786/941**；Master 同宽同高+导出摘要 |
| 左列再收窄（v0.2.5） | `clamp(192px,17%,212px)`（1280≈192 / 1440≈197；≤1120 184–204）→ 波形约 786/941；4 行/行高 122/Master 同宽同高；head 名称省略+title、按钮不重叠、5 轨/无横滚 |
| 国内镜像（hf-mirror / ModelScope） | 下载回退源：hf-mirror（1 次）→ ModelScope（2 次）→ HuggingFace（2 次）；RVC 预训练 ModelScope 镜像（contentvec 189MB 输出等价、rmvpe/f0G40k/f0D40k 逐位一致、fcpe 兼容回退）；日志注明来源 |
| 顶栏工具栏 | 自绘标题栏（Logic 控制栏风格，44–48px 实色）：品牌/面包屑/新建项目/任务中心/引擎胶囊/窗口按钮 |
| Logic Pro 风格 | v0.2 改版后的视觉方向：中性深灰、扁平面板、单一 Logic 蓝 `#4DA3FF`、系统字体、紧凑专业；无渐变/毛玻璃/霓虹（见 3.9） |
| 轨道行（Track Row，v0.2.2b/d；v0.2.5 收窄） | 混音台每条音轨**一行**（替代 v0.2 竖向通道条）：v0.2.4 起 4 行（head/meta/音量行/操作行）；左列 **v0.2.5：`clamp(192px,17%,212px)`（1280≈192/1440≈197；≤1120 184–204）**（v0.2.2–v0.2.4 为 232–268 历史）=色点+轨道名+kind/状态徽标 + M/S/试听/删除 + 子标题 + 响度水平滑块（**-24…+24 dB 步 0.5、0 dB 居中**；旧 -60…+6 历史）+「特效」按钮（icon+「特效」+caret；默认折叠；非默认小圆点；摘要 title/aria 与展开面板）+ 紧凑重置（约 33×24）；右列=横向长波形（高 52；1280≈746/1440≈895）；行高 88（展开 194）；Master 横向行；见 4.8/5.3 |
| 特效下拉（FX，v0.2.2b；v0.2.3b 仅三控件） | 每轨左列的「特效」按钮；默认折叠不渲染面板；展开后含 声像（-1…+1）、透亮度（-12…+12 dB 步 0.5）、干湿度（0–100% 步 1）；同一时间只展开一轨；非默认时按钮显示摘要；**v0.2.3b：面板不再含 EQ；10 段 EQ 在「EQ」按钮浮层面板；EQ 非零时「特效」摘要/title 也并入 `EQ 10段 …`** |
| 应用内更新 / 强制升级 / 更新日志（v0.2.8，已发布） | 启动约 1.2s 静默检测 GitHub `releases/latest`；设置 → 软件更新手动检查；`latest > current` 正式 Release → 强制弹窗（不可跳过，可退出应用）；一键升级：下载平台 zip→SHA-256→解压→版本/签名校验→helper 替换并重启；日志 `<userData>/logs/update.log`；无平台资产→打开发布页；更新自 v0.2.8 起生效（旧版需手动装一次） |
| 首次打开/放行（v0.2.7） | **ad-hoc 深度签名**（`codesign --verify --deep --strict` 通过；`Identifier=com.naiteiy.musiccover`、`Signature=adhoc`、Sealed Resources）修复「已损坏」；首次提示「无法验证开发者/Apple 无法验证」→ **系统设置 → 隐私与安全性 → 仍要打开**；DMG 内 `Open MusicCover Studio.command`（复制/清 quarantine/打开）与 `FIRST LAUNCH.txt`；终端 `xattr -dr com.apple.quarantine "/Applications/MusicCover Studio.app"`；**未做 Developer ID/公证**（首次需放行一次，非静默安装；未来可接） |

| 界面语言（v0.2.6） | 设置 → 界面语言（`settings-language`）：简体中文（默认）/ English；`settings.language`（`zh`/`en`，默认 `zh`）写入 `workspace/settings.json`；切换保存并刷新、重启保持；`mc.uiLang` 仅首屏缓存；`<html lang>` 同步；覆盖/不译/限制见 `docs/I18N.md` |
| 响度（Loudness，v0.2.2b；v0.2.5 改 ±24） | 每轨水平滑块 **-24…+24 dB、步 0.5、默认 0 dB 居中**（`gain_db`；v0.2.2b–v0.2.4 为 -60…+6 历史）；Master 主音量同范围；替代旧竖推子；`mixer-volume`/`master-volume`；+24≈15.85×、-24≈0.063×；大幅提升可能削波 |
| 音量滑块 ±24 / 0 dB 居中（v0.2.5） | 响度/主音量 `min=-24/max=24/step=0.5`、默认 0 dB 位于正中；**中点填充**（0→thumb 高亮，正向右/负向左）+ **中心 0 dB 刻度**；后端 `GAIN_LIMIT(-80,24)` 接受 +24；硬限幅 ±1 + 削波警告（无自动限幅/归一化）；默认 0 dB 导出逐位一致 |
| 面包屑 | 当前页/阶段路径（项目 / 歌名 / 阶段；工具 / 名称） |
| 任务中心 | 顶栏任务浮层：运行中角标、最近任务、进度/阶段/日志 |
| 引擎胶囊 | 顶栏运行环境状态指示（全部就绪/缺依赖/未就绪），点击去设置 |
| 保存点（checkpoint） | 训练每 N 轮保存的可推理权重；每个可试听（12s）；「设为当前」决定默认；导入模型的每个 `.pth` 也是一个保存点 |
| 导入模型 | 通过应用内「导入模型」把用户自己的 RVC 模型（`.pth` 可多个 + 可选 `.index` + 可选参考音频）加入模型库；同名不可覆盖；仅本人/已授权模型 |
| 转换轨（converted） | RVC 转换后的人声轨（项目内）或工具转换输出 wav（工具页）；**v0.2.1 起以音色名（模型名）命名/显示** |
| 音色名 | 模型名（如 `test01`）；v0.2.1 起转换轨/结果的主标题；源于 `model_label`；旧数据含 `→` 取箭头后音色名，回退 `model_id`/「转换轨」 |
| 去电音（`de_electric`） | v0.2.1 可选后处理：长 S/SH 擦音高频用原始输入气声替换（sibilant transplant，MIT RVC_natural），只修这类电音；API 默认 false、UI 默认开启；见 `docs/DE_ELECTRIC.md` |
| 自然（少电音）预设 | 一键 `rmvpe` + `index_rate 0.5` + `protect 0.33`（v0.2.3 起；0.5=关闭保护）+ 变调 0；可再手动微调 |
| 合唱/重叠轨 | 多人声分轨中同时发声的片段；可保留或整体换音色 |
| 试听（preview） | 保存点 12s mp3；或源/转换/混音轨的预览（mp3 base64 + peaks） |
| 主增益/独奏/静音/声像 | 混音参数；solo 时非 solo 轨按静音导出 |
| 中间产物 | 分离/训练过程中的临时文件，自动清理；只保留最终结果 |
| MPS | Apple Silicon GPU 加速；并发训练/推理会挂死（见 8.5） |

| 10 段图示均衡器（v0.2.3b） | 每轨「EQ」按钮 → 10 段浮层面板：32/64/125/250/500/1k/2k/4k/8k/16k Hz，每段 peaking Q=1.41，±12 dB 步 0.5，竖直滑块，实时；`完成`/Esc/点遮罩关闭；导出字段 `eq_bands_db`（10 元）；旧 `eq_low_db/mid_db/high_db` 作废 |
| 清晰去闷（v0.2.3b） | 10 段 EQ 一键预设：bands `[0, 0, -1, -2, -1.5, -0.5, +1, +3, +2.5, +2]` dB（125Hz −1/250 −2/500 −1.5/1k −0.5/2k +1/4k +3/8k +2.5/16k +2）+ 透亮度 +1.5 dB + 干湿度 12%；可继续手调 |
| 清晰人声 `de_muffle`（v0.2.3） | 转换后的确定性四段 EQ（70 Hz 高通/250 −2.5/3500 +3.0/9000 +2.5）；默认开、可关；不改语速/音高/时长；不是 AI 音质修复 |
| “假感”/“闷”（v0.2.3） | AI 翻唱听起来电音/发闷/干瘪/机械/假空间等综合听感问题；成因与排查见 `docs/DE_FAKE.md`；模型与训练数据是第一因素 |
| 自然（少电音）/清晰（去闷）预设（v0.2.3） | 转换预置：自然=protect 0.33/index 0.5/rmvpe/原调/去电音开；清晰=protect 0.33/index 0.6/rmvpe/原调/去电音开/清晰人声开 |

### 10.2 与契约的对应关系

| 本文档 | 依据 |
|---|---|
| 1.3/1.4/3.1–3.3 | CONTRACT_V2 §1/§3（架构、导航、顶栏、路由） |
| 3.5/4.9/5.5 | CONTRACT_V2 §2（runtime_info/run_setup/setup_status）、§4（Python 探测/路径/打包/首启） |
| 4.3/4.4/4.5–4.8 | CONTRACT_V2 §3.3–§3.5（新建项目/项目详情/工具页） |
| 5.1 | CONTRACT §4 separate、§3 Stem、CONTRACT_V2 §5（ephemeral） |
| 5.2 | CONTRACT §4 convert/train/preview_checkpoints、§3 Model、CONTRACT_V2 §5（convert_file/train files/import_model/preview path）、§6.5（导入模型）、§6.7（去电音/音色命名） |
| 4.4/4.6/4.8/5.2/8.3（v0.2.1） | CONTRACT_V2 §6.7（去电音）、§6.6（应用名/图标）、`docs/DE_ELECTRIC.md`（调研/原理/限制） |
| 5.3 | CONTRACT §4 export_mix、CONTRACT_V2 §5（files 模式） |
| 3.4/6.3 | CONTRACT_V2 §3.5、§5（cleanup_tool_projects/audio_file） |
| 第 8 节 | CONTRACT §4/§8、CONTRACT_V2 §6/§7 |
| 3.2/3.9/4.8/5.3 | CONTRACT_V2 §6（Logic 风格颜色/字体/顶栏/通道条混音台/图标；用户要求改版）；§6.6（v0.2.1 极简图标/应用名） |
| 4.8/5.3/5.6/10.1（v0.2.2b 二轮反馈） | 用户二轮反馈（底栏 68px 单行/主按钮 42px/次按钮 36px；混音台横向轨道行/左响度/特效下拉默认折叠/Master 行）+ `docs/UI_NOTES.md` v0.2.2b（`mixer-volume`/`mixer-fx-toggle`/`mixer-fx-panel`/`mixer-pan`/`master-row`/`master-volume` 等）+ `tests/electron_v022_*` |
| 3.10/3.11/4.4/4.6/4.8/5.6/8.4（v0.2.2） | CONTRACT_V2 §8（8.1 波形拖动、8.2 透亮度/干湿度 DSP、8.3 子页签+底栏+等高卡片、8.4 兼容/版本）、`docs/MIXER_DSP.md`、`docs/UI_NOTES.md` v0.2.2（A–F：波形/透亮度·干湿度/pan 同律/IR/导出/子页签+底栏/testid）、`tests/electron_v022_interact.js`/`tests/electron_v022_layout.js`/`tests/test_v022_dsp.py`、`docs/QA_REPORT.md` v0.2.2 |

| v0.2.8 已发布（2027-01-02；应用内更新/强制升级 + reveal/剪贴板修复；QA §0.3l/§0.3m；REVIEW 第十四部分发布通过） | 无 CONTRACT 新节（安装/分发 + 应用内更新增强）；`RELEASE_NOTES_v0.2.8.md`、`ELECTRON.md` §5.8、`INSTALL.md` §5.5 | 1、4.2、8.4、8.5、9.1 P、10.1；README/README.en/QS/RELEASE_NOTES_v0.2.8/ACCEPTANCE |
| v0.2.7 已发布（2026-12-30；安装体验修复：ad-hoc 深度签名/首次放行/DMG 辅助/CI 校验；QA §0.3j/§0.3k；REVIEW 第十三部分发布通过） | CONTRACT_V2 §12/§13 之外的安装/分发修复（无 CONTRACT 新节）；`RELEASE_NOTES_v0.2.7.md`、`ELECTRON.md`、`INSTALL.md` | 1、8.4、8.5、9.1 O、10.1；README/README.en/QS/RELEASE_NOTES_v0.2.7/ACCEPTANCE |

| v0.2.6 已发布（2026-12-30；界面英文选项；QA §0.3h/§0.3i；REVIEW 第十二部分发布通过） | CONTRACT_V2 §13（13.1 语言选项与持久化、13.2 英文覆盖、13.3 测试/文档/发布）；`docs/I18N.md` | 1、4.2、4.8、5.3、8.4、8.5、9.1 N、10.1；README/README.en/RELEASE_NOTES_v0.2.6/QS/PRODUCT/ACCEPTANCE |
| v0.2.5 已发布（2026-12-30；左列 192/197、波形 786/941、音量 ±24 0 dB 居中；QA §0.3f/§0.3g、REVIEW 第十/十一部分） | CONTRACT_V2 §12（§12.1 左列再收窄、§12.2 音量滑块 ±24/0 居中） | 4.8、5.3、5.6、8.4、8.5、9.1 M、10.1；README（精简）/QUICKSTART/PRODUCT/ACCEPTANCE/RELEASE_NOTES_v0.2.5/MIXER_DSP/UI_NOTES/ELECTRON/INSTALL | `QA_REPORT.md` §0.3f、`REVIEW.md` 第十部分、`RELEASE_NOTES_v0.2.5.md`；**本地候选未发布；当时已发布 v0.2.3（历史）；v0.2.4 本地候选作废/历史** |
| v0.2.4 本地候选（历史；已并入 v0.2.5；专辑封面/项目页按钮/混音台左列；QA §0.3e 定稿、REVIEW 第九部分通过） | CONTRACT_V2 §11（§11.1 封面、§11.2 项目页按钮、§11.3 混音台左列、§11.4 版本与纪律） | 4.2、4.4、4.8、5.3、5.4、8.4、8.5、9.1 L、10.1；README（精简）/QUICKSTART/ACCEPTANCE/RELEASE_NOTES_v0.2.4/UI_NOTES/ELECTRON/INSTALL/COVER_IMPL | `RELEASE_NOTES_v0.2.4.md`、`COVER_IMPL.md`、`QA_REPORT.md` §0.3e、`REVIEW.md` 第九部分；**本地候选未发布；当时已发布 v0.2.3（历史）** |
| v0.2.3 正式发布（CI/6 附件/Release/冒烟/issue #1 open） | 用户授权发布；CONTRACT_V2 §9.5/§10；[RELEASE_NOTES_v0.2.3.md](RELEASE_NOTES_v0.2.3.md)；`REVIEW.md` 第八部分 | 8.5、9.1 J/K、10.3；README/QS/ACCEPTANCE V29/V35 | Release v0.2.3、CI run 52429843988、`RELEASE_NOTES_v0.2.3.md`、`QA_REPORT.md` §0.3c+§0.3d、`REVIEW.md` 第六/七/八部分 |
| v0.2.3 issue #1 修复（已随 v0.2.3 发布；issue 保持 open 待反馈；安装含模型/一键下载/国内镜像/续传） | CONTRACT_V2 §10（§10.1 安装含模型、§10.2 提示框一键下载、§10.3 下载鲁棒性/镜像、§10.4 测试与验收、发布纪律） | 1.x、3.5、3.6、4.9、5.5、8.4、8.5、9.1 K、10.1；README/QUICKSTART（Q6–Q10b）/INSTALL/RELEASE_NOTES_v0.2.3 | [`ISSUE1_FIX.md`](ISSUE1_FIX.md)、[INSTALL.md](INSTALL.md)、`QA_REPORT.md` §0.3c、`REVIEW.md` 第七部分；**本地候选未发布** |
| v0.2.3b（已随 v0.2.3 发布；进度合并/主音量上移/**10 段 EQ 按钮/面板**/de_muffle/底栏精简） | CONTRACT_V2 §9（§9.1 进度、§9.2 主音量、§9.3 10 段 EQ（v0.2.3b）、§9.4 假感/de_muffle、§9.5 发布纪律） | 3.12、4.4、4.6、4.8、5.2、5.3、5.6、5.7、8.3、8.4、8.5、9.1 J、10.1 | `DE_FAKE.md`、`MIXER_DSP.md`、`QA_REPORT.md` §0.3b、`REVIEW.md` v0.2.3b；**本地候选未发布** |

### 10.3 修订记录

| 版本 | 日期 | 变更 | 作者 |
|---|---|---|---|
| v0.1 | 2026-12-27 | 初版（pywebview 六页签）；含完整实测/问题清单/验收映射 | PM |
| v0.2-draft | 2026-12-27 | 按 CONTRACT_V2 重写：Electron 外壳/自绘顶栏/项目与独立工具/首页/项目列表/新建项目/项目详情三阶段/4 工具页/设置/首启运行环境引导/工具临时会话；删除 pywebview/六页签/顶部项目选择器；v0.1 实测精简为 §9.2 | PM |
| v0.2-draft2 | 2026-12-27 | 按用户反馈改版为 **Apple Logic Pro 风格**（中性深灰/扁平/单一 Logic 蓝/系统字体/最小 11px/固定 100% 缩放/通道条混音台/新图标；无渐变/毛玻璃/霓虹）；新增 3.9 视觉与字体规范、4.8 通道条、模型导入（3 入口/import_model/5.2/8.3）；截图待 Logic 风格重拍 | PM |
| v0.2-rc | 2026-12-27 | 补录 §9.1：PM 只读走查（12 页截图）、字体/缩放/1280×800 审计、PM-V2-01/02/03、QA-V2-01；按实际 UI 文案校准（引擎就绪/创建项目并开始分离/导入模型等）；对齐 QA 最终截图清单 01–18 | PM |
| v0.2-rc2 | 2026-12-27 | 补录 §9.1 D 轻量真实流程（MP3/NCM 建项目→项目详情→删除、`.pd-cover-fmt` 11px 复核、`import_model` 9 项 API 实测、NCM 元数据命名）；修正 NCM 回填口径（歌名/元数据）；更新 QA-V2-01 状态 | PM |
| v0.2-rc3 | 2026-12-27 | 补录 §9.1 D2（H1 前两段：自动分离 20.2s + test01 转换，真实 UI/文件/时序；混音前中止配合 QA 串行）、E 首启 `--no-python`；更新 E 未跑项（由 QA flow/回归 + devmgr 独立链路覆盖）；同步 rvc 最终口径（convert_file 命名/返回、train files、import_model 参考/命名/HEAVY）、cleanup 范围、PM-V2-04 关窗措辞、dmg/zip/app 与退出码；revision/验收/文档对齐 | PM |
| v0.2 | 2026-12-27 | 终稿：QA_REPORT v0.2（110,593B，0 占位符）**PASS**——UI 434/434、`test_packaging` 13/13、`v02_visual` 7/7、v0.1 回归全 PASS（separate 5/5、convert 6/6、training 4/4、mixer 6/6、robustness 12/12；回归链 745.8s）；最终截图 01–18 定稿、旧图归档；最终 dist `BiTXgRsq` + dmg/zip hashes 入档；补 QA flow 434/434、H1 前两段、首启、import_model/字体/缩放证据；PM 证据路径与不入库说明；遗留 P2 与未验证项随 QA/REVIEW 声明 | PM |
| **v0.2.8 正式发布（2027-01-02）** | 2027-01-02 | 用户要求发布并新增应用内更新/一键强制升级：① 应用内更新（启动静默检测/设置软件更新手动检查/强制升级弹窗（不可跳过、可退出）/更新日志 Markdown/一键升级（下载→SHA-256→解压→版本+签名校验→helper 替换重启）/无资产→发布页/失败重试/离线静默/`<userData>/logs/update.log`）；② 修复软链 workspace reveal + 打包 Electron copy_path；③ 版本 0.2.8、API 33=18+15、dist 重建；④ 测试 `unit_updater`（16 组）/`unit_markdown`/`unit_path_guard`/`unit_clipboard`/`run_updater_qa.py`（6 组）/`electron_updater_*`；⑤ 文档/QA §0.3l/§0.3m/REVIEW 第十四部分；**已发布（2027-01-02；Release v0.2.8；CI 53165595678；6 附件；Latest；publishedAt 2027-01-01T16:34:03Z / 本地 2027-01-02 00:34:03）；QA §0.3l/§0.3m 已落盘；REVIEW 第十四部分随后落盘；v0.2.7 历史保留、v0.2.4 作废历史** | PM |
| **v0.2.7 发布（历史，2026-12-30）** | 2026-12-30 | 用户反馈 v0.2.6 macOS 下载后「已损坏，无法移到废纸篓」（根因：外层 `.app` 未完整签名）：① `afterPack` 深度 ad-hoc 签名（`codesign --verify --deep --strict`；`Identifier=com.naiteiy.musiccover`、`Signature=adhoc`、Sealed Resources）；② 首次打开不再「已损坏」→ 系统设置 → 隐私与安全性 → 仍要打开（用户实机确认）；③ DMG 内置 `Open MusicCover Studio.command`（安装/升级+清 quarantine+打开；旧版运行中提示先退出、数据保留）+ `FIRST LAUNCH.txt`（双语）；④ `xattr` 终端备选；⑤ `PYTHONDONTWRITEBYTECODE=1` + `sys.dont_write_bytecode=True` 首启不写 `__pycache__`（保持封签）；⑥ CI/make_dmg 签名校验 + `tests/test_macos_signing.py`（18 项）；⑦ 版本 0.2.7；**无 UI 功能变化**（i18n/41 图沿用；`12-setup-firstrun` 重拍 214,986B/21:14:29）；仍为 ad-hoc 未公证（首次放行一次；未来可接 Developer ID+notarize）；**已发布：Release v0.2.7（`MusicCover Studio v0.2.7`；id 503972451；publishedAt 2026-12-30T13:30:05Z / 本地 21:30:05；6 个 CI 附件；Latest；非 draft/pre；tag `v0.2.7`→`1bfbe2f`；CI run 52758659433 全绿；更新日志=RN_v0.2.7 正式版；issue #1 open/`Refs #1`）**；QA §0.3j（1433/1433、41 图）+ ****QA §0.3k 发布验收定稿（`QA_REPORT.md` 379,310B/21:41:15（§0.3k L1015–L1063）；`ui_electron_report.json` 1,084,234B/21:41:11、1444/1444、0 failed、0 errors、41 图、shot_quality 37/41、`published_version=v0.2.7`；`qa_timings.json` 147,180B/21:41:03；Release body=更新日志 14,367 字符/92 行（`strip()`==RN 21,193B/21:37:24 版）、Contributors 无区块/0 mention、issue #1 OPEN/comments 2；README 加官网链接后 **165 行/20,177B**（EN 165 行/20,803B；官网链接 L20/L30；QA 验收时点 162 行/19,910B/EN 20,557B，post-freeze 备注）、链接 0、41 图；QA 独立抽样 arm64 DMG 完整下载 sha=digest/挂载/首启/EN 两阶段）****；REVIEW 第十三部分 2026-12-30 21:18 本地候选通过 + 2026-12-30 21:40 发布通过（签署二）；v0.2.6 历史保留；v0.2.4 本地候选作废/历史 | PM |

| **v0.2.6 发布（历史，2026-12-30）** | 2026-12-30 | 用户要求「应用页面提供英文选项；改完测完后发布 0.2.6」：① 界面语言设置（默认简体中文；设置 → 界面语言可选 English；`settings.language` 持久化；切换保存+刷新+重启保持；`<html lang>`；`mc.uiLang` 缓存）；② 全站英文（页面/组件/属性/弹窗/toast/空态/错误 + 后端可见消息 `tm()`）；③ 不译/限制 7 条（原始 `job.log`/setup 输出、复合错误内层、极低频内部错误、用户数据/技术名、macOS 原生菜单保持中文、英文长文案高度略增/长标签省略、`≤1120`/`≤900` mock）；④ 英文 1280/1440 布局；默认 zh 零回归；⑤ 测试/文档：QA §0.3h（1352/1352、41 图、quality 37/41；EN E2E 167/167、0 CJK；中文回归全 PASS）、QA §0.3i 发布验收、REVIEW 第十二部分发布通过、中英 README、`RELEASE_NOTES_v0.2.6.md`、QS/P/A；**已发布：Release v0.2.6（`MusicCover Studio v0.2.6`；id 503646577；publishedAt 2026-12-30T08:42:16Z / 本地 16:42:16；6 个 CI 附件；Latest；非 draft/pre；tag `v0.2.6`→`e72fb89`；CI run 52712337146 全绿；更新日志=RN_v0.2.6 正式版；issue #1 open/`Refs #1`）**；v0.2.5 历史保留；v0.2.4 本地候选作废/历史 | PM |
| **v0.2.5 发布（历史，2026-12-30）** | 2026-12-30 | 用户明确授权发布（**带更新日志、README 保持精简**）：Release **v0.2.5**（`MusicCover Studio v0.2.5`；publishedAt 2026-12-30T02:18:47Z / 本地 10:18:47 +08:00；**6 个 CI 附件**；Release **Latest**；非 draft/pre；tag `v0.2.5`→`709bd58`；CI run **52660737328** 全绿；更新日志=`RELEASE_NOTES_v0.2.5.md` 即 Release body，无数字 @mention/无 Fixes/Closes #1；issue #1 open/`Refs #1`）；README 发布版 **145 行/16,773B**（6 条 v0.2.5 更新、下载/CI 6 附件 SHA、35 图（README 16 精选缩略图 4×4 + 全部 35 张见目录）、link 0）；QS/PRODUCT/ACCEPTANCE 发布口径；v0.2.4 本地候选作废/历史；v0.2.3 发布记录保留；QA §0.3g / REVIEW 第十一部分；未 push 由 lead 提交 | PM |
| **v0.2.5 本地候选阶段（历史；2026-12-30 发布前；QA §0.3f 定稿 292,746B/09:29；1189/1189、0 failed、35 图；REVIEW 第十部分通过 2026-12-30 09:40）** | 2026-12-30 | 用户反馈：① 混音台左列再收窄（192@1280/197@1440；clamp 192–212；≤1120 184–204；波形约 786/941；4 行/行高 122/Master 同宽同高）；② 每轨响度与 Master 主音量滑块改 **-24…+24 dB 步 0.5、默认 0 dB 居中**（中点填充/中心 0 刻度；+24≈15.85×、-24≈0.063×；大幅提升可能削波/硬限幅+警告；后端 GAIN_LIMIT(-80,24) 接受 +24；旧 -60…+6 文案移除）；版本 0.2.5 本地候选；**未发布、当时已发布 v0.2.3（历史）**；v0.2.4 本地候选作废/历史；旧 v0.2.4 本地包作废 | PM |
| **v0.2.4 本地候选（历史；已作废/并入 v0.2.5；未发布；QA §0.3e 定稿 1123/1123、34 图；REVIEW 第九部分通过 2026-12-29 23:50）** | 2026-12-29 | 用户反馈：① 专辑封面（内嵌 MP3/FLAC/M4A/NCM；取不到不显示；流程页头部 84×84；仅内嵌不联网；列表卡片本轮不显示）；② 项目页按钮（卡片浮动删除移除→底部操作行；详情头部按钮分组/间距/换行）；③ 混音台左列 4 行（head/meta/音量行/操作行 特效+EQ+重置；行高 118–124；按钮 26/间距 6–8；左列 232–243、波形 746/895；Master 同高+导出摘要）；版本 0.2.4 本地候选；**未发布、当时已发布 v0.2.3（历史）**；旧 v0.2.3 本地包作废 | PM |
| **v0.2.3 正式发布（2026-12-29）** | 2026-12-29 | 用户明确授权发布：Release v0.2.3（2026-12-29T02:09:51Z / 本地 10:09:51 +08:00；https://github.com/Naiteiy/music-cover/releases/tag/v0.2.3；6 个 CI 附件；tag `v0.2.3`→`34dd1f1`；CI run 52429843988 全绿；CI arm64 dmg 冒烟通过）；issue #1 修复随 v0.2.3 发布、**issue 保持 open 待反馈（Refs #1，不自动关闭）**；v0.2.2 为历史基线；旧本地候选/中间包作废；README/QS/PRODUCT/ACC/INSTALL/RELEASE_NOTES/ELECTRON 更新为已发布口径 | PM |
| **v0.2.3 issue #1 修复（随 v0.2.3 发布；issue 保持 open 待反馈）** | 2026-12-29 | 用户/GitHub issue #1（v0.2.1 macOS 安装运行环境后仍提示 RVC 预训练缺少）：① 安装/修复运行环境含模型（`--with-models`/`-WithModels`；约 1.5GB/RVC 约 780MB；失败非致命、`MODELS_STATE`、warning toast）；② 设置页提示框「一键下载缺失依赖（约 X MB）」+ 缺失依赖区；③ 下载重试（4 次尝试/退避 0.5/1/2s/超时 60s）+ 断点续传（`.part`+`.part.json`/Range）+ 镜像回退（hf-mirror 1 次→ModelScope 2 次→HF 2 次）+ RVC 预训练 ModelScope 回退 + `swift.onnx` optional；④ FAQ Q10b/INSTALL/RELEASE_NOTES；**版本 0.2.3 本地候选、未发布；v0.2.2 用户手动一键下载** | PM |
| **v0.2.3b（已并入 v0.2.3 发布）** | 2026-12-29 | 用户反馈：EQ 改为**按钮 → 10 段图示均衡器面板**（32/64/125/250/500/1k/2k/4k/8k/16k Hz；每段 peaking Q=1.41；±12 dB 步 0.5；竖直滑块；实时；`清晰去闷`=bands `[0,0,-1,-2,-1.5,-0.5,+1,+3,+2.5,+2]`+透亮 +1.5+干湿 12%；重置 EQ；完成/Esc/点遮罩关闭；默认不展开；「特效」仅声像/透亮度/干湿度）；导出 `eq_bands_db`（10 元；旧 `eq_low_db/mid_db/high_db` 作废）；日志 `EQ 10段` 只列非零段；旧 3 段/旧 `mixer-eq-low/mid/high` 作废；版本 0.2.3 本地候选未发布；v0.2.3b 已验收（QA §0.3b 1006/1006、30 图；REVIEW 第六部分）；issue #1 见 v0.2.3c（QA §0.3c 1055/1055、32 图；REVIEW 第七部分 09:58 通过） | PM |
| **v0.2.3（3 段 EQ 版；已被 v0.2.3b 取代，历史）** | 2026-12-28 | 用户反馈五件事：① 项目页进度合并（单一可点击阶段进度，删除三卡）；② Master/主音量移到顶部；③ 每轨 3 段高级 EQ（120/1k/8k ±12 dB + 清晰去闷 + EQ 重置 + 导出字段 + 默认逐位一致；v0.2.3b 已改为 10 段按钮/面板）；④ 底栏精简（各页 ≤3 关键摘要）；⑤ AI 翻唱“假/闷”优化：`docs/DE_FAKE.md`、`de_muffle` 清晰人声、自然/清晰预设、EQ/透亮度/干湿、排查表/训练建议/边界/未盲测；⑥ 版本 0.2.3 本地候选、不 push/tag/Release（GitHub/下载仍 v0.2.2 `dbc3c0d`）；截图以 QA 重拍为准 | PM |
| **v0.2.2d** | 2026-12-28 | 用户四轮反馈终稿：① 底栏 **68px 单行/主按钮 42/次按钮 36/内容留白 108/Toast 88/≤1360 隐藏次要 chips**；② 混音台横向轨道行 **左列压缩 232–268px（1280=232/1440=243）**、波形拉长（1280≈746/1440≈895）、**FX 按钮精简为 icon+「特效」+caret**（默认折叠；非默认小圆点；摘要 `title`/`aria` 与展开面板）、重置紧凑、行高 88/展开 194；③ 声像步 0.05（显示 居中/左 x%/右 x%）；④ 中间构建（60px/84px 两行/第三轮宽左列 `0ukKQ5gD`）与旧 tag CI 全部作废；最终 dist `Bx6pT2zf`/`Csk8zdlT`、main `be582dd`、tag `v0.2.2`→`be582dd`（CI 52319847533 全绿；Release v0.2.2 已发布 2026-12-28T15:13:57Z，6 附件；main `dbc3c0d`）、本地验证包 dmg 131,773,121B/zip 117,764,697B；**REVIEW 第四轮最终签署（22:56）：通过**；QA_REPORT v0.2.2 定稿 23:24（flow 563/563、layout 816/816、interact 910/910、desktop 912/912、合并 912/912、26 图）；截图 22 重拍+4 沿用 | PM |
| **v0.2.2b** | 2026-12-28 | 用户二轮反馈：① 底栏经多轮反馈最终 **68px 单行**（chips，无第二行；1280 隐藏次要并 title）、主按钮约 **42px**、次按钮约 **36px**；② 混音台改**横向轨道行**（每轨一行；左列响度 -60…+6 dB 步 0.5（v0.2.2 历史；v0.2.5 起 ±24、0 dB 居中）+ 「特效」下拉默认折叠；展开=声像/透亮度/干湿度，同时只展一轨；右列横向长波形；**Master 横向行**；无竖推子/竖向通道条）；旧 60px 包/旧 tag CI 作废重打；更新 1.3/1.4/3.2/3.10/4.8/5.3/5.6/8.4/10.1/10.2 与 README/QUICKSTART/ACCEPTANCE；截图 06/10/22/23 等按新布局重拍；第三轮构建 `0ukKQ5gD`（宽左列；已被第 4 轮紧凑左列取代/作废）；**第 4 轮最终构建 dist/main/tag、本地包与 CI 6 附件 hashes 以新构建、`RELEASE_NOTES_v0.2.2.md`/`ELECTRON.md` 为准**；QA_REPORT v0.2.2、REVIEW 第 4 轮（以最新为准） | PM |
| **v0.2.2** | 2026-12-28 | 用户反馈增量：① 所有预览波形支持鼠标拖动进度指针（StemCard/源人声/转换轨/混音通道/transport；键盘/aria；单例试听；混音实时 seek）；② 混音台每轨「透亮度」（-12…+12 dB，3200 Hz 高架）与「干湿度」（0–100%，1.2 s 确定性卷积混响；实时预览与导出同配方、尾部截断、重置；默认逐位一致；**非 AI 音质修复**）；③ 卡片布局重做：子页签（首页/新建/分离设置\|结果/转换\|模型库\|结果/训练设置\|模型/混音\|导出/设置）+ 底部固定操作栏 + 等高卡片；④ 版本 0.2.2、Release 说明；**声像/电平前后端同律（v0.2.2 修复 P1：前端不再用 StereoPanner，改 splitter/gainL/R/merger 与 `_pan_gains` 同律；后端 pan 律未变）**；新增 3.10/3.11/5.6、更新 1.3/1.4/4.4/4.6/4.8/5.3/8.4/9.1/9.3/10.2；**最终校准**：底栏 84px（60→84）/主按钮 46px/摘要两行；最终 dist/main/tag、本地包与 CI 6 附件 hashes 以 `RELEASE_NOTES_v0.2.2.md`/`ELECTRON.md` 为准；截图 01–26（84px 重拍）、`MIXER_DSP.md`、`QA_REPORT.md` v0.2.2 | PM |
| **v0.2.1** | 2026-12-27 | 用户增量反馈：① converted 轨/结果以**音色名**命名（旧数据含 `→` 取箭头后/回退 `model_id`/「转换轨」）；② **去电音修复（S/SH 电音，实验性）**（UI 默认开/可关、自然预设、A/B、失败回退、`de_electric_segments`/`de_electric_error`；只修长 S/SH 高频、模型/素材仍是第一因素）+ 引用 `docs/DE_ELECTRIC.md`；③ 应用名 **MusicCover Studio**（打包 app 菜单栏/About/Dock/任务栏/Info.plist/进程名；dev 菜单栏/Dock 仍 Electron，验收以打包 app 为准）；④ 极简石墨图标（银白 5 栏声波 + 中间 Logic 蓝；`19-new-icon.png`）；版本 0.2.1、最终 dist `C8uay1ls`/`D20E0S05`；**QA_REPORT v0.2.1（127,148B/22:57:54/0 占位）§0.1 PASS：合并 UI 517/517、21 图（20=打包菜单栏、21=dev 对照）、`test_v021` 5/5、`test_v021_assets` 5/5、`v021_flow` 60/60、`test_packaging` 13/13、`v02_import_model` 4/4、`v02_visual` 7/7、rvc 定向 PASS；最终 dmg 131,730,666B/`5a567084…`、zip 117,732,109B/`99902847…`；残留见 §9.1 G/§9.3** | PM |

---

*本文档由产品经理维护；接口与内部协议以 `docs/CONTRACT_V2.md` + `docs/CONTRACT.md` 为准；验收执行以 `docs/ACCEPTANCE.md` 为准。*
