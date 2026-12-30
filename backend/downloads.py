"""Dependency detection + one-click download of missing models.

v0.2.3 (issue #1) download hardening:
* ``_download_to`` retries failed transfers (default 4 attempts: first + 3 retries,
  backoff 0.5/1/2 s, 60 s socket timeout), resumes from a ``<dest>.part`` file over
  HTTP Range (206 append / 200 overwrite), validates Content-Length / final size,
  keeps the ``.part`` (valid prefix) on failure for the next attempt/run, and logs
  every retry/resume/failure with its source.
* ``download_missing`` tries *all* URLs of each required dependency (hf-mirror once,
  then ModelScope / HuggingFace up to 2 attempts each), skips ``optional`` entries
  (optional RVC ``swift.onnx`` is never required), keeps going after a failed
  dependency and finally reports the failed labels.
"""
from __future__ import annotations

import json
import os
import subprocess
import tarfile
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

from . import config

UVR_MODEL_FILES = {
    "hq3": "UVR-MDX-NET-Inst_HQ_3.onnx",
    "kim": "Kim_Vocal_2.onnx",
    "karaoke": "5_HP-Karaoke-UVR.pth",
    "dereverb": "UVR-DeEcho-DeReverb.pth",
    "denoise": "UVR-DeNoise.pth",
}
UVR_AUX_FILES = ["download_checks.json", "vr_model_data.json", "mdx_model_data.json"]

RVC_PRETRAINED = {
    "contentvec": ["embedders/contentvec/pytorch_model.bin", "embedders/contentvec/config.json"],
    "rmvpe": ["predictors/rmvpe.pt"],
    "fcpe": ["predictors/fcpe.pt"],
    "swift": ["predictors/swift.onnx"],
    "f0G40k": ["pretraineds/hifi-gan/f0G40k.pth"],
    "f0D40k": ["pretraineds/hifi-gan/f0D40k.pth"],
}
#: Optional pretrained keys: kept in engine status (``pretraineds``) so users can
#: see whether swift.onnx exists, but they are **never** required downloads and do
#: not make the RVC engine "incomplete" (the app does not use swift; issue #1).
RVC_OPTIONAL_PRETRAINED = {"swift"}

#: ``_download_to`` defaults (v0.2.3 issue #1): first attempt + 3 retries with
#: exponential-ish backoff 0.5/1/2 s; 60 s socket timeout per attempt.
DOWNLOAD_RETRIES = 3
DOWNLOAD_TIMEOUT = 60.0
DOWNLOAD_BACKOFF = (0.5, 1.0, 2.0)

_probe_cache: dict[tuple[str, str], tuple[float, bool]] = {}


def invalidate_cache() -> None:
    _probe_cache.clear()


def _probe_python(python: str, module: str, ttl: float = 8.0) -> bool:
    key = (python, module)
    now = time.time()
    hit = _probe_cache.get(key)
    if hit and now - hit[0] < ttl:
        return hit[1]
    ok = False
    if python and Path(python).is_file():
        try:
            proc = subprocess.run(
                [python, "-c", f"import {module}"],
                capture_output=True, timeout=30, env=config.python_env(),
            )
            ok = proc.returncode == 0
        except Exception:
            ok = False
    _probe_cache[key] = (now, ok)
    return ok


def _module_ok_here(module: str) -> bool:
    try:
        __import__(module)
        return True
    except Exception:
        return False


