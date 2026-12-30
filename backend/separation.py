"""Import + separation tasks for MusicCover Studio.

``TASKS = {"import": import_task, "separate": separate_task}`` — both follow the
``(job, params) -> dict`` contract and run inside a JobManager worker thread.

Import
------
Each input path becomes a new project (no directories).  ``.ncm`` files are decrypted with
``backend.ncm`` (ncmdump) directly into ``original/``; normal audio/video files are copied
byte-for-byte.  All paths are validated up-front and a failed file rolls back every project
created by the same job, so a failed import never leaves half-created projects behind.

v0.2 (CONTRACT_V2 §5) options on ``import``:

- ``ephemeral: true`` -> project gets ``"ephemeral": true`` and its name is prefixed with
  ``"临时 · "`` (the base name still comes from NCM metadata / the file name).  Ephemeral
  projects are created by the standalone tool pages and are filtered out of the project
  list by the frontend (``cleanup_tool_projects`` removes them).
- ``name: str`` -> custom project name; honoured only when a single path is imported
  (overrides the NCM metadata title / file name); ignored for multi-path imports and
  when empty/whitespace.

Separate
--------
Pipeline: source -> WAV 44.1k -> UVR vocals/instrumental -> dereverb -> denoise -> optional
multi-singer diarization -> final stems.  Every intermediate file lives in
``<project>/.tmp_sep/`` and is removed in ``finally`` on success *and* failure.  Only the
final stems are moved into ``stems/``; all previous stems (including converted) are removed
when the new stems are written atomically at the end of the task.  A missing UVR model
raises a readable error; an unavailable/failing diarization module degrades gracefully to a
single ``vocals`` stem.

All heavy dependencies (audio-separator via subprocess, backend.diarization, ncmdump) are
loaded lazily so importing this module never blocks the bridge.
"""
from __future__ import annotations

import re
import os
import signal
import shutil
import subprocess
import threading
import time
import urllib.parse
from collections import deque
from pathlib import Path

from . import config, covers, media, ncm, store

# --------------------------------------------------------------------------- constants
UVR_MODELS: dict[str, dict] = {
    "hq3": {
        "filename": "UVR-MDX-NET-Inst_HQ_3.onnx",
        "label": "UVR · MDX HQ3 人声模型",
        "size_mb": 64,
    },
    "kim": {
        "filename": "Kim_Vocal_2.onnx",
        "label": "UVR · Kim Vocal 2 人声模型",
        "size_mb": 64,
    },
    "karaoke": {
        "filename": "5_HP-Karaoke-UVR.pth",
        "label": "UVR · Karaoke 人声模型",
        "size_mb": 121,
    },
    "dereverb": {
        "filename": "UVR-DeEcho-DeReverb.pth",
        "label": "UVR 去混响模型（DeEcho-DeReverb）",
        "size_mb": 213,
    },
    "denoise": {
        "filename": "UVR-DeNoise.pth",
        "label": "UVR 降噪模型（DeNoise）",
        "size_mb": 121,
    },
}

# local file name -> (upstream relative path in TRvlvr/application_data, label)
UVR_AUX: dict[str, dict] = {
    "download_checks.json": {
        "upstream": "filelists/download_checks.json",
        "label": "UVR 模型索引 download_checks.json",
        "size_mb": 0.1,
    },
    "vr_model_data.json": {
        "upstream": "vr_model_data/model_data_new.json",
        "label": "UVR VR 模型索引 vr_model_data.json",
        "size_mb": 0.1,
    },
    "mdx_model_data.json": {
        "upstream": "mdx_model_data/model_data_new.json",
        "label": "UVR MDX 模型索引 mdx_model_data.json",
        "size_mb": 0.1,
    },
}

VOCAL_MODEL_ALIASES = ("hq3", "kim", "karaoke")
DEFAULT_OPTIONS = {
    "vocal_model": "hq3",
    "dereverb": True,
    "denoise": True,
    "multi_singer": False,
}

# Extensions accepted by the import task (audio + video containers with an audio stream).
AUDIO_EXTS = {
    ".mp3", ".wav", ".flac", ".m4a", ".aac", ".ogg", ".oga", ".opus", ".wma",
    ".aiff", ".aif", ".alac", ".mp4", ".m4v", ".mkv", ".mov", ".webm", ".3gp", ".amr",
}
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".heic", ".tif", ".tiff", ".svg", ".ico"}

_UVR_TIMEOUT = 3600  # seconds per audio-separator invocation (generous for CPU-only runs)
_LOCK_WAIT = 1800  # max seconds a duplicate separate job waits for the running one

_project_locks: dict[str, threading.Lock] = {}
_locks_guard = threading.Lock()

_ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
_TQDM_RE = re.compile(r"(\d{1,3})%\|")
_LOG_RE = re.compile(r"^\d{4}-\d{2}-\d{2} [0-9:.]+ - ([A-Z]+) - ([\w.]+) - (.*)$")
_UPLOAD_PREFIX_RE = re.compile(r"^\d{13}_")
_EPHEMERAL_PREFIX = "临时 · "
_NOISE_PREFIXES = (
    "Separator version",
    "Operating System:",
    "System:",
    "Python Version:",
    "PyTorch Version:",
    "FFmpeg installed:",
    "ONNX Runtime",
    "Apple Silicon",
    "ONNXruntime",
    "Hash of model file",
    "Input audio subtype:",
    "Detected input bit depth:",
    "Clearing input audio file paths",
    "Audio duration is",
    "Using pydub for writing",
    "Writing output with",
)


