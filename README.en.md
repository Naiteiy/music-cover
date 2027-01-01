<div align="center">
  <img src="build/icon.png" width="120" alt="MusicCover Studio icon">
  <h1>MusicCover Studio</h1>
  <p><strong>Local AI cover studio · separate, convert, mix and export without leaving your computer</strong></p>
  <p>
    <a href="https://github.com/Naiteiy/music-cover/releases/latest"><img src="https://img.shields.io/github/v/release/Naiteiy/music-cover?style=for-the-badge&label=release&color=4da3ff" alt="Latest release"></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-2ea44f?style=for-the-badge" alt="MIT License"></a>
    <a href="https://github.com/Naiteiy/music-cover/releases/latest"><img src="https://img.shields.io/badge/platform-macOS%20%7C%20Windows-1f6feb?style=for-the-badge&logo=apple&logoColor=white" alt="Platforms: macOS / Windows"></a>
    <a href="package.json"><img src="https://img.shields.io/badge/desktop-Electron%20%2B%20Vue-41B883?style=for-the-badge&logo=electron&logoColor=white" alt="Electron + Vue"></a>
    <a href="backend/"><img src="https://img.shields.io/badge/AI-RVC%20%2B%20UVR-FF6F00?style=for-the-badge&logo=python&logoColor=white" alt="RVC + UVR"></a>
  </p>
  <p>
    <a href="README.md">简体中文</a> ·
    <strong>English</strong>
  </p>
</div>

---

**Official website (GitHub Pages)**: <https://naiteiy.github.io/music-cover/> — overview, features, screenshots and latest downloads.

**MusicCover Studio** is a local-first desktop app for AI song covers: drop in a song, separate vocals and accompaniment, remove reverb and noise, convert the voice with RVC (or train your own voice model), mix with a 10-band EQ, and export WAV / MP3. Everything runs on your machine — **audio never leaves your device**.

Current release: **v0.2.8 (2027-01-02)** — adds **in-app updates** (silent startup check / manual check in Settings → Software update / mandatory upgrade modal + release notes + one-click upgrade: download → SHA-256 → extract + version/signature check → swap & restart) and fixes for "Show in folder" (symlinked workspace) / "Copy path" (native clipboard); everything from v0.2.7 is kept (ad-hoc signing / first-launch allow / website links / 43 screenshots). macOS 12+ (Apple Silicon tested) and Windows 10/11 x64 (CI-built).

## Quick Links