def engine_status() -> dict:
    s = config.resolved_settings()
    uvr_python = s.get("uvr_python") or ""
    uvr_models_dir = Path(s.get("uvr_models_dir") or "")
    uvr_ok = bool(uvr_python) and _probe_python(uvr_python, "audio_separator")
    uvr_models = {}
    for alias, fname in UVR_MODEL_FILES.items():
        uvr_models[alias] = (uvr_models_dir / fname).is_file()
    aux_ok = all((uvr_models_dir / f).is_file() for f in UVR_AUX_FILES)
    uvr_msg = ""
    if not uvr_ok:
        uvr_msg = "未找到 UVR 环境（需要安装 audio-separator）"
    elif not aux_ok:
        uvr_msg = "UVR 模型索引文件缺失，可在设置页一键下载"

    rvc_dir = Path(s.get("rvc_dir") or "")
    rvc_python = s.get("rvc_python") or ""
    rvc_ok = bool(rvc_dir) and (rvc_dir / "core.py").is_file() and bool(rvc_python) and Path(rvc_python).is_file()
    pre = {}
    for key, rels in RVC_PRETRAINED.items():
        pre[key] = all((rvc_dir / "rvc" / "models" / rel).is_file() for rel in rels)
    rvc_msg = "" if rvc_ok else "未找到 RVC（Applio）环境"
    # Optional entries (swift.onnx) stay visible in ``pretraineds`` but do not make
    # the engine incomplete (issue #1 / CONTRACT_V2 §10.3).
    required_pre = {k: v for k, v in pre.items() if k not in RVC_OPTIONAL_PRETRAINED}
    if rvc_ok and not all(required_pre.values()):
        rvc_msg = "RVC 预训练资源不完整，可在设置页一键下载"

    try:
        diar_mod = __import__(f"{__package__}.diarization", fromlist=["is_available"])
        diar_ok = bool(diar_mod.is_available())
        if diar_ok:
            diar_msg = ""
        elif _module_ok_here("sherpa_onnx"):
            reason = ""
            try:
                reason = diar_mod.unavailable_reason()
            except Exception:
                pass
            diar_msg = reason or "多人声分离模型未就绪（可在设置页一键下载）"
        else:
            diar_msg = "未安装 sherpa-onnx（多人声分离不可用）"
    except Exception:
        diar_ok, diar_msg = False, "多人声分离模块不可用"

    return {
        "uvr": {"ok": uvr_ok, "python": uvr_python, "message": uvr_msg, "models": uvr_models, "aux": aux_ok},
        "rvc": {"ok": rvc_ok, "dir": str(rvc_dir), "python": rvc_python, "message": rvc_msg, "pretraineds": pre},
        "diarization": {"ok": diar_ok, "message": diar_msg},
    }


def _load_modules():
    mods = []
    for name in ("separation", "rvc", "diarization"):
        try:
            mod = __import__(f"{__package__}.{name}", fromlist=["deps"])
            if hasattr(mod, "deps"):
                mods.append(mod)
        except Exception:
            pass
    return mods


def missing_deps() -> list[dict]:
    out: list[dict] = []
    for mod in _load_modules():
        try:
            for dep in mod.deps() or []:
                out.append(dep)
        except Exception:
            pass
    return out


def _url_source(url: str) -> str:
    """Human-readable download source for logs (hf-mirror / ModelScope / HF / host)."""
    try:
        host = (urllib.parse.urlparse(str(url)).hostname or "").lower()
    except Exception:  # noqa: BLE001
        host = ""
    raw = str(url).lower()
    if "hf-mirror" in host or "hf-mirror" in raw:
        return "hf-mirror 国内镜像"
    if "modelscope" in host or "modelscope" in raw:
        return "ModelScope 国内镜像"
    if "huggingface.co" in host or "huggingface.co" in raw:
        return "HuggingFace 官方"
    return host or "其他来源"


def _is_hf_mirror(url: str) -> bool:
    try:
        host = (urllib.parse.urlparse(str(url)).hostname or "").lower()
    except Exception:  # noqa: BLE001
        host = ""
    return "hf-mirror" in host


def _url_attempt_retries(url: str) -> int:
    """Retry budget for one alternative URL in ``download_missing``.

    hf-mirror is tried **once** (the Xet redirect can stall for a long time in
    mainland China); ModelScope / HuggingFace get 2 attempts each.  Direct callers
    of ``_download_to`` still default to 3 retries (4 attempts).
    """
    return 0 if _is_hf_mirror(url) else 1


def _read_part_meta(meta_path: Path) -> dict | None:
    try:
        data = json.loads(meta_path.read_text("utf-8"))
        return data if isinstance(data, dict) else None
    except Exception:  # noqa: BLE001
        return None


def _write_part_meta(meta_path: Path, url: str, total: int) -> None:
    try:
        meta_path.write_text(
            json.dumps({"url": str(url), "total": int(total or 0)}, ensure_ascii=False), "utf-8"
        )
    except OSError:
        pass


def _int_header(value: object) -> int | None:
    try:
        if value is None or str(value).strip() == "":
            return None
        n = int(str(value).strip())
        return n if n >= 0 else None
    except (TypeError, ValueError):
        return None


