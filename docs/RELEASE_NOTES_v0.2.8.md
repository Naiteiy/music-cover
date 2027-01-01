# MusicCover Studio v0.2.8 更新日志（2027-01-02）

> ✅ **已发布 v0.2.8（2027-01-02）**：GitHub Release → **https://github.com/Naiteiy/music-cover/releases/tag/v0.2.8**；tag `v0.2.8` → `e70cc62`（annotated tag object `9ed0c9ae…`）；CI run `53165595678`（Windows 16:24:56–16:28:25Z / 3m29s；macOS 16:24:58–16:33:23Z / 8m25s；Publish 16:33:26–16:34:05Z / 39s）；6 附件；Release id 506668081 · publishedAt 2027-01-01T16:34:03Z（本地 2027-01-02 00:34:03）· Latest / 非 draft / 非 prerelease。
>
> **关联 GitHub issue #1**：v0.2.3 修复（安装/修复运行环境含模型 + 下载鲁棒性/国内镜像）继续保留；本次发布说明/提交写 **`Refs #1`（不自动关闭 issue）**，issue 保持 **open**。
>
> **版本关系**：**v0.2.7（2026-12-30；tag `v0.2.7`→`1bfbe2f`）为上一已发布版本**；v0.2.8 新增 **应用内更新 / 一键升级 / 强制升级提示 / 更新日志**，并合并 2027-01-01 的 **reveal（软链 workspace）与复制路径修复**。**应用内更新自 v0.2.8 起生效**：v0.2.7 及更早版本没有更新器，需先手动安装 v0.2.8 一次；之后 v0.2.8 → 后续版本可应用内一键升级。

**本地 AI 翻唱工作台 · 把「上传原唱 → 分离 → 换声 → 混音导出」收进一个桌面应用。** 全程本机处理，音频不上传云端。

v0.2.8 让应用可以自己检查并升级到新的 GitHub Release：启动时自动静默检测一次，设置页可手动检查；**只要发现新版本就弹出不可跳过的强制升级提示**（展示更新日志、支持一键升级）；同时修复了导出后「在文件夹中显示」一直报错和「复制路径」失败的用户反馈问题。

## 下载与校验（GitHub Release v0.2.8 的 6 个 CI 附件）

