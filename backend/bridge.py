"""Python API surface for Electron.

v0.2: the desktop shell (Electron) talks to this module through
``backend/rpc_server.py`` (stdio JSON lines) and exposes the same methods on
``window.musicCover.api`` via preload. There is no HTTP server. Native methods
(file pickers, revealing files, window controls) live in electron/main.js.
"""
from __future__ import annotations

import base64
import importlib
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

from . import config, covers, downloads, store
from .jobs import JobManager

TASK_MODULES = ("separation", "mixer", "rvc", "training", "downloads")

_safe_name = re.compile(r"[^\w\u4e00-\u9fff .\-()（）\[\]@,+]+")


def _jsonable(obj):
    """Best-effort conversion to JSON-serializable structures."""
    if isinstance(obj, Path):
        return str(obj)
    if isinstance(obj, dict):
        return {str(k): _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_jsonable(v) for v in obj]
    if isinstance(obj, (str, int, float, bool)) or obj is None:
        return obj
    return str(obj)


class Api:
    def __init__(self):
        self._window = None
        self._submit_lock = threading.Lock()
        self._setup_until = 0.0
        self._task_errors: dict[str, str] = {}
        self._runners: dict = {}
        self._load_tasks()
        self._manager = JobManager(self._runners)

    # ------------------------------------------------------------------ setup
    def _load_tasks(self):
        for name in TASK_MODULES:
            try:
                mod = importlib.import_module(f"{__package__}.{name}")
                tasks = getattr(mod, "TASKS", {}) or {}
                self._runners.update(tasks)
            except Exception as exc:  # noqa: BLE001
                self._task_errors[name] = f"{type(exc).__name__}: {exc}"

    # ------------------------------------------------------------------ state
    def get_state(self) -> dict:
        config.ensure_workspace()
        settings = config.resolved_settings()
        try:
            engines = downloads.engine_status()
        except Exception as exc:  # noqa: BLE001
            engines = {"error": str(exc)}
        try:
            deps = downloads.missing_deps()
        except Exception as exc:  # noqa: BLE001
            deps = []
            self._task_errors["downloads"] = str(exc)
        models = []
        try:
            rvc = importlib.import_module(f"{__package__}.rvc")
            models = rvc.list_models()
        except Exception as exc:  # noqa: BLE001
            self._task_errors["rvc"] = f"{type(exc).__name__}: {exc}"
        projects = store.list_projects()
        active_id = store.get_app_state().get("active_project_id")
        if active_id and not any(p.get("id") == active_id for p in projects):
            active_id = None
        return _jsonable(
            {
                "version": config.app_version(),
                "platform": config.platform_name(),
                "workspace": str(config.WORKSPACE),
                "engines": engines,
                "deps": deps,
                "models": models,
                "projects": projects,
                "pending_deletions": store.pending_deletions(),
                "active_project_id": active_id,
                "settings": settings,
                "recent_jobs": self._manager.list(12),
                "task_errors": self._task_errors,
                "tasks": sorted(self._runners.keys()),
            }
        )

    def ping(self) -> dict:
        return {"ok": True, "version": config.app_version()}

    # ------------------------------------------------------------------ jobs
    @staticmethod
    def _touched_projects(params: dict) -> list[str]:
        pids: list[str] = []
        pid = params.get("project_id")
        if isinstance(pid, str) and pid:
            pids.append(pid)
        for src in params.get("sources", []) or []:
            if isinstance(src, dict) and isinstance(src.get("project_id"), str):
                pids.append(src["project_id"])
        return list(dict.fromkeys(pids))

    def prepare_setup(self) -> bool:
        """由主进程在关闭后端前调用，和提交任务互斥。"""
        with self._submit_lock:
            if self._manager.list(active_only=True):
                return False
            # 主进程在安装全程拦截 RPC。短时保留防止已派发的提交晚到，
            # 若握手应答丢失且后端未关闭，也能自行恢复。
            self._setup_until = time.monotonic() + 30
            return True

    def submit(self, task: str, params: dict | None = None) -> dict:
        params = params or {}
        # One heavy job per project at a time: prevents stems/ being rewritten while
        # convert/export/train read from it.  All UI entries funnel through here.
        with self._submit_lock:
            if time.monotonic() < self._setup_until:
                raise RuntimeError("运行环境安装已在进行中，请稍候。")
            for pid in self._touched_projects(params):
                active = self._manager.active_for_project(pid)
                if active:
                    raise RuntimeError("该项目有任务正在运行，请等待完成后再试")
            try:
                job_id = self._manager.submit(task, params)
            except Exception as exc:  # noqa: BLE001
                raise RuntimeError(str(exc))
        return {"id": job_id}

    def job(self, job_id: str) -> dict | None:
        return _jsonable(self._manager.get(job_id))

    def jobs(self, limit: int = 20, active_only: bool = False) -> list:
        return _jsonable(self._manager.list(int(limit or 20), active_only))

    # ------------------------------------------------------------------ files
    def save_upload(self, filename: str, b64: str) -> dict:
        config.ensure_workspace()
        raw = str(filename or "upload.bin").replace("\\", "/")
        name = _safe_name.sub("_", Path(raw).name).strip().strip(".") or "upload.bin"
        try:
            data = base64.b64decode(str(b64 or "").split(",", 1)[-1])
        except Exception:
            raise RuntimeError("上传失败：文件内容不是合法的 base64 数据")
        if not data:
            raise RuntimeError("上传失败：文件为空")
        # unique subdir keeps the original filename (so the project name is clean)
        sub = config.UPLOADS_DIR / store.new_id("u")
        sub.mkdir(parents=True, exist_ok=True)
        dest = sub / name
        dest.write_bytes(data)
        return {"path": str(dest)}

    # ------------------------------------------------------------------ audio
    def _media(self):
        return importlib.import_module(f"{__package__}.media")

    def audio(self, project_id: str, stem_id: str) -> dict | None:
        project = store.get_project(project_id)
        if not project:
            raise RuntimeError("项目不存在")
        stem = store.get_stem(project, stem_id)
        if not stem:
            raise RuntimeError("音轨不存在")
        path = store.stem_path(project, stem)
        if not path.is_file():
            raise RuntimeError("音频文件已丢失，请重新分离")
        return _jsonable(self._media().get_audio_payload(path))

    @staticmethod
    def _workspace_path(path: str) -> Path:
        """Resolve a user-supplied path and make sure it stays inside WORKSPACE."""
        try:
            p = Path(str(path)).expanduser().resolve()
        except Exception:
            raise RuntimeError("路径无效")
        base = config.WORKSPACE.resolve()
        if p != base and base not in p.parents:
            raise RuntimeError("路径无效：只能访问工作区内的文件")
        return p

    def audio_file(self, path: str) -> dict | None:
        if not path:
            raise RuntimeError("缺少音频路径")
        p = self._workspace_path(path)
        if not p.is_file():
            raise RuntimeError("音频文件不存在")
        return _jsonable(self._media().get_audio_payload(p))

    def get_project(self, project_id: str) -> dict | None:
        return _jsonable(store.get_project(project_id))

    def cleanup_tool_projects(self) -> dict:
        deleted = 0
        failed = []
        for project in store.list_projects():
            pid = project.get("id")
            if not pid or not project.get("ephemeral"):
                continue
            with self._submit_lock:
                if self._manager.active_for_project(pid):
                    continue
                try:
                    store.delete_project(pid)
                    deleted += 1
                except (OSError, RuntimeError) as exc:
                    failed.append(str(exc))
        return {"deleted": deleted, "failed": failed}

    def checkpoint_audio(self, model_id: str, checkpoint_id: str) -> dict | None:
        try:
            rvc = importlib.import_module(f"{__package__}.rvc")
            model = rvc.get_model(model_id)
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(f"模型不可用: {exc}")
        if not model:
            raise RuntimeError("模型不存在")
        for ck in model.get("checkpoints", []):
            if ck.get("id") == checkpoint_id:
                if not ck.get("preview_rel"):
                    return None
                path = Path(model["dir"]) / ck["preview_rel"]
                if not path.is_file():
                    return None
                return _jsonable(self._media().get_audio_payload(path))
        raise RuntimeError("保存点不存在")

    def project_cover(self, project_id: str) -> dict:
        """Return a project's stored album cover as a base64 data URL (v0.2.4 §11.1).

        ``{"data_url": str | None, "mime": str, "size": int}``.  Missing project, no
        ``source.cover`` field, unsafe/oversized/non-image cover file and any read error
        all return ``{"data_url": None, "mime": "", "size": 0}`` — this method never
        raises and never triggers a UI error.  Loaded on demand only; the base64 payload
        is never stored in ``get_state`` / ``get_project``.
        """
        empty = {"data_url": None, "mime": "", "size": 0}
        try:
            project = store.get_project(project_id)
            if not project:
                return empty
            payload = covers.project_cover_payload(project)
            data_url = payload.get("data_url") if isinstance(payload, dict) else None
            if not data_url:
                return empty
            return {
                "data_url": str(data_url),
                "mime": str(payload.get("mime") or ""),
                "size": int(payload.get("size") or 0),
            }
        except Exception:  # noqa: BLE001 - cover loading is best-effort / silent
            return empty

    # ------------------------------------------------------------------ project ops
    def set_active_project(self, project_id: str | None) -> bool:
        store.set_active_project(project_id)
        return True

    def delete_project(self, project_id: str, pending_only: bool = False) -> bool:
        with self._submit_lock:
            active = self._manager.active_for_project(project_id)
            if active:
                raise RuntimeError("该项目有任务正在运行，请等待任务完成后再删除")
            return store.delete_project(project_id, pending_only=pending_only)

    def delete_stem(self, project_id: str, stem_id: str) -> bool:
        with self._submit_lock:
            active = self._manager.active_for_project(project_id)
            if active:
                raise RuntimeError("该项目有任务正在运行，请等待任务完成后再删除音轨")
            project = store.get_project(project_id)
            if not project or not store.get_stem(project, stem_id):
                return False
            # remove converted tracks derived from this stem too
            derived = [s["id"] for s in project.get("stems", []) if s.get("source_stem_id") == stem_id]
            for sid in [stem_id] + derived:
                store.remove_stem(project, sid, delete_file=False)
            store.commit_stems(project, [])
            return True

    def delete_model(self, model_id: str) -> bool:
        active = self._manager.active_for_model(model_id)
        if active:
            raise RuntimeError("该模型有任务正在运行，请等待任务完成后再删除")
        try:
            rvc = importlib.import_module(f"{__package__}.rvc")
            return bool(rvc.delete_model(model_id))
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(f"删除模型失败: {exc}")

    def set_active_checkpoint(self, model_id: str, checkpoint_id: str) -> bool:
        try:
            rvc = importlib.import_module(f"{__package__}.rvc")
            return bool(rvc.set_active_checkpoint(model_id, checkpoint_id))
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(f"设置保存点失败: {exc}")

    # ------------------------------------------------------------------ misc
    def reveal(self, path: str) -> bool:
        p = Path(str(path)).expanduser()
        target = p if p.exists() else p.parent
        try:
            if sys.platform == "darwin":
                subprocess.Popen(["open", "-R", str(target)])
            elif sys.platform.startswith("win"):
                subprocess.Popen(["explorer", "/select,", str(target)])
            else:
                subprocess.Popen(["xdg-open", str(target.parent if target.is_file() else target)])
            return True
        except Exception:
            return False

    def open_workspace(self) -> bool:
        config.ensure_workspace()
        try:
            if sys.platform == "darwin":
                subprocess.Popen(["open", str(config.WORKSPACE)])
            elif sys.platform.startswith("win"):
                os.startfile(str(config.WORKSPACE))  # type: ignore[attr-defined]
            else:
                subprocess.Popen(["xdg-open", str(config.WORKSPACE)])
            return True
        except Exception:
            return False

    def save_settings(self, patch: dict) -> dict:
        if not isinstance(patch, dict):
            raise RuntimeError("设置格式错误")
        config.save_settings(patch or {})
        config.invalidate_settings_cache()
        downloads.invalidate_cache()
        return _jsonable(config.resolved_settings())