def _parse_content_range(value: object) -> tuple[int | None, int | None]:
    """Parse ``Content-Range: bytes <start>-<end>/<total>`` → ``(start, total)``."""
    raw = str(value or "").strip()
    if not raw.lower().startswith("bytes "):
        return None, None
    body = raw[6:].strip()
    try:
        rng, _sep, total_s = body.partition("/")
        start_s = rng.split("-")[0].strip()
        start = int(start_s)
        total = None if total_s.strip() in ("", "*") else int(total_s.strip())
        return start, total
    except (TypeError, ValueError):
        return None, None


def _download_to(
    url: str,
    dest: Path,
    job,
    label: str,
    size_hint: float = 0,
    *,
    retries: int | None = None,
    timeout: float | None = None,
    backoff: tuple[float, ...] | None = None,
) -> bool:
    """Download ``url`` to ``dest`` with retries + HTTP Range resume (issue #1).

    * ``retries`` defaults to 3 (4 attempts total) with backoff 0.5/1/2 s; ``timeout``
      defaults to 60 s per attempt.  ``download_missing`` passes smaller budgets
      (hf-mirror 0 retries, other mirrors 1) so alternative sources are tried fast.
    * Resume: a ``<dest>.part`` file is reused only for the **same URL** (metadata in
      ``<dest>.part.json`` holds the URL and expected total); a ``Range: bytes=<n>-``
      request is sent.  A ``206`` response is appended after verifying the
      Content-Range start/total; a ``200`` (server ignores Range) overwrites the
      partial file.  A ``.part`` from a *different* URL is dropped first — important
      because the ModelScope contentvec bin (189 MB) differs from the official one
      (378 MB) and must never be spliced into a partial download of the other.
    * Validation: bytes received must match ``Content-Length`` and the final file
      size must match the total from ``Content-Range`` / ``Content-Length``; empty
      results fail.  HTTP errors / disconnects / timeouts / size mismatches are
      retried.
    * On failure the valid ``.part`` prefix (+ metadata) is **kept** for the next
      attempt or a later run; on success it is atomically moved to ``dest`` and the
      ``.part`` / meta files are removed.  Every retry/resume/failure is logged with
      its source (hf-mirror / ModelScope / HuggingFace).
    """
    if retries is None:
        retries = DOWNLOAD_RETRIES
    if timeout is None:
        timeout = DOWNLOAD_TIMEOUT
    if backoff is None:
        backoff = DOWNLOAD_BACKOFF
    retries = max(0, int(retries))
    attempts = retries + 1
    backoff = tuple(float(x) for x in (backoff or ()))

    def _log(msg: str) -> None:
        try:
            job.log(msg)
        except Exception:  # noqa: BLE001
            pass

    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    meta_path = tmp.with_name(tmp.name + ".json")
    source = _url_source(url)

    for attempt in range(1, attempts + 1):
        # --- decide whether an existing .part can be resumed (same URL only)
        resume_from = 0
        if tmp.is_file() and tmp.stat().st_size > 0:
            meta = _read_part_meta(meta_path)
            if isinstance(meta, dict) and meta.get("url") == url:
                resume_from = tmp.stat().st_size
            else:
                # stale/foreign partial (e.g. other mirror with different bytes) → restart clean
                try:
                    tmp.unlink()
                except OSError:
                    pass
                try:
                    meta_path.unlink()
                except OSError:
                    pass
        if resume_from > 0:
            _log(f"断点续传 {label}：从 {resume_from / 1048576:.1f} MB 继续（来源：{source}）")
        headers = {
            "User-Agent": "MusicCoverStudio/0.2",
            "Accept-Encoding": "identity",
        }
        if resume_from > 0:
            headers["Range"] = f"bytes={resume_from}-"
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=float(timeout)) as resp:
                status = int(getattr(resp, "status", 0) or resp.getcode() or 0)
                clen = _int_header(resp.headers.get("Content-Length"))
                cr_start, cr_total = _parse_content_range(resp.headers.get("Content-Range"))
                if status == 206 and resume_from > 0:
                    if cr_start is not None and cr_start != resume_from:
                        raise RuntimeError(
                            f"续传位置不一致（请求从 {resume_from} 字节开始，服务端从 {cr_start} 开始）"
                        )
                    total = int(cr_total or (resume_from + clen if clen is not None else 0))
                    if total and resume_from >= total:
                        raise RuntimeError(f"续传位置超出文件总大小（{resume_from} >= {total}）")
                    mode, offset = "ab", resume_from
                else:
                    mode, offset = "wb", 0
                    total = int(clen or 0)
                    if resume_from > 0:
                        _log(f"{label}：服务端忽略 Range，重新完整下载（来源：{source}）")
                _write_part_meta(meta_path, url, total)
                got = 0
                last = 0.0
                with open(tmp, mode) as fh:
                    while True:
                        chunk = resp.read(1024 * 256)
                        if not chunk:
                            break
                        fh.write(chunk)
                        got += len(chunk)
                        now = time.time()
                        if now - last > 0.5:
                            last = now
                            done_mb = (offset + got) / 1048576
                            if total:
                                job.report(
                                    message=f"{label} 下载中 {done_mb:.1f}/{total / 1048576:.1f} MB（{source}）"
                                )
                            else:
                                job.report(message=f"{label} 下载中 {done_mb:.1f} MB（{source}）")
                if clen is not None and got != clen:
                    raise RuntimeError(f"下载不完整：收到 {got} 字节，Content-Length 为 {clen} 字节")
                final_size = tmp.stat().st_size if tmp.is_file() else 0
                if total:
                    if final_size != total:
                        raise RuntimeError(f"文件大小校验失败：{final_size} 字节 ≠ {total} 字节")
                elif final_size <= 0:
                    raise RuntimeError("下载结果为空文件")
            os.replace(tmp, dest)
            try:
                meta_path.unlink()
            except OSError:
                pass
            mb = dest.stat().st_size / 1048576
            resumed = "，已续传" if resume_from > 0 else ""
            _log(f"下载完成 {label}：{mb:.1f} MB（来源：{source}{resumed}）")
            return True
        except urllib.error.HTTPError as exc:
            if exc.code == 416 and tmp.is_file():
                # Range not satisfiable → the partial prefix is unusable; drop it and retry fresh
                try:
                    tmp.unlink()
                except OSError:
                    pass
                try:
                    meta_path.unlink()
                except OSError:
                    pass
                err = "HTTP 416（续传范围无效，已丢弃断点）"
            else:
                err = f"HTTP {exc.code} {exc.reason or ''}".strip()
            kept = tmp.is_file() and tmp.stat().st_size > 0
            _log(
                f"下载失败 {label}（来源：{source}，第 {attempt}/{attempts} 次）：{err}；{url}"
                + (f"；已保留断点 {tmp.stat().st_size / 1048576:.1f} MB" if kept else "")
            )
        except Exception as exc:  # noqa: BLE001 - network/timeout/size errors are retried
            kept = tmp.is_file() and tmp.stat().st_size > 0
            _log(
                f"下载失败 {label}（来源：{source}，第 {attempt}/{attempts} 次）：{type(exc).__name__}: {exc}；{url}"
                + (f"；已保留断点 {tmp.stat().st_size / 1048576:.1f} MB" if kept else "")
            )
        if attempt < attempts:
            delay = backoff[min(attempt - 1, len(backoff) - 1)] if backoff else 0.0
            _log(f"重试 {label}（{attempt + 1}/{attempts}，{delay:.1f}s 后，来源：{source}）")
            if delay > 0:
                time.sleep(delay)
    _log(f"下载失败 {label}：{attempts} 次尝试均失败（来源：{source}）")
    return False


