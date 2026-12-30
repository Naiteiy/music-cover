<#
.SYNOPSIS
  MusicCover Studio - Windows 一键安装脚本（PowerShell 5.1+，Windows 10/11）

.DESCRIPTION
  安装内容（v0.2：Electron 桌面外壳 + Python stdio JSON-RPC 后端 backend/rpc_server.py；
  默认位于仓库内，不污染系统 Python，不写死本机路径）：
    <engines>\app-venv   后端运行环境（requirements.txt：ncmdump/sherpa-onnx/numpy/soundfile/requests/psutil）
    <engines>\uvr-venv   UVR 人声分离环境（requirements-uvr.txt: audio-separator[cpu]）
    <engines>\Applio     RVC 引擎（git clone + .venv，安装 Applio requirements-engine.txt）
    workspace\           用户数据、模型、settings.json（已 gitignore）

  <engines> 默认 <repo>\engines；可用 -EnginesDir 或 MUSIC_COVER_ENGINES_DIR 指定
  （Electron 打包版调用时传 <userData>\engines；workspace 由 MUSIC_COVER_DATA 指定）。

  安装后目录（默认）：
    engines\app-venv\Scripts\python.exe
    engines\uvr-venv\Scripts\python.exe 与 Scripts\audio-separator.exe
    engines\Applio\.venv\Scripts\python.exe 与 engines\Applio\core.py
    workspace\settings.json

  注意：本脚本在 macOS 开发机上编写并做静态审查，未在 Windows 实机跑过；如遇问题请附上
  终端输出反馈。详见 docs\INSTALL.md。

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1
  powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1 -WithModels
  powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1 -ApplioBackend CPU

.NOTES
  环境变量（可选）：
    HTTPS_PROXY / https_proxy   透传给 uv / git / curl；例如 http://127.0.0.1:7897
    UV_DEFAULT_INDEX            PyPI 镜像，例如 https://pypi.tuna.tsinghua.edu.cn/simple
    PIP_INDEX_URL               未设 UV_DEFAULT_INDEX 时作为默认源
    PIP_EXTRA_INDEX_URL         未设 UV_EXTRA_INDEX_URL 时作为附加源
    UV_OFFLINE=1                离线模式（仅用 uv 缓存；首次安装不适用）
    UV_HTTP_TIMEOUT             下载超时秒数（默认 300）
    UV_BIN                      指定 uv.exe 路径
    MUSIC_COVER_PYTHON_VERSION  默认 3.12；也可填已安装的 Python 3.12 解释器路径
    MUSIC_COVER_DATA            自定义 workspace 目录（默认 <repo>\workspace）
    APPLIO_REPO                 Applio 仓库地址（默认 https://github.com/IAHispano/Applio.git）
    FFMPEG_BIN                  指定 ffmpeg.exe 路径
#>
[CmdletBinding()]
param(
    [string]$EnginesDir = "",
    [string]$WorkspaceDir = "",
    [switch]$WithModels,
    [switch]$Update,
    [switch]$UpdateApplio,
    [switch]$SkipApp,
    [switch]$SkipUvr,
    [switch]$SkipApplio,
    [switch]$SkipEngines,
    [switch]$NoUvInstall,
    [ValidateSet("Auto", "CUDA", "CPU")]
    [string]$ApplioBackend = "Auto",
    [switch]$Yes,
    [switch]$Help
)

$ErrorActionPreference = "Stop"
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }

