#!/usr/bin/env python
"""stdio JSON-RPC bridge for the Electron shell.

Protocol (one JSON object per line):
  request : {"id": 1, "method": "get_state", "args": []}
  response: {"id": 1, "ok": true, "result": ...}
            {"id": 1, "ok": false, "error": "readable message"}

Guarantees:
  * fd 1 is redirected to stderr at the OS level, then the original stdout fd is
    used exclusively for protocol lines (C extensions can't corrupt the stream).
  * requests run on a thread pool, responses are written under a lock.
  * stdin EOF / SIGTERM kills all descendant processes (UVR / Applio runs use
    start_new_session, so they are found via the process tree, not a group kill).
"""
from __future__ import annotations

import sys

# v0.2.7: never create backend/__pycache__ inside the signed app bundle (see electron/main.js
# childEnv PYTHONDONTWRITEBYTECODE); keep the .app seal valid after first launch.
sys.dont_write_bytecode = True

import json
import os
import signal
import subprocess
import threading
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

os.environ.setdefault("PYTHONUTF8", "1")
os.environ.setdefault("PYTHONIOENCODING", "utf-8")

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# --- isolate the protocol stream at the file-descriptor level -----------------
_PROTO_FD = os.dup(1)
os.dup2(2, 1)
sys.stdout = sys.stderr
try:
    sys.stdin.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
except Exception:
    pass

from backend.bridge import Api  # noqa: E402

# Methods Electron is allowed to invoke over RPC (native ones are handled in JS).
ALLOWED_METHODS = {
    "ping",
    "get_state",
    "submit",
    "prepare_setup",  # Electron 主进程专用，不经 preload 暴露
    "job",
    "jobs",
    "audio",
    "checkpoint_audio",
    "save_upload",
    "delete_project",
    "delete_stem",
    "set_active_project",
    "set_active_checkpoint",
    "delete_model",
    "save_settings",
    # v0.2 additions
    "audio_file",
    "get_project",
    "cleanup_tool_projects",
    # v0.2.4 additions
    "project_cover",
}

_api: Api | None = None
_api_lock = threading.Lock()
_out_lock = threading.Lock()
_shutting_down = threading.Event()


def _get_api() -> Api:
    global _api
    with _api_lock:
        if _api is None:
            _api = Api()
        return _api


def _send(obj: dict) -> None:
    try:
        line = json.dumps(obj, ensure_ascii=False, default=str, allow_nan=False)
    except Exception as exc:  # NaN/inf in payload → send a clean error instead of invalid JSON
        line = json.dumps(
            {"id": obj.get("id"), "ok": False, "error": f"响应序列化失败: {exc}"},
            ensure_ascii=False,
        )
    data = (line + "\n").encode("utf-8")
    with _out_lock:
        view = memoryview(data)
        while view:
            try:
                written = os.write(_PROTO_FD, view)
                if written <= 0:
                    break
                view = view[written:]
            except InterruptedError:
                continue
            except OSError:
                break


def _handle(request: dict) -> None:
    req_id = request.get("id")
    method = request.get("method")
    args = request.get("args") or []
    try:
        if method not in ALLOWED_METHODS:
            raise RuntimeError(f"未知桥接方法: {method}")
        if not isinstance(args, list):
            raise RuntimeError("args 必须是数组")
        fn = getattr(_get_api(), method)
        result = fn(*args)
        _send({"id": req_id, "ok": True, "result": result})
    except Exception as exc:  # noqa: BLE001
        msg = str(exc).strip() or type(exc).__name__
        print(f"[rpc] {method} failed: {msg}", file=sys.stderr, flush=True)
        if "--debug" in sys.argv:
            traceback.print_exc()
        _send({"id": req_id, "ok": False, "error": msg})


# ---------------------------------------------------------------- tree kill
def _descendant_pids() -> list[int]:
    """Return all descendants of this process (works for start_new_session children)."""
    me = os.getpid()
    if sys.platform.startswith("win"):
        # taskkill /T handles descendants itself; this branch only used for reporting.
        return []
    try:
        out = subprocess.run(
            ["ps", "-Ao", "pid=,ppid="],
            capture_output=True, text=True, timeout=10, check=False,
        ).stdout
    except Exception:
        return []
    children: dict[int, list[int]] = {}
    for line in out.splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        try:
            pid, ppid = int(parts[0]), int(parts[1])
        except ValueError:
            continue
        children.setdefault(ppid, []).append(pid)
    result: list[int] = []
    stack = [me]
    seen = {me}
    while stack:
        cur = stack.pop()
        for child in children.get(cur, []):
            if child in seen:
                continue
            seen.add(child)
            result.append(child)
            stack.append(child)
    return result


def kill_descendants() -> None:
    if sys.platform.startswith("win"):
        # Kill direct children with their trees (Python's own tree must survive if
        # Electron is still waiting for a response; we do it child by child).
        try:
            import ctypes
        except Exception:
            ctypes = None  # type: ignore[assignment]
        if ctypes is not None:
            # Use taskkill on each known child via WMIC-less approach: list via psutil if present.
            try:
                import psutil  # type: ignore

                proc = psutil.Process()
                victims = proc.children(recursive=True)
                for v in victims:
                    try:
                        v.terminate()
                    except Exception:
                        pass
                psutil.wait_procs(victims, timeout=1.0)
                for v in victims:
                    try:
                        if v.is_running():
                            v.kill()
                    except Exception:
                        pass
            except Exception:
                pass
        return
    pids = _descendant_pids()
    if not pids:
        return
    for pid in reversed(pids):
        try:
            os.kill(pid, signal.SIGTERM)
        except Exception:
            pass
    import time

    deadline = time.time() + 1.5
    while time.time() < deadline:
        alive = []
        for pid in pids:
            try:
                os.kill(pid, 0)
                alive.append(pid)
            except Exception:
                pass
        if not alive:
            return
        time.sleep(0.1)
    for pid in pids:
        try:
            os.kill(pid, signal.SIGKILL)
        except Exception:
            pass


def _shutdown(*_args) -> None:
    if _shutting_down.is_set():
        return
    _shutting_down.set()
    try:
        kill_descendants()
    finally:
        os._exit(0)


def main() -> int:
    for sig_name in ("SIGTERM", "SIGINT", "SIGHUP"):
        sig = getattr(signal, sig_name, None)
        if sig is not None:
            try:
                signal.signal(sig, _shutdown)
            except Exception:
                pass
    try:
        _get_api()
    except Exception:  # noqa: BLE001
        traceback.print_exc()
    executor = ThreadPoolExecutor(max_workers=8, thread_name_prefix="rpc")
    for raw in sys.stdin:
        raw = raw.strip()
        if not raw:
            continue
        try:
            request = json.loads(raw)
        except Exception:
            _send({"id": None, "ok": False, "error": "请求不是合法的 JSON"})
            continue
        if not isinstance(request, dict):
            _send({"id": None, "ok": False, "error": "请求必须是 JSON 对象"})
            continue
        executor.submit(_handle, request)
    # stdin closed (Electron quitting or crashed): finish in-flight replies, then kill trees
    executor.shutdown(wait=True)
    _shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
