#!/usr/bin/env python3
"""Merge engine paths into ``workspace/settings.json``.

Called by ``scripts/setup_macos.sh``, ``scripts/setup_windows.ps1`` and
``scripts/dev_run_macos.sh`` so the app does not have to rely on path
auto-detection (which differs between distribution layouts and dev machines).

Rules:
* Only stdlib, so any Python 3.8+ interpreter can run it.
* Existing values that still point at an existing file/directory are kept
  unless ``--overwrite`` is given.  This keeps a developer machine's
  ``../envs/uvr`` settings intact when ``setup_macos.sh --skip-engines`` runs.
* Values that no longer exist are cleared and, when a new valid value is
  supplied, replaced.
* ``MUSIC_COVER_DATA`` is honoured the same way as ``backend/config.py``.

Usage:
    python scripts/configure_settings.py \
        --uvr-python /abs/engines/uvr-venv/bin/python \
        --rvc-dir /abs/engines/Applio \
        --rvc-python /abs/engines/Applio/.venv/bin/python \
        --uvr-models-dir /abs/workspace/models/uvr \
        --rvc-models-dir /abs/workspace/models/rvc \
        --ffmpeg /opt/homebrew/bin/ffmpeg
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEYS = ("uvr_python", "rvc_dir", "rvc_python", "uvr_models_dir", "rvc_models_dir", "ffmpeg")
DIR_KEYS = {"rvc_dir", "uvr_models_dir", "rvc_models_dir"}


def workspace_dir() -> Path:
    env = os.environ.get("MUSIC_COVER_DATA")
    if env:
        return Path(env).expanduser().resolve()
    return (ROOT / "workspace").resolve()


def is_valid(key: str, value: str) -> bool:
    if not value:
        return False
    p = Path(value).expanduser()
    if not p.is_absolute():
        # Old relative entries are interpreted relative to the repo root,
        # which is also the app's working directory when launched by scripts.
        p = ROOT / p
    return p.is_dir() if key in DIR_KEYS else p.is_file()


def load_current(path: Path) -> dict:
    data = {k: "" for k in KEYS}
    if not path.is_file():
        return data
    try:
        disk = json.loads(path.read_text("utf-8"))
    except Exception as exc:  # noqa: BLE001
        print(f"[settings] 警告：{path} 解析失败（{exc}），忽略旧内容", file=sys.stderr)
        return data
    if not isinstance(disk, dict):
        return data
    # 安装器只管理引擎路径，保留语言等应用设置。
    data.update({key: value for key, value in disk.items() if key not in KEYS})
    for key in KEYS:
        if isinstance(disk.get(key), str):
            data[key] = disk[key]
    return data


def norm(key: str, raw: str) -> str:
    """Absolute path *without* resolving symlinks.

    Venv interpreters (``engines/uvr-venv/bin/python``) are usually symlinks to
    the base CPython.  Resolving them would point the app at the base
    interpreter, which does not see the venv's site-packages, so keep the
    venv path exactly as given.
    """
    raw = raw.strip()
    if not raw:
        return ""
    p = Path(raw).expanduser()
    if not p.is_absolute():
        p = ROOT / p
    return os.path.abspath(str(p))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Merge engine paths into workspace/settings.json")
    for key in KEYS:
        ap.add_argument("--" + key.replace("_", "-"), default="", metavar="PATH")
    ap.add_argument("--overwrite", action="store_true", help="覆盖已存在且仍有效的旧值")
    ap.add_argument("--print-only", action="store_true", help="只打印结果，不写文件")
    args = ap.parse_args(argv)

    ws = workspace_dir()
    for sub in ("", "models/uvr", "models/rvc"):
        (ws / sub).mkdir(parents=True, exist_ok=True)
    settings_file = ws / "settings.json"

    current = load_current(settings_file)
    for key in KEYS:
        if current[key] and not is_valid(key, current[key]):
            print(f"[settings] 清除失效项 {key} = {current[key]}")
            current[key] = ""

    for key in KEYS:
        raw = getattr(args, key)
        if not raw:
            continue
        new = norm(key, raw)
        if not is_valid(key, new):
            print(f"[settings] 跳过不存在的路径 --{key.replace('_', '-')} = {raw}", file=sys.stderr)
            continue
        old = current[key]
        if old and old != new and not args.overwrite:
            print(f"[settings] 保留已有有效配置 {key} = {old}（加 --overwrite 可改为 {new}）")
            continue
        current[key] = new

    if not args.print_only:
        tmp = settings_file.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(current, indent=2, ensure_ascii=False) + "\n", "utf-8")
        os.replace(tmp, settings_file)

    print(f"[settings] {'（未写入）' if args.print_only else '已写入'} {settings_file}")
    for key in KEYS:
        print(f"  {key} = {current[key] or '(留空，由应用自动探测)'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