function Show-Usage {
    $usage = @'
MusicCover Studio · Windows 一键安装（PowerShell 5.1+）

用法（在仓库根目录打开 PowerShell）：
  powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1 [选项]

选项：
  -EnginesDir <dir>        引擎安装目录（默认 <repo>\engines；Electron 打包版传 <userData>\engines）
  -WorkspaceDir <dir>      工作区目录（默认读取 MUSIC_COVER_DATA 或使用 <repo>\workspace）
  -WithModels              安装完成后立即下载缺失模型（约 1.5 GB；Electron 安装/修复默认启用；
                           下载失败不会中止安装，可在应用「设置 → 缺失依赖」一键重试）
  -Update                  强制同步已有 venv 的依赖（默认健康则跳过）
  -UpdateApplio            对已有 <engines>\Applio 执行 git pull --ff-only 并同步依赖
  -SkipApp                 跳过 app-venv（主程序/后端环境）
  -SkipUvr                 跳过 uvr-venv（UVR 人声分离环境）
  -SkipApplio              跳过 Applio（RVC 环境）
  -SkipEngines             等价于 -SkipUvr -SkipApplio
  -NoUvInstall             找不到 uv 时不自动安装（直接报错）
  -Yes                     非交互确认（兼容 Electron/CI 调用；脚本本身不会询问或暂停）
  -ApplioBackend Auto|CUDA|CPU
                           Applio 的 PyTorch 后端，默认 Auto（检测到 nvidia-smi 用 CUDA，否则 CPU）；
                           CUDA 走 https://download.pytorch.org/whl/cu128，CPU 走 .../whl/cpu 并去掉
                           onnxruntime-gpu/nvidia-* 包（改用 onnxruntime CPU 包）。
  -Help                    显示帮助

说明：
  - 脚本不会询问/暂停（Electron run_setup 以 stdin=ignore 非交互调用）；日志由 Electron 写入 userData\logs\setup.log。
  - 本脚本不会自动安装 ffmpeg；检测不到时会提示 winget install Gyan.FFmpeg（或写入已有路径）。
  - 本脚本不会自动安装 git；请先安装 Git for Windows（https://git-scm.com/download/win）。
  - 模型文件（UVR / RVC 预训练 / 多人声，约 1.5 GB；RVC 预训练约 780 MB）：Electron 安装/修复（-WithModels）
    会默认下载；下载失败不会导致安装失败（退出码 0），可稍后在应用「设置 → 缺失依赖」一键重试，或设代理后重跑 -WithModels。
    单独命令行运行默认不下载；也可用 -WithModels 或稍后在应用内设置页下载。
  - 脚本可重复运行：已完成的步骤自动跳过，不会删除已有引擎和模型。
'@
    Write-Host $usage
}

if ($Help) { Show-Usage; exit 0 }
if ($SkipEngines) { $SkipUvr = $true; $SkipApplio = $true }

# ---------------------------------------------------------------------------
# 输出工具与全局错误处理
# ---------------------------------------------------------------------------
$script:StepNo = 0
function Step([string]$Text) {
    $script:StepNo++
    Write-Host ""
    Write-Host "==> $Text" -ForegroundColor Cyan
}
function Info([string]$Text) { Write-Host "    $Text" }
function Ok([string]$Text)   { Write-Host "[ok] $Text" -ForegroundColor Green }
function Warn([string]$Text) { Write-Host "[警告] $Text" -ForegroundColor Yellow }
function Fail([string]$Text) { Write-Host "[错误] $Text" -ForegroundColor Red; exit 1 }

trap {
    $hint = @'
常见原因与处理：
  - 网络/下载失败：先在 PowerShell 设置代理再重试，例如：
      $env:HTTPS_PROXY = "http://127.0.0.1:7897"; $env:HTTP_PROXY = "http://127.0.0.1:7897"
    或换 PyPI 镜像：
      $env:UV_DEFAULT_INDEX = "https://pypi.tuna.tsinghua.edu.cn/simple"
  - uv 下载 Python 3.12 失败：先设置代理；或指定已安装的 Python 3.12：
      $env:MUSIC_COVER_PYTHON_VERSION = "C:\Path\To\python.exe"; powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1
  - git clone Applio 失败：设置代理后重试；或手动克隆到 engines\Applio（或 -EnginesDir 指定目录下）再运行本脚本
  - 本脚本可重复运行：已完成的步骤会自动跳过，不会删除已有引擎和模型。
'@
    Write-Host ""
    Write-Host "[错误] 安装未完成：$($_.Exception.Message)" -ForegroundColor Red
    Write-Host $hint -ForegroundColor Yellow
    exit 1
}

# ---------------------------------------------------------------------------
# 路径与常量
# ---------------------------------------------------------------------------
$Root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")).Path
Set-Location -LiteralPath $Root

