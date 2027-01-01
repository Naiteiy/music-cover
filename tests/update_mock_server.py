#!/usr/bin/env python3
"""Mock GitHub Releases feed for updater QA (local, no network).

Usage:
  python3 tests/update_mock_server.py [--port 8795] [--asset PATH] [--notes-file PATH]
Prints "READY <port>" after binding and serves:
  /update.json   -> release v0.2.8 with a macOS arm64 zip asset
  /current.json  -> same (use MC_UPDATE_CURRENT_VERSION=0.2.8 for "already latest")
  /missing.json  -> release v0.2.8 without a macOS arm64 asset
  /error         -> HTTP 500
  /asset.zip     -> the local update archive (digest/size match the feed)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DEFAULT_ASSET = Path('/tmp/mc-upd-feed/MusicCover.Studio-0.2.8-arm64.zip')

DEFAULT_NOTES = """# MusicCover Studio v0.2.8 更新日志（2027-01-02）

## 新增
- **应用内更新**：启动时自动检测 GitHub Release；设置页可手动检查；发现新版本会弹出强制升级提示并支持更新日志。
- 支持一键升级：下载更新包、校验 SHA-256、解压并自动替换应用后重启。

## 修复
- 修复软链 `workspace` 下导出文件「在文件夹中显示」一直报错的问题。
- 修复打包环境「复制路径」失败的问题（改用系统剪贴板）。

## 下载与校验
| 附件 | 大小（bytes） | SHA-256 |
|---|---|---|
| `MusicCover.Studio-0.2.8-arm64.zip` | {size} | `{sha}` |

> 升级完成后应用会自动重启。
"""


def _digest(path: Path) -> tuple[str, int]:
    h = hashlib.sha256()
    size = 0
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
            size += len(chunk)
    return h.hexdigest(), size


def build_routes(asset: Path, notes_file: Path | None = None) -> dict:
    sha, size = _digest(asset)
    notes = notes_file.read_text('utf-8') if notes_file and notes_file.is_file() else DEFAULT_NOTES.format(size=size, sha=sha)
    base = {
        'tag_name': 'v0.2.8',
        'name': 'MusicCover Studio v0.2.8',
        'body': notes,
        'html_url': 'https://github.com/Naiteiy/music-cover/releases/tag/v0.2.8',
        'published_at': '2027-01-02T00:00:00Z',
        'prerelease': False,
        'draft': False,
    }
    return {'sha': sha, 'size': size, 'base': base, 'asset_path': str(asset)}


def make_handler(routes: dict):
    state = {'port': 0}

    class Handler(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'

        def log_message(self, fmt, *args):
            pass

        def _json(self, obj, code=200):
            data = json.dumps(obj, ensure_ascii=False).encode('utf-8')
            self.send_response(code)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _asset(self):
            port = state['port']
            return {
                'id': 1001,
                'name': 'MusicCover.Studio-0.2.8-arm64.zip',
                'size': routes['size'],
                'digest': 'sha256:' + routes['sha'],
                'url': f'http://127.0.0.1:{port}/asset.zip',
                'browser_download_url': f'http://127.0.0.1:{port}/asset.zip',
                'content_type': 'application/zip',
            }

        def do_GET(self):
            path = self.path.split('?')[0]
            if path in ('/update.json', '/current.json'):
                body = dict(routes['base'])
                body['assets'] = [self._asset()]
                return self._json(body)
            if path == '/missing.json':
                body = dict(routes['base'])
                body['assets'] = [{
                    'id': 1002, 'name': 'MusicCover.Studio-0.2.8-x64-win.zip', 'size': 123,
                    'digest': 'sha256:' + '0' * 64,
                    'url': f'http://127.0.0.1:{state["port"]}/asset.zip',
                    'browser_download_url': f'http://127.0.0.1:{state["port"]}/asset.zip',
                }]
                return self._json(body)
            if path == '/error':
                return self._json({'message': 'mock upstream error'}, code=500)
            if path == '/asset.zip':
                p = Path(routes['asset_path'])
                self.send_response(200)
                self.send_header('Content-Type', 'application/zip')
                self.send_header('Content-Length', str(p.stat().st_size))
                self.end_headers()
                try:
                    with p.open('rb') as f:
                        for chunk in iter(lambda: f.read(1 << 20), b''):
                            self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError):
                    pass
                return
            return self._json({'error': 'not found'}, code=404)

    return Handler, state


def start_server(asset: Path | str | None = None, notes_file: Path | str | None = None, port: int = 0):
    """Start the mock feed in a daemon thread; returns (server, port)."""
    asset_p = Path(asset) if asset else DEFAULT_ASSET
    if not asset_p.is_file():
        raise FileNotFoundError(f'mock update asset missing: {asset_p}')
    routes = build_routes(asset_p, Path(notes_file) if notes_file else None)
    Handler, state = make_handler(routes)
    srv = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    state['port'] = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, srv.server_address[1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=8795)
    ap.add_argument('--asset', default=str(DEFAULT_ASSET))
    ap.add_argument('--notes-file', default='')
    args = ap.parse_args()
    srv, port = start_server(args.asset, args.notes_file or None, args.port)
    print(f'READY {port}', flush=True)
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        srv.shutdown()
    return 0


if __name__ == '__main__':
    sys.exit(main())