# --------------------------------------------------------------------------- small utils
def _project_lock(pid: str) -> threading.Lock:
    with _locks_guard:
        lock = _project_locks.get(pid)
        if lock is None:
            lock = threading.Lock()
            _project_locks[pid] = lock
        return lock


def _file_ok(path: Path) -> bool:
    try:
        return path.is_file() and path.stat().st_size > 0
    except OSError:
        return False


def _uvr_models_dir() -> Path:
    s = config.resolved_settings()
    raw = str(s.get("uvr_models_dir") or "").strip()
    if raw:
        return Path(raw).expanduser()
    # Fresh install: download destination before the directory exists.
    return (config.WORKSPACE / "models" / "uvr").resolve()


def _require_project(project_id: str) -> dict:
    pid = str(project_id or "").strip()
    if not pid:
        raise RuntimeError("缺少 project_id 参数")
    try:
        project = store.get_project(pid)
    except ValueError:
        raise RuntimeError(f"项目不存在或已被删除：{pid}") from None
    if not project:
        raise RuntimeError(f"项目不存在或已被删除：{pid}")
    if not store.project_dir(pid).is_dir():
        raise RuntimeError(f"项目目录不存在或已被删除：{pid}")
    return project


def _ensure_project_alive(pid: str) -> None:
    if not store.project_file(pid).is_file():
        raise RuntimeError("项目已被删除，任务已取消。")


def _cleanup_ghost(pid: str, project_dir: Path) -> None:
    """If the project was deleted mid-run, remove any directory we may have recreated."""
    try:
        if project_dir.is_dir() and not store.project_file(pid).is_file():
            shutil.rmtree(project_dir, ignore_errors=True)
    except OSError:
        pass


def _cleanup_stale_tmp(project_dir: Path, keep: Path | None = None) -> None:
    """Remove temp dirs/files left behind by a crashed previous run (``.tmp*``).

    ``keep`` (the current run's temp dir) is never removed.
    """
    keep_name = keep.name if keep is not None else None
    try:
        if not project_dir.is_dir():
            return
        for p in project_dir.iterdir():
            if p.name.startswith(".tmp"):
                if keep_name is not None and p.name == keep_name:
                    continue
                if p.is_dir():
                    shutil.rmtree(p, ignore_errors=True)
                else:
                    try:
                        p.unlink()
                    except OSError:
                        pass
    except OSError:
        pass


def _stage_ranges(steps: list[tuple[str, float]]) -> dict[str, tuple[float, float]]:
    """Scale stage weights so they span 0..100 monotonically."""
    total = sum(w for _, w in steps) or 1.0
    out: dict[str, tuple[float, float]] = {}
    cur = 0.0
    for name, w in steps:
        span = w * 100.0 / total
        out[name] = (cur, cur + span)
        cur += span
    return out


# --------------------------------------------------------------------------- deps
def _model_urls(filename: str) -> list[str]:
    q = urllib.parse.quote(filename)
    gh = f"https://github.com/TRvlvr/model_repo/releases/download/all_public_uvr_models/{q}"
    return [
        f"https://hf-mirror.com/Blane187/all_public_uvr_models/resolve/main/{q}",
        gh,
        f"https://huggingface.co/Blane187/all_public_uvr_models/resolve/main/{q}",
        f"https://gh-proxy.com/{gh}",
    ]


def _aux_urls(upstream_rel: str) -> list[str]:
    raw = f"https://raw.githubusercontent.com/TRvlvr/application_data/main/{upstream_rel}"
    return [raw, f"https://gh-proxy.com/{raw}"]


def deps() -> list[dict]:
    """Return only the *missing* UVR model / index files (downloads.py consumes this)."""
    models_dir = _uvr_models_dir()
    out: list[dict] = []
    for alias in ("hq3", "kim", "karaoke", "dereverb", "denoise"):
        spec = UVR_MODELS[alias]
        dest = models_dir / spec["filename"]
        if _file_ok(dest):
            continue
        out.append(
            {
                "id": f"uvr.{alias}",
                "label": spec["label"],
                "module": "uvr",
                "filename": spec["filename"],
                "dest": str(dest),
                "urls": _model_urls(spec["filename"]),
                "kind": "file",
                "size_mb": spec["size_mb"],
            }
        )
    for name, spec in UVR_AUX.items():
        dest = models_dir / name
        if _file_ok(dest):
            continue
        out.append(
            {
                "id": f"uvr.aux.{Path(name).stem}",
                "label": spec["label"],
                "module": "uvr",
                "filename": name,
                "dest": str(dest),
                "urls": _aux_urls(spec["upstream"]),
                "kind": "file",
                "size_mb": spec["size_mb"],
            }
        )
    return out


# --------------------------------------------------------------------------- import task
def _safe_filename(name: str) -> str:
    return ncm.sanitize_filename(name, fallback="audio")


def _display_name(raw: Path) -> str:
    """User-facing file name: strips the ``save_upload`` timestamp prefix for uploads/ files."""
    name = raw.name
    try:
        if raw.parent.resolve() == config.UPLOADS_DIR.resolve():
            stripped = _UPLOAD_PREFIX_RE.sub("", name)
            if stripped:
                name = stripped
    except OSError:
        pass
    return name