$EnginesRoot = if ($EnginesDir) { $EnginesDir } elseif ($env:MUSIC_COVER_ENGINES_DIR) { $env:MUSIC_COVER_ENGINES_DIR } else { Join-Path $Root "engines" }
if (-not [System.IO.Path]::IsPathRooted($EnginesRoot)) { $EnginesRoot = Join-Path $Root $EnginesRoot }
New-Item -ItemType Directory -Force -Path $EnginesRoot | Out-Null
$Engines  = (Resolve-Path -LiteralPath $EnginesRoot).Path
$env:MUSIC_COVER_ENGINES_DIR = $Engines
$AppVenv  = Join-Path $Engines "app-venv"
$AppPy    = Join-Path $AppVenv "Scripts\python.exe"
$UvrVenv  = Join-Path $Engines "uvr-venv"
$UvrPy    = Join-Path $UvrVenv "Scripts\python.exe"
$UvrBin   = Join-Path $UvrVenv "Scripts\audio-separator.exe"
$RvcDir   = Join-Path $Engines "Applio"
$RvcPy    = Join-Path $RvcDir ".venv\Scripts\python.exe"
$ApplioRepo = if ($env:APPLIO_REPO) { $env:APPLIO_REPO } else { "https://github.com/IAHispano/Applio.git" }
$PySpec   = if ($env:MUSIC_COVER_PYTHON_VERSION) { $env:MUSIC_COVER_PYTHON_VERSION } else { "3.12" }
if ($WorkspaceDir) { $env:MUSIC_COVER_DATA = $WorkspaceDir }
$Workspace = if ($env:MUSIC_COVER_DATA) { $env:MUSIC_COVER_DATA } else { Join-Path $Root "workspace" }

if (-not $env:UV_HTTP_TIMEOUT) { $env:UV_HTTP_TIMEOUT = "300" }
$env:PYTHONUTF8 = "1"
if (-not $env:UV_DEFAULT_INDEX -and $env:PIP_INDEX_URL) { $env:UV_DEFAULT_INDEX = $env:PIP_INDEX_URL }
if (-not $env:UV_EXTRA_INDEX_URL -and $env:PIP_EXTRA_INDEX_URL) { $env:UV_EXTRA_INDEX_URL = $env:PIP_EXTRA_INDEX_URL }

if ($env:OS -ne "Windows_NT") {
    Warn "本脚本面向 Windows（当前系统环境变量 OS=$($env:OS)）；请仅在 Windows 上运行。"
}

if ($Yes) { $env:MUSIC_COVER_NONINTERACTIVE = "1" }
Write-Host "MusicCover Studio · Windows 安装（v0.2 Electron 后端环境）"
Write-Host "  仓库根目录 : $Root"
Write-Host "  引擎目录   : $Engines"
Write-Host "  工作区目录 : $Workspace"
Write-Host "  Python 版本: ${PySpec}（由 uv 准备）"
if ($env:HTTPS_PROXY -or $env:https_proxy) {
    Write-Host "  代理       : 已设置（透传给 uv / git）"
} else {
    Write-Host "  代理       : 未设置（网络慢/无法访问 GitHub 时可 `$env:HTTPS_PROXY='http://127.0.0.1:7897'）"
}
if ($env:UV_DEFAULT_INDEX) { Write-Host "  PyPI 源    : $($env:UV_DEFAULT_INDEX)" }
if ($env:UV_OFFLINE -eq "1") { Write-Host "  uv 模式    : 离线（UV_OFFLINE=1）" }

New-Item -ItemType Directory -Force -Path $Engines | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $Workspace "models\uvr") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $Workspace "models\rvc") | Out-Null

# ---------------------------------------------------------------------------
# 辅助函数
# ---------------------------------------------------------------------------
function Invoke-NativeQuiet {
    param(
        [string]$Exe,
        [string[]]$Arguments,
        [string]$WorkingDirectory = ""
    )
    $old = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $pushed = $false
    try {
        if ($WorkingDirectory) {
            Push-Location -LiteralPath $WorkingDirectory
            $pushed = $true
        }
        & $Exe @Arguments *> $null
        return ($LASTEXITCODE -eq 0)
    } catch {
        return $false
    } finally {
        if ($pushed) { Pop-Location }
        $ErrorActionPreference = $old
    }
}

function Test-AppHealth {
    if (-not (Test-Path -LiteralPath $AppPy)) { return $false }
    return (Invoke-NativeQuiet -Exe $AppPy -Arguments @("-c", "import ncmdump, sherpa_onnx, numpy, soundfile, requests, psutil"))
}

