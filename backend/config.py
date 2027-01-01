"""Runtime paths, settings and engine discovery for MusicCover Studio."""
from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent
IS_WIN = sys.platform.startswith("win")


def _default_workspace() -> Path:
    env = os.environ.get("MUSIC_COVER_DATA")
    return Path(env).expanduser().resolve() if env else APP_DIR / "workspace"


WORKSPACE = _default_workspace()
PROJECTS_DIR = WORKSPACE / "projects"
MODELS_DIR = WORKSPACE / "models"
DATASETS_DIR = WORKSPACE / "datasets"
UPLOADS_DIR = WORKSPACE / "uploads"
LOGS_DIR = WORKSPACE / "logs"
EXPORTS_DIR = WORKSPACE / "exports"
SETTINGS_FILE = WORKSPACE / "settings.json"

#: UI languages supported by the app (v0.2.6): zh = 简体中文 (default), en = English.
#: Stored in workspace/settings.json as ``language``; unknown/legacy/invalid values
#: normalise to ``zh`` so the renderer always gets a supported value.
VALID_LANGUAGES = ("zh", "en")
DEFAULT_LANGUAGE = "zh"


def normalize_language(value: object) -> str:
    """Return a supported UI language: ``'en'`` when asked for (case-insensitive), else ``'zh'``."""
    if isinstance(value, str) and value.strip().lower() == "en":
        return "en"
    return DEFAULT_LANGUAGE

KIND_LABELS = {
    "instrumental": "伴奏",
    "vocals": "人声",
    "speaker": "人声",
    "chorus": "合唱/重叠",
    "converted": "转换后人声",
}


def engines_dir() -> Path:
    """Where the runtime environments (app-venv / uvr-venv / Applio) live.

    Packaged Electron sets MUSIC_COVER_ENGINES_DIR to <userData>/engines;
    dev checkouts use <repo>/engines.
    """
    env = os.environ.get("MUSIC_COVER_ENGINES_DIR")
    if env:
        return Path(env).expanduser().resolve()
    return APP_DIR / "engines"


def ensure_workspace() -> None:
    for p in (WORKSPACE, PROJECTS_DIR, MODELS_DIR, DATASETS_DIR, UPLOADS_DIR, LOGS_DIR, EXPORTS_DIR,
              MODELS_DIR / "uvr", WORKSPACE / "tools"):
        p.mkdir(parents=True, exist_ok=True)


def _venv_python(root: Path) -> Path | None:
    if IS_WIN:
        cands = [
            root / ".venv" / "Scripts" / "python.exe",
            root / "venv" / "Scripts" / "python.exe",
            root / "Scripts" / "python.exe",
        ]
    else:
        cands = [
            root / ".venv" / "bin" / "python",
            root / "venv" / "bin" / "python",
            root / "bin" / "python",
        ]
    for c in cands:
        if c.is_file():
            return c
    return None


def _uvr_candidates() -> list[Path]:
    out = []
    env = os.environ.get("MUSIC_COVER_UVR_PYTHON")
    if env:
        out.append(Path(env).expanduser())
    # repo/distribution layout (engines dir may be overridden by Electron)
    for base in (
        engines_dir() / "uvr-venv",
        engines_dir() / "uvr",
        APP_DIR / "engines" / "uvr-venv",
        APP_DIR / "engines" / "uvr",
        APP_DIR.parent / "envs" / "uvr",
    ):
        py = _venv_python(base)
        if py:
            out.append(py)
    # dev layout: ../envs/uvr/bin/python (no nested venv)
    for base in (APP_DIR.parent / "envs" / "uvr", engines_dir() / "uvr-venv"):
        direct = base / ("Scripts/python.exe" if IS_WIN else "bin/python")
        if direct.is_file():
            out.append(direct)
    # running interpreter itself
    out.append(Path(sys.executable))
    return out


def _rvc_dir_candidates() -> list[Path]:
    out = []
    env = os.environ.get("MUSIC_COVER_RVC_DIR")
    if env:
        out.append(Path(env).expanduser())
    for base in (engines_dir() / "Applio", APP_DIR / "engines" / "Applio", APP_DIR.parent / "rvc" / "Applio"):
        out.append(base)
    return out


def _dir_candidates(env_key: str, names: tuple[str, ...]) -> list[Path]:
    out = []
    env = os.environ.get(env_key)
    if env:
        out.append(Path(env).expanduser())
    for base in (engines_dir(), APP_DIR / "engines", APP_DIR.parent, WORKSPACE):
        for name in names:
            out.append(base / name)
            out.append(base / "models" / name)  # e.g. engines/models/rvc
    return out


