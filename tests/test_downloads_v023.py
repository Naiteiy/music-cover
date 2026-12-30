"""v0.2.3 issue #1 — download hardening + RVC ModelScope mirrors + optional swift.

Self-contained (no QA harness / no real network): a local ``ThreadingHTTPServer``
plays hf-mirror / ModelScope / HuggingFace for the transfer scenarios, and
``rvc.deps()`` / ``download_missing()`` are exercised with temp dirs + monkeypatch.

Covered:
  * ``_download_to`` retry on dropped connection; default 4 attempts / 0.5-1-2 s
    backoff; Range 206 resume appends from ``.part``; server ignoring Range (200)
    overwrites the partial file; Content-Length mismatch → retry / fail; ``.part``
    retained on failure (with URL/total metadata) and removed on success; stale or
    foreign-URL ``.part`` is never spliced; 416 drops the partial and restarts;
    all-attempts-fail returns False.
  * ``download_missing``: tries every URL in order; per-URL budgets (hf-mirror 1
    attempt, ModelScope/HuggingFace 2); logs the source; skips ``optional`` deps
    (rvc.swift) and never lists them as done/failed; keeps going after a failed
    required dep and raises a readable summary; ``download_deps_task`` returns
    ``{"downloaded": [...]}`` and clears the probe cache.
  * ``rvc.deps()``: 6 required entries (no swift) in fixed order with
    ``urls = [hf-mirror, ModelScope, HuggingFace]`` + ``sources`` + ``mirror_note``;
    exact ModelScope URLs; existing files skipped; ``downloads.RVC_PRETRAINED`` and
    engine ``pretraineds`` still expose swift; optional-only missing does not mark
    the RVC engine incomplete.
"""
from __future__ import annotations

import json
import shutil
import socket
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend import config, downloads, rvc  # noqa: E402

PAYLOAD = bytes(((i * 37 + 11) % 256) for i in range(2_000_000))  # 2.0 MB deterministic
PAYLOAD_B = bytes(((i * 53 + 7) % 256) for i in range(500_000))  # different file (0.5 MB)


class FakeJob:
    def __init__(self) -> None:
        self.logs: list[str] = []
        self.reports: list[dict] = []

    def log(self, line: str) -> None:
        self.logs.append(str(line))

    def report(self, progress=None, stage=None, message=None) -> None:
        self.reports.append({"progress": progress, "stage": stage, "message": message})

    @property
    def text(self) -> str:
        return "\n".join(self.logs)