function Test-UvrHealth {
    if (-not (Test-Path -LiteralPath $UvrPy)) { return $false }
    if (-not (Test-Path -LiteralPath $UvrBin)) { return $false }
    return (Invoke-NativeQuiet -Exe $UvrPy -Arguments @("-c", "import audio_separator"))
}

function Test-ApplioHealth {
    if (-not (Test-Path -LiteralPath (Join-Path $RvcDir "core.py"))) { return $false }
    if (-not (Test-Path -LiteralPath $RvcPy)) { return $false }
    $imports = "import torch, faiss, librosa, soundfile, onnxruntime, torchcrepe, torchfcpe, transformers, einops, click, tensorboard"
    if (-not (Invoke-NativeQuiet -Exe $RvcPy -Arguments @("-c", $imports))) { return $false }
    return (Invoke-NativeQuiet -Exe $RvcPy -Arguments @("core.py", "--help") -WorkingDirectory $RvcDir)
}

function Find-Uv {
    if ($env:UV_BIN -and (Test-Path -LiteralPath $env:UV_BIN)) { return $env:UV_BIN }
    $cmd = Get-Command uv -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $candidates = @()
    if ($env:USERPROFILE) {
        $candidates += (Join-Path $env:USERPROFILE ".local\bin\uv.exe")
        $candidates += (Join-Path $env:USERPROFILE ".cargo\bin\uv.exe")
    }
    if ($env:LOCALAPPDATA) {
        $candidates += (Join-Path $env:LOCALAPPDATA "Programs\uv\uv.exe")
    }
    foreach ($c in $candidates) {
        if (Test-Path -LiteralPath $c) { return $c }
    }
    return $null
}

function Invoke-Uv {
    param([string[]]$UvArgs)
    & $script:Uv @UvArgs
    if ($LASTEXITCODE -ne 0) {
        throw "uv 执行失败（退出码 ${LASTEXITCODE}）：uv $($UvArgs -join ' ')"
    }
}

function Find-Ffmpeg {
    if ($env:FFMPEG_BIN -and (Test-Path -LiteralPath $env:FFMPEG_BIN)) { return $env:FFMPEG_BIN }
    $cmd = Get-Command ffmpeg -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    return $null
}

function Pick-HelperPython {
    foreach ($c in @($AppPy, $UvrPy, $RvcPy)) {
        if (Test-Path -LiteralPath $c) { return $c }
    }
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    return $null
}

# ---------------------------------------------------------------------------
# 1/7 uv 与 Python
# ---------------------------------------------------------------------------
Step "1/7 检查 uv 与 Python"
$script:Uv = Find-Uv
if (-not $script:Uv) {
    if ($NoUvInstall) {
        throw "未找到 uv（-NoUvInstall 禁止自动安装）。请先安装 uv：winget install --id=astral-sh.uv -e，或参考 https://docs.astral.sh/uv/ ，或设置 UV_BIN。"
    }
    Info "未找到 uv，使用官方脚本安装（irm https://astral.sh/uv/install.ps1 | iex）..."
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex"
    if ($LASTEXITCODE -ne 0) {
        throw "uv 自动安装失败。可改用 winget install --id=astral-sh.uv -e 或手动安装后重试；网络问题请先设置代理。"
    }
    $env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
    $script:Uv = Find-Uv
    if (-not $script:Uv) {
        throw "uv 安装后仍未找到。请重新打开 PowerShell 后再运行本脚本，或设置 UV_BIN 指向 uv.exe。"
    }
}
$uvVer = (& $script:Uv --version | Select-Object -First 1)
Ok "uv: $uvVer"
Info "Python: ${PySpec}（若本机没有，uv 会自动下载 CPython 3.12）"

# ---------------------------------------------------------------------------
# 2/7 ffmpeg
# ---------------------------------------------------------------------------
Step "2/7 检查 ffmpeg"
$FfmpegBin = Find-Ffmpeg
$FfmpegState = ""
if ($FfmpegBin) {
    Ok "ffmpeg: $FfmpegBin"
    $FfmpegState = "就绪: $FfmpegBin"
} else {
    $FfmpegBin = $null
    Warn "未找到 ffmpeg：导入/裁剪/导出 mp3、RVC 预处理等会用到它。"
    Info "推荐安装：winget install --id Gyan.FFmpeg -e（安装后重开 PowerShell）"
    Info "或从 https://www.gyan.dev/ffmpeg/builds/ 下载，把 bin 目录加入 PATH；本脚本不会自动安装 ffmpeg。"
    Info "装好后重新运行本脚本，可把 ffmpeg 路径写入 workspace\settings.json。"
    $FfmpegState = "未找到（需手动安装，见 docs\INSTALL.md）"
}