def _validate_input_path(raw: Path) -> None:
    shown = _display_name(raw)
    if not raw.exists():
        raise RuntimeError(f"文件不存在：{raw}")
    if raw.is_dir():
        raise RuntimeError(f"不支持导入文件夹：{shown}（请直接选择音频文件，不支持目录）")
    if not raw.is_file():
        raise RuntimeError(f"不是有效的文件：{raw}")
    suffix = raw.suffix.lower()
    if suffix == ".ncm":
        return
    if suffix in IMAGE_EXTS:
        raise RuntimeError(f"不支持导入图片文件：{shown}（请选择音频文件）")
    if suffix not in AUDIO_EXTS:
        raise RuntimeError(
            f"不支持的文件格式：{suffix or '无扩展名'}（{shown}）。"
            "支持 mp3 / wav / flac / m4a / mp4 等音频，以及网易云 .ncm 加密文件。"
        )


def _clean_project_name(value) -> str:
    """Normalise a user-supplied project name; empty/whitespace -> ''."""
    if not isinstance(value, str):
        return ""
    return re.sub(r"\s+", " ", value).strip()


def _import_one(
    job,
    raw: Path,
    lo: float,
    hi: float,
    *,
    ephemeral: bool = False,
    custom_name: str = "",
) -> str:
    """Create one project from a validated input path and return its project id.

    ``custom_name`` (already normalised, non-empty) overrides the default project name
    (NCM metadata title / file name).  ``ephemeral`` marks the project as a tool-page
    temporary project and prefixes its display name with "临时 · ".
    """
    config.ensure_workspace()
    pid = store.new_id("p")
    pdir = store.project_dir(pid)
    while pdir.exists():
        pid = store.new_id("p")
        pdir = store.project_dir(pid)
    orig_dir = pdir / "original"
    stems_dir = pdir / "stems"
    orig_dir.mkdir(parents=True, exist_ok=True)
    stems_dir.mkdir(parents=True, exist_ok=True)
    shown = _display_name(raw)
    shown_stem = Path(shown).stem or shown
    job.report(progress=lo, stage="导入音频", message=f"处理：{shown}")
    try:
        if raw.suffix.lower() == ".ncm":
            job.log(f"[导入] 解密 NCM：{shown}")
            meta = ncm.decrypt(raw, orig_dir, filename=_safe_filename(shown_stem))
            audio_path = Path(meta["path"])
            for warn in meta.get("warnings") or []:
                job.log(f"[导入] {warn}")
            name = (meta.get("title") or "").strip() or shown_stem
            if meta.get("artist"):
                job.log(f"[导入] NCM 元数据：{meta.get('title') or shown_stem} - {meta.get('artist')}")
        else:
            audio_path = orig_dir / _safe_filename(shown)
            if audio_path.exists():
                audio_path = orig_dir / f"{store.new_id('a')}_{_safe_filename(shown)}"
            shutil.copy2(raw, audio_path)
            name = shown_stem
        if custom_name:
            name = custom_name
        if ephemeral:
            name = f"{_EPHEMERAL_PREFIX}{name}"
        job.log(f"[导入] 分析音频：{audio_path.name}")
        info = media.probe(audio_path)
        if info["duration"] <= 0:
            raise RuntimeError("音频时长为 0，无法导入")
        # Album art (v0.2.4 §11.1): embedded cover only; missing/failed never blocks import.
        # Extraction writes <pdir>/cover.<jpg|png|webp> atomically; any error is ignored.
        try:
            cover_rel = covers.save_cover(pdir, audio_path) or ""
        except Exception:  # noqa: BLE001 - cover art is strictly optional
            cover_rel = ""
        rel = f"original/{audio_path.name}"
        project = {
            "id": pid,
            "name": name,
            "created_at": store.now_iso(),
            "updated_at": store.now_iso(),
            "state": "imported",
            "source": {
                "filename": shown,
                "rel": rel,
                "duration": round(float(info["duration"]), 3),
                "sample_rate": int(info["sample_rate"]),
                "channels": int(info["channels"]),
                "format": info["format"],
                "size": int(info["size"]),
            },
            "options": {},
            "stems": [],
        }
        if ephemeral:
            project["ephemeral"] = True
        if cover_rel:
            project["source"]["cover"] = cover_rel
        store.save_project(project)
        if cover_rel:
            job.log("[导入] 已提取专辑封面")
        job.log(
            f"[导入] 完成：{name}（{info['duration']:.1f}s，{info['sample_rate']} Hz / "
            f"{info['channels']} 声道，{info['format']}）"
        )
        job.report(progress=hi)
        return pid
    except Exception:
        # Never leave a half-created project directory behind.
        shutil.rmtree(pdir, ignore_errors=True)
        raise