| Purpose | Link |
| --- | --- |
| Official website (GitHub Pages) | <https://naiteiy.github.io/music-cover/> |
| Download latest (v0.2.8) · changelog & checksums | <https://github.com/Naiteiy/music-cover/releases/tag/v0.2.8> · [RELEASE_NOTES_v0.2.8.md](docs/RELEASE_NOTES_v0.2.8.md) |
| Getting started · install & troubleshooting | [docs/QUICKSTART.md](docs/QUICKSTART.md) · [docs/INSTALL.md](docs/INSTALL.md) |
| Screenshots (43) · product spec & acceptance | [docs/screenshots/](docs/screenshots/) · [docs/PRODUCT.md](docs/PRODUCT.md) · [docs/ACCEPTANCE.md](docs/ACCEPTANCE.md) |
| Feedback | [GitHub Issues](https://github.com/Naiteiy/music-cover/issues) |

## What it does

Two workflows: a **project flow** for finishing a whole song (new project → separate → voice → mix → export) and **tools** for quick jobs (separator, voice conversion, voice training, mixer).

- **Import**: NetEase `.ncm` (auto-decrypted), mp3/wav/flac/m4a/aac/ogg, mp4/mkv/mov (audio extracted automatically); embedded album art is read on import (embedded only, no network; hidden when unavailable).
- **Separation & cleanup**: UVR vocal/accompaniment separation (HQ3 / Kim / Karaoke), dereverb, denoise, and optional multi-vocal split for duets/choruses.
- **RVC voice conversion**: pick a model and checkpoint, audition, batch convert; tune pitch, `rmvpe/fcpe`, `index_rate`, `protect`; import your own RVC models and train a voice.
- **"Fake/muffled" fixes**: de-electric (S/SH repair), clarity `de_muffle`, "Natural / Clear" presets, plus a **10-band graphic EQ**, brightness and dry/wet in the mixer. Deterministic DSP, not AI audio restoration (see [docs/DE_FAKE.md](docs/DE_FAKE.md)).
- **Logic-style mixer**: one horizontal row per track; 4-row left column (head / meta / volume / actions `FX`+`EQ`+`Reset`); Master on top; drag-scrub waveforms; WAV / MP3 export. Left column 192 px @1280 / 197 px @1440, waveform 786/941; track and master faders are **−24…+24 dB, 0 dB centered by default**.
- **Clean layout & local-first**: clickable stage progress, sub-tabs, a fixed 68 px single-row action bar (42 px primary button), equal-height cards, no horizontal scroll at 1440/1280; no account, no cloud upload, no telemetry — works offline once the runtime and models are installed.

## Screenshots

> Click a thumbnail to open the full image. All **43** real Electron screenshots (v0.2.8 adds 42 mandatory update modal / 43 Settings · Software update and re-shoots 11/37; v0.2.6 adds 36–41 language switch / English UI; v0.2.5 adds 33–35) are in [docs/screenshots/](docs/screenshots/).

<table>
  <tr>
    <td align="center"><a href="docs/screenshots/01-home.png"><img src="docs/screenshots/01-home.png" width="200" alt="Home"></a><br><sub>Home</sub></td>
    <td align="center"><a href="docs/screenshots/02-projects.png"><img src="docs/screenshots/02-projects.png" width="200" alt="Projects"></a><br><sub>Projects</sub></td>
    <td align="center"><a href="docs/screenshots/03-new-project.png"><img src="docs/screenshots/03-new-project.png" width="200" alt="New project"></a><br><sub>New project</sub></td>
    <td align="center"><a href="docs/screenshots/04-project-separate.png"><img src="docs/screenshots/04-project-separate.png" width="200" alt="Project · Separate"></a><br><sub>Project · Separate</sub></td>
  </tr>
  <tr>
    <td align="center"><a href="docs/screenshots/05-project-voice.png"><img src="docs/screenshots/05-project-voice.png" width="200" alt="Project · Voice (RVC)"></a><br><sub>Project · Voice (RVC)</sub></td>
    <td align="center"><a href="docs/screenshots/28-mixer-master-eq.png"><img src="docs/screenshots/28-mixer-master-eq.png" width="200" alt="Project · Mixer + 10-band EQ"></a><br><sub>Project · Mixer + 10-band EQ</sub></td>
    <td align="center"><a href="docs/screenshots/07-tool-separate.png"><img src="docs/screenshots/07-tool-separate.png" width="200" alt="Tool · Separator"></a><br><sub>Tool · Separator</sub></td>
    <td align="center"><a href="docs/screenshots/43-settings-update.png"><img src="docs/screenshots/43-settings-update.png" width="200" alt="Settings · Software update"></a><br><sub>Settings · Software update</sub></td>
  </tr>
  <tr>
    <td align="center"><a href="docs/screenshots/09-tool-train.png"><img src="docs/screenshots/09-tool-train.png" width="200" alt="Tool · Voice training"></a><br><sub>Tool · Voice training</sub></td>
    <td align="center"><a href="docs/screenshots/10-tool-mixer.png"><img src="docs/screenshots/10-tool-mixer.png" width="200" alt="Tool · Mixer"></a><br><sub>Tool · Mixer</sub></td>
    <td align="center"><a href="docs/screenshots/11-settings.png"><img src="docs/screenshots/11-settings.png" width="200" alt="Settings"></a><br><sub>Settings</sub></td>
    <td align="center"><a href="docs/screenshots/42-update-modal.png"><img src="docs/screenshots/42-update-modal.png" width="200" alt="Update · Mandatory upgrade modal"></a><br><sub>Update · Mandatory upgrade modal</sub></td>
  </tr>
  <tr>
    <td align="center"><a href="docs/screenshots/06-project-mixer.png"><img src="docs/screenshots/06-project-mixer.png" width="200" alt="Project · Mixer (4-row left column + cover)"></a><br><sub>Project · Mixer (4-row left column + cover)</sub></td>
    <td align="center"><a href="docs/screenshots/33-project-cover.png"><img src="docs/screenshots/33-project-cover.png" width="200" alt="Project header · Embedded album cover"></a><br><sub>Project header · Embedded album cover</sub></td>
    <td align="center"><a href="docs/screenshots/34-mixer-left-spacious.png"><img src="docs/screenshots/34-mixer-left-spacious.png" width="200" alt="Mixer · 4-row left column (narrower)"></a><br><sub>Mixer · 4-row left column (narrower)</sub></td>
    <td align="center"><a href="docs/screenshots/35-mixer-volume-center.png"><img src="docs/screenshots/35-mixer-volume-center.png" width="200" alt="Mixer · Volume ±24 dB, 0 dB centered"></a><br><sub>Mixer · Volume ±24 dB, 0 dB centered</sub></td>
  </tr>
  <tr>
    <td align="center"><a href="docs/screenshots/36-settings-language.png"><img src="docs/screenshots/36-settings-language.png" width="200" alt="Settings · Language"></a><br><sub>Settings · Language</sub></td>
    <td align="center"><a href="docs/screenshots/38-home-en.png"><img src="docs/screenshots/38-home-en.png" width="200" alt="Home (English)"></a><br><sub>Home (English)</sub></td>
    <td align="center"><a href="docs/screenshots/39-project-en.png"><img src="docs/screenshots/39-project-en.png" width="200" alt="Project · Separate (English)"></a><br><sub>Project · Separate (English)</sub></td>
    <td align="center"><a href="docs/screenshots/40-mixer-en.png"><img src="docs/screenshots/40-mixer-en.png" width="200" alt="Mixer (English)"></a><br><sub>Mixer (English)</sub></td>
  </tr>
</table>

## Download & Install

Get the latest build from **[Releases v0.2.8](https://github.com/Naiteiy/music-cover/releases/tag/v0.2.8)** (published 2027-01-02):

| Platform | Recommended download | Notes |
|---|---|---|
| macOS Apple Silicon | `MusicCover.Studio-0.2.8-arm64.dmg` | Tested on real hardware; portable build: `…-arm64.zip` |
| macOS Intel | `MusicCover.Studio-0.2.8-x64.dmg` | CI-built, not tested on real hardware |
| Windows 10/11 x64 | `MusicCover.Studio-0.2.8-x64-setup.exe` | CI-built, not tested on real hardware; portable build: `…-x64-win.zip` |

1. Open the DMG → drag **MusicCover Studio** into Applications. The DMG also contains **`FIRST LAUNCH.txt`** (first-launch guide, bilingual) and **`Open MusicCover Studio.command`** (first-launch helper). Builds are **ad-hoc locally signed, not notarized by Apple** (no Developer ID).
2. **First launch**: since v0.2.7 the misleading "damaged" dialog is gone. If macOS says "cannot verify the developer / Apple cannot verify": **System Settings → Privacy & Security → Open Anyway** (allow once); or double-click **`Open MusicCover Studio.command`** in the DMG (installs/upgrades to v0.2.7, clears quarantine and opens the app; if an old version is running it asks you to quit first — data is kept; if the script is blocked, right-click → Open); Terminal fallback: `xattr -dr com.apple.quarantine "/Applications/MusicCover Studio.app"`.
3. On first run, follow the prompt to **install the runtime** (about 10–40 minutes; since v0.2.3 this also **downloads the missing models**, about 1.5 GB). If a model download is interrupted: Settings shows "N items need attention" — click **Download missing dependencies** or re-run "Install / Repair runtime" (see [QUICKSTART](docs/QUICKSTART.md) / [INSTALL](docs/INSTALL.md), mirrors included).
4. Once the runtime and models are ready, the app works **offline**. Projects, models and exports live under `~/Library/Application Support/MusicCover Studio/` by default.

<details>
<summary>SHA-256 checksums (v0.2.8 · 6 CI assets; matches the Release page)</summary>

| Asset | bytes | SHA-256 |
|---|---|---|
| `MusicCover.Studio-0.2.8-arm64.dmg` | 131,985,331 | `5abd018c82b7c902e17e39da7c1b194405831cdb14601246d8c32e9026ec7450` |
| `MusicCover.Studio-0.2.8-arm64.zip` | 117,957,797 | `fe45571744574b090693fc0765a03765c1d69c19376c545b7e1ac2e80a0a174d` |
| `MusicCover.Studio-0.2.8-x64.dmg` | 139,319,116 | `11bdb9493b12ad2dbea259dcec6e1f1078b7f3bd86dde989e12dac887ad05a5a` |
| `MusicCover.Studio-0.2.8-x64.zip` | 123,883,120 | `a87a40a575b9149c7a896d0659dee0cfe45c7d286eba7e846c834571a6add295` |
| `MusicCover.Studio-0.2.8-x64-setup.exe` | 122,016,998 | `2396b29f608db11ce13434671854f00a993206a4232f5366888b79e9ec9bf515` |
| `MusicCover.Studio-0.2.8-x64-win.zip` | 154,103,324 | `caa66c8d66261c531ac5722009fc4c36e586dcb08e4180249d5956316ce11c13` |

macOS: `shasum -a 256 <file>`; Windows: `Get-FileHash <file> -Algorithm SHA256`. **Full changelog and release notes: [RELEASE_NOTES_v0.2.8.md](docs/RELEASE_NOTES_v0.2.8.md)** (Chinese).

</details>

### Run from source / build locally

Requires Node.js ≥ 22.12, npm, bun 1.4.2, git (ffmpeg recommended); see [INSTALL.md](docs/INSTALL.md).

```bash
npm install && npm run install:web          # install dependencies
npm run build:web && npm run electron:dev   # run in development
npm run dist:mac                            # build for macOS (outputs to release/)
npm run dist:win                            # build for Windows (on Windows or CI)
```

## What's new in v0.2.8 (2027-01-02)

- **In-app updates / mandatory upgrade**: ~1.2 s after startup the app silently checks the latest GitHub Release (up-to-date/failure stays quiet); **Settings → Software update** adds a manual check + release notes; a stable `latest > current` Release opens a **mandatory upgrade** modal (no close button, `Esc`/backdrop ignored — only **Upgrade now** or **Quit app**), showing Markdown notes, package name/size/SHA-256 and progress.
- **One-click upgrade**: download the platform zip (macOS `-arm64.zip`/`-x64.zip`; Windows `-x64-win.zip`) → **SHA-256 verify** → extract → version/signature check (macOS `Info.plist` + `codesign --verify --deep --strict`; Windows version best-effort) → helper swaps & relaunches after exit; log `<userData>/logs/update.log`; no asset → **Open release page**; retry on failure; offline startup quiet, manual check errors.
- **Fixes**: ① "Show in folder" under a symlinked `workspace` (realpath + lexical containment, still rejecting outside the root); ② "Copy path" in packaged Electron (native `copy_text` + `navigator.clipboard`/`execCommand` fallbacks).
- **Compatibility / limits**: **updates start with v0.2.8** (v0.2.7 and earlier must install v0.2.8 manually once); packages only for macOS arm64/x64 + Windows x64 zip (`setup.exe` not used for auto-replace; Linux unsupported); **macOS auto-replace verified on real hardware (0.2.7→0.2.8 temp target); Windows auto-replace CI/static only**; still ad-hoc / not notarized; full changelog **[RELEASE_NOTES_v0.2.8.md](docs/RELEASE_NOTES_v0.2.8.md)**.

**Earlier releases**: **v0.2.7 (2026-12-30; fixes the macOS "damaged" dialog — ad-hoc signing, first-launch allow, `Open MusicCover Studio.command`, `FIRST LAUNCH.txt`, `xattr`; website links; 41 shots)**; v0.2.6 (2026-12-30; English UI option — Settings → Language: English / 简体中文, reloads + persists, full English pages + backend messages; 41 shots) — **v0.2.6 and earlier shipped an incompletely signed outer `.app`, so downloads may still show "damaged": run `xattr -dr com.apple.quarantine "/Applications/MusicCover Studio.app"` first or upgrade to v0.2.7/v0.2.8**; v0.2.5 (album cover/project buttons/192–197 column/±24 dB centered); v0.2.3 (10-band EQ/merged progress/Master on top/issue #1); v0.2.2 (waveform/brightness/dry-wet); v0.2.1 (de-electric/new name). See [v0.2.7](docs/RELEASE_NOTES_v0.2.7.md) / [v0.2.6](docs/RELEASE_NOTES_v0.2.6.md) / [v0.2.5](docs/RELEASE_NOTES_v0.2.5.md) / [v0.2.3](docs/RELEASE_NOTES_v0.2.3.md) / [v0.2.2](docs/RELEASE_NOTES_v0.2.2.md) / [v0.2.1](docs/RELEASE_NOTES_v0.2.1.md).

## Known limitations

- **Platforms / signing**: macOS arm64 is verified on real hardware; Windows, Linux, Intel Mac and a clean-machine first online install are not tested on real hardware; builds are **deep ad-hoc signed, not signed with an Apple Developer ID and not notarized**; `≤1120` / `≤900` viewports are covered by mocks only.
- **First launch (v0.2.7)**: release artifacts (the app inside the DMG/zip, before first run) pass `codesign --verify --deep --strict`; `electron/main.js` sets `PYTHONDONTWRITEBYTECODE=1` so no `__pycache__` is written into the bundle on first run; deep ad-hoc signing is **not** Apple notarization; allow once via **System Settings → Privacy & Security → Open Anyway**, the DMG helper script, or `xattr` — **not a silent install**; if "damaged" still appears, the download is likely incomplete — verify SHA-256 and re-download; v0.2.6 and earlier were not fully signed (`xattr` or upgrade to v0.2.7); Developer ID + notarization can be added later (no certificates/secrets today).
- **Album cover**: embedded art only (MP3/FLAC/M4A and decrypted NCM); no online fetch; missing, corrupt, >8 MB or unsupported formats (e.g. Ogg/WAV without embedded art) are hidden; project list cards and older projects show no cover.
- **±24 dB faders**: +24 dB will hard-clip normal-level material (backend hard-limits ±1 and logs; no auto-normalization; results contain no `peak`/`clipped` fields) — leave headroom. Existing projects with gains below −24 dB are clamped to −24 dB.
- **DSP is not AI restoration**: de-electric, `de_muffle`, 10-band EQ, brightness and dry/wet are deterministic DSP; they don't fix pitch, diction or emotion, and the model/training data still matters most. Subjective quality was not blind-tested.
- **UI language**: Simplified Chinese by default; English covers app pages and visible backend messages. Kept in Chinese/as-is: ① raw `job.log` lines and setup script output/tail; ② compound errors (outer prefix translated, rare uncovered inner messages may stay Chinese); ③ a few low-frequency internal errors fall back to Chinese; ④ user data (project/song/file/model names, paths, custom labels); ⑤ the native macOS app menu (this update covers the app UI; system dialogs/file pickers follow the system language). English copy makes some areas slightly taller (EQ overlay 880×406 vs 389 in Chinese; row height/26 px buttons unchanged); English mixer `FX` 59 / `Reset` 48 are slightly wider; long labels ellipsize inside the 192/197 left column (`title`/`aria` keep full text, master summary fits) — still fine at 1280/1440; switching language saves and refreshes the UI.
- **Downloads & heavy jobs**: model downloads depend on the network and mirrors (hf-mirror / ModelScope / HuggingFace), failures don't break the runtime and can be retried/resumed; run one separation/conversion/training task at a time; multi-vocal/duet splitting is experimental.

## Documentation

Detailed docs are currently written in **Simplified Chinese**; this README covers the essentials in English.

| Document | Content |
| --- | --- |
| [QUICKSTART.md](docs/QUICKSTART.md) | Getting started: install, page-by-page walkthrough, FAQ |
| [INSTALL.md](docs/INSTALL.md) | Install/troubleshooting, model downloads and mirrors, FAQ |
| [RELEASE_NOTES_v0.2.8.md](docs/RELEASE_NOTES_v0.2.8.md) · [v0.2.7](docs/RELEASE_NOTES_v0.2.7.md) · [v0.2.6](docs/RELEASE_NOTES_v0.2.6.md) · [v0.2.5](docs/RELEASE_NOTES_v0.2.5.md) | v0.2.8 (current release, 2027-01-02): in-app updates / mandatory upgrade / release notes + reveal/copy fixes, CI 6-asset checksums, CI and known limits; v0.2.7 (history, 2026-12-30): macOS signing/first-launch fix; v0.2.6 (history): English UI; v0.2.5 (history): historical checksums |
| [PRODUCT.md](docs/PRODUCT.md) · [ACCEPTANCE.md](docs/ACCEPTANCE.md) · [I18N.md](docs/I18N.md) | Product spec and feature reference; acceptance checklist and release acceptance; v0.2.6 interface-English conventions, glossary, scope & limits |
| [DE_FAKE.md](docs/DE_FAKE.md) · [MIXER_DSP.md](docs/MIXER_DSP.md) | "Fake/muffled" causes and fixes; brightness/dry-wet/10-band EQ and ±24 dB gain chain |
| [QA_REPORT.md](docs/QA_REPORT.md) · [REVIEW.md](docs/REVIEW.md) | Test evidence (v0.2.8 release acceptance §0.3m / local candidate §0.3l; v0.2.7 release acceptance §0.3k, 379,310 B/21:41:15: 1444/1444, 41 shots, quality 37/41; v0.2.6 release acceptance §0.3i, 344,722 B/16:51:54: 1352/1352; v0.2.5 §0.3g) and engineering review (part 14 v0.2.8; part 13 v0.2.7 release approved; part 12 v0.2.6 release approved; part 11) |
| [ELECTRON.md](docs/ELECTRON.md) · [UI_NOTES.md](docs/UI_NOTES.md) · [COVER_IMPL.md](docs/COVER_IMPL.md) | Electron architecture and packaging, UI notes, album-cover implementation |
| [RELEASE_NOTES_v0.2.3.md](docs/RELEASE_NOTES_v0.2.3.md) · [ISSUE1_FIX.md](docs/ISSUE1_FIX.md) | v0.2.3 historical release notes; issue #1 fix record |
| [docs/screenshots/](docs/screenshots/) | **43** real Electron screenshots (v0.2.8 adds 42 mandatory update modal / 43 Settings · Software update; the rest carried over from v0.2.7) |

## License & Credits

[MIT License](LICENSE); third-party components and bundled code are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Thanks to Applio, audio-separator / UVR, sherpa-onnx, ncmdump, Electron, Vue, Vite, RVC_natural and the other open-source projects that make this possible.

Use it only with audio and voices you own or are authorized to process. Questions and suggestions are welcome in [Issues](https://github.com/Naiteiy/music-cover/issues).
