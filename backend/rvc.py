"""RVC model scanning, voice conversion (convert / convert_file), model import and preview tasks.

This module owns:

* model discovery under ``rvc_models_dir``: v0.1 ``<name>_<epoch>e_<step>s.pth``
  checkpoints plus v0.2 imported models with arbitrary inference ``.pth`` names
  (``G_*`` / ``D_*`` resume files are never listed);
* persistent per-model metadata in ``WORKSPACE/rvc_state.json`` (active
  checkpoint, previews, training params, ``source="trained"|"imported"``);
* the ``convert`` task (Applio ``core.py infer`` per source stem, v0.1) — v0.2.1:
  converted stems are labelled with the **voice/model name** (``model_label``),
  not ``<source> → <model>``, and optional post-processes can be applied in order:
  ``de_electric`` (S/SH repair, :mod:`backend.de_electric`) then ``de_muffle``
  ("clear voice" de-muffle EQ, :mod:`backend.de_muffle`, v0.2.3 §9.4);
* the ``convert_file`` task (v0.2 CONTRACT_V2 §5: standalone workspace audio →
  ``WORKSPACE/tools/convert/convert_<ts>_<slug>.wav``, no project/stem; result
  ``label`` is the voice/model name; supports ``de_electric`` + ``de_muffle``);
* the ``import_model`` task (v0.2 CONTRACT_V2 §5 / §6.5: import user-supplied
  ``.pth`` / ``.index`` / reference audio from WORKSPACE into ``rvc_models_dir``);
* the ``preview_checkpoints`` task (12 s MP3 preview per checkpoint; optional
  workspace ``path`` reference for imported models);
* shared helpers used by :mod:`backend.training` and v0.2 tasks
  (``resolve_workspace_path``, Applio subprocess driver, checkpoint validation).

Every Applio invocation runs as a subprocess with ``cwd=rvc_dir`` and the env
required by docs/CONTRACT.md §2 (``APPLIO_LOGS_DIR=rvc_models_dir``,
``PYTORCH_ENABLE_MPS_FALLBACK=1``, ``OMP_NUM_THREADS=1``,
``KMP_DUPLICATE_LIB_OK=TRUE``).  Applio's ``core.py`` exits 0 even when a
stage fails (it only prints ``... failed for model ...``), so callers must
check both the captured output *and* the produced artifacts.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import threading
import wave
import zipfile
from collections import deque
from datetime import datetime
from pathlib import Path

from . import config, de_electric, de_muffle, store

# --------------------------------------------------------------------------- constants
STATE_FILENAME = "rvc_state.json"
CKPT_RE = re.compile(r"^(?P<base>.+?)_(?P<epoch>\d+)e_(?P<step>\d+)s\.pth$", re.IGNORECASE)
_ANSI_RE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
_INVALID_NAME_CHARS = set('/\\:*?"<>|\x00')
_SOFT_FAIL_RE = re.compile(
    r"(?i)(preprocessing|feature extraction|training|index generation|inference|conversion)\s+failed"
    r"|traceback \(most recent call last\)"
    r"|no space left on device"
    r"|out of memory"
    r"|no model path provided"
)
_ERROR_LINE_RE = re.compile(
    r"(?i)\b(failed|error|traceback|exception|no such file|not found|no space left|out of memory"
    r"|permission denied|could not|cannot)\b"
)
_RESUME_PREFIXES = ("G_", "D_")
#: Real RVC inference checkpoints are ~50 MB+ zip-format torch files (test01: 52.6 MB,
#: a 40k G_ resume checkpoint: 418 MB).  Anything smaller or not a zip / pickle is a
#: truncated or half-written file and must not be listed as a usable save point (R-37).
_PTH_MIN_BYTES = 5 * 1024 * 1024
_PICKLE_MAGIC = (b"\x80\x02", b"\x80\x03", b"\x80\x04", b"\x80\x05")


def is_valid_checkpoint_file(path: str | Path) -> bool:
    """Lightweight integrity check for an inference ``.pth`` (size + zip/pickle header).

    ``extract_model`` in Applio writes the ``<name>_<e>e_<s>s.pth`` files with
    ``torch.save`` (zip format); a process killed mid-write leaves a truncated
    file that would otherwise be listed as a checkpoint.  Legacy non-zip torch
    pickle checkpoints are accepted when they start with a pickle protocol header.
    """
    p = Path(path)
    try:
        if not p.is_file() or p.stat().st_size < _PTH_MIN_BYTES:
            return False
        if zipfile.is_zipfile(p):
            return True
        with open(p, "rb") as fh:
            head = fh.read(2)
        return head in _PICKLE_MAGIC
    except OSError:
        return False

#: RVC pretrained resources (relative to ``<rvc_dir>/rvc/models``), mirroring
#: ``downloads.RVC_PRETRAINED``.  URL order per resource (v0.2.3 issue #1):
#: hf-mirror → domestic ModelScope mirror(s) → HuggingFace official.  ``swift`` is
#: **optional** (the app never uses it): kept for engine status under
#: ``downloads.RVC_PRETRAINED`` but skipped by :func:`deps` so it never blocks or
#: fails a required download.
_MODELSCOPE_BASE = "https://www.modelscope.cn/models/"
_MS_USVC_BASE = _MODELSCOPE_BASE + "baicai1145/usvc-pretrained/resolve/master/contentvec/"
_MS_RVC_BASE = _MODELSCOPE_BASE + "rookie6667/RVC-BaseModels/resolve/master/"
_MS_FCPE = _MODELSCOPE_BASE + "licyks/rvc-model/resolve/master/fcpe/fcpe_c_v001.pt"
RVC_PRETRAINED_FILES: list[dict] = [
    {
        "id": "rvc.contentvec.bin",
        "label": "RVC · ContentVec 特征模型（pytorch_model.bin）",
        "rel": "embedders/contentvec/pytorch_model.bin",
        "size_mb": 361,
        "mirror_urls": [_MS_USVC_BASE + "pytorch_model.bin"],
        "mirror_note": "国内 ModelScope 镜像（实际约 189 MB；与官方文件在 HubertModel 上输出逐值一致，config 同 SHA）",
    },
    {
        "id": "rvc.contentvec.config",
        "label": "RVC · ContentVec 配置（config.json）",
        "rel": "embedders/contentvec/config.json",
        "size_mb": 1,
        "mirror_urls": [_MS_USVC_BASE + "config.json"],
        "mirror_note": "国内 ModelScope 镜像（与官方 config 同 SHA：2ddde063…）",
    },
    {
        "id": "rvc.rmvpe",
        "label": "RVC · RMVPE 音高提取模型",
        "rel": "predictors/rmvpe.pt",
        "size_mb": 173,
        "mirror_urls": [_MS_RVC_BASE + "rmvpe/rmvpe.pt"],
        "mirror_note": "国内 ModelScope 镜像（SHA 6d62215f… 与官方逐位一致）",
    },
    {
        "id": "rvc.fcpe",
        "label": "RVC · FCPE 音高提取模型",
        "rel": "predictors/fcpe.pt",
        "size_mb": 41,
        "mirror_urls": [_MS_FCPE],
        "mirror_note": "国内 ModelScope 镜像（torchfcpe 兼容，可加载并推理；与 Applio 同名文件非逐位一致，仅作最后回退）",
    },
    {
        "id": "rvc.swift",
        "label": "RVC · Swift 音高提取模型",
        "rel": "predictors/swift.onnx",
        "size_mb": 1,
        "optional": True,
        "mirror_urls": [],
        "mirror_note": "可选资源（应用未使用；不参与必需下载/失败清单）",
    },
    {
        "id": "rvc.f0G40k",
        "label": "RVC · 40k 预训练生成器（f0G40k）",
        "rel": "pretraineds/hifi-gan/f0G40k.pth",
        "size_mb": 70,
        "mirror_urls": [_MS_RVC_BASE + "pretrained_v2/f0G40k.pth"],
        "mirror_note": "国内 ModelScope 镜像（SHA 3b2c4403… 与官方逐位一致）",
    },
    {
        "id": "rvc.f0D40k",
        "label": "RVC · 40k 预训练判别器（f0D40k）",
        "rel": "pretraineds/hifi-gan/f0D40k.pth",
        "size_mb": 136,
        "mirror_urls": [_MS_RVC_BASE + "pretrained_v2/f0D40k.pth"],
        "mirror_note": "国内 ModelScope 镜像（SHA 6b6ab091… 与官方逐位一致）",
    },
]
_HF_RES_BASE = "https://huggingface.co/IAHispano/Applio/resolve/main/Resources/"
_HF_MIRROR_RES_BASE = "https://hf-mirror.com/IAHispano/Applio/resolve/main/Resources/"

_state_lock = threading.RLock()


# --------------------------------------------------------------------------- small utils
def _now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _is_within(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except (ValueError, OSError):
        return False


def _is_nonempty_file(path: Path) -> bool:
    try:
        return path.is_file() and path.stat().st_size > 0
    except OSError:
        return False


def _clean_model_id(model_id: object) -> str | None:
    """Validate a model directory name (reject path traversal / illegal chars)."""
    if not isinstance(model_id, str):
        return None
    mid = model_id.strip()
    if not mid or len(mid) > 128:
        return None
    if any(ch in _INVALID_NAME_CHARS for ch in mid) or any(ord(ch) < 32 for ch in mid):
        return None
    if mid in (".", "..") or mid.startswith("."):
        return None
    return mid


def _dir_created_iso(path: Path) -> str:
    try:
        st = path.stat()
        ts = getattr(st, "st_birthtime", None) or st.st_mtime
        return datetime.fromtimestamp(float(ts)).astimezone().isoformat(timespec="seconds")
    except OSError:
        return _now_iso()


def _sha1(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def checkpoint_id_for(model_id: str, filename: str) -> str:
    """Deterministic checkpoint id from model id + file name (stable across scans)."""
    return "c_" + _sha1(f"{model_id}/{filename}")[:8]


def model_slug(model_id: str) -> str:
    """Filesystem-friendly ASCII slug for a model id (never empty, no spaces/CJK)."""
    raw = str(model_id).strip()
    base = re.sub(r"[^A-Za-z0-9_-]+", "_", raw).strip("_")
    if base and base == raw and len(base) <= 32:
        return base
    digest = _sha1(raw)[:6]
    if not base:
        return "m" + digest
    return f"{base[:24]}_{digest}"


# --------------------------------------------------------------------------- settings / env
def rvc_settings() -> dict:
    """Resolved RVC settings (never raises)."""
    try:
        s = config.resolved_settings()
    except Exception:
        s = {}
    rvc_dir = Path(s.get("rvc_dir") or "")
    rvc_python = s.get("rvc_python") or ""
    models_root = Path(s.get("rvc_models_dir") or (config.MODELS_DIR / "rvc"))
    return {"rvc_dir": rvc_dir, "rvc_python": rvc_python, "models_root": models_root}


def models_root() -> Path:
    """Absolute ``rvc_models_dir``."""
    return rvc_settings()["models_root"].expanduser().resolve()


def require_rvc_env() -> tuple[Path, Path, Path]:
    """Validate the Applio installation; returns ``(rvc_dir, rvc_python, models_root)``."""
    s = rvc_settings()
    rvc_dir, rvc_python, root = s["rvc_dir"], s["rvc_python"], s["models_root"]
    if not str(rvc_dir) or not (rvc_dir / "core.py").is_file():
        raise RuntimeError("缺少 RVC 环境：未找到 Applio（core.py），请在“设置”页检查 rvc_dir")
    if not str(rvc_python) or not Path(rvc_python).is_file():
        raise RuntimeError("缺少 RVC 环境：未找到 Applio 的 Python 解释器，请在“设置”页检查 rvc_python")
    return rvc_dir.resolve(), Path(rvc_python), root.expanduser().resolve()


def applio_env(extra: dict | None = None) -> dict:
    """Environment for Applio subprocesses (CONTRACT §2 + proxy-friendly defaults)."""
    _rvc_dir, _rvc_python, root = require_rvc_env()
    env = config.python_env(
        {
            "APPLIO_LOGS_DIR": str(root),
            "PYTORCH_ENABLE_MPS_FALLBACK": "1",
            "PYTORCH_MPS_HIGH_WATERMARK_RATIO": "0.0",
            "OMP_NUM_THREADS": "1",
            "KMP_DUPLICATE_LIB_OK": "TRUE",
            "PYTHONUNBUFFERED": "1",
            "PYTHONIOENCODING": "utf-8",
            "HF_ENDPOINT": "https://hf-mirror.com",
        }
    )
    if extra:
        env.update({str(k): str(v) for k, v in extra.items()})
    return env


# --------------------------------------------------------------------------- state file
def state_file() -> Path:
    return config.WORKSPACE / STATE_FILENAME


def read_state() -> dict:
    """Read ``rvc_state.json`` (returns {} when missing/corrupt)."""
    with _state_lock:
        try:
            data = json.loads(state_file().read_text("utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}


def _write_state(state: dict) -> None:
    config.ensure_workspace()
    path = state_file()
    tmp = path.with_name(f"{path.name}.tmp{os.getpid()}.{threading.get_ident()}")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2, default=str), "utf-8")
    os.replace(tmp, path)


def patch_state(model_id: str, patch: dict) -> dict:
    """Merge ``patch`` into the state entry for ``model_id`` (``checkpoints`` is deep-merged)."""
    with _state_lock:
        state = read_state()
        entry = state.get(model_id)
        if not isinstance(entry, dict):
            entry = {}
        for key, value in (patch or {}).items():
            if key == "checkpoints" and isinstance(value, dict):
                existing = entry.get("checkpoints")
                merged = dict(existing) if isinstance(existing, dict) else {}
                merged.update(value)
                entry["checkpoints"] = merged
            else:
                entry[key] = value
        state[model_id] = entry
        _write_state(state)
        return entry


def remove_state_entry(model_id: str) -> bool:
    """Drop the state entry for ``model_id`` (no-op when absent)."""
    with _state_lock:
        state = read_state()
        if model_id not in state:
            return False
        state.pop(model_id, None)
        _write_state(state)
        return True


# --------------------------------------------------------------------------- model dirs / scan
def model_dir(model_id: str) -> Path | None:
    """Resolve an existing model directory, strictly inside ``rvc_models_dir``."""
    mid = _clean_model_id(model_id)
    if mid is None:
        return None
    root = models_root()
    try:
        cand = (root / mid).resolve()
    except OSError:
        return None
    # Must be a direct child of rvc_models_dir (rejects "..", nested paths, symlinks out).
    if cand.parent != root or not cand.is_dir():
        return None
    return cand


def _audio_duration(path: Path) -> float | None:
    info = media_info(path)
    dur = info.get("duration") or 0.0
    return round(float(dur), 2) if dur > 0 else None


def _resolve_preview_rel(model_dir_path: Path, rel: str | None) -> str | None:
    """Validate a preview relative path (must stay inside the model dir and exist)."""
    if not rel or not isinstance(rel, str):
        return None
    try:
        target = (model_dir_path / rel).resolve()
    except OSError:
        return None
    if not _is_within(target, model_dir_path) or not _is_nonempty_file(target):
        return None
    return rel.replace("\\", "/")


def _find_index_rel(model_dir_path: Path, model_id: str, entry: dict) -> str | None:
    recorded = _resolve_preview_rel(model_dir_path, entry.get("index_rel")) if entry.get("index_rel") else None
    if recorded:
        return recorded
    # Only top-level *.index directly in the model dir.
    cands: list[Path] = []
    try:
        for p in model_dir_path.iterdir():
            if p.is_file() and p.suffix.lower() == ".index":
                cands.append(p)
    except OSError:
        return None
    if not cands:
        return None
    preferred = model_dir_path / f"{model_id}.index"
    if preferred in cands and _is_nonempty_file(preferred):
        return preferred.name
    # Prefer non-"added" index, newest first.
    def _key(p: Path):
        return (p.name.startswith("added"), -p.stat().st_mtime)

    for p in sorted(cands, key=_key):
        if _is_nonempty_file(p):
            return p.name
    return None


def _infer_model_params(model_dir_path: Path, model_id: str, entry: dict) -> dict:
    params = {"sample_rate": 40000, "f0_method": "rmvpe"}
    recorded = entry.get("params")
    if isinstance(recorded, dict):
        params.update(recorded)
    info_path = model_dir_path / "model_info.json"
    if info_path.is_file():
        try:
            info = json.loads(info_path.read_text("utf-8"))
            sec = info.get("total_seconds")
            if isinstance(sec, (int, float)) and sec > 0:
                params.setdefault("dataset_seconds", round(float(sec), 1))
        except Exception:
            pass
    return params


def scan_checkpoints(model_id: str, model_dir_path: Path, entry: dict | None = None) -> list[dict]:
    """List inference checkpoints in a model dir; ``G_*`` / ``D_*`` are excluded.

    * v0.1 rule: ``<name>_<epoch>e_<step>s.pth`` → label ``第 <epoch> 轮 · step <step>``
      (``epoch``/``step`` are ints).
    * v0.2 imported-model rule (CONTRACT_V2 §5): any other inference ``.pth`` →
      label = file-name stem, ``epoch``/``step`` are ``None``.  This lets users
      import their own RVC models whose checkpoints use arbitrary file names.

    Every listed file must still pass :func:`is_valid_checkpoint_file` (size +
    zip/pickle header — a half-written ``extract_model`` output is skipped, R-37).
    """
    entry = entry or {}
    recorded = entry.get("checkpoints") if isinstance(entry.get("checkpoints"), dict) else {}
    out: list[dict] = []
    try:
        files = list(model_dir_path.iterdir())
    except OSError:
        return []
    for p in files:
        if not p.is_file() or p.suffix.lower() != ".pth":
            continue
        # Case-insensitive: Windows/macOS filesystems are case-insensitive, so
        # ``g_*.pth`` / ``d_*.pth`` resume files must be excluded too (V2-21).
        if p.name[:2].upper() in ("G_", "D_"):
            continue
        if not is_valid_checkpoint_file(p):
            # Truncated / half-written file (e.g. training killed during extract_model) — R-37.
            continue
        m = CKPT_RE.match(p.name)
        if m:
            epoch: int | None = int(m.group("epoch"))
            step: int | None = int(m.group("step"))
            label = f"第 {epoch} 轮 · step {step}"
        else:
            # v0.2 imported model: arbitrary inference pth, label = file-name stem.
            epoch = None
            step = None
            label = p.stem
        cid = checkpoint_id_for(model_id, p.name)
        meta = recorded.get(p.name) if isinstance(recorded.get(p.name), dict) else {}
        preview_rel = _resolve_preview_rel(model_dir_path, meta.get("preview_rel"))
        preview_duration = meta.get("preview_duration")
        if preview_rel is None:
            default_rel = f"previews/{p.stem}.mp3"
            if _resolve_preview_rel(model_dir_path, default_rel):
                preview_rel = default_rel
                if not isinstance(preview_duration, (int, float)) or preview_duration <= 0:
                    preview_duration = _audio_duration(model_dir_path / default_rel)
        if preview_rel is None:
            preview_duration = None
        out.append(
            {
                "id": cid,
                "label": label,
                "epoch": epoch,
                "step": step,
                "filename": p.name,
                "rel": p.name,
                "preview_rel": preview_rel,
                "preview_duration": round(float(preview_duration), 2)
                if isinstance(preview_duration, (int, float))
                else None,
            }
        )
    # Old-style epoch checkpoints first (by epoch/step), then arbitrary imported
    # checkpoints alphabetically.  For v0.1-only dirs this is identical to the old
    # (epoch, step, filename) ordering.
    out.sort(key=lambda c: (c["epoch"] is None, c["epoch"] or 0, c["step"] or 0, c["filename"]))
    return out


def state_source(entry: dict | None) -> str:
    """Effective ``source`` for a model state entry (V2-20 legacy-state migration).

    * explicit ``"trained"`` / ``"imported"`` always wins (v0.1+/v0.2);
    * a legacy (pre-v0.2) state entry without ``source``:
        - training produced entries with ``source`` already, but an old *incomplete*
          training entry (or one carrying training ``params``/``epochs``) must stay
          retrainable with the same name → ``"trained"``;
        - a preview/active-checkpoint-only entry (e.g. previews generated for a bare
          externally placed model like ``test01``) → ``"imported"``;
    * no state entry at all (bare model dir) → ``"imported"``.
    """
    if isinstance(entry, dict):
        source = entry.get("source")
        if source in ("trained", "imported"):
            return source
        params = entry.get("params")
        if entry.get("incomplete") or (isinstance(params, dict) and params.get("epochs")):
            return "trained"
    return "imported"


def _build_model(model_id: str, state: dict | None = None) -> dict | None:
    """Build the contract Model dict for an existing model dir (None if not a model)."""
    mid = _clean_model_id(model_id)
    if mid is None:
        return None
    d = model_dir(mid)
    if d is None:
        return None
    state = read_state() if state is None else state
    entry = state.get(mid)
    if not isinstance(entry, dict):
        entry = {}
    checkpoints = scan_checkpoints(mid, d, entry)
    if not checkpoints:
        return None
    ids = [c["id"] for c in checkpoints]
    active = entry.get("active_checkpoint_id")
    if active not in ids:
        active = ids[-1]
    source = state_source(entry)
    name = entry.get("name") if isinstance(entry.get("name"), str) and entry.get("name") else mid
    created_at = entry.get("created_at") if isinstance(entry.get("created_at"), str) else _dir_created_iso(d)
    return {
        "id": mid,
        "dir": str(d),
        "name": name,
        "source": source,
        "checkpoints": checkpoints,
        "active_checkpoint_id": active,
        "index_rel": _find_index_rel(d, mid, entry),
        "created_at": created_at,
        "params": _infer_model_params(d, mid, entry),
        # True when a failed training kept its already-generated save points
        # (PRODUCT “保留已生成保存点”): such a model may lack index/previews and
        # can be replaced by retraining with the same name.
        "incomplete": bool(entry.get("incomplete", False)),
    }


def list_models() -> list[dict]:
    """Scan ``rvc_models_dir`` live (state file is only an overlay, never required)."""
    root = models_root()
    if not root.is_dir():
        return []
    state = read_state()
    out: list[dict] = []
    try:
        dirs = sorted([p for p in root.iterdir() if p.is_dir()], key=lambda p: p.name)
    except OSError:
        return []
    for d in dirs:
        model = _build_model(d.name, state)
        if model is not None:
            out.append(model)
    out.sort(key=lambda m: (str(m.get("created_at") or ""), m["id"]), reverse=True)
    return out


def get_model(model_id: str) -> dict | None:
    """Return one model dict (None when missing / invalid name)."""
    mid = _clean_model_id(model_id)
    if mid is None:
        return None
    return _build_model(mid)


def set_active_checkpoint(model_id: str, checkpoint_id: str) -> bool:
    """Persist which checkpoint is the model's active one.

    Raises ``ValueError`` with a readable Chinese message for unknown model /
    checkpoint (the bridge wraps it into ``设置保存点失败: ...``).
    """
    mid = _clean_model_id(model_id)
    if mid is None:
        raise ValueError(f"模型不存在：{model_id}")
    model = get_model(mid)
    if model is None:
        raise ValueError(f"模型不存在：{model_id}")
    ck_ids = [c["id"] for c in model["checkpoints"]]
    if checkpoint_id not in ck_ids:
        raise ValueError(f"保存点不存在：{checkpoint_id}")
    patch_state(
        mid,
        {
            "name": model["name"],
            "source": model["source"],
            "created_at": model["created_at"],
            "active_checkpoint_id": checkpoint_id,
        },
    )
    return True


def delete_model(model_id: str) -> bool:
    """Delete a model directory inside ``rvc_models_dir`` (never anything outside).

    Returns ``False`` when the model does not exist; raises ``ValueError`` for
    unsafe names (``..``, absolute paths, separators, ...).
    """
    mid = _clean_model_id(model_id)
    if mid is None:
        raise ValueError(f"非法模型名称：{model_id}")
    root = models_root()
    d = model_dir(mid)
    if d is None:
        return False
    if d.parent != root or d == root:
        raise ValueError(f"非法模型路径：{model_id}")
    try:
        shutil.rmtree(d)
    except OSError as exc:
        raise RuntimeError(f"删除模型目录失败：{exc}") from exc
    with _state_lock:
        state = read_state()
        if mid in state:
            state.pop(mid, None)
            _write_state(state)
    return True


# --------------------------------------------------------------------------- deps
def deps() -> list[dict]:
    """Missing **required** RVC pretrained resources (issue #1 v0.2.3).

    Each dep's ``urls`` are ordered ``[hf-mirror, *ModelScope mirrors, HuggingFace]``
    with parallel ``sources`` (``"hf-mirror"`` / ``"modelscope"`` / ``"huggingface"``)
    and optional ``mirror_note``; existing non-empty files are skipped.  Optional
    resources (``swift.onnx``) are never listed — they stay visible in engine status
    via ``downloads.RVC_PRETRAINED`` but do not block required downloads.
    """
    s = rvc_settings()
    rvc_dir = s["rvc_dir"]
    if not str(rvc_dir) or not rvc_dir.is_dir():
        return []
    models_base = rvc_dir / "rvc" / "models"
    if not models_base.is_dir():
        return []
    out: list[dict] = []
    for item in RVC_PRETRAINED_FILES:
        if item.get("optional"):
            # swift.onnx & friends: optional, never required / never in download lists
            continue
        rel = item["rel"]
        dest = models_base / rel
        if _is_nonempty_file(dest):
            continue
        mirror_urls = [str(u) for u in (item.get("mirror_urls") or []) if str(u).strip()]
        urls = [_HF_MIRROR_RES_BASE + rel, *mirror_urls, _HF_RES_BASE + rel]
        sources = ["hf-mirror", *(["modelscope"] * len(mirror_urls)), "huggingface"]
        dep = {
            "id": item["id"],
            "label": item["label"],
            "module": "rvc",
            "filename": rel,
            "dest": str(dest.resolve()),
            "urls": urls,
            "sources": sources,
            "kind": "file",
            "size_mb": item["size_mb"],
        }
        if item.get("mirror_note"):
            dep["mirror_note"] = item["mirror_note"]
        out.append(dep)
    return out


# --------------------------------------------------------------------------- audio / ffmpeg helpers
def _ffmpeg() -> str:
    try:
        ff = config.resolved_settings().get("ffmpeg") or ""
    except Exception:
        ff = ""
    return ff or shutil.which("ffmpeg") or "ffmpeg"


def _ffprobe() -> str:
    try:
        ff = config.resolved_settings().get("ffmpeg") or ""
    except Exception:
        ff = ""
    if ff:
        cand = Path(ff).with_name("ffprobe.exe" if os.name == "nt" else "ffprobe")
        if cand.is_file():
            return str(cand)
    return shutil.which("ffprobe") or "ffprobe"


def run_ffmpeg(args: list[str], timeout: float = 600.0) -> None:
    """Run ffmpeg; raises readable Chinese ``RuntimeError`` on failure."""
    cmd = [_ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", *[str(a) for a in args]]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError as exc:
        raise RuntimeError("缺少 ffmpeg，无法处理音频（请在“设置”页检查 ffmpeg 路径）") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("音频处理超时（ffmpeg）") from exc
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()[-400:]
        raise RuntimeError(f"音频处理失败（ffmpeg）：{detail}")


def media_info(path: str | Path) -> dict:
    """Return ``{duration, sample_rate, channels, format}`` (cheap for WAV, ffprobe otherwise)."""
    p = Path(path)
    info: dict = {"duration": 0.0, "sample_rate": None, "channels": None, "format": None}
    if not p.is_file():
        return info
    if p.suffix.lower() == ".wav":
        try:
            with wave.open(str(p), "rb") as w:
                sr = w.getframerate()
                n = w.getnframes()
                info.update(
                    duration=round(n / float(sr), 3) if sr else 0.0,
                    sample_rate=sr,
                    channels=w.getnchannels(),
                    format="wav",
                )
                return info
        except Exception:
            pass
    try:
        proc = subprocess.run(
            [
                _ffprobe(),
                "-v",
                "error",
                "-show_entries",
                "format=duration,format_name:stream=codec_type,sample_rate,channels",
                "-of",
                "json",
                str(p),
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if proc.returncode == 0:
            data = json.loads(proc.stdout or "{}")
            fmt = data.get("format") or {}
            try:
                info["duration"] = round(float(fmt.get("duration") or 0.0), 3)
            except (TypeError, ValueError):
                info["duration"] = 0.0
            info["format"] = fmt.get("format_name")
            for st in data.get("streams") or []:
                if st.get("codec_type") == "audio":
                    if st.get("sample_rate") is not None:
                        info["sample_rate"] = int(st["sample_rate"])
                    if st.get("channels") is not None:
                        info["channels"] = int(st["channels"])
                    break
    except Exception:
        pass
    return info


def _wav_rms(path: Path) -> float | None:
    try:
        import numpy as np

        with wave.open(str(path), "rb") as w:
            if w.getsampwidth() != 2:
                return None
            raw = w.readframes(w.getnframes())
        if not raw:
            return 0.0
        data = np.frombuffer(raw, dtype="<i2").astype("float32") / 32768.0
        return float(np.sqrt(float(np.mean(data * data))))
    except Exception:
        return None


def ensure_disk_space(path: Path, need_mb: float, what: str) -> None:
    """Raise a readable error when the filesystem holding ``path`` is nearly full."""
    try:
        probe = Path(path)
        while not probe.exists() and probe != probe.parent:
            probe = probe.parent
        free = shutil.disk_usage(str(probe)).free
    except Exception:
        return
    if free < need_mb * 1024 * 1024:
        raise RuntimeError(
            f"磁盘空间不足：{what}至少需要 {need_mb:.0f} MB，当前可用 {free / 1048576:.0f} MB，请清理磁盘后重试"
        )


# --------------------------------------------------------------------------- Applio subprocess
def _clean_output_line(raw: str) -> list[str]:
    """Strip ANSI + split on CR/LF; empty pieces removed."""
    text = _ANSI_RE.sub("", raw)
    out: list[str] = []
    for piece in text.replace("\r", "\n").split("\n"):
        line = piece.strip()
        if line:
            out.append(line)
    return out


def _is_progress_noise(line: str) -> bool:
    return ("%|" in line) or ("it/s]" in line) or bool(re.search(r"\bbatch=\d+/\d+\b", line))


def _kill_process_tree(proc: subprocess.Popen) -> None:
    """Kill a subprocess and its children (Applio spawns worker processes)."""
    if proc.poll() is not None:
        return
    try:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                capture_output=True,
                timeout=20,
            )
        else:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except (ProcessLookupError, PermissionError, OSError):
                try:
                    proc.kill()
                except OSError:
                    pass
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass
    try:
        proc.wait(timeout=10)
    except Exception:
        pass


def run_applio(
    args: list[str],
    *,
    job=None,
    stage: str = "",
    timeout: float | None = None,
    log_file: str | Path | None = None,
    on_line=None,
    env_extra: dict | None = None,
) -> dict:
    """Run ``python core.py <args>`` in the Applio dir, streaming and capturing output.

    Returns ``{"returncode", "lines", "tail", "errors", "cmd"}``.  Never raises
    for a non-zero exit — use :func:`applio_failure` + artifact checks to turn
    that into a readable error.
    """
    rvc_dir, rvc_python, _root = require_rvc_env()
    cmd = [str(rvc_python), "core.py", *[str(a) for a in args]]
    if job is not None:
        job.log("$ core.py " + " ".join(str(a) for a in args))
    lines: list[str] = []
    tail: deque[str] = deque(maxlen=80)
    errors: list[str] = []
    last_logged: str | None = None
    fh = None
    if log_file is not None:
        try:
            lp = Path(log_file)
            lp.parent.mkdir(parents=True, exist_ok=True)
            fh = open(lp, "a", encoding="utf-8", buffering=1)
            fh.write(f"\n===== {_now_iso()} $ core.py {' '.join(str(a) for a in args)} =====\n")
        except OSError:
            fh = None

    popen_kwargs: dict = {
        "cwd": str(rvc_dir),
        "env": applio_env(env_extra),
        "stdout": subprocess.PIPE,
        "stderr": subprocess.STDOUT,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
        "bufsize": 1,
    }
    if os.name != "nt":
        popen_kwargs["start_new_session"] = True
    try:
        proc = subprocess.Popen(cmd, **popen_kwargs)
    except (FileNotFoundError, PermissionError, OSError) as exc:
        if fh is not None:
            try:
                fh.close()
            except Exception:
                pass
        raise RuntimeError(f"无法启动 RVC（Applio）进程：{exc}") from exc

    # Timeout must be enforced while we are blocked reading stdout: when a child
    # hangs without closing its pipe, ``proc.wait(timeout=...)`` would never be
    # reached.  A watchdog timer kills the whole process tree, which closes the
    # pipe and unblocks the read loop.
    timed_out = threading.Event()
    timer: threading.Timer | None = None
    if timeout and float(timeout) > 0:
        def _on_timeout() -> None:
            timed_out.set()
            _kill_process_tree(proc)

        timer = threading.Timer(float(timeout), _on_timeout)
        timer.daemon = True
        timer.start()

    rc: int | None = None
    try:
        stream = proc.stdout
        if stream is not None:
            for raw in stream:
                for line in _clean_output_line(raw):
                    lines.append(line)
                    if len(lines) > 4000:
                        del lines[: len(lines) - 4000]
                    tail.append(line)
                    if fh is not None:
                        try:
                            fh.write(line + "\n")
                        except OSError:
                            pass
                    if _ERROR_LINE_RE.search(line):
                        errors.append(line)
                        if len(errors) > 80:
                            del errors[: len(errors) - 80]
                    if on_line is not None:
                        try:
                            on_line(line)
                        except Exception:
                            pass
                    if job is not None and not _is_progress_noise(line):
                        if line != last_logged:
                            last_logged = line
                            job.log(line[:500])
        if timed_out.is_set():
            raise RuntimeError(
                f"{stage or 'RVC 处理'}超时（超过 {int(timeout)} 秒），已终止后台进程"
            )
        try:
            rc = proc.wait(timeout=30)
        except subprocess.TimeoutExpired as exc:
            _kill_process_tree(proc)
            raise RuntimeError(
                f"{stage or 'RVC 处理'}未能正常退出，已终止后台进程"
            ) from exc
    except BaseException:
        if proc.poll() is None:
            _kill_process_tree(proc)
        raise
    finally:
        if timer is not None:
            timer.cancel()
        if proc.poll() is None:
            _kill_process_tree(proc)
        try:
            if proc.stdout is not None:
                proc.stdout.close()
        except Exception:
            pass
        if fh is not None:
            try:
                fh.close()
            except Exception:
                pass
    if rc is None:
        rc = proc.returncode if proc.returncode is not None else -1
    return {"returncode": rc, "lines": lines, "tail": list(tail), "errors": errors, "cmd": cmd}


_TRACEBACK_HEAD = "Traceback (most recent call last)"
# Concrete exception / ERROR lines (root cause), as opposed to the traceback header.
_EXC_LINE_RE = re.compile(
    r"^(?:[A-Za-z_][\w.]*(?:Error|Exception)|Error|Exception|ERROR|FATAL)\s*:"
)


def _is_failure_noise(line: str) -> bool:
    """Progress bars / multiprocessing cleanup warnings never explain a failure."""
    if _is_progress_noise(line):
        return True
    if "resource_tracker:" in line or "warnings.warn(" in line or line.startswith("UserWarning"):
        return True
    return False


def _clean_failure_lines(res: dict) -> list[str]:
    out: list[str] = []
    for ln in res.get("lines") or []:
        if not ln or _TRACEBACK_HEAD in ln or _is_failure_noise(ln):
            continue
        out.append(ln)
    return out


def _failure_detail(res: dict) -> tuple[str, bool]:
    """Pick the most useful root-cause line(s) from captured Applio output.

    Returns ``(detail, concrete)`` where ``concrete`` is True only when a real
    exception / soft-failure marker / error line was found.  ``concrete=False``
    means the process died without explaining itself (e.g. killed by the OS
    under memory pressure, or an external kill): callers must not present
    ordinary progress/save lines as the "error".
    """
    lines = _clean_failure_lines(res)
    # 1) Concrete exception lines (e.g. "RuntimeError: PytorchStreamReader failed ...").
    for ln in reversed(lines):
        if _EXC_LINE_RE.search(ln):
            return ln, True
    # 2) Soft-failure markers printed by core.py (e.g. "Training failed for model X.").
    soft = [ln for ln in lines if _SOFT_FAIL_RE.search(ln)]
    if soft:
        return " / ".join(soft[-2:]), True
    # 3) Other error-looking lines (file missing, OOM, permission, ...).
    errs = [
        ln
        for ln in (res.get("errors") or [])
        if ln and _TRACEBACK_HEAD not in ln and not _is_failure_noise(ln)
    ]
    if errs:
        return " / ".join(errs[-2:]), True
    # 4) Fallback: last meaningful non-noise output lines (never treated as a root cause).
    return " / ".join(lines[-3:]), False


def _abnormal_exit_message(action: str, rc: int) -> str:
    """Readable summary when Applio died without printing a reason (R-29/R-36)."""
    if rc < 0:
        how = f"被外部终止（信号 {-rc}）"
    else:
        how = f"异常退出（退出码 {rc}）"
    return (
        f"{action}失败：Applio 进程{how}，未输出错误原因；"
        "可能是内存/显存不足或被系统终止，请查看任务日志，降低 batch、关闭其它占用大的任务后重试"
    )


def _failure_hint(detail: str) -> str:
    """Append an actionable Chinese hint for common root causes."""
    low = detail.lower()
    if "out of memory" in low or "outofmemory" in low:
        return "（显存/内存不足：请降低 batch 大小、减少素材或关闭其它任务后重试）"
    if "no space left" in low:
        return "（磁盘空间不足：请清理磁盘后重试）"
    if "no such file" in low or "not found" in low or "filenotfound" in low:
        return "（文件缺失：请检查模型/素材/索引是否完整后重试）"
    if "permission denied" in low or "permissionerror" in low:
        return "（没有文件访问权限：请检查目录权限后重试）"
    return ""


def applio_failure(res: dict, action: str) -> str | None:
    """Detect Applio failures even when exit code is 0 (core.py prints and exits 0).

    The summary prefers a concrete root-cause line (exception / ``ERROR: ...``)
    over the generic ``Traceback (most recent call last)`` header; the full
    output is always kept in ``job.log`` by :func:`run_applio`.
    """
    rc = int(res.get("returncode") or 0)
    soft = [ln for ln in res.get("lines", []) if _SOFT_FAIL_RE.search(ln)]
    if rc == 0 and not soft:
        return None
    detail, concrete = _failure_detail(res)
    detail = detail.strip()[:500]
    if rc != 0 and not concrete:
        # No exception / "failed" marker at all: process was killed or died silently
        # (e.g. OOM/swap pressure or an external kill).  Progress/save lines are NOT
        # an error summary — report the abnormal exit with actionable advice instead.
        return _abnormal_exit_message(action, rc)
    if not detail:
        return _abnormal_exit_message(action, rc)
    return f"{action}失败：{detail}{_failure_hint(detail)}"


# --------------------------------------------------------------------------- inference helpers
def infer_args(
    input_path: str | Path,
    output_path: str | Path,
    pth_path: str | Path,
    index_path: str | Path | None,
    *,
    pitch: int | float = 0,
    f0_method: str = "rmvpe",
    index_rate: float = 0.75,
    protect: float = 0.33,
) -> list[str]:
    """Arguments for ``core.py infer`` (WAV output at the model's sample rate)."""
    return [
        "infer",
        "--input-path",
        str(input_path),
        "--output-path",
        str(output_path),
        "--pth-path",
        str(pth_path),
        "--index-path",
        str(index_path or ""),
        "--pitch",
        str(int(pitch)),
        "--f0-method",
        str(f0_method or "rmvpe"),
        "--index-rate",
        str(float(index_rate)),
        "--protect",
        str(float(protect)),
    ]


def _prepare_reference_audio(src: str | Path, dst: str | Path, seconds: float = 12.0) -> Path:
    """Create a mono 44.1 kHz WAV of at most ``seconds`` seconds from ``src``."""
    src = Path(src)
    dst = Path(dst)
    if not src.is_file():
        raise RuntimeError(f"参考音频不存在：{src}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    run_ffmpeg(
        [
            "-i",
            str(src),
            "-t",
            str(seconds),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "44100",
            "-c:a",
            "pcm_s16le",
            str(dst),
        ]
    )
    if not _is_nonempty_file(dst):
        raise RuntimeError("参考音频处理失败：未生成有效的 WAV 文件")
    return dst


def make_previews(
    model: dict,
    ref_source: str | Path,
    targets: list[dict] | None = None,
    *,
    job=None,
    progress_start: float = 10.0,
    progress_end: float = 98.0,
    save_reference: bool = False,
    overwrite_reference: bool = False,
) -> list[dict]:
    """Generate 12 s MP3 previews for the given checkpoints (all when ``targets`` is None).

    Updates ``rvc_state.json`` per checkpoint and optionally writes the trimmed
    reference clip to ``<model_dir>/reference.wav``.  Returns
    ``[{"checkpoint_id", "preview_rel", "preview_duration"}]`` for generated items.
    """
    model_id = model["id"]
    model_dir_path = Path(model["dir"])
    if targets is None:
        targets = list(model.get("checkpoints") or [])
    if not targets:
        return []
    rvc_dir, _py, _root = require_rvc_env()
    index_rel = model.get("index_rel")
    index_path = (model_dir_path / index_rel) if index_rel else None
    params = model.get("params") or {}
    f0_method = str(params.get("f0_method") or "rmvpe")
    previews_dir = model_dir_path / "previews"
    previews_dir.mkdir(parents=True, exist_ok=True)

    results: list[dict] = []
    tmp = Path(tempfile.mkdtemp(prefix="rvc_previews_"))
    try:
        ref_wav = _prepare_reference_audio(ref_source, tmp / "ref_12s.wav", 12.0)
        ref_info = media_info(ref_wav)
        ref_duration = float(ref_info.get("duration") or 0.0)
        if ref_duration <= 0:
            raise RuntimeError("参考音频无有效时长，无法生成试听")
        if save_reference:
            target_ref = model_dir_path / "reference.wav"
            if overwrite_reference or not target_ref.is_file():
                try:
                    shutil.copyfile(ref_wav, target_ref)
                except OSError as exc:
                    if job is not None:
                        job.log(f"警告：写入 reference.wav 失败：{exc}")
        if job is not None:
            job.log(f"试听参考音频：{ref_duration:.1f}s（来自 {Path(ref_source).name}）")
        total = len(targets)
        for i, ck in enumerate(targets):
            pct = progress_start + (progress_end - progress_start) * (i / max(1, total))
            if job is not None:
                job.report(
                    progress=pct,
                    stage="生成试听",
                    message=f"生成试听 {ck.get('label') or ck['filename']}（{i + 1}/{total}）",
                )
                job.log(f"生成试听：{ck['filename']}（{i + 1}/{total}）")
            pth = model_dir_path / ck["rel"]
            if not _is_nonempty_file(pth):
                raise RuntimeError(f"试听生成失败：模型文件不存在：{ck['rel']}")
            raw = tmp / f"preview_{i}.wav"
            res = run_applio(
                infer_args(
                    ref_wav,
                    raw,
                    pth,
                    index_path,
                    pitch=0,
                    f0_method=f0_method,
                    index_rate=0.75,
                    protect=0.33,
                ),
                job=job,
                stage="生成试听",
                timeout=1200,
            )
            err = applio_failure(res, "试听生成")
            if err:
                raise RuntimeError(err)
            if not _is_nonempty_file(raw):
                tail = " / ".join(res.get("tail", [])[-4:])
                raise RuntimeError(f"试听生成失败：未生成输出音频（{ck['filename']}）" + (f"：{tail}" if tail else ""))
            mp3_rel = f"previews/{Path(ck['filename']).stem}.mp3"
            mp3_path = model_dir_path / mp3_rel
            run_ffmpeg(
                [
                    "-i",
                    str(raw),
                    "-vn",
                    "-ac",
                    "1",
                    "-ar",
                    "44100",
                    "-c:a",
                    "libmp3lame",
                    "-b:a",
                    "128k",
                    str(mp3_path),
                ]
            )
            if not _is_nonempty_file(mp3_path):
                raise RuntimeError(f"试听生成失败：MP3 编码失败（{mp3_rel}）")
            duration = float(media_info(mp3_path).get("duration") or 0.0)
            if duration <= 0:
                raise RuntimeError(f"试听生成失败：输出音频无法解码（{mp3_rel}）")
            duration = round(duration, 2)
            patch_state(
                model_id,
                {"checkpoints": {ck["filename"]: {"preview_rel": mp3_rel, "preview_duration": duration}}},
            )
            results.append(
                {
                    "checkpoint_id": ck["id"],
                    "preview_rel": mp3_rel,
                    "preview_duration": duration,
                }
            )
            if job is not None:
                job.log(f"试听已生成：{mp3_rel}（{duration:.1f}s）")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return results


# --------------------------------------------------------------------------- reference resolution
def resolve_preview_reference(model: dict, params: dict, job=None) -> tuple[Path, str]:
    """Find a reference audio for previews.

    Priority (CONTRACT §4 ``preview_checkpoints`` + CONTRACT_V2 §5):

    1. ``path`` — a workspace audio file (v0.2, takes priority over project/stem);
    2. passed project stem (``project_id`` + ``stem_id``);
    3. model dir ``reference.wav``;
    4. any existing preview audio in ``previews/``.

    Returns ``(path, kind)`` where kind is ``"path" | "stem" | "reference" | "preview"``.
    """
    raw_path = params.get("path")
    pid = params.get("project_id")
    sid = params.get("stem_id")
    if raw_path not in (None, ""):
        # v0.2: path wins over project/stem; must resolve inside WORKSPACE.
        ref_path, ref_rel = resolve_workspace_path(raw_path, label="参考音频")
        info = media_info(ref_path)
        if float(info.get("duration") or 0.0) <= 0:
            raise RuntimeError(f"参考音频不是可读取的音频：{ref_path.name}（{ref_rel}）")
        return ref_path, "path"
    if pid or sid:
        if not (pid and sid):
            raise RuntimeError("预览参数不完整：需要同时提供 project_id 与 stem_id")
        project = store.get_project(str(pid))
        if not project:
            raise RuntimeError(f"项目不存在：{pid}")
        stem = store.get_stem(project, str(sid))
        if not stem:
            raise RuntimeError(f"音轨不存在：{sid}")
        path = store.stem_path(project, stem)
        if not path.is_file():
            raise RuntimeError(f"参考音轨文件已丢失：{stem.get('label') or sid}")
        return path, "stem"
    model_dir_path = Path(model["dir"])
    ref = model_dir_path / "reference.wav"
    if _is_nonempty_file(ref):
        return ref, "reference"
    previews_dir = model_dir_path / "previews"
    if previews_dir.is_dir():
        cands = sorted(
            [
                p
                for p in previews_dir.iterdir()
                if p.is_file() and p.suffix.lower() in (".mp3", ".wav") and _is_nonempty_file(p)
            ],
            key=lambda p: p.name,
        )
        if cands:
            return cands[0], "preview"
    raise RuntimeError(
        "缺少预览参考音频：请选择一段人声作为参考，或先训练模型生成 reference.wav / 已有试听"
    )


# --------------------------------------------------------------------------- workspace paths (v0.2)
def _path_within(child: Path, parent: Path) -> bool:
    """Containment check on already-resolved paths, case-insensitive on Windows."""
    c = os.path.normcase(str(child))
    p = os.path.normcase(str(parent))
    return c == p or c.startswith(p.rstrip(os.sep) + os.sep)


def _workspace_rel(path: Path, ws: Path | None = None) -> str:
    """POSIX path of ``path`` relative to WORKSPACE (handles Windows case differences)."""
    base = (ws or config.WORKSPACE.resolve())
    try:
        return path.resolve().relative_to(base).as_posix()
    except ValueError:
        rel = os.path.relpath(str(path.resolve()), str(base))
        return Path(rel).as_posix()


def resolve_workspace_path(
    raw: object,
    *,
    label: str = "文件",
    must_exist: bool = True,
) -> tuple[Path, str]:
    """Resolve a caller-supplied path and require it to stay inside WORKSPACE.

    v0.2 CONTRACT_V2 §5: every new entry point that accepts a path must
    ``resolve()`` it and confirm it lies inside ``WORKSPACE``, otherwise raise a
    Chinese error containing "路径无效".  Absolute paths are used as given;
    relative paths are interpreted relative to WORKSPACE.  Symlinks are followed
    before the containment check, so a link inside the workspace that points
    outside is rejected.  Returns ``(resolved_path, workspace_relative_posix)``.
    """
    if not isinstance(raw, (str, os.PathLike)):
        raise RuntimeError(f"路径无效：缺少{label}路径")
    raw_s = str(raw).strip()
    if not raw_s:
        raise RuntimeError(f"路径无效：缺少{label}路径")
    try:
        ws = config.WORKSPACE.resolve()
        p = Path(raw_s).expanduser()
        if not p.is_absolute():
            p = ws / p
        resolved = p.resolve(strict=False)
    except (OSError, RuntimeError) as exc:
        raise RuntimeError(f"路径无效：无法解析{label}路径") from exc
    if not _path_within(resolved, ws):
        raise RuntimeError(f"路径无效：{label}必须位于工作区内")
    try:
        rel = _workspace_rel(resolved, ws)
    except (ValueError, OSError) as exc:
        raise RuntimeError(f"路径无效：{label}必须位于工作区内") from exc
    if must_exist:
        if not resolved.exists():
            raise RuntimeError(f"路径无效：{label}不存在（{Path(raw_s).name or rel}）")
        if resolved.is_dir():
            raise RuntimeError(f"路径无效：{label}需要是音频文件，不能是目录")
        if not resolved.is_file():
            raise RuntimeError(f"路径无效：{label}不是可读取的文件")
        try:
            if resolved.stat().st_size <= 0:
                raise RuntimeError(f"路径无效：{label}为空文件")
        except OSError as exc:
            raise RuntimeError(f"路径无效：无法读取{label}") from exc
    return resolved, rel


def _unique_output_path(directory: Path, stem: str, suffix: str = ".wav") -> Path:
    """Return a non-existing ``directory/<stem><suffix>`` (``_2``, ``_3`` … on collision)."""
    cand = directory / f"{stem}{suffix}"
    n = 2
    while cand.exists():
        cand = directory / f"{stem}_{n}{suffix}"
        n += 1
        if n > 999:
            raise RuntimeError("输出文件重名过多，请稍后重试")
    return cand


# --------------------------------------------------------------------------- tasks
def _require_project(project_id: object) -> dict:
    pid = str(project_id or "").strip()
    if not pid:
        raise RuntimeError("缺少项目 ID（project_id）")
    project = store.get_project(pid)
    if not project:
        raise RuntimeError(f"项目不存在：{pid}")
    return project


def _stem_source_label(stem: dict) -> str:
    label = str(stem.get("label") or "").strip()
    if "→" in label or "->" in label:
        label = re.split(r"\s*(?:→|->)\s*", label)[0].strip()
    if not label:
        label = config.KIND_LABELS.get(str(stem.get("kind") or ""), "人声")
    return label


def _as_bool_flag(value: object) -> bool:
    """Coerce an optional boolean API flag (``de_electric``): default False.

    Accepts real booleans, numbers, and the usual string spellings; ``"false"``,
    ``"0"``, ``"no"``, ``"off"``, ``""`` and ``None`` are False.
    """
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        return value.strip().lower() in ("1", "true", "yes", "on")
    return bool(value)


def _postprocess_de_electric(
    job,
    source_path: Path,
    target_wav: Path,
    *,
    label_for_log: str = "",
) -> dict:
    """Run the optional S/SH de-electric repair on a finished 44.1k conversion.

    Best-effort: never raises.  ``target_wav`` is repaired in place only on
    success; on failure it is left untouched (the plain RVC conversion is kept),
    a warning is written to the job log and ``{"ok": False, "error": ...}`` is
    returned.  Patchable seam for tests: ``rvc.de_electric.apply_de_electric``.
    """
    name = label_for_log or target_wav.name
    try:
        result = de_electric.apply_de_electric(source_path, target_wav, job=job)
    except Exception as exc:  # noqa: BLE001 - post-process must never fail the conversion
        result = {"ok": False, "segments": 0, "error": f"去电音失败：{type(exc).__name__}: {exc}"}
    if not isinstance(result, dict):
        result = {"ok": False, "segments": 0, "error": "去电音失败：后处理返回结果异常"}
    if result.get("ok"):
        segs = int(result.get("segments") or 0)
        elapsed = result.get("elapsed_s")
        extra = f"，耗时 {elapsed}s" if elapsed is not None else ""
        if segs > 0:
            job.log(f"去电音：{name} 已应用 S/SH 修复（检测到并修复 {segs} 个长擦音片段{extra}）")
        else:
            job.log(f"去电音：{name} 已执行 S/SH 修复，但未检测到长 S/SH 片段（输出保持不变{extra}）")
        result["segments"] = segs
        return result
    err = str(result.get("error") or "去电音失败")
    job.log(f"警告：去电音失败，已保留原转换结果（{name}）：{err}")
    result["segments"] = 0
    result["error"] = err
    return result


def _postprocess_de_muffle(
    job,
    target_wav: Path,
    *,
    label_for_log: str = "",
) -> dict:
    """Run the optional "clear voice" (de-muffle / presence) EQ on a finished 44.1k WAV.

    v0.2.3 CONTRACT_V2 §9.4: RBJ highpass 70 Hz Q0.7071 → peaking 250 Hz -2.5 dB
    Q1.0 → peaking 3500 Hz +3.0 dB Q0.9 → high-shelf 9000 Hz +2.5 dB (S=1), applied
    after ``de_electric`` (callers order the two).  Best-effort like de_electric:
    never raises; on failure ``target_wav`` is left untouched (the conversion — or
    the de_electric result — is kept), a warning ``警告：清晰人声（去闷/提亮）失败，已保留原转换结果：…``
    is logged and ``{"ok": False, "error": ...}`` is returned.  Patchable seam for
    tests: ``rvc.de_muffle.apply_de_muffle``; test-only env switch:
    ``MUSIC_COVER_DE_MUFFLE_FORCE_FAIL=1`` (see :mod:`backend.de_muffle`).
    """
    name = label_for_log or target_wav.name
    try:
        result = de_muffle.apply_de_muffle(target_wav, job=job)
    except Exception as exc:  # noqa: BLE001 - post-process must never fail the conversion
        result = {"ok": False, "error": f"去闷失败：{type(exc).__name__}: {exc}"}
    if not isinstance(result, dict):
        result = {"ok": False, "error": "去闷失败：后处理返回结果异常"}
    chain = de_muffle.muffle_chain()
    if result.get("ok"):
        elapsed = result.get("elapsed_s")
        extra = f"，耗时 {elapsed}s" if elapsed is not None else ""
        # Wording aligned with UI/PM docs/QA (v0.2.3): "清晰人声（去闷/提亮）：已应用（…）"
        job.log(
            f"清晰人声（去闷/提亮）：已应用（70Hz 高通 / 250Hz -2.5dB / 3500Hz +3.0dB / 9000Hz +2.5dB，实验性 DSP{extra}）— {name}"
        )
        result["chain"] = chain
        return result
    err = str(result.get("error") or "去闷失败")
    # Wording aligned with UI/PM docs/QA (v0.2.3): "警告：清晰人声（去闷/提亮）失败，已保留原转换结果"
    job.log(f"警告：清晰人声（去闷/提亮）失败，已保留原转换结果：{err}（{name}）")
    result["error"] = err
    result["chain"] = chain
    return result


def _resolve_conversion_setup(params: dict) -> dict:
    """Validate model / checkpoint / conversion parameters (shared by convert & convert_file).

    Raises readable Chinese ``RuntimeError`` for missing model, unknown model,
    unknown checkpoint, missing pth, bad pitch / index_rate / protect / f0.
    ``de_electric`` (CONTRACT_V2 §6.7) and ``de_muffle`` (v0.2.3 §9.4) are optional
    booleans (default False) selecting the post-process steps: RVC output →
    de_electric → de_muffle → publish.
    """
    params = params or {}
    model_id = str(params.get("model_id") or "").strip()
    if not model_id:
        raise RuntimeError("请选择 RVC 模型")
    model = get_model(model_id)
    if model is None:
        raise RuntimeError(f"RVC 模型不存在：{model_id}")
    checkpoint_id = str(params.get("checkpoint_id") or "").strip() or model.get("active_checkpoint_id") or ""
    ckpt = next((c for c in model["checkpoints"] if c["id"] == checkpoint_id), None)
    if ckpt is None:
        raise RuntimeError(f"保存点不存在：{checkpoint_id or '（未选择）'}")
    model_dir_path = Path(model["dir"])
    pth_path = model_dir_path / ckpt["rel"]
    if not _is_nonempty_file(pth_path):
        raise RuntimeError(f"模型文件不存在或为空：{ckpt['rel']}")
    index_path = (model_dir_path / model["index_rel"]) if model.get("index_rel") else None

    raw_pitch = params.get("pitch")
    if raw_pitch in (None, ""):
        pitch = 0
    else:
        try:
            pitch = int(raw_pitch)
        except (TypeError, ValueError) as exc:
            raise RuntimeError("变调参数格式错误（pitch 需为整数）") from exc
    if pitch < -24 or pitch > 24:
        raise RuntimeError("变调范围应在 -24 ~ +24 半音之间")
    try:
        index_rate = float(params.get("index_rate", 0.75))
        protect = float(params.get("protect", 0.33))
    except (TypeError, ValueError) as exc:
        raise RuntimeError("转换参数格式错误（index_rate / protect 需为数字）") from exc
    index_rate = max(0.0, min(1.0, index_rate))
    protect = max(0.0, min(0.5, protect))
    f0_method = str(params.get("f0_method") or "rmvpe")
    # Applio ``core.py infer --f0-method`` only accepts rmvpe / fcpe / crepe
    # (plus hybrid[...] combos) — anything else exits with click code 2.
    if f0_method not in ("rmvpe", "fcpe", "crepe"):
        raise RuntimeError(f"不支持的音高提取算法：{f0_method}（可选 rmvpe / fcpe / crepe）")
    ckpt_short = (
        checkpoint_id[2:10]
        if re.match(r"^c_[0-9a-fA-F]{8,}$", checkpoint_id)
        else _sha1(checkpoint_id)[:8]
    )
    return {
        "model": model,
        "model_id": model_id,
        "model_name": str(model.get("name") or model_id),
        "slug": model_slug(model_id),
        "checkpoint_id": checkpoint_id,
        "ckpt": ckpt,
        "ckpt_short": ckpt_short,
        "pth_path": pth_path,
        "index_path": index_path,
        "pitch": pitch,
        "index_rate": index_rate,
        "protect": protect,
        "f0_method": f0_method,
        "de_electric": _as_bool_flag(params.get("de_electric")),
        "de_muffle": _as_bool_flag(params.get("de_muffle")),
    }


def convert_task(job, params: dict) -> dict:
    """Convert one or more vocal stems with an RVC model (CONTRACT §4 ``convert``).

    v0.2.1:
    * converted stems are labelled with the **voice/model name** (``model_label``,
      e.g. ``"test01"`` / ``"Naiteiy_tain_mic"``) — no ``<source> → <model>``
      prefix; ``source_stem_id`` / ``model_id`` / ``model_label`` /
      ``checkpoint_id`` are still recorded on the stem;
    * optional ``de_electric`` (default False) applies the S/SH de-electric repair
      to each converted stem using that stem's own source audio as reference.
    v0.2.3 §9.4:
    * optional ``de_muffle`` (default False) applies the "clear voice" EQ chain
      (70 Hz HP → 250 Hz -2.5 dB → 3500 Hz +3 dB → 9000 Hz +2.5 dB) to each
      converted stem **after** ``de_electric``; the two flags are independent and
      may be combined.

    Result: ``{"converted_stem_ids": [...], "de_electric": bool, "de_muffle": bool}``
    plus, when requested, ``de_electric_segments`` / ``de_electric_error`` and
    ``de_muffle_chain`` / ``de_muffle_error``.  For a multi-stem request where
    some stems fail a post-process, the successful stems keep their processed
    audio and the failed ones keep the previous stage; the top-level flag is then
    False with an error listing the failed stems (same semantics for both
    post-processes; a de_electric failure does not prevent de_muffle from running
    on the plain conversion — and vice versa).
    """
    params = params or {}
    project = _require_project(params.get("project_id"))
    project_dir = store.project_dir(project["id"])

    raw_stem_ids = params.get("stem_ids")
    if isinstance(raw_stem_ids, str):
        raw_stem_ids = [raw_stem_ids]
    stem_ids = list(dict.fromkeys(str(s) for s in (raw_stem_ids or []) if s))
    if not stem_ids:
        raise RuntimeError("请选择要转换的人声轨")

    # 整批输出暂存于项目所在卷。任一轨失败都保留上次的全部转换结果。
    with tempfile.TemporaryDirectory(dir=project_dir, prefix=".tmp_convert_", ignore_cleanup_errors=True) as stage:
        return _convert_stems(job, params, project, project_dir, stem_ids, Path(stage))


def _convert_stems(job, params: dict, project: dict, project_dir: Path, stem_ids: list[str], stage: Path) -> dict:
    staged = []
    setup = _resolve_conversion_setup(params)
    model_id = setup["model_id"]
    model_name = setup["model_name"]
    checkpoint_id = setup["checkpoint_id"]
    ckpt = setup["ckpt"]
    ckpt_short = setup["ckpt_short"]
    slug = setup["slug"]
    pth_path = setup["pth_path"]
    index_path = setup["index_path"]
    pitch = setup["pitch"]
    index_rate = setup["index_rate"]
    protect = setup["protect"]
    f0_method = setup["f0_method"]

    rvc_dir, _rvc_py, _root = require_rvc_env()
    ensure_disk_space(project_dir, 200, "音色转换")

    de_requested = bool(setup["de_electric"])
    de_segments_total = 0
    de_errors: list[str] = []
    muffle_requested = bool(setup["de_muffle"])
    muffle_errors: list[str] = []
    if de_requested:
        job.log("去电音：已开启 S/SH 电音修复（实验性后处理，失败时保留原转换结果）")
    if muffle_requested:
        job.log("清晰人声（去闷/提亮）：已开启（实验性 DSP，在去电音之后执行；失败时保留原转换结果）")
    total = len(stem_ids)
    converted_ids: list[str] = []
    job.report(progress=2, stage="RVC 音色转换", message=f"准备转换 {total} 条音轨 → {model_name}")

    for idx, sid in enumerate(stem_ids):
        src_stem = store.get_stem(project, sid)
        if src_stem is None:
            raise RuntimeError(f"源音轨不存在：{sid}")
        src_label = _stem_source_label(src_stem)
        if src_stem.get("kind") == "instrumental":
            raise RuntimeError(f"不能转换伴奏轨“{src_label}”，请选择人声轨")
        src_path = store.stem_path(project, src_stem)
        if not src_path.is_file():
            raise RuntimeError(f"源音轨文件已丢失：{src_label}（{sid}）")
        src_safe = re.sub(r"[^A-Za-z0-9_-]+", "_", sid).strip("_")[:24] or "src"
        final_rel = f"stems/converted_{src_safe}_{slug}_{ckpt_short}.wav"
        base_progress = 5.0 + (idx / total) * 88.0

        # Replacement rule (CONTRACT §4 + PRODUCT “转换记录”): the same source
        # stem + same model keeps only the latest conversion (changing the
        # checkpoint or parameters replaces the old file & stem); different
        # models (or different source stems) coexist.
        stale = [
            s
            for s in list(project.get("stems", []))
            if s.get("kind") == "converted"
            and s.get("source_stem_id") == sid and s.get("model_id") == model_id
        ]
        if stale:
            job.log(
                f"替换已有转换结果：{src_label} → {model_name}（旧轨 {len(stale)} 条，新音频生成成功后替换）"
            )

        job.report(
            progress=base_progress + 2,
            stage="RVC 音色转换",
            message=f"转换 {src_label}（{idx + 1}/{total}）→ {model_name}",
        )
        job.log(
            f"转换：{src_label}（{src_stem.get('duration') or '?'}s）→ {model_name} / {ckpt['label']}"
            f"（pitch={pitch}, f0={f0_method}, index_rate={index_rate}, protect={protect}）"
        )
        tmp_raw = stage / f"{idx}.raw.wav"
        tmp_final = stage / f"{idx}.44k.wav"
        try:
            res = run_applio(
                infer_args(
                    src_path,
                    tmp_raw,
                    pth_path,
                    index_path,
                    pitch=pitch,
                    f0_method=f0_method,
                    index_rate=index_rate,
                    protect=protect,
                ),
                job=job,
                stage="RVC 音色转换",
                timeout=1800,
                on_line=lambda line: job.report(
                    message=f"转换 {src_label}（{idx + 1}/{total}）→ {model_name}"
                )
                if "Converting audio" in line
                else None,
            )
            err = applio_failure(res, "RVC 音色转换")
            if err:
                raise RuntimeError(f"{err}（{src_label}）")
            if not _is_nonempty_file(tmp_raw):
                tail = " / ".join(res.get("tail", [])[-4:])
                raise RuntimeError(
                    f"RVC 音色转换失败：未生成输出音频（{src_label}）" + (f"：{tail}" if tail else "")
                )
            # Applio writes at the model sample rate (often 40 kHz); project stems are 44.1 kHz.
            run_ffmpeg(
                [
                    "-i",
                    str(tmp_raw),
                    "-vn",
                    "-ac",
                    "1",
                    "-ar",
                    "44100",
                    "-c:a",
                    "pcm_s16le",
                    str(tmp_final),
                ]
            )
            if not _is_nonempty_file(tmp_final):
                raise RuntimeError(f"RVC 音色转换失败：重采样失败（{src_label}）")
            if de_requested:
                # v0.2.1 CONTRACT_V2 §6.7: repair long S/SH fricatives using the
                # ORIGINAL source stem's real hiss as reference.  Best-effort: on
                # failure tmp_final stays the plain RVC conversion and we warn.
                job.report(
                    progress=base_progress + 80.0 / total,
                    stage="RVC 音色转换",
                    message=f"去电音修复（S/SH）：{src_label}",
                )
                de_res = _postprocess_de_electric(
                    job, src_path, tmp_final, label_for_log=f"{src_label} → {model_name}"
                )
                if de_res.get("ok"):
                    de_segments_total += int(de_res.get("segments") or 0)
                else:
                    de_errors.append(f"{src_label}: {de_res.get('error') or '去电音失败'}")
            if muffle_requested:
                # v0.2.3 CONTRACT_V2 §9.4: "clear voice" EQ chain runs AFTER
                # de_electric on the same 44.1k temp WAV (independent of whether
                # de_electric succeeded/failed).  Best-effort: on failure tmp_final
                # keeps the previous stage and we warn.
                job.report(
                    progress=base_progress + 84.0 / total,
                    stage="RVC 音色转换",
                    message=f"清晰人声（去闷/提亮）：{src_label}",
                )
                m_res = _postprocess_de_muffle(
                    job, tmp_final, label_for_log=f"{src_label} → {model_name}"
                )
                if not m_res.get("ok"):
                    muffle_errors.append(f"{src_label}: {m_res.get('error') or '去闷失败'}")
        finally:
            try:
                tmp_raw.unlink(missing_ok=True)
            except OSError:
                pass  # 整批结束时由 TemporaryDirectory 再次清理

        for old in stale:
            store.remove_stem(project, old["id"], delete_file=False)
        info = media_info(tmp_final)
        duration = round(float(info.get("duration") or 0.0), 3)
        if duration <= 0:
            raise RuntimeError(f"RVC 音色转换失败：输出音频无法解码（{src_label}）")
        rms = _wav_rms(tmp_final)
        if rms is not None and rms < 1e-4:
            job.log(f"警告：转换结果音量极低（RMS={rms:.6f}），请检查源音轨或模型")
        # v0.2.1 naming: the converted track is labelled with the VOICE name only
        # (model_label), so the mixer can tell voices apart at a glance; the source
        # relation stays available via source_stem_id (and model_label/model_id).
        new_stem = store.add_stem(
            project,
            kind="converted",
            label=model_name,
            rel=final_rel,
            duration=duration,
            sample_rate=int(info.get("sample_rate") or 44100),
            channels=int(info.get("channels") or 1),
            source_stem_id=sid,
            model_id=model_id,
            checkpoint_id=checkpoint_id,
            model_label=model_name,
        )
        staged.append((tmp_final, new_stem))
        converted_ids.append(new_stem["id"])
        job.report(progress=base_progress + 88.0 / total, stage="RVC 音色转换", message=f"已完成 {idx + 1}/{total}")

    job.report(progress=99, stage="RVC 音色转换", message="保存项目")
    store.commit_stems(project, staged, job)
    for _, stem in staged:
        job.log(f"转换完成：{stem['rel']}（{stem['duration']:.2f}s）")
    job.report(progress=100, stage="RVC 音色转换", message=f"转换完成（{len(converted_ids)} 条）")
    result: dict = {"converted_stem_ids": converted_ids, "de_electric": False, "de_muffle": False}
    if de_requested:
        ok_all = not de_errors
        result["de_electric"] = ok_all
        result["de_electric_segments"] = int(de_segments_total)
        if de_errors:
            result["de_electric_error"] = "；".join(de_errors)[:500]
    if muffle_requested:
        result["de_muffle"] = not muffle_errors
        result["de_muffle_chain"] = de_muffle.muffle_chain()
        if muffle_errors:
            result["de_muffle_error"] = "；".join(muffle_errors)[:500]
    return result


def convert_file_task(job, params: dict) -> dict:
    """Convert one standalone audio file (CONTRACT_V2 §5 ``convert_file``).

    ``params = {path, model_id, checkpoint_id?, pitch?, index_rate?, protect?, f0_method?, de_electric?, de_muffle?}``

    * ``path`` must resolve inside ``WORKSPACE`` (otherwise a Chinese "路径无效" error);
    * no project / stem is created — the result is a standalone 44.1 kHz mono WAV
      under ``WORKSPACE/tools/convert/convert_<ts>_<model_slug>.wav``;
    * model / checkpoint / parameter validation, atomic temp-then-replace writing
      and the Applio watchdog are shared with the project ``convert`` task;
    * v0.2.1: the result ``label`` is the **voice/model name** (``model_label``),
      e.g. ``"test01"``; optional ``de_electric`` (default False) runs the S/SH
      de-electric repair on the 44.1k output using ``path`` as the reference source
      (failure keeps the plain conversion, logs a warning, and reports
      ``de_electric=false`` + ``de_electric_error``);
    * v0.2.3 §9.4: optional ``de_muffle`` (default False) applies the "clear voice"
      de-muffle EQ chain **after** ``de_electric`` (failure keeps the previous
      stage, logs a warning, reports ``de_muffle=false`` + ``de_muffle_error``).
      Unrequested post-processes never touch the converted WAV.

    Returns ``{"path": abs, "rel": workspace-relative, "duration": s,
    "label": model name, "model_id", "checkpoint_id", "model_label",
    "de_electric": bool, "de_muffle": bool}`` (+ ``de_electric_segments`` /
    ``de_muffle_chain`` when requested, and ``de_*_error`` on failure).
    """
    params = params or {}
    src_path, src_rel = resolve_workspace_path(params.get("path"), label="输入音频")
    src_info = media_info(src_path)
    src_duration = float(src_info.get("duration") or 0.0)
    if src_duration <= 0:
        raise RuntimeError(f"音色转换失败：输入文件不是可读取的音频（{src_path.name}）")

    setup = _resolve_conversion_setup(params)
    model_name = setup["model_name"]
    model_id = setup["model_id"]
    checkpoint_id = setup["checkpoint_id"]
    ckpt = setup["ckpt"]
    slug = setup["slug"]
    pth_path = setup["pth_path"]
    index_path = setup["index_path"]
    pitch = setup["pitch"]
    index_rate = setup["index_rate"]
    protect = setup["protect"]
    f0_method = setup["f0_method"]
    de_requested = bool(setup["de_electric"])
    muffle_requested = bool(setup["de_muffle"])

    rvc_dir, _rvc_py, _root = require_rvc_env()
    config.ensure_workspace()
    out_dir = config.WORKSPACE / "tools" / "convert"
    out_dir.mkdir(parents=True, exist_ok=True)
    ensure_disk_space(out_dir, 200, "音色转换")
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    final_path = _unique_output_path(out_dir, f"convert_{ts}_{slug}", ".wav")
    # v0.2.1 naming: result label is the voice/model name only (no "人声 → " prefix).
    label = model_name

    job.report(progress=3, stage="RVC 音色转换", message=f"准备转换 → {model_name}")
    job.log(
        f"转换文件：{src_rel}（{src_duration:.1f}s）→ {model_name} / {ckpt['label']}"
        f"（pitch={pitch}, f0={f0_method}, index_rate={index_rate}, protect={protect}"
        f"{', de_electric=on' if de_requested else ''}{', de_muffle=on' if muffle_requested else ''}）"
    )
    if de_requested:
        job.log("去电音：已开启 S/SH 电音修复（实验性后处理，失败时保留原转换结果）")
    if muffle_requested:
        job.log("清晰人声（去闷/提亮）：已开启（实验性 DSP，在去电音之后执行；失败时保留原转换结果）")
    config.LOGS_DIR.mkdir(parents=True, exist_ok=True)
    tmp_raw = config.LOGS_DIR / f"convert_file_{job.id}.raw.wav"
    tmp_final = config.LOGS_DIR / f"convert_file_{job.id}.44k.wav"
    de_res: dict | None = None
    m_res: dict | None = None
    try:
        for tmp in (tmp_raw, tmp_final):
            try:
                if tmp.is_file():
                    tmp.unlink()
            except OSError:
                pass
        job.report(progress=10, stage="RVC 音色转换", message=f"转换 {src_path.name} → {model_name}")
        res = run_applio(
            infer_args(
                src_path,
                tmp_raw,
                pth_path,
                index_path,
                pitch=pitch,
                f0_method=f0_method,
                index_rate=index_rate,
                protect=protect,
            ),
            job=job,
            stage="RVC 音色转换",
            timeout=1800,
            on_line=lambda line: job.report(progress=60, message=f"转换 {src_path.name} → {model_name}")
            if "Converting audio" in line
            else None,
        )
        err = applio_failure(res, "RVC 音色转换")
        if err:
            raise RuntimeError(err)
        if not _is_nonempty_file(tmp_raw):
            tail = " / ".join(res.get("tail", [])[-4:])
            raise RuntimeError("RVC 音色转换失败：未生成输出音频" + (f"：{tail}" if tail else ""))
        job.report(progress=80, stage="RVC 音色转换", message="重采样为 44.1 kHz 单声道 WAV")
        run_ffmpeg(
            [
                "-i",
                str(tmp_raw),
                "-vn",
                "-ac",
                "1",
                "-ar",
                "44100",
                "-c:a",
                "pcm_s16le",
                str(tmp_final),
            ]
        )
        if not _is_nonempty_file(tmp_final):
            raise RuntimeError("RVC 音色转换失败：重采样失败")
        if de_requested:
            # v0.2.1 CONTRACT_V2 §6.7: repair long S/SH fricatives in the 44.1k WAV
            # using params.path (the original upload) as the real-hiss reference.
            # Best-effort: on failure tmp_final stays the plain conversion.
            job.report(progress=85, stage="RVC 音色转换", message="去电音修复（S/SH）")
            de_res = _postprocess_de_electric(
                job, src_path, tmp_final, label_for_log=f"{src_path.name} → {model_name}"
            )
        if muffle_requested:
            # v0.2.3 CONTRACT_V2 §9.4: "clear voice" EQ chain AFTER de_electric on
            # the same 44.1k temp WAV.  Best-effort: on failure tmp_final keeps the
            # previous stage (plain RVC or de_electric result).
            job.report(progress=90, stage="RVC 音色转换", message="清晰人声（去闷/提亮）")
            m_res = _postprocess_de_muffle(
                job, tmp_final, label_for_log=f"{src_path.name} → {model_name}"
            )
        # Atomic publish: the complete 44.1 kHz WAV only appears under tools/convert/
        # once it is ready; failures above never leave a half-written result there.
        try:
            os.replace(tmp_final, final_path)
        except OSError:
            shutil.move(str(tmp_final), str(final_path))
    finally:
        for tmp in (tmp_raw, tmp_final):
            try:
                if tmp.is_file():
                    tmp.unlink()
            except OSError:
                pass

    if not _is_nonempty_file(final_path):
        raise RuntimeError("RVC 音色转换失败：未生成最终文件")
    info = media_info(final_path)
    duration = round(float(info.get("duration") or 0.0), 3)
    if duration <= 0:
        raise RuntimeError("RVC 音色转换失败：输出音频无法解码")
    rms = _wav_rms(final_path)
    if rms is not None and rms < 1e-4:
        job.log(f"警告：转换结果音量极低（RMS={rms:.6f}），请检查输入音频或模型")
    try:
        rel = _workspace_rel(final_path)
    except (ValueError, OSError) as exc:  # pragma: no cover - final_path is built under WORKSPACE
        raise RuntimeError("RVC 音色转换失败：输出路径不在工作区内") from exc
    job.log(f"转换完成：{rel}（{duration:.2f}s）")
    job.report(progress=100, stage="RVC 音色转换", message=f"转换完成：{final_path.name}")
    result = {
        "path": str(final_path.resolve()),
        "rel": rel,
        "duration": duration,
        "label": label,
        "model_id": model_id,
        "checkpoint_id": checkpoint_id,
        "model_label": model_name,
        "de_electric": False,
        "de_muffle": False,
    }
    if de_requested:
        if de_res and de_res.get("ok"):
            result["de_electric"] = True
            result["de_electric_segments"] = int(de_res.get("segments") or 0)
        else:
            result["de_electric"] = False
            result["de_electric_segments"] = 0
            result["de_electric_error"] = str((de_res or {}).get("error") or "去电音失败")
    if muffle_requested:
        result["de_muffle_chain"] = de_muffle.muffle_chain()
        if m_res and m_res.get("ok"):
            result["de_muffle"] = True
        else:
            result["de_muffle"] = False
            result["de_muffle_error"] = str((m_res or {}).get("error") or "去闷失败")
    return result


def _validate_preview_params(params: dict) -> None:
    """Validate explicitly passed preview reference params before any no-op return.

    CONTRACT_V2 §5: every entry point that accepts a path must resolve it inside
    WORKSPACE.  Even when all checkpoints already have previews (so nothing needs
    generating), an out-of-workspace / missing / non-audio ``path`` — or an
    incomplete/broken ``project_id``/``stem_id`` pair — must fail readably instead
    of silently returning the existing previews.  ``path`` wins over project/stem.
    """
    params = params or {}
    raw_path = params.get("path")
    if raw_path not in (None, ""):
        ref_path, ref_rel = resolve_workspace_path(raw_path, label="参考音频")
        if float(media_info(ref_path).get("duration") or 0.0) <= 0:
            raise RuntimeError(f"参考音频不是可读取的音频：{ref_path.name}（{ref_rel}）")
        return
    pid = params.get("project_id")
    sid = params.get("stem_id")
    if not (pid or sid):
        return
    if not (pid and sid):
        raise RuntimeError("预览参数不完整：需要同时提供 project_id 与 stem_id")
    project = store.get_project(str(pid))
    if not project:
        raise RuntimeError(f"项目不存在：{pid}")
    stem = store.get_stem(project, str(sid))
    if not stem:
        raise RuntimeError(f"音轨不存在：{sid}")
    path = store.stem_path(project, stem)
    if not path.is_file():
        raise RuntimeError(f"参考音轨文件已丢失：{stem.get('label') or sid}")


def preview_task(job, params: dict) -> dict:
    """Generate MP3 previews for checkpoints that do not have one (CONTRACT §4 / V2 §5).

    Reference audio priority: ``path`` (v0.2 workspace audio, wins over
    project/stem) → ``project_id``+``stem_id`` → model ``reference.wav`` → an
    existing preview clip.  A passed reference is cached as ``reference.wav``
    when the model has none yet.  Explicitly passed ``path`` / project/stem params
    are validated *before* the "all previews already exist" no-op return, so an
    invalid path is always rejected with "路径无效".
    """
    params = params or {}
    model_id = str(params.get("model_id") or "").strip()
    if not model_id:
        raise RuntimeError("缺少模型 ID（model_id）")
    model = get_model(model_id)
    if model is None:
        raise RuntimeError(f"RVC 模型不存在：{model_id}")
    checkpoints = model.get("checkpoints") or []
    if not checkpoints:
        raise RuntimeError(f"模型“{model['name']}”没有可用的保存点")
    # Must run before the targets/no-op check (V2-19 follow-up): an invalid path must
    # never be masked by "all checkpoints already have previews".
    _validate_preview_params(params)

    # Persist an explicit source the first time previews touch a bare/externally
    # placed model, so the v0.1 state migration (state_source) never misclassifies
    # it as "trained" merely because a previews entry now exists (V2-20).
    entry_now = read_state().get(model_id)
    if not (isinstance(entry_now, dict) and entry_now.get("source") in ("trained", "imported")):
        patch_state(model_id, {"name": model["name"], "source": model["source"], "created_at": model["created_at"]})

    ck_param = params.get("checkpoint_ids")
    if ck_param is None:
        ck_param = params.get("checkpoint_id")
    requested: list[str] | None = None
    if ck_param:
        raw = ck_param if isinstance(ck_param, (list, tuple)) else [ck_param]
        requested = [str(x) for x in raw if x]
        known = {c["id"] for c in checkpoints}
        unknown = [x for x in requested if x not in known]
        if unknown:
            raise RuntimeError(f"保存点不存在：{', '.join(unknown)}")
    if requested is not None:
        targets = [c for c in checkpoints if c["id"] in requested]
    else:
        targets = [c for c in checkpoints if not c.get("preview_rel")]

    if not targets:
        existing = [
            {
                "checkpoint_id": c["id"],
                "preview_rel": c["preview_rel"],
                "preview_duration": c.get("preview_duration"),
            }
            for c in checkpoints
            if c.get("preview_rel")
        ]
        job.log("所有保存点均已有试听，无需重新生成")
        job.report(progress=100, stage="生成试听", message="试听已是最新")
        return {"previews": existing}

    rvc_dir, _py, _root = require_rvc_env()
    ensure_disk_space(Path(model["dir"]), 150, "生成试听")
    job.report(progress=3, stage="生成试听", message="准备参考音频")
    ref_source, ref_kind = resolve_preview_reference(model, params, job)
    job.log(f"试听参考：{ref_source}（来源：{ref_kind}）")

    # A reference supplied by the caller (project stem or v0.2 workspace path) is
    # cached as <model>/reference.wav so future previews work without picking it again.
    save_ref = ref_kind in ("stem", "path") and not (Path(model["dir"]) / "reference.wav").is_file()
    generated = make_previews(
        model,
        ref_source,
        targets,
        job=job,
        progress_start=8.0,
        progress_end=98.0,
        save_reference=save_ref,
        overwrite_reference=False,
    )
    job.report(progress=100, stage="生成试听", message=f"已生成 {len(generated)} 个试听")
    return {"previews": generated}


# --------------------------------------------------------------------------- v0.2 model import
_IMPORT_NAME_MAX = 64
_IMPORT_MAX_FILES = 10
_WIN_RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}
_import_lock = threading.RLock()


def _derive_import_model_name(first_pth_name: str) -> str:
    """Default model name from the first ``.pth`` (strip extension and ``_<e>e_<s>s``)."""
    stem = Path(first_pth_name).stem
    derived = re.sub(r"_\d+e_\d+s$", "", stem, flags=re.IGNORECASE).strip()
    derived = re.sub(r"^[.\s]+|[.\s]+$", "", derived)
    if (
        not derived
        or derived[:2].upper() in ("G_", "D_")
        or derived.upper() in _WIN_RESERVED_NAMES
        or any(ch in _INVALID_NAME_CHARS or ord(ch) < 32 for ch in derived)
    ):
        derived = "导入模型"
    return derived[: _IMPORT_NAME_MAX].strip(" .") or "导入模型"


def _validate_import_model_name(name: object) -> str:
    """Validate a custom import model name (V2-21: reject, never rewrite, unsafe names).

    Rules mirror training's model-name validation: non-empty, no path separators /
    illegal characters / control chars, cannot start with "." (``..`` included),
    cannot start with ``G_``/``D_``, no ``.pth``/``.index`` suffix, no Windows
    reserved device names, max 64 chars.  Illegal names are rejected with a readable
    Chinese error so nothing is ever created outside ``rvc_models_dir``.
    """
    if name is None:
        raise RuntimeError("模型名称不能为空")
    text = str(name).strip()
    if not text:
        raise RuntimeError("模型名称不能为空")
    if len(text) > _IMPORT_NAME_MAX:
        raise RuntimeError(f"模型名称过长（最多 {_IMPORT_NAME_MAX} 个字符）")
    if any(ch in _INVALID_NAME_CHARS or ord(ch) < 32 for ch in text):
        raise RuntimeError('模型名称包含非法字符（不能包含 / \\ : * ? " < > | 等），请更换模型名称')
    if text in (".", "..") or text.startswith("."):
        raise RuntimeError("模型名称不能以 . 开头，请更换模型名称")
    if text[:2].upper() in ("G_", "D_"):
        raise RuntimeError("模型名称不能以 G_/D_ 开头，请更换模型名称")
    if text.lower().endswith((".pth", ".index")):
        raise RuntimeError("模型名称不能使用 .pth / .index 后缀，请更换模型名称")
    if text.upper() in _WIN_RESERVED_NAMES:
        raise RuntimeError(f"模型名称不能使用系统保留名：{text}，请更换模型名称")
    if _clean_model_id(text) is None:
        raise RuntimeError(f"模型名称非法：{text}，请更换模型名称")
    return text


def import_model_task(job, params: dict) -> dict:
    """Import user-supplied RVC model files into ``rvc_models_dir`` (CONTRACT_V2 §5 / §6.5).

    ``params = {paths: [pth...], index_path?, name?, reference_path?, auto_preview?}``

    * every path (pth / index / reference) must resolve inside ``WORKSPACE``;
    * every ``.pth`` must be a real RVC inference checkpoint
      (:func:`is_valid_checkpoint_file`); ``G_*`` / ``D_*`` training-resume files
      are rejected with an explicit message;
    * the model name defaults to the first pth stem (``_<e>e_<s>s`` stripped); a custom
      name is validated and unsafe names (path separators / ``..`` / leading ``.`` /
      ``G_``/``D_`` prefix / Windows reserved names / too long) are rejected readably;
      an existing model directory *or* state entry is never overwritten ("模型已存在");
    * files are copied by original name into a staging directory (duplicate pth names
      get ``_2`` …), optional ``.index`` keeps its file name, optional reference audio
      becomes a 12 s mono ``reference.wav``; the staging dir is atomically renamed to
      ``rvc_models_dir/<id>`` only when complete (a failed import leaves nothing);
    * writes ``rvc_state.json`` with ``source="imported"``.  When a reference audio is
      supplied, previews are generated for all checkpoints by default (CONTRACT_V2
      §6.5, lead ruling A); pass ``auto_preview: false`` to keep the import
      lightweight and chain ``preview_checkpoints {model_id, path}`` (or without
      ``path`` → the copied ``reference.wav``) afterwards.  Without a reference
      audio no inference runs and ``previews`` is empty.  Because auto previews run
      Applio on MPS, this task is registered in ``jobs.HEAVY_TASKS`` (lead) so it
      never runs concurrently with train/convert/separate; a preview failure never
      rolls back the imported model and is reported as ``preview_error``.

    Returns ``{"model_id", "name", "checkpoints": [{"id", "label", "filename", ...}],
    "index_rel", "source", "previews"}`` (``previews`` lists auto-generated previews;
    ``preview_error`` only when auto-preview generation failed).

    Note: the RVC environment (``rvc_dir`` / ``rvc_models_dir``) is required even for
    a pth-only import because models are stored under ``rvc_models_dir``.  Sample
    rate / f0 are recorded as the RVC defaults (40000 / rmvpe); user pths may be
    32k/48k models — inference still uses the pth's own config, only the metadata
    shown in the UI is the default.
    """
    params = params or {}
    job.report(progress=2, stage="导入模型", message="校验模型文件")
    raw_paths = params.get("paths")
    if isinstance(raw_paths, (str, os.PathLike)):
        raw_paths = [raw_paths]
    if not isinstance(raw_paths, list) or not raw_paths:
        raise RuntimeError("请选择至少 1 个 .pth 模型文件")
    if len(raw_paths) > _IMPORT_MAX_FILES:
        raise RuntimeError(f"一次最多导入 {_IMPORT_MAX_FILES} 个模型文件（当前 {len(raw_paths)} 个）")

    pth_sources: list[tuple[Path, str]] = []
    seen: set[str] = set()
    for i, raw in enumerate(raw_paths):
        resolved, rel = resolve_workspace_path(raw, label="模型文件")
        if resolved.suffix.lower() != ".pth":
            raise RuntimeError(f"模型文件必须是 .pth 格式：{resolved.name}（第 {i + 1} 个文件）")
        # Case-insensitive (Windows/macOS filesystems): g_*/d_* are resume files too (V2-21).
        if resolved.name[:2].upper() in ("G_", "D_"):
            raise RuntimeError(
                f"{resolved.name} 是训练断点文件（G_/D_），不是推理模型，请选择推理保存点导入"
            )
        if not is_valid_checkpoint_file(resolved):
            raise RuntimeError(
                f"不是有效的 RVC 模型文件（.pth）：{resolved.name}（文件过小、已损坏或不是 RVC 推理模型）"
            )
        key = str(resolved)
        if key in seen:
            continue
        seen.add(key)
        pth_sources.append((resolved, rel))
    if not pth_sources:
        raise RuntimeError("请选择至少 1 个 .pth 模型文件")
    if len(pth_sources) > _IMPORT_MAX_FILES:
        raise RuntimeError(f"一次最多导入 {_IMPORT_MAX_FILES} 个模型文件（去重后 {len(pth_sources)} 个）")

    index_src: Path | None = None
    idx_rel = ""
    raw_index = params.get("index_path")
    if raw_index not in (None, ""):
        index_src, idx_rel = resolve_workspace_path(raw_index, label="索引文件")
        if index_src.suffix.lower() != ".index":
            raise RuntimeError(f"索引文件必须是 .index 格式：{index_src.name}")
        if index_src.stat().st_size <= 0:
            raise RuntimeError(f"索引文件为空：{index_src.name}")

    ref_src: Path | None = None
    raw_ref = params.get("reference_path")
    if raw_ref not in (None, ""):
        ref_src, ref_rel = resolve_workspace_path(raw_ref, label="参考音频")
        if float(media_info(ref_src).get("duration") or 0.0) <= 0:
            raise RuntimeError(f"参考音频不是可读取的音频：{ref_src.name}（{ref_rel}）")

    # v0.2 lead ruling (A): when a reference audio is supplied, previews are generated
    # for every checkpoint by default (CONTRACT_V2 §6.5); pass auto_preview:false to
    # keep the import lightweight and chain preview_checkpoints {model_id, path}
    # afterwards.  Without a reference there is nothing to auto-generate.  The task is
    # registered in jobs.HEAVY_TASKS (lead) because auto previews run Applio MPS.
    raw_auto = params.get("auto_preview", None)
    if raw_auto is None:
        auto_preview = ref_src is not None
    elif isinstance(raw_auto, str):
        auto_preview = raw_auto.strip().lower() in ("1", "true", "yes", "on")
    else:
        auto_preview = bool(raw_auto)

    fallback = _derive_import_model_name(pth_sources[0][0].name)
    raw_name = params.get("name")
    if raw_name is None or str(raw_name).strip() == "":
        name = _validate_import_model_name(fallback)
    else:
        name = _validate_import_model_name(raw_name)

    # The bridge's delete_model guard (jobs.active_for_model) keys on params["model_id"];
    # import_model's own param is "name", so publish it for the duration of the import.
    try:
        job.params.setdefault("model_id", name)
    except Exception:
        pass

    _rvc_dir, _rvc_py, root = require_rvc_env()
    root.mkdir(parents=True, exist_ok=True)
    target = root / name
    staging: Path | None = None
    committed = False
    try:
        with _import_lock:
            state_entry = read_state().get(name)
            if target.exists() or isinstance(state_entry, dict):
                raise RuntimeError(f"模型已存在：{name}，请先删除旧模型或更换名称")
            staging = root / f".import_{os.getpid()}_{threading.get_ident()}_{datetime.now().strftime('%H%M%S%f')}"
            try:
                staging.mkdir(parents=True, exist_ok=False)
            except FileExistsError as exc:
                raise RuntimeError("导入进行中，请稍后重试") from exc
        need_mb = sum(p.stat().st_size for p, _r in pth_sources) / 1048576 + 100
        ensure_disk_space(root, max(200.0, need_mb), "导入模型")
        config.ensure_workspace()

        # --- build the complete model directory in staging first (never a half model in place)
        job.report(progress=8, stage="导入模型", message=f"复制模型文件 → {name}")
        copied: list[tuple[Path, str, str]] = []
        for src, rel in pth_sources:
            dest = _unique_output_path(staging, src.stem, ".pth")  # duplicate names -> _2, _3 …
            shutil.copy2(src, dest)
            copied.append((src, rel, dest.name))
            job.log(f"模型文件：{rel} → {dest.name}（{dest.stat().st_size / 1048576:.1f} MB）")
        index_filename: str | None = None
        if index_src is not None:
            index_dest = staging / index_src.name
            shutil.copy2(index_src, index_dest)
            index_filename = index_dest.name
            job.log(f"索引文件：{idx_rel} → {index_filename}（{index_dest.stat().st_size / 1048576:.1f} MB）")
        if ref_src is not None:
            job.report(progress=40, stage="导入模型", message="准备参考音频")
            # ffmpeg probes the content, so e.g. mp3 bytes with a .wav extension still work.
            _prepare_reference_audio(ref_src, staging / "reference.wav", 12.0)
            job.log(f"参考音频：{ref_rel} → reference.wav（12.0s，44.1k mono）")

        # --- atomic publish: staging -> rvc_models_dir/<name> (re-check under lock)
        with _import_lock:
            state_entry = read_state().get(name)
            if target.exists() or isinstance(state_entry, dict):
                raise RuntimeError(f"模型已存在：{name}，请先删除旧模型或更换名称")
            try:
                os.replace(staging, target)
            except FileExistsError as exc:
                raise RuntimeError(f"模型已存在：{name}，请先删除旧模型或更换名称") from exc
            except OSError as exc:
                # Cross-process race: another import published the same name first.
                if target.exists():
                    raise RuntimeError(f"模型已存在：{name}，请先删除旧模型或更换名称") from exc
                raise RuntimeError(f"导入失败：无法创建模型目录（{exc}）") from exc
            staging = None
            committed = True

        imported_from = [rel for _src, rel, _n in copied] + ([idx_rel] if index_src is not None else [])
        patch_state(
            name,
            {
                "name": name,
                "source": "imported",
                "created_at": store.now_iso(),
                "index_rel": index_filename,
                "params": {"sample_rate": 40000, "f0_method": "rmvpe", "imported": True},
                "imported_from": imported_from,
                "incomplete": False,
            },
        )
        model = get_model(name)
        if model is None:
            raise RuntimeError("导入失败：复制后无法扫描到可用的模型保存点")
        patch_state(name, {"active_checkpoint_id": model["checkpoints"][-1]["id"]})
        model = get_model(name) or model

        previews: list[dict] = []
        preview_error: str | None = None
        if ref_src is not None and auto_preview:
            job.report(progress=55, stage="导入模型", message="为保存点生成试听")
            try:
                previews = make_previews(
                    model,
                    target / "reference.wav",
                    targets=list(model["checkpoints"]),
                    job=job,
                    progress_start=60.0,
                    progress_end=98.0,
                    save_reference=False,
                    overwrite_reference=False,
                )
            except Exception as exc:  # noqa: BLE001 - the model import itself succeeded
                preview_error = f"{type(exc).__name__}: {exc}"
                job.log(f"警告：模型已导入，但自动生成试听失败：{preview_error}（可稍后对保存点补生成试听）")
        final_model = get_model(name) or model
        job.log(
            f"导入完成：{name}（{len(final_model['checkpoints'])} 个保存点，索引：{final_model.get('index_rel') or '无'}，"
            f"试听：{len(previews)} 个，来源=imported）"
        )
        job.report(progress=100, stage="导入模型", message=f"模型“{name}”已导入（{len(final_model['checkpoints'])} 个保存点）")
        result = {
            "model_id": name,
            "name": name,
            "checkpoints": [
                {
                    "id": c["id"],
                    "label": c["label"],
                    "filename": c["filename"],
                    "epoch": c["epoch"],
                    "step": c["step"],
                    "preview_rel": c["preview_rel"],
                    "preview_duration": c["preview_duration"],
                }
                for c in final_model["checkpoints"]
            ],
            "index_rel": final_model.get("index_rel"),
            "source": "imported",
            "previews": previews,
        }
        if preview_error:
            result["preview_error"] = preview_error
        return result
    except BaseException:
        # Roll back: remove staging (if any) and the published dir/state (if committed).
        if staging is not None:
            shutil.rmtree(staging, ignore_errors=True)
        if committed:
            try:
                if target.resolve().parent == root.resolve():
                    shutil.rmtree(target, ignore_errors=True)
            except OSError:
                pass
            try:
                remove_state_entry(name)
            except Exception:
                pass
        raise

#: Job runner registry consumed by ``bridge.Api``.  ``set_active_checkpoint``
#: is a synchronous function called directly by the bridge (not a task).
#: v0.2 CONTRACT_V2 §5 adds ``convert_file`` (standalone tool) and
#: ``import_model`` (user model import); v0.1 ``convert`` /
#: ``preview_checkpoints`` keep their behaviour.
TASKS = {
    "convert": convert_task,
    "convert_file": convert_file_task,
    "import_model": import_model_task,
    "preview_checkpoints": preview_task,
}

__all__ = [
    "TASKS",
    "applio_env",
    "applio_failure",
    "checkpoint_id_for",
    "convert_file_task",
    "convert_task",
    "delete_model",
    "deps",
    "ensure_disk_space",
    "get_model",
    "import_model_task",
    "infer_args",
    "is_valid_checkpoint_file",
    "list_models",
    "make_previews",
    "media_info",
    "model_dir",
    "model_slug",
    "models_root",
    "patch_state",
    "preview_task",
    "read_state",
    "remove_state_entry",
    "require_rvc_env",
    "resolve_preview_reference",
    "resolve_workspace_path",
    "run_applio",
    "run_ffmpeg",
    "rvc_settings",
    "scan_checkpoints",
    "set_active_checkpoint",
    "state_file",
    "state_source",
]