def import_task(job, params: dict) -> dict:
    """Import one or more audio/.ncm paths; each path becomes a new project."""
    params = params if isinstance(params, dict) else {}
    paths = params.get("paths")
    if isinstance(paths, str):
        paths = [paths]
    if not paths or not isinstance(paths, (list, tuple)):
        raise RuntimeError("请提供要导入的音频文件路径（paths）。")

    raw_items = [Path(str(p)).expanduser() for p in paths]
    total = len(raw_items)
    ephemeral = _as_bool(params.get("ephemeral"), False)
    # Custom name only applies to single-path imports; multi-path imports ignore it.
    custom_name = _clean_project_name(params.get("name")) if total == 1 else ""
    if total > 1 and params.get("name") not in (None, ""):
        job.log("[导入] 多文件导入时忽略自定义项目名 name。")
    if ephemeral:
        job.log("[导入] 临时项目（ephemeral）：不进入项目列表，可在设置页清理。")
    job.report(progress=0, stage="导入音频", message=f"共 {total} 个文件")

    # 1) Validate the whole batch up-front: no projects are created if anything is invalid.
    problems: list[str] = []
    for raw in raw_items:
        try:
            _validate_input_path(raw)
        except RuntimeError as exc:
            problems.append(str(exc))
    if problems:
        message = "导入失败：" + "；".join(problems)
        job.log(f"[导入] {message}")
        raise RuntimeError(message)

    # 2) Import sequentially; if any file fails, roll back the projects of this job.
    created: list[str] = []
    errors: list[str] = []
    try:
        for i, raw in enumerate(raw_items):
            lo = i * 100.0 / total
            hi = (i + 1) * 100.0 / total
            try:
                pid = _import_one(
                    job,
                    raw,
                    lo,
                    hi,
                    ephemeral=ephemeral,
                    custom_name=custom_name,
                )
            except Exception as exc:  # noqa: BLE001 - add file context
                msg = str(exc)
                shown = _display_name(raw)
                if shown not in msg and raw.name not in msg:
                    msg = f"{shown}：{msg}"
                errors.append(msg)
                raise RuntimeError("导入失败：" + "；".join(errors)) from exc
            created.append(pid)
    except Exception:
        for pid in created:
            try:
                store.delete_project(pid)
            except Exception:  # noqa: BLE001
                pass
        if created:
            job.log(f"[导入] 已回滚本次创建的 {len(created)} 个项目。")
        raise

    if ephemeral:
        # Tool-page temporary projects must never hijack the user's active project.
        try:
            active = store.get_app_state().get("active_project_id")
        except Exception:  # noqa: BLE001
            active = None
        if active:
            # Return the current *real* active project, or None (never an ephemeral/stale id).
            try:
                active_project = store.get_project(active)
            except Exception:  # noqa: BLE001
                active_project = None
            if not active_project or active_project.get("ephemeral"):
                active = None
        job.log("[导入] 临时项目不改变当前项目（active_project_id 保持不变）。")
    else:
        active = created[-1]
        try:
            store.set_active_project(active)
        except Exception:  # noqa: BLE001 - active project is best-effort
            pass
    job.report(progress=100, stage="导入音频", message=f"完成，导入 {len(created)} 个项目")
    job.log(f"[导入] 完成，共 {len(created)} 个项目" + ("" if ephemeral else f"；当前项目：{active}"))
    return {"project_ids": created, "active_project_id": active}


# --------------------------------------------------------------------------- UVR runner
def _kill_process_tree(proc) -> None:
    """Kill audio-separator and any child processes (ffmpeg) it may have spawned."""
    try:
        if os.name == "posix":
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                return
            except (ProcessLookupError, PermissionError, OSError):
                pass
        proc.kill()
    except Exception:  # noqa: BLE001
        pass


def _resolve_uvr() -> tuple[str, Path]:
    s = config.resolved_settings()
    exe = config.uvr_executable()
    found = exe if (exe and Path(exe).is_file()) else (shutil.which(exe) if exe else None)
    if not found:
        raise RuntimeError(
            "未找到 UVR 音频分离环境（audio-separator）。请在「设置」页检查 UVR Python 路径，"
            "或重新运行安装脚本。"
        )
    return str(found), _uvr_models_dir()


def _require_model(alias: str, models_dir: Path, stage: str = "") -> Path:
    spec = UVR_MODELS.get(alias)
    if not spec:
        raise RuntimeError(f"未知的 UVR 模型：{alias}")
    path = models_dir / spec["filename"]
    if not _file_ok(path):
        where = f"（{stage}需要）" if stage else ""
        raise RuntimeError(
            f"缺少 {spec['label']}：{spec['filename']}{where}。"
            "请在「设置」页点击「一键下载依赖」下载后重试。"
        )
    return path


def _require_aux(models_dir: Path) -> None:
    missing = [name for name in UVR_AUX if not _file_ok(models_dir / name)]
    if missing:
        raise RuntimeError(
            "UVR 模型索引文件缺失：" + "、".join(missing) + "。"
            "请在「设置」页点击「一键下载依赖」下载后重试。"
        )


def _clean_line(raw: str) -> tuple[str, str]:
    """Strip ANSI codes / log prefixes; returns ``(level, message)``."""
    line = _ANSI_RE.sub("", str(raw)).strip()
    m = _LOG_RE.match(line)
    if m:
        return m.group(1), m.group(3).strip()
    return "", line


