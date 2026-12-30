"""Offline multi-speaker diarization for MusicCover Studio (sherpa-onnx).

Public API used by ``separation.py`` and ``downloads.py``:

- ``is_available()``          -> True when sherpa_onnx is importable AND models are present
- ``deps()``                  -> missing model downloads (see docs/CONTRACT.md §6)
- ``split_speakers(wav, out)``-> aligned per-speaker WAVs (+ optional chorus WAV)
- ``to_mono_16k(src, dst)``   -> ffmpeg helper (mono 16 kHz 16-bit WAV)

Design notes
------------
* ``sherpa_onnx`` / ``numpy`` / ``torch`` are imported lazily inside functions so
  the bridge can start even on a machine without the diarization stack.
* Diarization runs on a mono 16 kHz copy; the actual stems are cut from a mono
  44.1 kHz copy of the *same* input so sample alignment is exact.
* Speaker stems contain only that speaker's solo regions; the chorus stem
  contains regions where two or more speakers overlap.  Therefore
  ``sum(speaker tracks) + chorus == original`` sample-for-sample on every
  active region (no double counting, no weighting needed).
* All outputs are 44.1 kHz mono 16-bit PCM WAV, all the same length as the
  input (silence is preserved where appropriate).
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

from . import config

# --------------------------------------------------------------------------- model layout
SEG_DIRNAME = "segmentation"
SEG_ARCHIVE_DIR = "sherpa-onnx-pyannote-segmentation-3-0"
SEG_MODEL_FILENAME = "model.onnx"
EMBED_FILENAME = "3dspeaker_speech_campplus_sv_zh-cn_16k-common.onnx"

_GITHUB_SEG_TAR = (
    "https://github.com/k2-fsa/sherpa-onnx/releases/download/"
    "speaker-segmentation-models/sherpa-onnx-pyannote-segmentation-3-0.tar.bz2"
)
_GITHUB_EMBED = (
    "https://github.com/k2-fsa/sherpa-onnx/releases/download/"
    "speaker-recongition-models/3dspeaker_speech_campplus_sv_zh-cn_16k-common.onnx"
)
_HF_EMBED = (
    "https://huggingface.co/csukuangfj/speaker-embedding-models/resolve/main/"
    "3dspeaker_speech_campplus_sv_zh-cn_16k-common.onnx"
)

# Mirrors first (hf-mirror / GitHub proxies), official sources last.
SEG_URLS = [
    "https://gh-proxy.com/" + _GITHUB_SEG_TAR,
    "https://ghproxy.net/" + _GITHUB_SEG_TAR,
    _GITHUB_SEG_TAR,
]
EMBED_URLS = [
    "https://hf-mirror.com/csukuangfj/speaker-embedding-models/resolve/main/"
    "3dspeaker_speech_campplus_sv_zh-cn_16k-common.onnx",
    "https://gh-proxy.com/" + _GITHUB_EMBED,
    "https://ghproxy.net/" + _GITHUB_EMBED,
    _HF_EMBED,
    _GITHUB_EMBED,
]

# 16 kHz model inputs; stems are cut at 44.1 kHz.
MODEL_SR = 16000
OUTPUT_SR = 44100
SPEAKER_LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# FastClustering cosine-similarity threshold.  Singing voices are far more
# variable than speech, so sherpa's speech default (0.5) over-segments duets:
# PM measured 4 speakers for 2 alternating singers, and only ~0.75+ merged
# them correctly.  Local sweep (0.65 / 0.70 / 0.72 / 0.75 / 0.80) on 6 clips:
#   single singer 12 s / 60 s   -> 1 speaker at every threshold
#   two singers 30 s            -> 2 speakers
#   alternating A/B/A/B 70 s    -> 2 speakers (4 at threshold 0.5)
#   100 s with two overlaps     -> 2 speakers + chorus (~10 s detected)
# Default is therefore 0.75; override with MUSIC_COVER_DIAR_THRESHOLD or
# ``split_speakers(..., threshold=...)``.
CLUSTER_THRESHOLD = 0.75
CLUSTER_THRESHOLD_ENV = "MUSIC_COVER_DIAR_THRESHOLD"


def _default_threshold() -> float:
    raw = os.environ.get(CLUSTER_THRESHOLD_ENV)
    if raw:
        try:
            val = float(raw)
            if 0.0 < val < 1.0:
                return val
        except ValueError:
            pass
    return CLUSTER_THRESHOLD


# --------------------------------------------------------------------------- paths / models
def models_dir() -> Path:
    """Directory where the sherpa-onnx diarization models live."""
    return config.WORKSPACE / "models" / "diarization"


def _seg_dir() -> Path:
    return models_dir() / SEG_DIRNAME


def _embed_file() -> Path:
    return models_dir() / EMBED_FILENAME


def _nonempty(path: Path) -> bool:
    try:
        return path.is_file() and path.stat().st_size > 0
    except OSError:
        return False


def _seg_model_path(directory: Path | None = None) -> Path | None:
    """Locate the pyannote segmentation model, tolerating archive layouts."""
    d = directory if directory is not None else _seg_dir()
    if not d.is_dir():
        return None
    candidates = [
        d / SEG_MODEL_FILENAME,
        d / SEG_ARCHIVE_DIR / SEG_MODEL_FILENAME,
    ]
    try:
        candidates += sorted(d.rglob(SEG_MODEL_FILENAME))
    except OSError:
        pass
    seen: set[Path] = set()
    for cand in candidates:
        try:
            resolved = cand.resolve()
        except OSError:
            continue
        if resolved in seen:
            continue
        seen.add(resolved)
        if _nonempty(resolved):
            return resolved
    return None


def _embed_model_path() -> Path | None:
    p = _embed_file()
    return p.resolve() if _nonempty(p) else None


def resolve_models() -> tuple[Path | None, Path | None]:
    """Return ``(segmentation_model, embedding_model)`` or ``(None, None)``."""
    return _seg_model_path(), _embed_model_path()


def is_available() -> bool:
    """True when sherpa-onnx and both models are usable (never raises)."""
    try:
        import sherpa_onnx  # noqa: F401
    except Exception:
        return False
    seg, emb = resolve_models()
    return bool(seg and emb)


def unavailable_reason() -> str:
    """Human readable explanation for ``is_available() == False`` ('' if available)."""
    try:
        import sherpa_onnx  # noqa: F401
    except Exception:
        return "未安装 sherpa-onnx（多人声分离不可用）"
    seg, emb = resolve_models()
    missing = []
    if not seg:
        missing.append("说话人分割模型")
    if not emb:
        missing.append("说话人声纹模型")
    if missing:
        return "缺少多人声分离模型（" + "、".join(missing) + "），请在设置页一键下载"
    return ""


def deps() -> list[dict]:
    """Missing diarization model downloads (empty list when everything is present)."""
    out: list[dict] = []
    if _seg_model_path() is None:
        out.append(
            {
                "id": "diarization.segmentation",
                "label": "多人声分离 · Pyannote 说话人分割模型",
                "module": "diarization",
                "filename": f"{SEG_DIRNAME}/{SEG_ARCHIVE_DIR}/{SEG_MODEL_FILENAME}",
                "dest": str(_seg_dir()),
                "urls": list(SEG_URLS),
                "kind": "tar.bz2",
                "marker": f"{SEG_ARCHIVE_DIR}/{SEG_MODEL_FILENAME}",
                "size_mb": 7,
            }
        )
    if _embed_model_path() is None:
        out.append(
            {
                "id": "diarization.embedding",
                "label": "多人声分离 · 3D-Speaker 声纹模型",
                "module": "diarization",
                "filename": EMBED_FILENAME,
                "dest": str(_embed_file()),
                "urls": list(EMBED_URLS),
                "kind": "file",
                "size_mb": 28,
            }
        )
    return out


# --------------------------------------------------------------------------- audio helpers
def _ffmpeg() -> str:
    try:
        ff = config.resolved_settings().get("ffmpeg") or ""
    except Exception:
        ff = ""
    return ff or shutil.which("ffmpeg") or "ffmpeg"


def _run_ffmpeg(args: list[str], timeout: float = 600.0) -> None:
    cmd = [_ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", *args]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError as exc:
        raise RuntimeError("缺少 ffmpeg，无法处理音频（请在设置页检查 ffmpeg 路径）") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("音频格式转换超时（ffmpeg）") from exc
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()[-400:]
        raise RuntimeError(f"音频格式转换失败（ffmpeg）：{detail}")


def _to_mono_wav(src: str | Path, dst: str | Path, sample_rate: int) -> Path:
    src = Path(src)
    dst = Path(dst)
    if not src.is_file():
        raise RuntimeError(f"音频文件不存在：{src}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    _run_ffmpeg(
        ["-i", str(src), "-vn", "-ac", "1", "-ar", str(sample_rate), "-c:a", "pcm_s16le", str(dst)]
    )
    if not _nonempty(dst):
        raise RuntimeError(f"音频转换失败：未生成 {dst}")
    return dst


def to_mono_16k(src: str | Path, dst: str | Path | None = None) -> Path:
    """Convert any audio file to mono 16 kHz 16-bit WAV (for sherpa-onnx).

    When ``dst`` is omitted a temporary file is created (caller may delete it);
    the returned path is always a ``Path``.
    """
    if dst is None:
        fd, tmp = tempfile.mkstemp(prefix="diar16k_", suffix=".wav")
        os.close(fd)
        dst = Path(tmp)
    return _to_mono_wav(src, dst, MODEL_SR)


def to_mono_44k(src: str | Path, dst: str | Path | None = None) -> Path:
    """Convert any audio file to mono 44.1 kHz 16-bit WAV (stem output format)."""
    if dst is None:
        fd, tmp = tempfile.mkstemp(prefix="diar44k_", suffix=".wav")
        os.close(fd)
        dst = Path(tmp)
    return _to_mono_wav(src, dst, OUTPUT_SR)


def _read_wav_int16(path: str | Path) -> tuple["object", int]:
    """Read a 16-bit PCM WAV -> (1-D int16 numpy array, sample_rate)."""
    import numpy as np

    with wave.open(str(path), "rb") as w:
        channels = w.getnchannels()
        width = w.getsampwidth()
        sr = w.getframerate()
        frames = w.readframes(w.getnframes())
    if width != 2:
        raise RuntimeError(f"内部音频格式错误：期望 16-bit PCM，实际 {width * 8}-bit")
    data = np.frombuffer(frames, dtype="<i2")
    if channels > 1:
        data = data.reshape(-1, channels).mean(axis=1).astype("<i2")
    return np.ascontiguousarray(data), int(sr)


def _write_wav_int16(path: str | Path, data: "object", sr: int = OUTPUT_SR) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = data.astype("<i2", copy=False).tobytes()
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(int(sr))
        w.writeframes(raw)
    return path


# --------------------------------------------------------------------------- timeline logic
def _speaker_label(index: int) -> str:
    if 0 <= index < len(SPEAKER_LETTERS):
        return f"人声 {SPEAKER_LETTERS[index]}"
    return f"人声 {index + 1}"


def _filter_segments(segments: list[tuple[float, float, int]]) -> list[tuple[float, float, int]]:
    """Drop clicks / vanishingly short speakers, sort by time, merge adjacent same-speaker runs."""
    total_by: dict[int, float] = {}
    for start, end, spk in segments:
        if end > start:
            total_by[spk] = total_by.get(spk, 0.0) + (end - start)
    total = sum(total_by.values())
    if total <= 0:
        return []
    keep = {
        spk
        for spk, dur in total_by.items()
        if dur >= min(0.8, total * 0.5) and dur >= total * 0.03
    }
    cleaned = sorted(
        ((max(0.0, s), e, spk) for s, e, spk in segments if spk in keep and e > s),
        key=lambda x: (x[0], x[1], x[2]),
    )
    # Merge consecutive runs of the same speaker (no other speaker in between).
    merged: list[tuple[float, float, int]] = []
    for start, end, spk in cleaned:
        if merged and merged[-1][2] == spk and start <= merged[-1][1] + 0.08:
            prev_s, prev_e, _ = merged[-1]
            merged[-1] = (prev_s, max(prev_e, end), spk)
        else:
            merged.append((start, end, spk))
    return merged


def _order_speakers(segments: list[tuple[float, float, int]]) -> list[int]:
    """Speaker ids ordered by first appearance (A = first heard)."""
    order: list[int] = []
    for start, _end, spk in sorted(segments, key=lambda x: (x[0], x[1])):
        if spk not in order:
            order.append(spk)
    return order


def _build_track_masks(
    segments: list[tuple[float, float, int]], n_samples: int, sr: int = OUTPUT_SR
) -> dict:
    """Turn time-stamped segments into boolean sample masks.

    Returns ``{"speakers": [spk...], "solo": {spk: mask}, "overlap": mask}`` where
    ``solo`` contains samples where exactly one speaker is active and ``overlap``
    contains samples where two or more speakers are active.  ``solo`` and
    ``overlap`` are pairwise disjoint, so tracks cut with them never double-count.
    """
    import numpy as np

    speakers: list[int] = []
    masks: dict[int, "np.ndarray"] = {}
    for start, end, spk in segments:
        if spk not in masks:
            speakers.append(spk)
            masks[spk] = np.zeros(n_samples, dtype=bool)
        a = int(round(float(start) * sr))
        b = int(round(float(end) * sr))
        a = max(0, min(n_samples, a))
        b = max(0, min(n_samples, b))
        if b > a:
            masks[spk][a:b] = True
    if not speakers:
        return {"speakers": [], "solo": {}, "overlap": np.zeros(n_samples, dtype=bool)}
    active = np.zeros(n_samples, dtype=np.int16)
    for spk in speakers:
        active += masks[spk].astype(np.int16)
    overlap = active >= 2
    solo = {spk: (masks[spk] & (active == 1)) for spk in speakers}
    return {"speakers": speakers, "solo": solo, "overlap": overlap}


def _build_config(sherpa_onnx, seg_model: Path, embed_model: Path, threshold: float | None = None):
    """Build OfflineSpeakerDiarizationConfig (tuned for singing voices, CPU)."""
    threads = max(1, min(4, os.cpu_count() or 2))
    thr = _default_threshold() if threshold is None else float(threshold)
    return sherpa_onnx.OfflineSpeakerDiarizationConfig(
        segmentation=sherpa_onnx.OfflineSpeakerSegmentationModelConfig(
            pyannote=sherpa_onnx.OfflineSpeakerSegmentationPyannoteModelConfig(
                model=str(seg_model),
            ),
            num_threads=threads,
            provider="cpu",
            debug=False,
        ),
        embedding=sherpa_onnx.SpeakerEmbeddingExtractorConfig(
            model=str(embed_model),
            num_threads=threads,
            provider="cpu",
            debug=False,
        ),
        clustering=sherpa_onnx.FastClusteringConfig(
            num_clusters=-1,
            threshold=thr,
        ),
        min_duration_on=0.3,
        min_duration_off=0.5,
    )


def _result_segments(result) -> list[tuple[float, float, int]]:
    """Extract ``(start, end, speaker)`` tuples from a sherpa-onnx result."""
    if result is None:
        return []
    if hasattr(result, "sort_by_start_time"):
        raw = result.sort_by_start_time()
    elif hasattr(result, "sort_by_speaker"):
        raw = result.sort_by_speaker()
    else:
        raw = result
    out: list[tuple[float, float, int]] = []
    for seg in raw:
        try:
            start = float(getattr(seg, "start", None) if hasattr(seg, "start") else seg[0])
            end = float(getattr(seg, "end", None) if hasattr(seg, "end") else seg[1])
            spk = int(getattr(seg, "speaker", None) if hasattr(seg, "speaker") else seg[2])
        except (TypeError, ValueError, IndexError):
            continue
        if end > start:
            out.append((start, end, spk))
    return out


def _run_diarizer(
    sherpa_onnx,
    audio,
    seg_model: Path,
    embed_model: Path,
    threshold: float | None = None,
):
    """Create the offline diarizer and process 16 kHz float32 samples."""
    config_obj = _build_config(sherpa_onnx, seg_model, embed_model, threshold)
    diarizer = sherpa_onnx.OfflineSpeakerDiarization(config_obj)
    sr = int(getattr(diarizer, "sample_rate", MODEL_SR) or MODEL_SR)
    if sr != MODEL_SR:
        raise RuntimeError(f"多人声分离模型采样率异常：{sr}（期望 {MODEL_SR}）")
    try:
        return diarizer.process(audio)
    except TypeError:
        return diarizer.process(audio, callback=None)


# --------------------------------------------------------------------------- public entry
def split_speakers(
    wav_path: str | Path,
    out_dir: str | Path,
    job=None,
    *,
    threshold: float | None = None,
) -> dict:
    """Split a vocal recording into aligned per-speaker stems (+ optional chorus).

    Parameters
    ----------
    wav_path:
        Any audio file (usually the cleaned mono 44.1 kHz vocal stem).
    out_dir:
        Directory where ``speaker_A.wav``, ``speaker_B.wav``, ... and (only when
        there is actual overlap) ``chorus.wav`` are written.  Created if missing.
    job:
        Optional job-like object used for ``report()`` / ``log()`` progress.
    threshold:
        Optional FastClustering cosine-similarity threshold override (0-1).
        Higher merges more aggressively (fewer speakers); default is
        ``CLUSTER_THRESHOLD`` (0.72), tuned for singing voices.

    Returns
    -------
    ``{"speakers": [{"label", "path", "duration"}], "chorus": path|None,
       "num_speakers": n}``
    All paths are absolute strings.  With only one detected speaker a single
    ``speaker_A.wav`` containing the whole track is returned (``num_speakers=1``);
    with none, ``speakers=[]`` and ``num_speakers=0``.
    """

    def _log(message: str) -> None:
        if job is not None:
            try:
                job.log(message)
            except Exception:
                pass

    def _report(progress: float | None = None, message: str | None = None) -> None:
        if job is not None:
            try:
                job.report(progress=progress, stage="多人声分离", message=message)
            except Exception:
                pass

    src = Path(wav_path)
    out = Path(out_dir)
    if not src.is_file():
        raise RuntimeError(f"多人声分离失败：音频文件不存在：{src}")

    seg_model, embed_model = resolve_models()
    if seg_model is None or embed_model is None:
        raise RuntimeError("多人声分离不可用：" + (unavailable_reason() or "缺少模型，请在设置页下载"))
    try:
        import numpy as np
        import sherpa_onnx
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(f"多人声分离不可用：未安装 sherpa-onnx（{exc}）") from exc

    out.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="diar_"))
    try:
        _report(progress=5, message="准备音频（16 kHz 单声道）")
        in16 = _to_mono_wav(src, tmp / "in16k.wav", MODEL_SR)
        in44 = _to_mono_wav(src, tmp / "in44k.wav", OUTPUT_SR)
        samples16, _sr16 = _read_wav_int16(in16)
        src44, sr44 = _read_wav_int16(in44)
        n44 = int(src44.shape[0])
        duration = round(n44 / float(sr44), 3) if sr44 else 0.0
        if samples16.size == 0 or n44 == 0:
            _log("多人声分离：输入音频为空")
            return {"speakers": [], "chorus": None, "num_speakers": 0}

        _report(progress=20, message="加载说话人分离模型")
        _log(
            f"多人声分离：模型={seg_model.name} + {embed_model.name}，"
            f"输入 {duration:.2f}s / {sr44} Hz"
        )
        audio = samples16.astype("float32") / 32768.0

        _report(progress=35, message="分析说话人（可能耗时数十秒）")
        result = _run_diarizer(sherpa_onnx, audio, seg_model, embed_model, threshold)
        raw_segments = _result_segments(result)
        segments = _filter_segments(raw_segments)
        _log(f"说话人分离：原始 {len(raw_segments)} 段 → 有效 {len(segments)} 段")

        order = _order_speakers(segments)
        if not order:
            _log("说话人分离：未检测到有效语音片段")
            _report(progress=100, message="未检测到说话人")
            return {"speakers": [], "chorus": None, "num_speakers": 0}

        _report(progress=75, message=f"检测到 {len(order)} 位说话人，生成音轨")
        if len(order) == 1:
            # Single speaker: keep the entire original track so nothing is lost
            # (the pipeline usually falls back to its own vocals stem in this case).
            solo_path = out / "speaker_A.wav"
            _write_wav_int16(solo_path, src44, sr44)
            total = sum(e - s for s, e, _spk in segments)
            _log(f"说话人分离：仅 1 位说话人（有效语音 {total:.2f}s），输出整轨 speaker_A.wav")
            _report(progress=100, message="仅 1 位说话人")
            return {
                "speakers": [
                    {"label": _speaker_label(0), "path": str(solo_path.resolve()), "duration": duration}
                ],
                "chorus": None,
                "num_speakers": 1,
            }

        masks = _build_track_masks(segments, n44, sr44)
        speakers_out: list[dict] = []
        for i, spk in enumerate(order):
            letter = SPEAKER_LETTERS[i] if i < len(SPEAKER_LETTERS) else str(i + 1)
            mask = masks["solo"][spk]
            track = np.where(mask, src44, 0).astype("<i2")
            path = out / f"speaker_{letter}.wav"
            _write_wav_int16(path, track, sr44)
            active = float(mask.sum()) / float(sr44)
            speakers_out.append(
                {"label": _speaker_label(i), "path": str(path.resolve()), "duration": duration}
            )
            _log(f"  {_speaker_label(i)}：solo {active:.2f}s → {path.name}")

        chorus_path: str | None = None
        overlap = masks["overlap"]
        overlap_seconds = float(overlap.sum()) / float(sr44)
        if overlap_seconds >= 0.1:
            chorus = np.where(overlap, src44, 0).astype("<i2")
            cp = out / "chorus.wav"
            _write_wav_int16(cp, chorus, sr44)
            chorus_path = str(cp.resolve())
            _log(f"  合唱/重叠：{overlap_seconds:.2f}s → {cp.name}")
        else:
            _log("  合唱/重叠：无（未生成 chorus 轨）")

        _report(progress=100, message=f"检测到 {len(order)} 位说话人")
        return {
            "speakers": speakers_out,
            "chorus": chorus_path,
            "num_speakers": len(speakers_out),
        }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


__all__ = [
    "MODEL_SR",
    "OUTPUT_SR",
    "deps",
    "is_available",
    "models_dir",
    "resolve_models",
    "split_speakers",
    "to_mono_16k",
    "to_mono_44k",
    "unavailable_reason",
]