class LocalHTTPServer:
    """Tiny threaded HTTP server with per-path route callables and request log."""

    def __init__(self) -> None:
        self.routes: dict[str, object] = {}
        self.requests: list[dict] = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *args) -> None:  # silence test output
                pass

            def do_GET(self) -> None:  # noqa: N802
                parsed = urlparse(self.path)
                outer.requests.append(
                    {"path": parsed.path, "range": self.headers.get("Range"), "ua": self.headers.get("User-Agent")}
                )
                fn = outer.routes.get(parsed.path)
                if fn is None:
                    self.send_response(404)
                    self.send_header("Content-Length", "0")
                    self.send_header("Connection", "close")
                    self.end_headers()
                    return
                try:
                    fn(self)
                except (BrokenPipeError, ConnectionResetError, OSError):
                    pass

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.httpd.daemon_threads = True
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    def start(self) -> "LocalHTTPServer":
        self.thread.start()
        return self

    def stop(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()

    def url(self, path: str) -> str:
        return f"http://127.0.0.1:{self.port}{path}"

    def __enter__(self) -> "LocalHTTPServer":
        return self.start()

    def __exit__(self, *exc) -> None:
        self.stop()


# --------------------------------------------------------------------------- route helpers
def _write_full(h, payload: bytes) -> None:
    h.send_response(200)
    h.send_header("Content-Length", str(len(payload)))
    h.send_header("Connection", "close")
    h.end_headers()
    h.wfile.write(payload)
    h.wfile.flush()
    h.close_connection = True


def _write_range(h, payload: bytes, range_header: str) -> None:
    start = int(range_header.split("=", 1)[1].split("-", 1)[0] or 0)
    total = len(payload)
    if start >= total:
        h.send_response(416)
        h.send_header("Content-Length", "0")
        h.send_header("Connection", "close")
        h.end_headers()
        h.close_connection = True
        return
    body = payload[start:]
    h.send_response(206)
    h.send_header("Content-Range", f"bytes {start}-{total - 1}/{total}")
    h.send_header("Content-Length", str(len(body)))
    h.send_header("Connection", "close")
    h.end_headers()
    h.wfile.write(body)
    h.wfile.flush()
    h.close_connection = True


def _write_partial_then_drop(h, payload: bytes, nbytes: int) -> None:
    """Claim the full Content-Length but send only ``nbytes`` then kill the socket."""
    h.send_response(200)
    h.send_header("Content-Length", str(len(payload)))
    h.send_header("Connection", "close")
    h.end_headers()
    h.wfile.write(payload[:nbytes])
    h.wfile.flush()
    h.close_connection = True
    try:
        h.connection.shutdown(socket.SHUT_RDWR)
    except OSError:
        pass
    try:
        h.connection.close()
    except OSError:
        pass


def _drop_before_headers(h) -> None:
    """Close the connection without sending any HTTP response (first-attempt flake)."""
    h.close_connection = True
    try:
        h.connection.shutdown(socket.SHUT_RDWR)
    except OSError:
        pass
    try:
        h.connection.close()
    except OSError:
        pass


def _range_aware(payload: bytes, fail_seconds: float | None = None):
    """Route: serve Range 206 when asked, otherwise full 200 (optionally drop first N requests)."""
    state = {"n": 0}

    def handler(h) -> None:
        state["n"] += 1
        rng = h.headers.get("Range")
        if rng:
            _write_range(h, payload, rng)
        else:
            _write_full(h, payload)

    return handler


# --------------------------------------------------------------------------- base test case
class DownloadV023Test(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="dl_v023_"))
        self.job = FakeJob()

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def dest(self, name: str = "model.bin") -> Path:
        return self.tmp / "dest" / name

    def parts(self, dest: Path) -> tuple[Path, Path]:
        tmp = dest.with_suffix(dest.suffix + ".part")
        return tmp, tmp.with_name(tmp.name + ".json")

    # ------------------------------------------------------------------ 01
    def test_01_retry_after_dropped_connection(self) -> None:
        """First attempt dies before headers → retry succeeds; logs name attempt/source."""
        with LocalHTTPServer() as srv:
            calls = {"n": 0}

            def route(h) -> None:
                calls["n"] += 1
                if calls["n"] == 1:
                    _drop_before_headers(h)
                else:
                    _write_full(h, PAYLOAD)

            srv.routes["/flaky"] = route
            job = self.job
            dest = self.dest("flaky.bin")
            ok = downloads._download_to(
                srv.url("/flaky"), dest, job, "测试文件", retries=2, timeout=5.0, backoff=(0.01, 0.01)
            )
            self.assertTrue(ok)
            self.assertEqual(dest.read_bytes(), PAYLOAD)
            self.assertEqual(calls["n"], 2, "first attempt dropped, second succeeded")
            self.assertEqual(len(srv.requests), 2)
            self.assertIn("下载失败 测试文件", job.text)
            self.assertIn("第 1/3 次", job.text)
            self.assertIn("重试 测试文件（2/3", job.text)
            self.assertIn("下载完成 测试文件", job.text)
            self.assertIn("来源：", job.text)
            # success cleans the .part + metadata
            part, meta = self.parts(dest)
            self.assertFalse(part.exists())
            self.assertFalse(meta.exists())
            self.assertEqual([p.name for p in dest.parent.iterdir()], ["flaky.bin"])

    # ------------------------------------------------------------------ 02
    def test_02_range_206_resume_appends_after_partial_failure(self) -> None:
        """Partial transfer keeps .part (+ URL/total meta); next attempt sends Range and appends."""
        with LocalHTTPServer() as srv:
            nbytes = 300_000

            def route(h) -> None:
                rng = h.headers.get("Range")
                if rng:
                    _write_range(h, PAYLOAD, rng)
                else:
                    _write_partial_then_drop(h, PAYLOAD, nbytes)

            srv.routes["/resume"] = route
            dest = self.dest("resume.bin")
            url = srv.url("/resume")
            # first call: one attempt (retries=0) → fails mid-body, keeps .part
            ok1 = downloads._download_to(url, dest, self.job, "续传文件", retries=0, timeout=5.0)
            self.assertFalse(ok1)
            part, meta = self.parts(dest)
            self.assertFalse(dest.exists(), "failed download must not create the final file")
            self.assertTrue(part.is_file(), ".part must be kept for resume")
            self.assertEqual(part.stat().st_size, nbytes)
            meta_data = json.loads(meta.read_text("utf-8"))
            self.assertEqual(meta_data["url"], url)
            self.assertEqual(meta_data["total"], len(PAYLOAD))
            self.assertIn("已保留断点", self.job.text)
            self.assertNotIn("Range", srv.requests[-1]["range"] or "")

            # second call: resumes from 300k via Range → 206 append → complete
            ok2 = downloads._download_to(url, dest, self.job, "续传文件", retries=0, timeout=5.0)
            self.assertTrue(ok2)
            self.assertEqual(dest.read_bytes(), PAYLOAD)
            self.assertEqual(srv.requests[-1]["range"], f"bytes={nbytes}-")
            self.assertIn("断点续传 续传文件", self.job.text)
            self.assertIn("已续传", self.job.text)
            self.assertIn("下载完成 续传文件", self.job.text)
            self.assertFalse(part.exists())
            self.assertFalse(meta.exists())
            self.assertEqual([p.name for p in dest.parent.iterdir()], ["resume.bin"])

    # ------------------------------------------------------------------ 03
    def test_03_server_ignores_range_200_overwrites_partial(self) -> None:
        """If the server answers 200 (ignores Range), the existing .part is overwritten, not appended."""
        with LocalHTTPServer() as srv:
            phase = {"first": True}

            def route(h) -> None:
                if phase["first"]:
                    phase["first"] = False
                    _write_partial_then_drop(h, PAYLOAD, 250_000)
                else:
                    _write_full(h, PAYLOAD)  # ignores Range on purpose

            srv.routes["/no-range"] = route
            dest = self.dest("norange.bin")
            url = srv.url("/no-range")
            self.assertFalse(downloads._download_to(url, dest, self.job, "忽略Range", retries=0, timeout=5.0))
            part, _meta = self.parts(dest)
            self.assertEqual(part.stat().st_size, 250_000)
            ok = downloads._download_to(url, dest, self.job, "忽略Range", retries=0, timeout=5.0)
            self.assertTrue(ok)
            # server got the Range header, but replied 200 → we restarted cleanly (no duplication)
            self.assertEqual(srv.requests[-1]["range"], "bytes=250000-")
            self.assertEqual(dest.read_bytes(), PAYLOAD)
            self.assertEqual(dest.stat().st_size, len(PAYLOAD))
            self.assertIn("服务端忽略 Range，重新完整下载", self.job.text)
            self.assertFalse(part.exists())

    # ------------------------------------------------------------------ 04
    def test_04_content_length_mismatch_fails_then_recovers_via_416_restart(self) -> None:
        """CL claims more than sent → length check fails; next attempt gets 416 on the .part; third restarts fresh."""
        with LocalHTTPServer() as srv:
            state = {"n": 0}

            def route(h) -> None:
                state["n"] += 1
                if state["n"] == 1:
                    # claim 100 extra bytes, send the real body, drop → got < Content-Length
                    h.send_response(200)
                    h.send_header("Content-Length", str(len(PAYLOAD) + 100))
                    h.send_header("Connection", "close")
                    h.end_headers()
                    h.wfile.write(PAYLOAD)
                    h.wfile.flush()
                    h.close_connection = True
                    try:
                        h.connection.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass
                elif h.headers.get("Range"):
                    _write_range(h, PAYLOAD, h.headers["Range"])  # start == total → 416
                else:
                    _write_full(h, PAYLOAD)

            srv.routes["/badlen"] = route
            dest = self.dest("badlen.bin")
            ok = downloads._download_to(
                srv.url("/badlen"), dest, self.job, "长度校验", retries=2, timeout=5.0, backoff=(0.01, 0.01)
            )
            self.assertTrue(ok, f"should recover after mismatch/416; log:\n{self.job.text}")
            self.assertEqual(dest.read_bytes(), PAYLOAD)
            self.assertEqual(state["n"], 3, "attempt1 CL mismatch → attempt2 Range→416 → attempt3 fresh")
            self.assertIn("HTTP 416", self.job.text)
            self.assertIn("已丢弃断点", self.job.text)
            part, meta = self.parts(dest)
            self.assertFalse(part.exists())
            self.assertFalse(meta.exists())

    def test_04b_content_length_mismatch_keeps_part_and_fails(self) -> None:
        """A lying Content-Length with no retry left → False; valid prefix kept; dest absent."""
        with LocalHTTPServer() as srv:
            def route(h) -> None:
                h.send_response(200)
                h.send_header("Content-Length", str(len(PAYLOAD) + 12345))
                h.send_header("Connection", "close")
                h.end_headers()
                h.wfile.write(PAYLOAD[:400_000])
                h.wfile.flush()
                h.close_connection = True
                try:
                    h.connection.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass

            srv.routes["/lie"] = route
            dest = self.dest("lie.bin")
            ok = downloads._download_to(srv.url("/lie"), dest, self.job, "坏长度", retries=0, timeout=5.0)
            self.assertFalse(ok)
            part, meta = self.parts(dest)
            self.assertFalse(dest.exists())
            self.assertTrue(part.is_file())
            self.assertEqual(part.stat().st_size, 400_000)
            self.assertEqual(json.loads(meta.read_text("utf-8"))["total"], len(PAYLOAD) + 12345)
            self.assertIn("已保留断点", self.job.text)
            # short body that ends "cleanly" (no exception) is still rejected by the size check
            self.assertIn("下载失败 坏长度", self.job.text)

    # ------------------------------------------------------------------ 05
    def test_05_all_attempts_fail_returns_false(self) -> None:
        """Dropped-before-headers server: retries exhausted → False, logs each attempt, no dest."""
        with LocalHTTPServer() as srv:
            srv.routes["/dead"] = lambda h: _drop_before_headers(h)
            dest = self.dest("dead.bin")
            t0 = time.time()
            ok = downloads._download_to(
                srv.url("/dead"), dest, self.job, "死链", retries=2, timeout=5.0, backoff=(0.01, 0.01)
            )
            self.assertFalse(ok)
            self.assertLess(time.time() - t0, 3.0)
            self.assertEqual(len(srv.requests), 3, "1 initial + 2 retries")
            self.assertFalse(dest.exists())
            self.assertIn("第 3/3 次", self.job.text)
            self.assertIn("3 次尝试均失败", self.job.text)
            self.assertEqual(self.job.text.count("重试 死链"), 2)

    def test_05b_partial_prefix_survives_exhausted_retries_and_resumes_next_run(self) -> None:
        """Every attempt grows the same .part; after giving up it is kept and a later run resumes."""
        with LocalHTTPServer() as srv:
            chunk = 200_000
            state = {"done": False}

            def route(h) -> None:
                rng = h.headers.get("Range")
                start = int(rng.split("=", 1)[1].split("-", 1)[0]) if rng else 0
                if state["done"]:
                    if rng:
                        _write_range(h, PAYLOAD, rng)
                    else:
                        _write_full(h, PAYLOAD)
                    return
                # always drop after `chunk` bytes of the remaining body
                h.send_response(206 if rng else 200)
                if rng:
                    h.send_header("Content-Range", f"bytes {start}-{len(PAYLOAD) - 1}/{len(PAYLOAD)}")
                h.send_header("Content-Length", str(len(PAYLOAD) - start))
                h.send_header("Connection", "close")
                h.end_headers()
                h.wfile.write(PAYLOAD[start : start + chunk])
                h.wfile.flush()
                h.close_connection = True
                try:
                    h.connection.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass

            srv.routes["/slow"] = route
            dest = self.dest("slow.bin")
            url = srv.url("/slow")
            ok = downloads._download_to(url, dest, self.job, "慢文件", retries=1, timeout=5.0, backoff=(0.01,))
            self.assertFalse(ok)
            part, meta = self.parts(dest)
            self.assertEqual(part.stat().st_size, 2 * chunk, "two attempts × 200k kept in the same .part")
            self.assertEqual(json.loads(meta.read_text("utf-8"))["total"], len(PAYLOAD))
            # server recovers; next run resumes from 400k and finishes
            state["done"] = True
            ok2 = downloads._download_to(url, dest, self.job, "慢文件", retries=0, timeout=5.0)
            self.assertTrue(ok2)
            self.assertEqual(dest.read_bytes(), PAYLOAD)
            self.assertEqual(srv.requests[-1]["range"], f"bytes={2 * chunk}-")
            self.assertFalse(part.exists())

    # ------------------------------------------------------------------ 06
    def test_06_foreign_and_stale_part_is_never_spliced(self) -> None:
        """A .part from another URL (or without metadata) is discarded before downloading a different file."""
        with LocalHTTPServer() as srv:
            # /a: partial 300k of PAYLOAD then drop; /b: different file PAYLOAD_B
            srv.routes["/a"] = lambda h: _write_partial_then_drop(h, PAYLOAD, 300_000)
            srv.routes["/b"] = lambda h: _write_full(h, PAYLOAD_B)
            dest = self.dest("cross.bin")
            url_a, url_b = srv.url("/a"), srv.url("/b")
            self.assertFalse(downloads._download_to(url_a, dest, self.job, "A", retries=0, timeout=5.0))
            part, meta = self.parts(dest)
            self.assertEqual(part.stat().st_size, 300_000)
            self.assertEqual(json.loads(meta.read_text("utf-8"))["url"], url_a)
            # now the fallback URL (different file, smaller): must NOT send Range / append
            ok = downloads._download_to(url_b, dest, self.job, "B", retries=0, timeout=5.0)
            self.assertTrue(ok)
            self.assertEqual(dest.read_bytes(), PAYLOAD_B)
            self.assertIsNone(srv.requests[-1]["range"], "foreign-URL partial must not trigger Range")
            self.assertFalse(part.exists())
            self.assertFalse(meta.exists())

            # stale .part without metadata → also discarded (full re-download, no Range)
            dest2 = self.dest("stale.bin")
            part2, meta2 = self.parts(dest2)
            part2.parent.mkdir(parents=True, exist_ok=True)
            part2.write_bytes(b"garbage-prefix" * 1000)
            self.assertFalse(meta2.exists())
            ok2 = downloads._download_to(srv.url("/b"), dest2, self.job, "B2", retries=0, timeout=5.0)
            self.assertTrue(ok2)
            self.assertEqual(dest2.read_bytes(), PAYLOAD_B)
            self.assertIsNone(srv.requests[-1]["range"])
            self.assertFalse(part2.exists())

    # ------------------------------------------------------------------ 07
    def test_07_download_missing_tries_all_urls_orders_sources_and_budgets(self) -> None:
        """hf-mirror fails once (no retry) → ModelScope succeeds (retry budget 1); source logged."""
        hf = "https://hf-mirror.com/IAHispano/Applio/resolve/main/Resources/predictors/rmvpe.pt"
        ms = "https://www.modelscope.cn/models/rookie6667/RVC-BaseModels/resolve/master/rmvpe/rmvpe.pt"
        official = "https://huggingface.co/IAHispano/Applio/resolve/main/Resources/predictors/rmvpe.pt"
        self.assertEqual(downloads._url_attempt_retries(hf), 0, "hf-mirror is tried once")
        self.assertEqual(downloads._url_attempt_retries(ms), 1, "ModelScope gets 2 attempts")
        self.assertEqual(downloads._url_attempt_retries(official), 1, "HuggingFace gets 2 attempts")
        self.assertIn("hf-mirror", downloads._url_source(hf))
        self.assertIn("ModelScope", downloads._url_source(ms))
        self.assertIn("HuggingFace", downloads._url_source(official))

        dest = self.dest("rmvpe.pt")
        dep = {
            "id": "rvc.rmvpe",
            "label": "RVC · RMVPE 音高提取模型",
            "module": "rvc",
            "filename": "predictors/rmvpe.pt",
            "dest": str(dest),
            "urls": [hf, ms, official],
            "sources": ["hf-mirror", "modelscope", "huggingface"],
            "kind": "file",
            "size_mb": 173,
            "mirror_note": "国内 ModelScope 镜像",
        }
        calls: list[tuple[str, int]] = []

        def fake_download_to(url, d, job, label, size_hint=0, *, retries=None, timeout=None, backoff=None):
            calls.append((url, int(retries if retries is not None else 3)))
            if "modelscope" in url:
                Path(d).parent.mkdir(parents=True, exist_ok=True)
                Path(d).write_bytes(b"ok")
                return True
            return False

        job = self.job
        with mock.patch.object(downloads, "missing_deps", return_value=[dep]), mock.patch.object(
            downloads, "_download_to", side_effect=fake_download_to
        ):
            done = downloads.download_missing(job)
        self.assertEqual(done, ["rvc.rmvpe"])
        self.assertEqual(calls, [(hf, 0), (ms, 1)], "hf-mirror 1 attempt (0 retries), then ModelScope (1 retry budget)")
        self.assertEqual(dest.read_bytes(), b"ok")
        text = job.text
        self.assertIn("尝试 RVC · RMVPE 音高提取模型 ← hf-mirror 国内镜像", text)
        self.assertIn("尝试 RVC · RMVPE 音高提取模型 ← ModelScope 国内镜像", text)
        self.assertIn("最多 1 次", text)
        self.assertIn("最多 2 次", text)
        self.assertIn("完成: RVC · RMVPE 音高提取模型（来源：ModelScope 国内镜像）", text)
        self.assertNotIn("huggingface", text.split("尝试 RVC · RMVPE 音高提取模型 ← ModelScope")[-1].split("完成:")[0])

    # ------------------------------------------------------------------ 08
    def test_08_download_missing_failure_continues_summary_and_optional_skipped(self) -> None:
        tmp_dest = self.tmp / "deps"
        dep_fail = {
            "id": "rvc.f0G40k",
            "label": "RVC · 40k 预训练生成器（f0G40k）",
            "module": "rvc",
            "dest": str(tmp_dest / "f0G40k.pth"),
            "urls": ["https://hf-mirror.com/a", "https://www.modelscope.cn/b"],
            "kind": "file",
        }
        dep_ok = {
            "id": "rvc.f0D40k",
            "label": "RVC · 40k 预训练判别器（f0D40k）",
            "module": "rvc",
            "dest": str(tmp_dest / "f0D40k.pth"),
            "urls": ["https://www.modelscope.cn/b"],
            "kind": "file",
        }
        dep_optional = {
            "id": "rvc.swift",
            "label": "RVC · Swift 音高提取模型",
            "module": "rvc",
            "dest": str(tmp_dest / "swift.onnx"),
            "urls": ["https://hf-mirror.com/swift"],
            "kind": "file",
            "optional": True,
        }
        seen: list[str] = []

        def fake_download_to(url, d, job, label, size_hint=0, *, retries=None, timeout=None, backoff=None):
            seen.append(f"{label}|{url}|{retries}")
            if "b" in url and ("f0D40k" in url or "f0D40k" in str(d)):
                Path(d).parent.mkdir(parents=True, exist_ok=True)
                Path(d).write_bytes(b"ok")
                return True
            return False

        job = self.job
        with mock.patch.object(downloads, "missing_deps", return_value=[dep_fail, dep_ok, dep_optional]), mock.patch.object(
            downloads, "_download_to", side_effect=fake_download_to
        ):
            with self.assertRaises(RuntimeError) as ctx:
                downloads.download_missing(job)
        err = str(ctx.exception)
        self.assertIn("以下依赖下载失败，请检查网络或代理后重试", err)
        self.assertIn("RVC · 40k 预训练生成器（f0G40k）", err)
        self.assertNotIn("f0D40k", err, "successful dep must not be in the failure summary")
        self.assertNotIn("Swift", err, "optional swift must never be in the failure summary")
        # failure of the first dep did not stop the second one
        self.assertIn("完成: RVC · 40k 预训练判别器（f0D40k）", job.text)
        self.assertIn("失败: RVC · 40k 预训练生成器（f0G40k）（所有来源均失败）", job.text)
        self.assertIn("跳过可选资源：RVC · Swift 音高提取模型", job.text)
        self.assertFalse(any("Swift" in s for s in seen), "optional dep must never be downloaded")
        # failed dep tried BOTH of its URLs (hf-mirror once, ModelScope once since fake returns False → 1 retry)
        fail_calls = [s for s in seen if "f0G40k" in s]
        self.assertEqual(len(fail_calls), 2, fail_calls)
        self.assertIn("hf-mirror.com/a|0", fail_calls[0])
        self.assertIn("modelscope.cn/b|1", fail_calls[1])
        self.assertFalse((tmp_dest / "f0G40k.pth").exists())
        self.assertTrue((tmp_dest / "f0D40k.pth").is_file())

    def test_08b_only_optional_missing_is_not_an_error(self) -> None:
        """If only optional resources remain, nothing is downloaded and no error is raised."""
        dep_optional = {
            "id": "rvc.swift",
            "label": "RVC · Swift 音高提取模型",
            "module": "rvc",
            "dest": str(self.tmp / "swift.onnx"),
            "urls": ["https://hf-mirror.com/swift"],
            "kind": "file",
            "optional": True,
        }
        job = self.job
        with mock.patch.object(downloads, "missing_deps", return_value=[dep_optional]), mock.patch.object(
            downloads, "_download_to", side_effect=AssertionError("optional must not download")
        ):
            done = downloads.download_missing(job)
        self.assertEqual(done, [])
        self.assertIn("跳过可选资源：RVC · Swift 音高提取模型", job.text)
        self.assertIn("所有必需依赖均已就绪", job.text)

    # ------------------------------------------------------------------ 09
    def test_09_download_deps_task_returns_downloaded_and_clears_cache(self) -> None:
        downloads._probe_cache[("fake", "mod")] = (time.time(), True)
        job = self.job
        with mock.patch.object(downloads, "download_missing", return_value=["rvc.rmvpe"]):
            res = downloads.download_deps_task(job, {})
        self.assertEqual(res, {"downloaded": ["rvc.rmvpe"]})
        self.assertEqual(downloads._probe_cache, {}, "probe cache must be invalidated after the task")
        self.assertEqual(downloads.TASKS, {"download_deps": downloads.download_deps_task})

    # ------------------------------------------------------------------ 10
    def test_10_rvc_deps_order_mirrors_optional_and_existing(self) -> None:
        """rvc.deps(): 6 required entries (no swift), [hf-mirror, ModelScope, HF] + sources/notes."""
        real = rvc.rvc_settings
        fake_dir = self.tmp / "fake_applio"
        (fake_dir / "rvc" / "models").mkdir(parents=True)
        rvc.rvc_settings = lambda: {**real(), "rvc_dir": fake_dir}  # type: ignore[assignment]
        try:
            deps = rvc.deps()
            self.assertEqual(
                [d["id"] for d in deps],
                [
                    "rvc.contentvec.bin",
                    "rvc.contentvec.config",
                    "rvc.rmvpe",
                    "rvc.fcpe",
                    "rvc.f0G40k",
                    "rvc.f0D40k",
                ],
            )
            self.assertFalse(any("swift" in d["id"] for d in deps), "swift must not be a required dep")
            by_id = {d["id"]: d for d in deps}
            expected_ms = {
                "rvc.contentvec.bin": "https://www.modelscope.cn/models/baicai1145/usvc-pretrained/resolve/master/contentvec/pytorch_model.bin",
                "rvc.contentvec.config": "https://www.modelscope.cn/models/baicai1145/usvc-pretrained/resolve/master/contentvec/config.json",
                "rvc.rmvpe": "https://www.modelscope.cn/models/rookie6667/RVC-BaseModels/resolve/master/rmvpe/rmvpe.pt",
                "rvc.fcpe": "https://www.modelscope.cn/models/licyks/rvc-model/resolve/master/fcpe/fcpe_c_v001.pt",
                "rvc.f0G40k": "https://www.modelscope.cn/models/rookie6667/RVC-BaseModels/resolve/master/pretrained_v2/f0G40k.pth",
                "rvc.f0D40k": "https://www.modelscope.cn/models/rookie6667/RVC-BaseModels/resolve/master/pretrained_v2/f0D40k.pth",
            }
            for dep_id, d in by_id.items():
                rel = d["filename"]
                self.assertEqual(d["module"], "rvc")
                self.assertEqual(d["kind"], "file")
                self.assertEqual(d["sources"], ["hf-mirror", "modelscope", "huggingface"])
                self.assertEqual(len(d["urls"]), 3)
                self.assertEqual(d["urls"][0], rvc._HF_MIRROR_RES_BASE + rel)
                self.assertEqual(d["urls"][1], expected_ms[dep_id])
                self.assertEqual(d["urls"][2], rvc._HF_RES_BASE + rel)
                self.assertEqual(d["dest"], str((fake_dir / "rvc" / "models" / rel).resolve()))
                self.assertTrue(d.get("mirror_note"), f"{dep_id}: mirror_note missing")
                self.assertIsInstance(d["size_mb"], (int, float))
            self.assertIn("189 MB", by_id["rvc.contentvec.bin"]["mirror_note"])
            self.assertIn("非逐位一致", by_id["rvc.fcpe"]["mirror_note"])
            self.assertIn("仅作最后回退", by_id["rvc.fcpe"]["mirror_note"])
            # existing non-empty files are skipped
            existing = fake_dir / "rvc" / "models" / "predictors" / "rmvpe.pt"
            existing.parent.mkdir(parents=True, exist_ok=True)
            existing.write_bytes(b"x")
            remaining = [d["id"] for d in rvc.deps()]
            self.assertNotIn("rvc.rmvpe", remaining)
            self.assertEqual(len(remaining), 5)
            # an empty placeholder is NOT considered present
            empty = fake_dir / "rvc" / "models" / "pretraineds" / "hifi-gan" / "f0G40k.pth"
            empty.parent.mkdir(parents=True, exist_ok=True)
            empty.write_bytes(b"")
            self.assertIn("rvc.f0G40k", [d["id"] for d in rvc.deps()])
        finally:
            rvc.rvc_settings = real  # type: ignore[assignment]

    # ------------------------------------------------------------------ 11
    def test_11_optional_swift_kept_in_status_but_not_required(self) -> None:
        """RVC_PRETRAINED / engine pretraineds keep swift; only-missing-swift is not an incomplete engine."""
        self.assertIn("swift", downloads.RVC_PRETRAINED)
        self.assertEqual(downloads.RVC_OPTIONAL_PRETRAINED, {"swift"})
        fake_dir = self.tmp / "fake_applio2"
        models = fake_dir / "rvc" / "models"
        for rel in (
            "embedders/contentvec/pytorch_model.bin",
            "embedders/contentvec/config.json",
            "predictors/rmvpe.pt",
            "predictors/fcpe.pt",
            "pretraineds/hifi-gan/f0G40k.pth",
            "pretraineds/hifi-gan/f0D40k.pth",
        ):
            p = models / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b"x")
        (fake_dir / "core.py").write_text("# stub", "utf-8")

        real_settings = config.resolved_settings
        real_probe = downloads._probe_python
        settings = {
            **real_settings(),
            "rvc_dir": str(fake_dir),
            "rvc_python": sys.executable,  # 此处只检验路径存在，和 UVR 一样使用当前解释器
            "rvc_models_dir": str(self.tmp / "rvc_models"),
            "uvr_python": sys.executable,
            "uvr_models_dir": str(self.tmp / "uvr_models"),
            "ffmpeg": shutil.which("ffmpeg") or "/usr/bin/ffmpeg",
        }
        (self.tmp / "uvr_models").mkdir(parents=True, exist_ok=True)
        for f in downloads.UVR_MODEL_FILES.values():
            (self.tmp / "uvr_models" / f).write_bytes(b"x")
        for f in downloads.UVR_AUX_FILES:
            (self.tmp / "uvr_models" / f).write_bytes(b"x")
        try:
            config.resolved_settings = lambda: settings  # type: ignore[assignment]
            downloads._probe_python = lambda *a, **k: True  # type: ignore[assignment]
            st = downloads.engine_status()
            pre = st["rvc"]["pretraineds"]
            self.assertIn("swift", pre, "swift key must stay in engine pretraineds status")
            self.assertIs(pre["swift"], False)
            self.assertTrue(all(v for k, v in pre.items() if k != "swift"), pre)
            self.assertEqual(st["rvc"]["message"], "", "only optional swift missing must not mark RVC incomplete")
            self.assertTrue(st["rvc"]["ok"])
            self.assertEqual(rvc.deps(), [], "only optional swift missing → no required deps")
            # deleting a required file does make it incomplete & list the dep
            (models / "predictors" / "rmvpe.pt").unlink()
            st2 = downloads.engine_status()
            self.assertIn("不完整", st2["rvc"]["message"])
            self.assertIn("rvc.rmvpe", [d["id"] for d in rvc.deps()])
        finally:
            config.resolved_settings = real_settings  # type: ignore[assignment]
            downloads._probe_python = real_probe  # type: ignore[assignment]


if __name__ == "__main__":
    unittest.main(verbosity=2)