def _run_uvr(
    job,
    *,
    exe: str,
    models_dir: Path,
    input_path: Path,
    model_alias: str,
    out_dir: Path,
    stage: str,
    lo: float,
    hi: float,
    extra_args: tuple[str, ...] = (),
) -> Path:
    """Run one audio-separator invocation, streaming progress/logs to the job.

    Progress is mapped from the CLI's tqdm output into ``[lo, hi]`` and is *monotonic*
    (the second tqdm bar some models print resets to 0 and is ignored).  On success the
    output directory is returned; a non-zero exit / timeout raises a readable error that
    includes the tail of the CLI output.
    """
    spec = UVR_MODELS[model_alias]
    model_path = _require_model(model_alias, models_dir, stage=stage)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        exe,
        str(input_path),
        "-m", spec["filename"],
        "--model_file_dir", str(models_dir),
        "--output_dir", str(out_dir),
        "--output_format", "WAV",
        *extra_args,
    ]
    job.report(stage=stage, message=f"加载模型 {model_path.name}…")
    job.log(f"[{stage}] 启动 audio-separator：{model_path.name}")
    started = time.time()
    try:
        popen_kwargs = {"start_new_session": True} if os.name == "posix" else {}
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            env=config.python_env(),
            **popen_kwargs,
        )
    except FileNotFoundError as exc:
        raise RuntimeError(f"无法启动 UVR（audio-separator 不存在）：{exe}") from exc
    except OSError as exc:
        raise RuntimeError(f"无法启动 UVR（audio-separator）：{exc}") from exc

    timed_out = {"flag": False}

    def _kill() -> None:
        timed_out["flag"] = True
        _kill_process_tree(proc)

    timer = threading.Timer(_UVR_TIMEOUT, _kill)
    timer.daemon = True
    timer.start()
    tail: deque[str] = deque(maxlen=40)
    last_pct = -1
    try:
        assert proc.stdout is not None
        for raw in proc.stdout:
            level, msg = _clean_line(raw)
            if not level and not msg:
                continue
            tail.append(msg or raw.strip())
            m = _TQDM_RE.search(raw)
            if m:
                try:
                    pct = int(m.group(1))
                except ValueError:
                    pct = 0
                if pct > last_pct:
                    last_pct = pct
                    job.report(
                        progress=lo + (hi - lo) * 0.96 * min(pct, 100) / 100.0,
                        message=f"{stage} {min(pct, 100)}%",
                    )
                continue
            if not msg:
                continue
            if any(msg.startswith(prefix) for prefix in _NOISE_PREFIXES):
                continue
            job.log(f"[{stage}] {msg}")
        rc = proc.wait()
    finally:
        timer.cancel()
        if proc.poll() is None:
            try:
                _kill_process_tree(proc)
                proc.wait(timeout=5)
            except Exception:  # noqa: BLE001
                pass
        try:
            if proc.stdout is not None:
                proc.stdout.close()
        except Exception:  # noqa: BLE001
            pass

    if timed_out["flag"]:
        raise RuntimeError(f"{stage}超时（超过 {_UVR_TIMEOUT // 60} 分钟），已终止 audio-separator。")
    if rc != 0:
        detail = " | ".join(list(tail)[-6:])
        raise RuntimeError(
            f"{stage}失败（audio-separator 退出码 {rc}）" + (f"：{detail}" if detail else "")
        )
    elapsed = time.time() - started
    job.report(progress=hi, message=f"{stage}完成（{elapsed:.1f}s）")
    job.log(f"[{stage}] 完成，用时 {elapsed:.1f}s")
    return out_dir


def _norm_name(name: str) -> str:
    return re.sub(r"[\s_]+", "", str(name).lower())


def _collect_outputs(out_dir: Path) -> list[Path]:
    d = Path(out_dir)
    if not d.is_dir():
        return []
    exts = (".wav", ".flac", ".mp3", ".ogg", ".m4a")
    return sorted(p for p in d.iterdir() if p.is_file() and p.suffix.lower() in exts)


def _pick_output(out_dir: Path, markers: list[str], *, stage: str, single_ok: bool = False) -> Path:
    """Find the audio-separator output matching one of ``markers`` (e.g. ``["vocals"]``).

    audio-separator names outputs ``<input>_(<Stem>)_<Model>.wav``.  Markers are matched
    case/space/underscore-insensitively against the bracketed stem name.  When
    ``single_ok`` is True and exactly one output file was produced (``--single_stem``),
    it is accepted even if its name does not carry the expected marker.
    """
    files = _collect_outputs(out_dir)
    if not files:
        raise RuntimeError(f"{stage}未生成任何音频文件（输出目录：{out_dir}）")
    wanted = [_norm_name(f"({m.strip('()')})") for m in markers]
    for f in files:
        norm = _norm_name(f.name)
        if any(w in norm for w in wanted):
            return f
    if single_ok and len(files) == 1:
        return files[0]
    names = "、".join(f.name for f in files)
    raise RuntimeError(
        f"{stage}输出不符合预期：未找到 {('/'.join(markers))} 音轨（实际输出：{names}）。"
        "请确认 audio-separator 版本与模型文件正确。"
    )


# --------------------------------------------------------------------------- diarization
class _MappedJob:
    """Proxy passed to diarization.split_speakers: maps its progress into our stage range."""

    def __init__(self, job, lo: float, hi: float, stage: str, prefix: str = "[多人声分离]"):
        self._job = job
        self._lo = lo
        self._hi = hi
        self._stage = stage
        self._prefix = prefix

    def report(self, progress=None, stage=None, message=None) -> None:
        mapped = None
        if progress is not None:
            try:
                p = max(0.0, min(100.0, float(progress)))
            except (TypeError, ValueError):
                p = None
            if p is not None:
                mapped = self._lo + (self._hi - self._lo) * p / 100.0
        self._job.report(progress=mapped, stage=self._stage, message=message)

    def log(self, line) -> None:
        text = str(line).rstrip("\n")
        if not text:
            return
        if not text.startswith("["):
            text = f"{self._prefix} {text}"
        self._job.log(text)

    def __getattr__(self, name):
        return getattr(self._job, name)