> 由 GitHub Actions 在 tag `v0.2.8` 上构建并发布：[运行记录 53165595678](https://github.com/Naiteiy/music-cover/actions/runs/53165595678)（Windows 16:24:56–16:28:25Z / 3m29s；macOS 16:24:58–16:33:23Z / 8m25s；Publish 16:33:26–16:34:05Z / 39s）。
>
> ⚠️ **应用内更新要求先安装 v0.2.8**：v0.2.7 及更早版本无更新器，不会自动升级到 v0.2.8；请先下载本页附件手动安装一次，之后即可在应用内自动/一键升级。

| 附件（GitHub Release 文件名） | 大小（bytes） | SHA-256 |
|---|---|---|
| `MusicCover.Studio-0.2.8-arm64.dmg` | 131,985,331 | `5abd018c82b7c902e17e39da7c1b194405831cdb14601246d8c32e9026ec7450` |
| `MusicCover.Studio-0.2.8-arm64.zip` | 117,957,797 | `fe45571744574b090693fc0765a03765c1d69c19376c545b7e1ac2e80a0a174d` |
| `MusicCover.Studio-0.2.8-x64.dmg` | 139,319,116 | `11bdb9493b12ad2dbea259dcec6e1f1078b7f3bd86dde989e12dac887ad05a5a` |
| `MusicCover.Studio-0.2.8-x64.zip` | 123,883,120 | `a87a40a575b9149c7a896d0659dee0cfe45c7d286eba7e846c834571a6add295` |
| `MusicCover.Studio-0.2.8-x64-setup.exe` | 122,016,998 | `2396b29f608db11ce13434671854f00a993206a4232f5366888b79e9ec9bf515` |
| `MusicCover.Studio-0.2.8-x64-win.zip` | 154,103,324 | `caa66c8d66261c531ac5722009fc4c36e586dcb08e4180249d5956316ce11c13` |

> 校验示例（macOS）：`shasum -a 256 ~/Downloads/MusicCover.Studio-0.2.8-arm64.dmg`；Windows PowerShell：`Get-FileHash .\MusicCover.Studio-0.2.8-x64-setup.exe -Algorithm SHA256`。以上 6 项来自 GitHub Release v0.2.8 附件的 `digest`/大小（GitHub 自动将文件名中的空格规范为点号）。
> **x64 macOS 与 Windows 产物由 CI 构建、未实机运行验证**；应用内自动升级在 macOS arm64 上已用临时目标副本完成 0.2.7→0.2.8 全流程验证；Windows 自动替换（`-x64-win.zip`）仅 CI 构建/静态测试层验证（未实机）。

### 发布后本机验证（v0.2.8）

发布后本机核验（2027-01-02）：

- **6 附件**：GitHub Release API 返回的 `digest`（SHA-256）与大小与上表逐项一致；`/releases/latest` 返回 `v0.2.8`（6 附件 / 非 draft / 非 prerelease / Latest）。
- **本机 0.2.8 构建**：`web/dist` = `index-Wk12qpGC.js`（689,313 B）/`style-CLF0CzpK.css`（157,957 B）；Info.plist `0.2.8`；`codesign --verify --deep --strict` 通过；已安装到 `/Applications`。
- **真实更新检测**：安装版 0.2.8 对真实 `https://api.github.com/repos/Naiteiy/music-cover/releases/latest` 启动静默检测无打扰、设置页手动检查返回「已是最新版本 v0.2.8」；以 `MC_UPDATE_CURRENT_VERSION=0.2.7` 触发（真实 feed，仅 dry、不点下载）时强制弹窗正确显示 `v0.2.7 → v0.2.8`、**真实 Release 更新日志**（标题/表格/`Refs #1` 均渲染）、**真实资产** `MusicCover.Studio-0.2.8-arm64.zip`（112.5 MB / SHA-256 `fe455717…`）。
- **完整一键升级流程**：下载（进度）→ SHA-256 校验 → 解压 → Info.plist 版本 + `codesign --verify --deep --strict` → helper 等旧进程退出→替换 0.2.7 目标副本→重启钩子；已在同一构建/同一代码路径用本地 mock feed + 同规格 0.2.8 zip 端到端验证（`0.2.7 → 0.2.8`、helper log `swapped app ok`、目标 Info.plist 0.2.8、无残留备份）。
- **网络说明**：本机测试网络对 GitHub 资产 CDN（`release-assets.githubusercontent.com`）限速约 30 KB/s，真实 118 MB 资产未在本机跑完下载（API asset URL 本身可用 206；正常用户网络不受此限）；真实 Release 的检测/更新日志/资产选择已实测，下载与替换代码路径由上述 mock 全流程与真实 feed 组合覆盖。


## 更新日志

### 新增

- **应用内更新（GitHub Releases）**：
  - **启动自动检测**：应用就绪后约 1.2 秒静默请求 `releases/latest`；已是最新或网络不可用时不打扰。
  - **设置页手动检查**：设置 → 「软件更新」卡片显示当前版本与状态，提供「检查更新」与「更新日志」；已最新时提示「已是最新版本 vX」；失败时在卡片与 toast 显示错误，不弹窗、不阻塞。
  - **强制升级提示**：检测到更新的 Release（`latest > current`，非 prerelease/draft）即弹出**不可关闭**的升级弹窗（无关闭按钮，Esc/点击遮罩无效；只能「立即升级」或「退出应用」）；展示当前→新版本、发布日期、更新包名/大小/SHA-256 与 **更新日志（Markdown 渲染）**。
  - **一键升级**：按平台下载更新包（macOS arm64 `-arm64.zip`；macOS x64 `-x64.zip`；Windows x64 `-x64-win.zip`；`setup.exe` 不用于自动替换）→ 进度显示 → **SHA-256 校验**（GitHub API `digest`；缺失则标记未校验）→ 解压 → macOS 校验 Info.plist 版本 + `codesign --verify --deep --strict` → 退出并由 helper 替换应用、重启（macOS 用 `ditto` 替换 `/Applications/MusicCover Studio.app`，失败自动回滚；Windows 用 PowerShell 替换安装目录）；日志写入 `<userData>/logs/update.log`。
  - **失败与无资产处理**：下载/校验/安装失败→错误提示 +「重试」+「重新检查」+「退出应用」；当前平台无可用更新包→主按钮「打开发布页」+「重新检查」+「退出应用」。
  - **安全**：默认仅信任 `api.github.com` 更新源与 GitHub 资产域名（`api.github.com`/`github.com`/`objects.githubusercontent.com`/`release-assets.githubusercontent.com`）；资产优先走 API asset URL（`Accept: application/octet-stream`）再回退 `browser_download_url`；更新日志全部先 HTML 转义、链接仅 `http(s)`。
- **更新日志展示**：弹窗内渲染 Release `body`（标题、列表、粗体、行内代码/代码块、表格、引用、链接）；本文件即 v0.2.8 更新日志。
- **测试与文档**：`tests/unit_updater.js`（16 组：版本比较/平台资产选择/URL 白名单/下载+SHA/错误路径/macOS helper 实跑/Windows helper 静态）、`tests/unit_markdown.test.mjs`、`tests/run_updater_qa.py`（mock feed 6 场景，含 0.2.7→0.2.8 全流程替换）、`tests/test_v028_updater.py`（7 项静态+单测）；`docs/ELECTRON.md` §4.2/§5.8、`docs/INSTALL.md` §5.5 更新。

### 修复

- **修复导出后「在文件夹中显示」一直报「文件可能已被移动或清理」**（用户反馈）：本机 `workspace` 为软链时，后端返回真实路径而 reveal 仅做词法归属校验，导致所有导出/音轨/项目目录 reveal 均失败。修复：新增 `electron/path_guard.js`，归属判定同时支持词法路径与 `realpath`（仍拒绝根外路径），并支持工作区/项目相对路径；`tests/unit_path_guard.js` + `tests/electron_reveal_copy.js` 覆盖。
- **修复打包环境「复制路径」失败**（用户反馈）：新增原生 `copy_text`（主进程 `clipboard.writeText`）与 `web/src/lib/clipboard.ts`（原生 → `navigator.clipboard` → `execCommand` 三级回退），混音/换声/运行环境/设置页全部复制按钮统一改用它。
- 继续保留 v0.2.7/v0.2.6/v0.2.5/v0.2.4 的全部修复（ad-hoc 深度签名与首次打开帮助、i18n 英文界面、专辑封面、混音台布局与 ±24 dB、Issue #1 安装含模型/国内镜像等）。

### 改进

- 原生 API 33 = 18 后端 + 15 原生（新增 `update_check` / `update_download` / `update_install`；进度事件 `mc:update-progress` 经 preload `onUpdateProgress`/`offUpdateProgress` 暴露，不计入冻结 API 方法数）。
- 版本面统一 **0.2.8**：`package.json`、`web/package.json`、`backend/config.py`、`web/dist`（重建）、UI 版本兜底、`tests/test_packaging.py`/`test_v021_assets.py` 断言。
- 更新器测试钩子：`MC_UPDATE_FEED`、`MC_UPDATE_CURRENT_VERSION`、`MC_UPDATE_APP_PATH`、`MC_UPDATE_RELAUNCH`、`MC_UPDATE_INSTALL_DRY`（仅测试/排障，生产默认不启用）。

### 兼容与升级

- **从 v0.2.7 升级**：下载 v0.2.8 的 DMG/zip 或 `-x64-setup.exe` 手动安装一次（覆盖安装；`userData` 项目/模型/设置/运行环境保留沿用）；**v0.2.7 不会自动升级**（无更新器）。
- **从 v0.2.8 起**：后续新版本发布后，启动检测或设置页手动检查会弹出强制升级提示，可一键升级；也可继续手动下载安装包覆盖安装。
- **平台**：macOS 12+（Apple Silicon 已实机验证；Intel 为 CI 构建，自动升级路径未实机）；Windows 10/11 x64（CI 构建；自动替换仅静态/CI 层验证，未实机）；Linux 不支持应用内更新。
- 数据格式/打包配置/安装脚本与 v0.2.7 相同；版本 0.2.8。

### 已知限制与未验证项

- **自动更新自 v0.2.8 起生效**：旧版（≤ v0.2.7）无更新器；请先手动安装 v0.2.8。
- **Windows 自动替换未实机**：`-x64-win.zip` 下载/解压/替换逻辑已实现并有静态/单元测试；`setup.exe` 不用于自动替换（仅无 zip 时按无可用资产处理→打开发布页）。
- **macOS 自动升级**已在本机用临时目标副本完成 0.2.7→0.2.8 验证（下载/解码/Info.plist/codesign/helper/无残留）；正式 `/Applications` 升级路径需在 v0.2.8→后续版本时再实机验证。
- **签名/公证**：仍为 ad-hoc 深度签名、未公证；首次打开需按 v0.2.7 相同方式在「系统设置 → 隐私与安全性 → 仍要打开」允许一次（或 helper/`xattr`）；自动升级后的新版本由 helper 清除 quarantine 并重启。
- **网络**：检测/下载需访问 `api.github.com` 与 GitHub 资产域名；受限网络下可手动从 Release 页下载。若 API 未返回 `digest`，则跳过 SHA-256 校验（结果标记 `verified=false`）。
- **强制升级语义**：发现新版本后弹窗不可关闭，只能升级或退出应用；用户退出后下次启动会再次检测并弹出（联网条件下），不会跳过。
- 其余功能边界与 v0.2.7 相同（i18n 仅 zh/en；原始日志/用户数据不译；封面仅内嵌；历史项目不自动补封面等）。

### 截图

- v0.2.8 新增 **`42-update-modal`**（强制升级弹窗 + 真实更新日志）与 **`43-settings-update`**（设置·软件更新卡），并重拍 `11-settings` / `37-settings-en`；其余截图沿用 v0.2.7，共 **43 张**（见 `docs/screenshots/`）。

### 文档与资源

- [README](https://github.com/Naiteiy/music-cover#readme) · [English README](README.en.md) · [新手教程](https://github.com/Naiteiy/music-cover/blob/main/docs/QUICKSTART.md) · [安装/排错](https://github.com/Naiteiy/music-cover/blob/main/docs/INSTALL.md) · [Electron 架构](https://github.com/Naiteiy/music-cover/blob/main/docs/ELECTRON.md) · [产品规格](https://github.com/Naiteiy/music-cover/blob/main/docs/PRODUCT.md) · [验收清单](https://github.com/Naiteiy/music-cover/blob/main/docs/ACCEPTANCE.md)
- [QA 报告](QA_REPORT.md) · [评审记录](REVIEW.md) · [Release v0.2.8](https://github.com/Naiteiy/music-cover/releases/tag/v0.2.8)（**当前已发布版本**） · [v0.2.7 更新日志](https://github.com/Naiteiy/music-cover/blob/main/docs/RELEASE_NOTES_v0.2.7.md)

## 许可与致谢

MIT License（[LICENSE](https://github.com/Naiteiy/music-cover/blob/main/LICENSE)）；第三方组件与内嵌代码声明见 [THIRD_PARTY_NOTICES.md](https://github.com/Naiteiy/music-cover/blob/main/THIRD_PARTY_NOTICES.md)。仅用于处理你合法拥有的音频与已获授权的声音；请遵守当地法律法规与平台规则。

---

*发布信息：MusicCover Studio v0.2.8 于 2027-01-02 发布（tag `v0.2.8` → `e70cc62`；annotated tag object `9ed0c9ae…`；CI run `53165595678`；Release 6 附件；Latest / 非 draft / 非 prerelease）；关联 issue #1（`Refs #1`，不自动关闭，待反馈后由维护者关闭）。*
