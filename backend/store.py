"""Project / app-state persistence (JSON files under WORKSPACE)."""
from __future__ import annotations

import json
import os
import re
import secrets
import shutil
import threading
from datetime import datetime
from pathlib import Path
from typing import Any

from . import config

_lock = threading.RLock()
APP_STATE_FILE = config.WORKSPACE / "app_state.json"

_PROJECT_ID_RE = re.compile(r"^p_[0-9a-f]{8}$")
_STEM_ID_RE = re.compile(r"^s_[0-9a-f]{8}$")


def is_valid_project_id(project_id: object) -> bool:
    return isinstance(project_id, str) and bool(_PROJECT_ID_RE.match(project_id))


def is_valid_stem_id(stem_id: object) -> bool:
    return isinstance(stem_id, str) and bool(_STEM_ID_RE.match(stem_id))


def _safe_project_path(project_id: str) -> Path:
    """Resolve a project dir and guarantee it stays inside PROJECTS_DIR."""
    if not is_valid_project_id(project_id):
        raise ValueError(f"invalid project id: {project_id!r}")
    base = config.PROJECTS_DIR.resolve()
    target = (base / project_id).resolve()
    if target.parent != base:
        raise ValueError(f"invalid project id: {project_id!r}")
    return target


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def new_id(prefix: str = "id") -> str:
    return f"{prefix}_{secrets.token_hex(4)}"


def _read_json(path: Path, default: Any = None) -> Any:
    try:
        return json.loads(path.read_text("utf-8"))
    except Exception:
        return default


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + f".tmp{os.getpid()}")
    try:
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), "utf-8")
        tmp.replace(path)
    except BaseException:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def project_dir(project_id: str) -> Path:
    return _safe_project_path(project_id)


def project_file(project_id: str) -> Path:
    return project_dir(project_id) / "project.json"