def _load_diarization():
    """Import backend.diarization lazily; return the module or None (graceful fallback)."""
    try:
        from . import diarization as mod
    except ImportError:
        return None
    except Exception:  # noqa: BLE001 - broken optional module must not break separation
        return None
    if not hasattr(mod, "split_speakers"):
        return None
    return mod


def _resolve_child_path(base_dir: Path, value) -> Path:
    p = Path(str(value)).expanduser()
    if not p.is_absolute():
        p = base_dir / p
    return p


def _try_diarize(job, clean_vocal: Path, tmp_dir: Path, lo: float, hi: float):
    """Run multi-singer diarization on the clean vocal; return stem entries or None.

    Returns ``[{"path": Path, "kind": "speaker"|"chorus", "label": str}, ...]`` when at
    least two speakers are detected; otherwise ``None`` so the caller keeps one vocals stem.
    Any unavailability / failure is logged and degrades gracefully.
    """
    mod = _load_diarization()
    if mod is None:
        job.log("[多人声分离] 未找到可用的 backend/diarization.py，降级为单人声 stem。")
        return None
    if hasattr(mod, "is_available"):
        try:
            available = bool(mod.is_available())
        except Exception as exc:  # noqa: BLE001
            job.log(f"[多人声分离] 检测说话人分离可用性失败（{type(exc).__name__}: {exc}），降级为单人声 stem。")
            return None
        if not available:
            job.log(
                "[多人声分离] 说话人分离不可用（缺少 sherpa-onnx 或模型），降级为单人声 stem。"
                "可在「设置」页下载多人声模型。"
            )
            return None

    out_dir = tmp_dir / "diarization"
    out_dir.mkdir(parents=True, exist_ok=True)
    child = _MappedJob(job, lo, hi, stage="多人声分离")
    job.log("[多人声分离] 开始检测说话人…")
    job.report(progress=lo, stage="多人声分离", message="检测说话人…")
    try:
        try:
            result = mod.split_speakers(str(clean_vocal), str(out_dir), job=child)
        except TypeError as exc:
            # Compatible with an older signature without the ``job`` keyword.
            if "job" in str(exc) or "unexpected keyword" in str(exc):
                result = mod.split_speakers(str(clean_vocal), str(out_dir))
            else:
                raise
    except Exception as exc:  # noqa: BLE001 - diarization is optional; degrade gracefully
        job.log(f"[多人声分离] 说话人分离失败（{type(exc).__name__}: {exc}），降级为单人声 stem。")
        return None

    if not isinstance(result, dict):
        job.log("[多人声分离] 说话人分离返回格式异常，降级为单人声 stem。")
        return None
    raw_speakers = result.get("speakers")
    if not isinstance(raw_speakers, (list, tuple)):
        job.log("[多人声分离] 说话人分离结果缺少 speakers 列表，降级为单人声 stem。")
        return None

    try:
        num_raw = result.get("num_speakers")
        num = int(num_raw) if num_raw is not None else len(raw_speakers)
    except (TypeError, ValueError):
        num = len(raw_speakers)

    speakers: list[dict] = []
    for i, sp in enumerate(raw_speakers):
        if not isinstance(sp, dict):
            job.log("[多人声分离] 说话人条目格式异常，降级为单人声 stem。")
            return None
        label = str(sp.get("label") or "").strip() or f"人声 {chr(65 + i)}"
        p = _resolve_child_path(out_dir, sp.get("path") or "")
        if not _file_ok(p):
            job.log(f"[多人声分离] 说话人音轨文件缺失（{sp.get('path')}），降级为单人声 stem。")
            return None
        speakers.append({"path": p, "kind": "speaker", "label": label})

    if num < 2 or len(speakers) < 2:
        job.log(f"[多人声分离] 仅检测到 {max(num, len(speakers))} 位说话人，保持单个 vocals stem。")
        return None

    entries = list(speakers)
    chorus_raw = result.get("chorus")
    if chorus_raw:
        cp = _resolve_child_path(out_dir, chorus_raw)
        if _file_ok(cp):
            entries.append({"path": cp, "kind": "chorus", "label": "合唱/重叠"})
        else:
            job.log(f"[多人声分离] 合唱音轨缺失（{chorus_raw}），不生成 chorus stem。")

    # Light alignment check: every speaker/chorus track should match the clean vocal length.
    try:
        clean_dur = float(media.probe(clean_vocal)["duration"])
        for e in entries:
            d = float(media.probe(e["path"])["duration"])
            if abs(d - clean_dur) > 1.0:
                job.log(
                    f"[多人声分离] 警告：{e['label']} 时长 {d:.2f}s 与干净人声 {clean_dur:.2f}s "
                    f"相差 {abs(d - clean_dur):.2f}s，可能存在错位。"
                )
    except Exception as exc:  # noqa: BLE001 - alignment warning is best-effort
        job.log(f"[多人声分离] 时长校验跳过：{exc}")

    job.log(
        f"[多人声分离] 检测到 {len(speakers)} 位说话人"
        + ("，已生成合唱/重叠 stem" if len(entries) > len(speakers) else "，无重叠段")
    )
    return entries


# --------------------------------------------------------------------------- separate task
def _as_bool(value, default: bool) -> bool:
    if value is None:
        return default
    if isinstance(value, str):
        return value.strip().lower() in ("1", "true", "yes", "on")
    return bool(value)