def _probe_python(python: str | Path, module: str) -> bool:
    try:
        proc = subprocess.run(
            [str(python), "-c", f"import {module}"],
            capture_output=True, timeout=25,
            env={**os.environ, "PYTHONWARNINGS": "ignore"},
        )
        return proc.returncode == 0
    except Exception:
        return False


def load_settings() -> dict:
    defaults = {
        "uvr_python": "",
        "rvc_dir": "",
        "rvc_python": "",
        "uvr_models_dir": "",
        "rvc_models_dir": "",
        "ffmpeg": "",
        "language": "zh",
    }
    data = dict(defaults)
    try:
        if SETTINGS_FILE.is_file():
            disk = json.loads(SETTINGS_FILE.read_text("utf-8"))
            if isinstance(disk, dict):
                data.update({k: v for k, v in disk.items() if k in defaults})
    except Exception:
        pass
    # Legacy settings.json files have no ``language`` key -> default zh; invalid values
    # (hand-edited files, older builds) also fall back to zh.
    data["language"] = normalize_language(data.get("language"))
    return data


def save_settings(patch: dict) -> dict:
    ensure_workspace()
    current = load_settings()
    for k, v in (patch or {}).items():
        if k in current:
            # ``language`` is validated/normalised ('zh' | 'en'); other keys are stored as given.
            current[k] = normalize_language(v) if k == "language" else v
    SETTINGS_FILE.write_text(json.dumps(current, indent=2, ensure_ascii=False), "utf-8")
    return current


def resolve_settings(settings: dict | None = None) -> dict:
    """Fill empty settings entries using auto-detection."""
    s = load_settings() if settings is None else dict(settings)
    resolved = dict(s)

    if not resolved.get("uvr_python"):
        for cand in _uvr_candidates():
            if _probe_python(cand, "audio_separator"):
                resolved["uvr_python"] = str(cand)
                break
        else:
            resolved["uvr_python"] = ""

    if not resolved.get("rvc_dir"):
        for cand in _rvc_dir_candidates():
            if (cand / "core.py").is_file() and (cand / "rvc").is_dir():
                resolved["rvc_dir"] = str(cand.resolve())
                break
        else:
            resolved["rvc_dir"] = ""

    if resolved.get("rvc_dir") and not resolved.get("rvc_python"):
        py = _venv_python(Path(resolved["rvc_dir"]))
        resolved["rvc_python"] = str(py) if py else ""

    if not resolved.get("uvr_models_dir"):
        for cand in _dir_candidates("MUSIC_COVER_UVR_MODELS", ("models/uvr", "uvr-models")):
            if cand.is_dir():
                resolved["uvr_models_dir"] = str(cand.resolve())
                break
        else:
            resolved["uvr_models_dir"] = str((MODELS_DIR / "uvr").resolve())

    if not resolved.get("rvc_models_dir"):
        for cand in _dir_candidates("MUSIC_COVER_RVC_MODELS", ("models/rvc", "rvc-models")):
            if cand.is_dir():
                resolved["rvc_models_dir"] = str(cand.resolve())
                break
        else:
            resolved["rvc_models_dir"] = str((MODELS_DIR / "rvc").resolve())

    if not resolved.get("ffmpeg"):
        resolved["ffmpeg"] = shutil.which("ffmpeg") or ""

    resolved["language"] = normalize_language(resolved.get("language"))
    return resolved


def ffmpeg_bin(resolved: dict | None = None) -> str:
    s = resolved_settings()
    return s.get("ffmpeg") or "ffmpeg"


_resolved_cache: dict | None = None


def resolved_settings() -> dict:
    global _resolved_cache
    if _resolved_cache is None:
        _resolved_cache = resolve_settings()
    return _resolved_cache


def invalidate_settings_cache() -> None:
    global _resolved_cache
    _resolved_cache = None


def uvr_executable() -> str:
    """audio-separator console script next to the detected UVR python."""
    py = Path(resolved_settings().get("uvr_python") or "")
    if py.is_file():
        name = "audio-separator.exe" if IS_WIN else "audio-separator"
        cand = py.parent / name
        if cand.is_file():
            return str(cand)
    return "audio-separator"


def python_env(extra: dict | None = None) -> dict:
    env = dict(os.environ)
    env.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
    env.setdefault("OMP_NUM_THREADS", "1")
    env.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
    # Never route localhost through the system proxy
    for key in ("NO_PROXY", "no_proxy"):
        cur = env.get(key, "")
        parts = [p for p in cur.split(",") if p]
        for host in ("localhost", "127.0.0.1", "::1"):
            if host not in parts:
                parts.append(host)
        env[key] = ",".join(parts)
    if extra:
        env.update({k: str(v) for k, v in extra.items()})
    return env


def platform_name() -> str:
    return sys.platform if not IS_WIN else "win32"


def app_version() -> str:
    return "0.2.8"