# ---------------------------------------------------------------------------
# 3/7 主程序环境 app-venv（Electron 后端 Python 环境）
# ---------------------------------------------------------------------------
Step "3/7 主程序环境（${AppVenv}）"
function Install-App {
    if (-not (Test-Path -LiteralPath $AppPy)) {
        if (Test-Path -LiteralPath $AppVenv) {
            Warn "检测到不完整的 ${AppVenv}，将重建"
            Invoke-Uv -UvArgs @("venv", "--clear", $AppVenv, "--python", $PySpec)
        } else {
            Invoke-Uv -UvArgs @("venv", $AppVenv, "--python", $PySpec)
        }
    }
    Info "安装 requirements.txt（ncmdump / sherpa-onnx / numpy / soundfile / requests / psutil；Electron 后端依赖）..."
    Invoke-Uv -UvArgs @("pip", "install", "--python", $AppPy, "-r", (Join-Path $Root "requirements.txt"))
    if (-not (Test-AppHealth)) {
        throw "主程序环境自检失败（import ncmdump/sherpa_onnx/numpy/soundfile/requests/psutil 不通过）。可重新运行本脚本，或检查上面的安装输出。"
    }
}

$AppState = ""
if ($SkipApp) {
    Warn "已跳过主程序环境（-SkipApp）"
    if (Test-AppHealth) { $AppState = "跳过（已有可用环境）" } else { $AppState = "已跳过（当前没有可用的 app-venv）" }
} elseif (-not $Update -and (Test-AppHealth)) {
    Ok "$AppVenv 已就绪，跳过（加 -Update 可强制同步依赖）"
    $AppState = "就绪（复用已有）"
} else {
    Info "创建/更新 $AppVenv ..."
    Install-App
    Ok "$AppVenv 就绪：$AppPy"
    $AppState = "就绪"
}

# ---------------------------------------------------------------------------
# 4/7 UVR 环境 uvr-venv
# ---------------------------------------------------------------------------
Step "4/7 UVR 人声分离环境（${UvrVenv}）"
function Install-Uvr {
    if (-not (Test-Path -LiteralPath $UvrPy)) {
        if (Test-Path -LiteralPath $UvrVenv) {
            Warn "检测到不完整的 ${UvrVenv}，将重建"
            Invoke-Uv -UvArgs @("venv", "--clear", $UvrVenv, "--python", $PySpec)
        } else {
            Invoke-Uv -UvArgs @("venv", $UvrVenv, "--python", $PySpec)
        }
    }
    Info "安装 requirements-uvr.txt（audio-separator[cpu]，会下载 torch/onnxruntime；首次约 1–2 GB，请耐心等待）..."
    Invoke-Uv -UvArgs @("pip", "install", "--python", $UvrPy, "-r", (Join-Path $Root "requirements-uvr.txt"))
    if (-not (Test-Path -LiteralPath $UvrBin)) {
        throw "未生成 audio-separator 入口脚本（期望 ${UvrBin}）。可尝试 -Update 重装，或检查 requirements-uvr.txt 的 [cpu] extra。"
    }
    if (-not (Test-UvrHealth)) {
        throw "UVR 环境自检失败（import audio_separator 不通过）。请查看上方安装输出。"
    }
}

$UvrState = ""
if ($SkipUvr) {
    Warn "已跳过 UVR 环境（-SkipUvr）"
    if (Test-UvrHealth) { $UvrState = "跳过（已有可用环境）" } else { $UvrState = "已跳过（当前没有可用的 uvr-venv）" }
} elseif (-not $Update -and (Test-UvrHealth)) {
    Ok "$UvrVenv 已就绪，跳过（加 -Update 可强制同步依赖）"
    $UvrState = "就绪（复用已有）"
} else {
    Info "创建/更新 $UvrVenv ..."
    Install-Uvr
    Ok "$UvrVenv 就绪：$UvrPy"
    $UvrState = "就绪"
}