def list_projects() -> list[dict]:
    with _lock:
        config.ensure_workspace()
        out: list[dict] = []
        if config.PROJECTS_DIR.is_dir():
            for d in sorted(config.PROJECTS_DIR.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
                if not is_valid_project_id(d.name) or not d.is_dir():
                    continue
                data = _read_json(d / "project.json")
                if isinstance(data, dict) and data.get("id"):
                    out.append(data)
        out.sort(key=lambda p: p.get("updated_at") or "", reverse=True)
        return out


def get_project(project_id: str) -> dict | None:
    if not is_valid_project_id(project_id):
        return None
    with _lock:
        data = _read_json(project_file(project_id))
        return data if isinstance(data, dict) and data.get("id") else None


def save_project(project: dict) -> dict:
    with _lock:
        pid = project.get("id")
        _safe_project_path(pid)
        project["updated_at"] = now_iso()
        _write_json(project_file(pid), project)
        return project


def commit_stems(project: dict, staged: list[tuple[Path, dict]], job=None) -> None:
    """以 project.json 的原子替换作为提交点，之前不覆盖或删除任何旧音轨。"""
    with _lock:
        pid = project["id"]
        previous = get_project(pid)
        if not previous:
            raise RuntimeError("项目已被删除，任务已取消。")
        directory = project_dir(pid) / "stems"
        directory.mkdir(exist_ok=True)
        old = {stem_path(previous, s) for s in previous.get("stems", [])}
        published: list[Path] = []
        try:
            for source, stem in staged:
                target = directory / Path(stem["rel"]).name
                while target in old or target.exists():
                    target = directory / f"{Path(stem['rel']).stem}_{secrets.token_hex(4)}.wav"
                stem["rel"] = f"stems/{target.name}"
                source.replace(target)
                published.append(target)
            keep = {stem_path(project, s) for s in project["stems"]}
            save_project(project)
        except BaseException:
            for path in published:
                try:
                    path.unlink(missing_ok=True)
                except OSError:
                    pass
            raise

        # 提交成功后再清理旧版本。文件被播放器占用时仍保留新项目。
        for path in old - keep:
            if path.parent != directory:
                continue
            try:
                path.unlink(missing_ok=True)
            except OSError as exc:
                if job:
                    job.log(f"旧音轨暂时无法清理：{path.name}（{exc}）")


def pending_deletions() -> list[str]:
    """只列出已经整体移走、但尚未清理完的项目。"""
    with _lock:
        return [
            path.name.removeprefix(".deleting-")
            for path in config.PROJECTS_DIR.glob(".deleting-p_*")
            if is_valid_project_id(path.name.removeprefix(".deleting-")) and path.is_dir()
        ]


def delete_project(project_id: str, pending_only: bool = False) -> bool:
    if not is_valid_project_id(project_id):
        raise ValueError(f"invalid project id: {project_id!r}")
    with _lock:
        d = _safe_project_path(project_id)
        # 先在同一卷上整体移走项目。Windows 文件占用导致改名失败时，原目录保持完整。
        pending = d.with_name(f".deleting-{project_id}")
        if not pending_only and d.is_dir():
            try:
                d.rename(pending)
            except OSError as exc:
                raise RuntimeError(f"无法移除项目，请关闭占用文件的程序后重试：{exc}") from exc
        app_state = get_app_state()
        if not pending_only and app_state.get("active_project_id") == project_id:
            app_state["active_project_id"] = None
            set_app_state(app_state)
        if pending.is_dir():
            try:
                if pending.resolve() != pending:
                    raise OSError("清理目录指向其他位置")
                shutil.rmtree(pending)
            except OSError as exc:
                raise RuntimeError(f"项目已移出列表，仍有文件未清理：{pending}（{exc}）") from exc
        return True


def stem_path(project: dict, stem: dict) -> Path:
    return project_dir(project["id"]) / stem["rel"]


def add_stem(project: dict, *, kind: str, label: str, rel: str, **fields) -> dict:
    """Append a stem record to project['stems'] (does not write audio)."""
    stem = {
        "id": new_id("s"),
        "kind": kind,
        "label": label,
        "rel": rel,
        "duration": fields.pop("duration", None),
        "sample_rate": fields.pop("sample_rate", None),
        "channels": fields.pop("channels", None),
        "source_stem_id": fields.pop("source_stem_id", None),
        "model_id": fields.pop("model_id", None),
        "checkpoint_id": fields.pop("checkpoint_id", None),
        "model_label": fields.pop("model_label", None),
        "created_at": now_iso(),
    }
    stem.update(fields)
    project.setdefault("stems", []).append(stem)
    return stem


def get_stem(project: dict, stem_id: str) -> dict | None:
    if not is_valid_stem_id(stem_id):
        return None
    for s in project.get("stems", []):
        if s.get("id") == stem_id:
            return s
    return None


def remove_stem(project: dict, stem_id: str, delete_file: bool = True) -> bool:
    if not is_valid_stem_id(stem_id):
        return False
    stems = project.get("stems", [])
    for i, s in enumerate(stems):
        if s.get("id") == stem_id:
            stems.pop(i)
            if delete_file:
                try:
                    p = stem_path(project, s)
                    if p.is_file():
                        p.unlink()
                except OSError:
                    pass
            return True
    return False


def get_app_state() -> dict:
    with _lock:
        data = _read_json(APP_STATE_FILE, {})
        return data if isinstance(data, dict) else {}


def set_app_state(patch: dict) -> dict:
    with _lock:
        data = get_app_state()
        data.update(patch)
        _write_json(APP_STATE_FILE, data)
        return data


def get_active_project() -> dict | None:
    pid = get_app_state().get("active_project_id")
    return get_project(pid) if pid else None


def set_active_project(project_id: str | None) -> None:
    if project_id is not None and (not is_valid_project_id(project_id) or not project_file(project_id).is_file()):
        raise ValueError(f"project not found: {project_id}")
    set_app_state({"active_project_id": project_id})