def _normalize_options(raw) -> dict:
    raw = raw if isinstance(raw, dict) else {}
    model = str(raw.get("vocal_model") or DEFAULT_OPTIONS["vocal_model"]).strip().lower()
    if model not in VOCAL_MODEL_ALIASES:
        raise RuntimeError(
            f"不支持的人声模型：{model}（可选：{' / '.join(VOCAL_MODEL_ALIASES)}）"
        )
    return {
        "vocal_model": model,
        "dereverb": _as_bool(raw.get("dereverb"), DEFAULT_OPTIONS["dereverb"]),
        "denoise": _as_bool(raw.get("denoise"), DEFAULT_OPTIONS["denoise"]),
        "multi_singer": _as_bool(raw.get("multi_singer"), DEFAULT_OPTIONS["multi_singer"]),
    }


def _vocal_label(opts: dict) -> str:
    if opts.get("dereverb") and opts.get("denoise"):
        return "人声（已去混响/降噪）"
    if opts.get("dereverb"):
        return "人声（已去混响）"
    if opts.get("denoise"):
        return "人声（已降噪）"
    return "人声"


def _speaker_file_name(index: int) -> str:
    if 0 <= index < 26:
        return f"speaker_{chr(65 + index)}.wav"
    return f"speaker_{index + 1}.wav"


def _finalize_stems(job, pid: str, project_dir: Path, opts: dict, entries: list[dict]) -> list[dict]:
    """校验、暂存所有音轨，整批提交后再清理上次的分离与转换结果。"""
    project = store.get_project(pid)
    if not project or not store.project_file(pid).is_file():
        raise RuntimeError("项目已被删除，任务已取消。")

    staged = []
    project["stems"] = []
    for e in entries:
        src = Path(e["src"])
        if not _file_ok(src):
            raise RuntimeError(f"最终音轨文件缺失：{e['label']}（{src.name}）")
        info = media.probe(src)
        stem = store.add_stem(
            project,
            kind=e["kind"],
            label=e["label"],
            rel=f"stems/{e['name']}",
            duration=info["duration"],
            sample_rate=info["sample_rate"],
            channels=info["channels"],
        )
        staged.append((src, stem))

    project["state"] = "separated"
    project["options"] = dict(opts)
    store.commit_stems(project, staged, job)
    return list(project.get("stems") or [])