# ---------------------------------------------------------------------------
# 5/7 RVC 引擎 Applio
# ---------------------------------------------------------------------------
Step "5/7 RVC 引擎（${RvcDir}）"
$ApplioState = ""
$BackendState = ""

function Install-ApplioDeps([string]$Backend, [string]$ReqEngine) {
    $installReq = $ReqEngine
    if ($Backend -eq "CUDA") {
        $torchIndex = "https://download.pytorch.org/whl/cu128"
    } else {
        $torchIndex = "https://download.pytorch.org/whl/cpu"
        # CPU-only Windows: requirements-engine.txt unconditionally pulls onnxruntime-gpu + nvidia-*
        # (sys_platform == "win32") which are unused without an NVIDIA GPU and cost several GB.
        # Replace them with the CPU onnxruntime and install torch from the CPU wheel index.
        $cpuReq = Join-Path $RvcDir "requirements-engine-cpu.txt"
        $srcLines = Get-Content -LiteralPath $ReqEngine -Encoding UTF8
        $outLines = New-Object System.Collections.Generic.List[string]
        $outLines.Add("# Auto-generated by scripts/setup_windows.ps1 (ApplioBackend=CPU).")
        $outLines.Add("# Derived from requirements-engine.txt: onnxruntime-gpu -> onnxruntime (CPU), nvidia-* dropped.")
        foreach ($line in $srcLines) {
            $t = $line.Trim()
            if ($t -match '^onnxruntime-gpu(\s*[=<>!~].*)?$') {
                $outLines.Add("onnxruntime>=1.17.0")
                continue
            }
            if ($t -match '^nvidia-[A-Za-z0-9_-]+(\s*[=<>!~].*)?$') { continue }
            $outLines.Add($line)
        }
        [System.IO.File]::WriteAllLines($cpuReq, $outLines.ToArray(), (New-Object System.Text.UTF8Encoding -ArgumentList $false))
        $installReq = $cpuReq
    }
    Info "安装 Applio requirements-engine.txt（只装引擎依赖，不装 Gradio 界面；后端=${Backend}，torch 源: ${torchIndex}）..."
    Info "首次会下载 torch / torchaudio / transformers / faiss 等，约 2–4 GB（CUDA 版更大），请耐心等待..."
    Invoke-Uv -UvArgs @("pip", "install", "--python", $RvcPy, "-r", $installReq, "--extra-index-url", $torchIndex, "--index-strategy", "unsafe-best-match")
    if (-not (Test-ApplioHealth)) {
        throw "Applio 环境自检失败（import / core.py --help 不通过）。请查看上方安装输出；可加 -Update 重试，或换 -ApplioBackend CPU/CUDA。"
    }
}