def _extract(archive: Path, dest: Path, kind: str) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    if kind == "tar.bz2" or archive.name.endswith((".tar.bz2", ".tar.gz", ".tgz")):
        with tarfile.open(archive) as tf:
            try:
                tf.extractall(dest, filter="data")
            except TypeError:  # Python < 3.12
                tf.extractall(dest)
    elif kind == "zip" or archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as zf:
            zf.extractall(dest)


def _archive_model(dep: dict, root: Path) -> Path | None:
    """下载器与运行时按同一规则识别模型，不能用目录非空代替。"""
    if dep.get("id") == "diarization.segmentation":
        from .diarization import _seg_model_path

        return _seg_model_path(root)
    marker = root / dep["marker"]
    return marker if marker.is_file() and marker.stat().st_size else None


def _install_archive(dep: dict, url: str, job, label: str, retries: int) -> bool:
    dest = Path(dep["dest"])
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        archive = Path(tmp) / "archive"
        if not _download_to(url, archive, job, label, retries=retries):
            return False
        stage = Path(tmp) / "extracted"
        _extract(archive, stage, dep["kind"])
        if dep.get("marker"):
            model = _archive_model(dep, stage)
            if model is None or not model.resolve().is_relative_to(stage.resolve()):
                raise RuntimeError(f"压缩包缺少有效模型文件：{dep['marker']}")
            # 仅发布运行时使用的模型，保留原目录中用户已有的其他文件。
            target = dest / dep["marker"]
            target.parent.mkdir(parents=True, exist_ok=True)
            os.replace(model, target)
            return _archive_model(dep, dest) is not None
        if not any(stage.iterdir()):
            raise RuntimeError("压缩包未包含文件")
        if dest.is_dir():
            dest.rmdir()  # 仅替换空目录
        os.replace(stage, dest)
        return True


