"""In-memory background job manager (thread per job)."""
from __future__ import annotations

import os
import threading
import time
import traceback
from datetime import datetime
from typing import Callable

from . import store

MAX_LOG_LINES = 1200
# Heavy GPU/CPU jobs (UVR separation, RVC convert/train, checkpoint previews) are
# serialized by default so an 8/16 GB machine does not thrash or OOM.
HEAVY_TASKS = {"separate", "convert", "convert_file", "train", "preview_checkpoints", "import_model"}


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


class Job:
    def __init__(self, job_id: str, task: str, params: dict):
        self.id = job_id
        self.task = task
        self.params = params or {}
        # 仅公开任务归属，避免将文件路径等完整参数发给任务列表。
        self.scope = {
            "project_id": self.params.get("project_id"),
            "model_id": self.params.get("model_id"),
            "ephemeral": bool(self.params.get("ephemeral")),
        }
        self.status = "queued"
        self.progress = 0.0
        self.stage = ""
        self.message = ""
        self.logs: list[str] = []
        self.result = None
        self.error = None
        self.created_at = _now()
        self.updated_at = self.created_at
        self._started = time.time()
        self._lock = threading.Lock()

    def report(self, progress: float | None = None, stage: str | None = None, message: str | None = None) -> None:
        with self._lock:
            if self.status == "queued":
                self.status = "running"
            if progress is not None:
                self.progress = max(0.0, min(100.0, float(progress)))
            if stage is not None:
                self.stage = stage
            if message is not None:
                self.message = message
            self.updated_at = _now()

    def log(self, line: str) -> None:
        line = str(line).rstrip("\n")
        if not line:
            return
        with self._lock:
            self.logs.append(line)
            if len(self.logs) > MAX_LOG_LINES:
                self.logs = self.logs[-MAX_LOG_LINES:]
            self.updated_at = _now()

    def to_dict(self, tail: int | None = None) -> dict:
        with self._lock:
            logs = self.logs if tail is None else self.logs[-tail:]
            return {
                "id": self.id,
                "task": self.task,
                **self.scope,
                "status": self.status,
                "progress": round(self.progress, 1),
                "stage": self.stage,
                "message": self.message,
                "log": list(logs),
                "result": self.result,
                "error": self.error,
                "created_at": self.created_at,
                "updated_at": self.updated_at,
            }


def _summary(job: Job) -> dict:
    with job._lock:
        return {
            "id": job.id,
            "task": job.task,
            **job.scope,
            "status": job.status,
            "progress": round(job.progress, 1),
            "stage": job.stage,
            "message": job.message,
            "created_at": job.created_at,
            "updated_at": job.updated_at,
        }


class JobManager:
    def __init__(self, runners: dict[str, Callable[[Job, dict], dict]]):
        self.runners = runners
        self._jobs: dict[str, Job] = {}
        self._order: list[str] = []
        self._lock = threading.RLock()
        try:
            limit = max(1, int(os.environ.get("MUSIC_COVER_MAX_HEAVY_JOBS", "1")))
        except Exception:
            limit = 1
        self._heavy_slots = threading.Semaphore(limit)

    def submit(self, task: str, params: dict | None = None) -> str:
        if task not in self.runners:
            raise ValueError(f"unknown task: {task}")
        job = Job(store.new_id("j"), task, params or {})
        with self._lock:
            self._jobs[job.id] = job
            self._order.append(job.id)
        t = threading.Thread(target=self._run, args=(job,), name=f"job-{task}-{job.id}", daemon=True)
        t.start()
        return job.id

    def _run(self, job: Job) -> None:
        heavy = job.task in HEAVY_TASKS
        if heavy:
            self._heavy_slots.acquire()
        try:
            job.status = "running"
            job.report(progress=0)
            result = self.runners[job.task](job, job.params or {})
            job.result = result if result is not None else {}
            job.progress = 100.0
            job.status = "done"
            job.report(message=job.message or "完成")
        except Exception as exc:  # noqa: BLE001
            job.error = f"{type(exc).__name__}: {exc}"
            job.log("ERROR: " + job.error)
            job.log(traceback.format_exc())
            job.status = "error"
            job.message = job.error
        finally:
            job.updated_at = _now()
            if heavy:
                self._heavy_slots.release()

    def get(self, job_id: str) -> dict | None:
        with self._lock:
            job = self._jobs.get(job_id)
        return job.to_dict() if job else None

    def active_for_project(self, project_id: str) -> list[str]:
        """Return ids of queued/running jobs that reference this project."""
        hits: list[str] = []
        with self._lock:
            for job in self._jobs.values():
                if job.status not in ("queued", "running"):
                    continue
                params = job.params or {}
                if params.get("project_id") == project_id:
                    hits.append(job.id)
                    continue
                for src in params.get("sources", []) or []:
                    if isinstance(src, dict) and src.get("project_id") == project_id:
                        hits.append(job.id)
                        break
                for tid in params.get("stem_ids", []) or []:
                    if params.get("project_id") == project_id and tid:
                        hits.append(job.id)
                        break
        return list(dict.fromkeys(hits))

    def active_for_model(self, model_id: str) -> list[str]:
        """Return ids of queued/running jobs that write to this model."""
        hits: list[str] = []
        with self._lock:
            for job in self._jobs.values():
                if job.status not in ("queued", "running"):
                    continue
                params = job.params or {}
                if job.task in ("train", "import_model") and params.get("name") == model_id:
                    hits.append(job.id)
                elif params.get("model_id") == model_id:
                    hits.append(job.id)
        return list(dict.fromkeys(hits))

    def list(self, limit: int = 20, active_only: bool = False) -> list[dict]:
        with self._lock:
            # 长任务可能早于最近的几十条记录，不应被历史窗口截断。
            ids = self._order if active_only else self._order[-int(limit):]
            jobs = [self._jobs[i] for i in ids if i in self._jobs]
            if active_only:
                jobs = [j for j in jobs if j.status in ("queued", "running")]
        return [_summary(j) for j in reversed(jobs)]