def _separate_impl(job, params: dict) -> dict:
    started = time.time()
    pid = str(params.get("project_id") or "").strip()
    if not pid:
        raise RuntimeError("缺少 project_id 参数")
    opts = _normalize_options(params.get("options"))
    project = _require_project(pid)
    project_dir = store.project_dir(pid)
    tmp_dir = project_dir / ".tmp_sep"

    src_rel = str((project.get("source") or {}).get("rel") or "")
    src = project_dir / src_rel
    if not src_rel or not src.is_file():
        raise RuntimeError("项目原始音频文件缺失，请重新导入该歌曲后再分离。")

    exe, models_dir = _resolve_uvr()
    # Pre-flight models & indexes: fail fast with an actionable message before any work.
    _require_model(opts["vocal_model"], models_dir, stage="UVR 人声分离")
    if opts["dereverb"]:
        _require_model("dereverb", models_dir, stage="去混响")
    if opts["denoise"]:
        _require_model("denoise", models_dir, stage="降噪")
    _require_aux(models_dir)

    steps: list[tuple[str, float]] = [("prepare", 4.0), ("uvr", 44.0)]
    if opts["dereverb"]:
        steps.append(("dereverb", 16.0))
    if opts["denoise"]:
        steps.append(("denoise", 16.0))
    if opts["multi_singer"]:
        steps.append(("diarization", 12.0))
    steps.append(("finalize", 8.0))
    ranges = _stage_ranges(steps)

    model_desc = UVR_MODELS[opts["vocal_model"]]["label"]
    stage_desc = " + ".join(
        x
        for x in (
            "UVR 人声/伴奏",
            "去混响" if opts["dereverb"] else "",
            "降噪" if opts["denoise"] else "",
            "多人声" if opts["multi_singer"] else "",
        )
        if x
    )
    job.log(
        f"[分离] 项目「{project.get('name') or pid}」开始：{model_desc}；流程：{stage_desc}；"
        f"源文件：{src.name}"
    )
    job.report(progress=0, stage="准备音频", message="读取源音频…")

    # Remove stale `.tmp*` from a crashed previous run *before* creating our own tmp dir.
    _cleanup_stale_tmp(project_dir, keep=tmp_dir)
    tmp_dir.mkdir(parents=True, exist_ok=True)
    try:
        # ------------------------------------------------------------ prepare
        lo, hi = ranges["prepare"]
        _ensure_project_alive(pid)
        input_wav = tmp_dir / "input.wav"
        media.to_wav(src, input_wav, sr=44100, channels=2)
        src_info = media.probe(input_wav)
        duration = float(src_info["duration"])
        job.log(f"[准备] 已转为 WAV 44.1k：时长 {duration:.2f}s，{src_info['channels']} 声道")
        job.report(progress=hi, message=f"已转为 WAV 44.1k（{duration:.1f}s）")
        _ensure_project_alive(pid)

        # ------------------------------------------------------------ UVR main
        lo, hi = ranges["uvr"]
        uvr_dir = tmp_dir / "uvr"
        _run_uvr(
            job,
            exe=exe,
            models_dir=models_dir,
            input_path=input_wav,
            model_alias=opts["vocal_model"],
            out_dir=uvr_dir,
            stage="UVR 人声分离",
            lo=lo,
            hi=hi,
        )
        _ensure_project_alive(pid)
        vocals_raw = _pick_output(uvr_dir, ["vocals"], stage="UVR 人声分离")
        instr_raw = _pick_output(uvr_dir, ["instrumental"], stage="UVR 人声分离")
        job.log(f"[UVR 人声分离] 输出：{vocals_raw.name} / {instr_raw.name}")
        clean_vocal = vocals_raw

        # ------------------------------------------------------------ dereverb
        if opts["dereverb"]:
            lo, hi = ranges["dereverb"]
            job.log("[去混响] 使用模型 UVR-DeEcho-DeReverb.pth，取 (No Reverb) 音轨")
            dr_dir = tmp_dir / "dereverb"
            _run_uvr(
                job,
                exe=exe,
                models_dir=models_dir,
                input_path=clean_vocal,
                model_alias="dereverb",
                out_dir=dr_dir,
                stage="去混响",
                lo=lo,
                hi=hi,
                extra_args=("--single_stem", "No Reverb"),
            )
            _ensure_project_alive(pid)
            clean_vocal = _pick_output(dr_dir, ["no reverb"], stage="去混响", single_ok=True)
            job.log(f"[去混响] 输出：{clean_vocal.name}")

        # ------------------------------------------------------------ denoise
        if opts["denoise"]:
            lo, hi = ranges["denoise"]
            job.log("[降噪] 使用模型 UVR-DeNoise.pth，取 (No Noise) 音轨")
            dn_dir = tmp_dir / "denoise"
            _run_uvr(
                job,
                exe=exe,
                models_dir=models_dir,
                input_path=clean_vocal,
                model_alias="denoise",
                out_dir=dn_dir,
                stage="降噪",
                lo=lo,
                hi=hi,
                extra_args=("--single_stem", "No Noise"),
            )
            _ensure_project_alive(pid)
            clean_vocal = _pick_output(dn_dir, ["no noise"], stage="降噪", single_ok=True)
            job.log(f"[降噪] 输出：{clean_vocal.name}")

        # ------------------------------------------------------------ diarization
        diar_entries = None
        if opts["multi_singer"]:
            lo, hi = ranges["diarization"]
            job.report(progress=lo, stage="多人声分离", message="准备多人声分离…")
            diar_entries = _try_diarize(job, clean_vocal, tmp_dir, lo, hi)
            _ensure_project_alive(pid)
            job.report(
                progress=hi,
                stage="多人声分离",
                message="多人声分离完成" if diar_entries else "保持单人声",
            )

        # ------------------------------------------------------------ finalize
        lo, hi = ranges["finalize"]
        job.report(progress=lo, stage="整理输出", message="写入最终 stems…")
        entries: list[dict] = [
            {"src": instr_raw, "name": "instrumental.wav", "kind": "instrumental", "label": "伴奏"}
        ]
        if diar_entries:
            sp_idx = 0
            for de in diar_entries:
                if de["kind"] == "speaker":
                    name = _speaker_file_name(sp_idx)
                    sp_idx += 1
                else:
                    name = "chorus.wav"
                entries.append(
                    {"src": de["path"], "name": name, "kind": de["kind"], "label": de["label"]}
                )
        else:
            entries.append(
                {
                    "src": clean_vocal,
                    "name": "vocals.wav",
                    "kind": "vocals",
                    "label": _vocal_label(opts),
                }
            )
        _ensure_project_alive(pid)
        stems = _finalize_stems(job, pid, project_dir, opts, entries)
        stem_ids = [s["id"] for s in stems]
        elapsed = time.time() - started
        job.log(
            f"[整理输出] 最终 stems："
            + "、".join(f"{s['label']}（{s['rel']}，{s['duration']:.1f}s）" for s in stems)
        )
        job.log(f"[分离] 全部完成，用时 {elapsed:.1f}s")
        job.report(progress=100, stage="整理输出", message=f"完成，共 {len(stems)} 个 stem（{elapsed:.1f}s）")
        return {"stem_ids": stem_ids}
    except Exception:
        if not store.project_file(pid).is_file():
            raise RuntimeError("项目已被删除，任务已取消。") from None
        raise
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        _cleanup_ghost(pid, project_dir)


def separate_task(job, params: dict) -> dict:
    """Separate a project into final stems (UVR + optional dereverb/denoise/multi-singer)."""
    params = params if isinstance(params, dict) else {}
    pid = str(params.get("project_id") or "").strip()
    if not pid:
        raise RuntimeError("缺少 project_id 参数")
    lock = _project_lock(pid)
    acquired = lock.acquire(blocking=False)
    if not acquired:
        job.report(stage="等待", message="同一项目已有分离任务在运行，排队等待…")
        job.log("[等待] 该项目已有分离任务在运行，排队等待其完成…")
        if not lock.acquire(timeout=_LOCK_WAIT):
            raise RuntimeError("该项目已有其他分离任务在运行，等待超时，请稍后重试。")
    try:
        return _separate_impl(job, params)
    finally:
        try:
            lock.release()
        except RuntimeError:
            pass


TASKS = {"import": import_task, "separate": separate_task}