def download_missing(job) -> list[str]:
    """Download every missing required dependency; return the downloaded ids.

    v0.2.3 (issue #1): each required dep tries **all** of its URLs in order
    (hf-mirror → ModelScope → HuggingFace); optional entries (``optional: True``,
    e.g. ``rvc.swift``) are skipped and never appear in the downloaded/failed
    lists.  A failed requirement does not abort the remaining ones; the failed
    labels are summarised in a readable ``RuntimeError`` at the end.
    """
    deps = missing_deps()
    optional = [d for d in deps if d.get("optional")]
    required = [d for d in deps if not d.get("optional")]
    for dep in optional:
        label = dep.get("label", dep.get("id", "?"))
        job.log(f"跳过可选资源：{label}（不影响必需功能，可忽略）")
    if not required:
        if optional:
            job.log("所有必需依赖均已就绪（可选资源未安装，不影响使用）。")
        else:
            job.log("所有依赖均已就绪。")
        return []
    done: list[str] = []
    failed: list[str] = []
    total = len(required)
    for i, dep in enumerate(required):
        dep_id = dep.get("id", "?")
        label = dep.get("label", dep_id)
        dest = Path(dep["dest"])
        kind = dep.get("kind", "file")
        if kind == "file":
            installed = dest.is_file() and dest.stat().st_size > 0
        elif dep.get("marker"):
            installed = _archive_model(dep, dest) is not None
        else:
            installed = dest.is_dir() and any(dest.iterdir())
        if installed:
            continue
        job.report(progress=i * 100 / total, stage="下载依赖", message=f"准备下载 {label}")
        job.log(f"== 下载 {label} ==")
        ok = False
        ok_source = ""
        raw_urls = dep.get("urls", []) or []
        for raw_url in raw_urls:
            url = raw_url.get("url") if isinstance(raw_url, dict) else raw_url
            if not url:
                continue
            source = _url_source(url)
            url_retries = _url_attempt_retries(url)
            job.report(message=f"{label}：{source}")
            job.log(f"尝试 {label} ← {source}：{url}（最多 {url_retries + 1} 次）")
            if kind == "file":
                if _download_to(url, dest, job, label, retries=url_retries):
                    ok = True
                    ok_source = source
                    break
            else:
                try:
                    if _install_archive(dep, url, job, label, url_retries):
                        ok = True
                        ok_source = source
                        break
                except Exception as exc:  # noqa: BLE001
                    job.log(f"解压失败（来源：{source}）: {exc}")
        if ok:
            done.append(dep_id)
            job.log(f"完成: {label}（来源：{ok_source}）")
        else:
            failed.append(label)
            job.log(f"失败: {label}（所有来源均失败）")
        job.report(progress=(i + 1) * 100 / total)
    job.report(progress=100, stage="下载依赖", message=f"完成 {len(done)}/{total}")
    if failed:
        raise RuntimeError("以下依赖下载失败，请检查网络或代理后重试：" + "、".join(failed))
    return done


def download_deps_task(job, params: dict) -> dict:
    try:
        downloaded = download_missing(job)
    finally:
        invalidate_cache()
    return {"downloaded": downloaded}


TASKS = {"download_deps": download_deps_task}