if ($SkipApplio) {
    Warn "已跳过 Applio（-SkipApplio）"
    if (Test-ApplioHealth) { $ApplioState = "跳过（已有可用环境）" } else { $ApplioState = "已跳过（当前没有可用的 Applio 环境）" }
} else {
    if (-not (Test-Path -LiteralPath (Join-Path $RvcDir "core.py"))) {
        if (Test-Path -LiteralPath $RvcDir) {
            throw "$RvcDir 已存在但不是有效的 Applio 仓库（找不到 core.py）。请先删除该目录后重试，或手动克隆 Applio 到该位置。"
        }
        if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
            throw "缺少 git。请先安装 Git for Windows（https://git-scm.com/download/win），重开 PowerShell 后重试。"
        }
    Info "克隆 Applio 到 ${RvcDir}（--depth 1）..."
        $env:GIT_TERMINAL_PROMPT = "0"
        & git clone --depth 1 $ApplioRepo $RvcDir
        if ($LASTEXITCODE -ne 0) {
            throw "克隆 Applio 失败。可先设置代理 `$env:HTTPS_PROXY='http://127.0.0.1:7897' 后重试；或手动执行：git clone $ApplioRepo `"$RvcDir`""
        }
        Ok "Applio 克隆完成"
    } else {
        $short = ""
        if (Test-Path -LiteralPath (Join-Path $RvcDir ".git")) {
            $oldEap = $ErrorActionPreference
            $ErrorActionPreference = "Continue"
            try {
                $short = (& git -C $RvcDir rev-parse --short HEAD 2>$null | Select-Object -First 1)
            } catch {
                $short = ""
            } finally {
                $ErrorActionPreference = $oldEap
            }
        }
        if (-not $short) { $short = "非 git 目录" }
        Ok "$RvcDir 已存在（${short}）"
        if ($UpdateApplio -and (Test-Path -LiteralPath (Join-Path $RvcDir ".git"))) {
            Info "更新 Applio（git pull --ff-only）..."
            & git -C $RvcDir pull --ff-only
            if ($LASTEXITCODE -eq 0) { Ok "Applio 已更新" } else { Warn "git pull 失败（可能有本地修改或网络问题），继续使用当前版本" }
        }
    }
    $ReqEngine = Join-Path $RvcDir "requirements-engine.txt"
    if (-not (Test-Path -LiteralPath $ReqEngine)) {
        throw "找不到 ${ReqEngine}，Applio 仓库结构异常；请删除 $RvcDir 后重试。"
    }

    if (-not $Update -and -not $UpdateApplio -and (Test-ApplioHealth)) {
        Ok "$RvcDir\.venv 已就绪，跳过依赖安装（加 -Update 可强制同步）"
        $ApplioState = "就绪（复用已有）"
    } else {
        # Decide CUDA vs CPU.
        $backend = $ApplioBackend
        $backendWhy = "用户指定"
        if ($backend -eq "Auto") {
            if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
                $backend = "CUDA"; $backendWhy = "Auto：检测到 nvidia-smi"
            } else {
                $backend = "CPU"; $backendWhy = "Auto：未检测到 nvidia-smi"
            }
        }
        $BackendState = "${backend}（${backendWhy}）"
        Info "Applio 后端：$BackendState"
        if ($backend -eq "CUDA") {
            Info "CUDA 模式：torch 走 cu128 源，并按 Applio 原样安装 onnxruntime-gpu + nvidia-*（需 NVIDIA 驱动支持 CUDA 12；显存建议 ≥6GB）"
        } else {
            Info "CPU 模式：torch 走 CPU 源；生成 requirements-engine-cpu.txt（去掉 onnxruntime-gpu/nvidia-*，改用 onnxruntime CPU 包）"
            Info "如之后想启用 CUDA：先删除 $RvcDir\.venv（CPU/CUDA 的 torch 版本号相同，uv 不会自动替换），再运行：powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1 -ApplioBackend CUDA"
        }
        if (-not (Test-Path -LiteralPath $RvcPy)) {
            $rvcVenv = Join-Path $RvcDir ".venv"
            if (Test-Path -LiteralPath $rvcVenv) {
                Warn "检测到不完整的 $RvcDir\.venv，将重建"
                Invoke-Uv -UvArgs @("venv", "--clear", $rvcVenv, "--python", $PySpec)
            } else {
                Invoke-Uv -UvArgs @("venv", $rvcVenv, "--python", $PySpec)
            }
        }
        Install-ApplioDeps -Backend $backend -ReqEngine $ReqEngine
        Ok "$RvcDir\.venv 就绪：$RvcPy"
        $ApplioState = "就绪（后端 ${backend}）"
    }
}

# ---------------------------------------------------------------------------
# 6/7 settings.json
# ---------------------------------------------------------------------------
Step "6/7 写入 workspace\settings.json"
$helperPy = Pick-HelperPython
$SettingsState = ""
$SettingsPyForModels = $helperPy
if (-not $helperPy) {
    Warn "找不到可用 Python 来写入 settings.json；应用首次启动时会自动探测引擎路径。"
    $SettingsState = "未写入（缺少 Python）"
} else {
    $settingsArgs = @(
        "--uvr-models-dir", (Join-Path $Workspace "models\uvr"),
        "--rvc-models-dir", (Join-Path $Workspace "models\rvc")
    )
    if (Test-Path -LiteralPath $UvrPy)  { $settingsArgs += @("--uvr-python", $UvrPy) }
    if (Test-Path -LiteralPath (Join-Path $RvcDir "core.py")) { $settingsArgs += @("--rvc-dir", $RvcDir) }
    if (Test-Path -LiteralPath $RvcPy)  { $settingsArgs += @("--rvc-python", $RvcPy) }
    if ($FfmpegBin) { $settingsArgs += @("--ffmpeg", $FfmpegBin) }
    & $helperPy (Join-Path $Root "scripts\configure_settings.py") @settingsArgs
    if ($LASTEXITCODE -ne 0) { throw "写入 workspace\settings.json 失败。" }
    $SettingsState = (Join-Path $Workspace "settings.json")
}

# ---------------------------------------------------------------------------
# 7/7 模型
# ---------------------------------------------------------------------------
Step "7/7 模型文件"
$ModelsState = ""
if ($WithModels) {
    # issue #1（v0.2.3）：模型下载是「尽力而为」——失败只 Warning 并继续，运行环境安装仍成功（退出码 0），
    # 缺失模型可在应用「设置 → 缺失依赖」一键重试（无需重装运行环境）。
    if (-not $SettingsPyForModels) {
        Write-Warning "无法下载模型：找不到可用的 Python 解释器；运行环境安装继续。可稍后在应用「设置 → 缺失依赖」一键重试。"
        $ModelsState = "未全部完成（可在应用「设置 → 缺失依赖」一键重试）"
    } else {
        Info "运行 scripts\download_models.py 下载缺失模型（UVR / RVC 预训练 / 多人声，合计约 1.5 GB）..."
        Info "如网络慢或失败：设置代理后重试，或稍后在应用「设置 → 缺失依赖」一键重试（下载失败不会中止安装）。"
        & $SettingsPyForModels (Join-Path $Root "scripts\download_models.py")
        if ($LASTEXITCODE -ne 0) {
            Write-Warning "模型下载未全部成功（运行环境已就绪，安装继续）。可稍后在应用「设置 → 缺失依赖」一键重试，或设置代理后运行：& '$SettingsPyForModels' scripts\download_models.py"
            $ModelsState = "未全部完成（可在应用「设置 → 缺失依赖」一键重试）"
        } else {
            $ModelsState = "下载完成（缺失项已安装）"
        }
    }
} else {
    Info "安装脚本默认不下载模型（UVR / RVC 预训练 / 多人声模型合计约 1.5 GB）。"
    Info "主路径：启动应用 → 「设置」页 → 「一键下载缺失依赖」。"
    if ($SettingsPyForModels) {
        Info "命令行方式：& '$SettingsPyForModels' scripts\download_models.py（或重新运行本脚本加 -WithModels）。"
    } else {
        Info "命令行方式：python scripts\download_models.py（或重新运行本脚本加 -WithModels）。"
    }
    $ModelsState = "待下载（应用「设置」页一键下载，或 setup -WithModels）"
}

# ---------------------------------------------------------------------------
# 完成汇总
# ---------------------------------------------------------------------------
Write-Host ""
Write-Host "================ 安装完成 ================" -ForegroundColor Green
Write-Host "  引擎目录   : $Engines"
Write-Host "  主程序环境 : $AppState"
Write-Host "  UVR 环境   : $UvrState"
Write-Host "  RVC 引擎   : $ApplioState"
if ($BackendState) { Write-Host "  Applio 后端: $BackendState" }
Write-Host "  ffmpeg     : $FfmpegState"
Write-Host "  settings   : $SettingsState"
Write-Host "  模型       : $ModelsState"
Write-Host ""
Write-Host "下一步："
Write-Host "  1) 启动应用：双击 scripts\start_windows.bat（Electron 外壳；需先 npm install 并 npm run build:web）"
Write-Host "     （或在仓库根执行：scripts\start_windows.bat）"
Write-Host "  2) 若提示缺少模型/依赖：到「设置」页点击「一键下载缺失依赖」重试（下载失败不影响运行环境）；模型就绪后即可导入歌曲开始使用。"
Write-Host "  3) 详细说明与常见问题：docs\INSTALL.md"
if ($SkipUvr -or $SkipApplio) {
    Write-Host ""
    Write-Host "提示：本次跳过了部分引擎。若对应环境实际未安装，分离 / RVC 功能将不可用；" -ForegroundColor Yellow
    Write-Host "      请去掉 -SkipUvr / -SkipApplio / -SkipEngines 后重新运行本脚本。" -ForegroundColor Yellow
}
if (-not $FfmpegBin) {
    Write-Host ""
    Write-Host "提示：ffmpeg 尚未安装，部分功能会报错；请执行 winget install --id Gyan.FFmpeg -e 后重新运行本脚本。" -ForegroundColor Yellow
}
Write-Host ""
exit 0
