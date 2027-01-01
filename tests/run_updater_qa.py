#!/usr/bin/env python3
"""End-to-end QA for the v0.2.8 in-app updater (mock GitHub feed; dev Electron; no real network).

Run:  python3 tests/run_updater_qa.py [--asset /tmp/mc-upd-feed/MusicCover.Studio-0.2.8-arm64.zip]
       [--notes-file docs/RELEASE_NOTES_v0.2.8.md] [--shots /tmp/mc-upd-shots]

Cases:
  1. startup forced modal + changelog + Escape ignored + one-click upgrade (download dry-run)
  2. update with no asset for this platform -> "Open release page" instead of upgrade
  3. already latest -> startup silent; Settings manual check -> "already latest"
  4. network/feed error -> startup silent; Settings manual check -> visible error, no modal
  5. full non-dry upgrade into MC_UPDATE_APP_PATH target bundle (helper swap + exit) -> target becomes 0.2.8
  6. screenshots (forced modal / Settings updater card) when --shots is given
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import update_mock_server as mock  # noqa: E402

DEFAULT_ASSET = Path('/tmp/mc-upd-feed/MusicCover.Studio-0.2.8-arm64.zip')
TARGET_APP = Path('/tmp/mc-upd-target/MusicCover Studio.app')
INSTALLED_APP = Path('/Applications/MusicCover Studio.app')


def base_env(extra: dict | None = None) -> dict:
    env = dict(os.environ)
    env.pop('ELECTRON_RUN_AS_NODE', None)
    for k in ('HTTPS_PROXY', 'HTTP_PROXY', 'ALL_PROXY', 'https_proxy', 'http_proxy', 'all_proxy'):
        env.pop(k, None)
    env.setdefault('NO_PROXY', '127.0.0.1,localhost')
    env.setdefault('no_proxy', '127.0.0.1,localhost')
    if extra:
        env.update(extra)
    return env


def launch(js: str, *, feed: str, current: str, extra_env: dict | None = None, no_python: bool = True,
           test_timeout: int = 180, test_wait: float = 1.5, screenshot_dir: str | None = None,
           timeout: float = 210.0, tag: str = 'case') -> dict:
    tmp = Path(tempfile.mkdtemp(prefix=f'mc-upd-{tag}-'))
    ud, ws = tmp / 'ud', tmp / 'ws'
    cmd = ['node', 'scripts/launch_electron.mjs', '--headless', '--allow-multiple-instances',
           '--user-data-dir', str(ud), '--data-dir', str(ws), '--test-js', str(REPO / 'tests' / js),
           '--test-wait', str(test_wait), '--test-timeout', str(test_timeout)]
    if no_python:
        cmd += ['--no-python']
    if screenshot_dir:
        cmd += ['--screenshot', screenshot_dir]
    env_extra = {
        'MC_UPDATE_FEED': feed,
        'MC_UPDATE_CURRENT_VERSION': current,
        'MC_UPDATE_RELAUNCH': '0',
    }
    if extra_env:
        env_extra.update(extra_env)
    t0 = time.time()
    try:
        proc = subprocess.run(cmd, cwd=str(REPO), env=base_env(env_extra), capture_output=True, text=True, timeout=timeout)
        rc, out, err = proc.returncode, proc.stdout, proc.stderr
    except subprocess.TimeoutExpired as exc:
        rc = 124
        out = (exc.stdout or '') if isinstance(exc.stdout, str) else ''
        err = (exc.stderr or '') if isinstance(exc.stderr, str) else ''
    el = round(time.time() - t0, 2)
    result, js_err, shot = None, '', ''
    for line in out.splitlines():
        if line.startswith('TEST_JS_RESULT: '):
            try:
                result = json.loads(line[len('TEST_JS_RESULT: '):])
            except Exception:
                result = {'raw': line}
        elif line.startswith('TEST_JS_ERROR: '):
            js_err = line[len('TEST_JS_ERROR: '):]
        elif line.startswith('TEST_SCREENSHOT: '):
            shot = line[len('TEST_SCREENSHOT: '):].strip()
    return {'rc': rc, 'elapsed': el, 'result': result, 'js_error': js_err, 'shot': shot,
            'ud': str(ud), 'ws': str(ws), 'stdout_tail': out[-1200:], 'stderr_tail': err[-1200:]}


def check_group(name: str, checks: dict, failures: list[str]) -> None:
    bad = [k for k, v in checks.items() if not v]
    print(f'  [{name}] ' + ('PASS' if not bad else f'FAIL: {bad}'))
    if bad:
        failures.append(f'{name}: {bad}')


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--asset', default=str(DEFAULT_ASSET))
    ap.add_argument('--notes-file', default=str(REPO / 'docs' / 'RELEASE_NOTES_v0.2.8.md'))
    ap.add_argument('--shots', default='')
    ap.add_argument('--skip-swap', action='store_true')
    args = ap.parse_args()

    asset = Path(args.asset)
    if not asset.is_file():
        print(f'ERROR: mock update asset not found: {asset}')
        return 2
    notes = Path(args.notes_file) if args.notes_file and Path(args.notes_file).is_file() else None
    srv, port = mock.start_server(asset, notes, 0)
    base = f'http://127.0.0.1:{port}'
    print(f'mock feed: {base} (asset={asset.name}, notes={notes or "builtin"})')
    failures: list[str] = []
    results: dict[str, dict] = {}

    try:
        print('\n== case 1: startup forced modal + dry one-click upgrade')
        r = launch('electron_updater_modal.js', feed=f'{base}/update.json', current='0.2.7',
                   extra_env={'MC_UPDATE_INSTALL_DRY': '1'}, tag='modal')
        results['modal'] = r
        res = r['result'] or {}
        chk = res.get('checks', {})
        check_group('modal', {
            'rc0': r['rc'] == 0, 'noJsError': not r['js_error'],
            **{k: bool(chk.get(k)) for k in (
                'modalShown', 'titleHasVersion', 'titleHasCurrentToLatest', 'forceNote', 'notesRendered',
                'notesHasHeading', 'notesHasTable', 'notesHasList', 'notesHasBold', 'hasPrimary',
                'primaryUpgradeLabel', 'hasQuitButton', 'noCloseButton', 'escapeKeepsModal',
                'progressSeen', 'installingSeen', 'modalStillOpen')},
            'noErrorSeen': not chk.get('errorSeen', False),
        }, failures)
        print('   texts:', json.dumps(res.get('texts', {}), ensure_ascii=False)[:220])
        print('   progress samples:', res.get('progressSamples'))
        if failures:
            print('   modal raw:', json.dumps(r, ensure_ascii=False)[:900])

        print('\n== case 2: update found but no platform asset')
        r = launch('electron_updater_missing.js', feed=f'{base}/missing.json', current='0.2.7',
                   extra_env={'MC_UPDATE_INSTALL_DRY': '1'}, tag='missing')
        results['missing'] = r
        chk = (r['result'] or {}).get('checks', {})
        check_group('missing', {'rc0': r['rc'] == 0, 'noJsError': not r['js_error'],
                                **{k: bool(chk.get(k)) for k in ('modalShown', 'primaryOpensRelease', 'noUpgradeLabel', 'hasRecheck', 'forceNote')}}, failures)
        print('   texts:', json.dumps((r['result'] or {}).get('texts', {}), ensure_ascii=False)[:220])

        print('\n== case 3: already latest + Settings manual check')
        r = launch('electron_updater_latest.js', feed=f'{base}/current.json', current='0.2.8', no_python=False, tag='latest', test_wait=1.0)
        results['latest'] = r
        chk = (r['result'] or {}).get('checks', {})
        check_group('latest', {'rc0': r['rc'] == 0, 'noJsError': not r['js_error'],
                               **{k: bool(chk.get(k)) for k in ('noModalOnStartup', 'settingsCardVisible', 'showsCurrentVersion', 'buttonEnabled', 'statusLatest', 'toastLatest', 'noModalAfterCheck', 'releaseNotesLink')}}, failures)
        print('   texts:', json.dumps((r['result'] or {}).get('texts', {}), ensure_ascii=False)[:260])

        print('\n== case 4: feed error + Settings manual check error')
        r = launch('electron_updater_error.js', feed=f'{base}/error', current='0.2.7', no_python=False, tag='error', test_wait=1.0)
        results['error'] = r
        chk = (r['result'] or {}).get('checks', {})
        check_group('error', {'rc0': r['rc'] == 0, 'noJsError': not r['js_error'],
                              **{k: bool(chk.get(k)) for k in ('noModalOnStartupError', 'settingsCardVisible', 'toastError', 'statusError', 'noModalOnError')}}, failures)
        print('   texts:', json.dumps((r['result'] or {}).get('texts', {}), ensure_ascii=False)[:260])

        if not args.skip_swap and INSTALLED_APP.is_dir():
            print('\n== case 5: full one-click upgrade into target bundle (helper swap)')
            if TARGET_APP.exists():
                shutil.rmtree(TARGET_APP)
            TARGET_APP.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(['ditto', str(INSTALLED_APP), str(TARGET_APP)], check=True)
            before = subprocess.run(['/usr/libexec/PlistBuddy', '-c', 'Print :CFBundleShortVersionString', str(TARGET_APP / 'Contents/Info.plist')], capture_output=True, text=True).stdout.strip()
            r = launch('electron_updater_swap.js', feed=f'{base}/update.json', current='0.2.7',
                       extra_env={'MC_UPDATE_APP_PATH': str(TARGET_APP)}, no_python=True, tag='swap', test_timeout=120, timeout=160)
            results['swap'] = r
            after = ''
            for _ in range(60):
                try:
                    after = subprocess.run(['/usr/libexec/PlistBuddy', '-c', 'Print :CFBundleShortVersionString', str(TARGET_APP / 'Contents/Info.plist')], capture_output=True, text=True).stdout.strip()
                except Exception:
                    after = ''
                if after == '0.2.8':
                    break
                time.sleep(1)
            log = Path(r['ud']) / 'logs' / 'update.log'
            log_text = log.read_text('utf-8', 'replace') if log.is_file() else ''
            sig = subprocess.run(['/usr/bin/codesign', '--verify', '--deep', '--strict', str(TARGET_APP)], capture_output=True, text=True) if TARGET_APP.is_dir() else None
            olds = list(TARGET_APP.parent.glob('MusicCover Studio.app.old.*'))
            print(f'   target version: {before} -> {after}; log: {log_text.strip()[-160:]!r}')
            check_group('swap', {
                'beforeIs027': before == '0.2.7',
                'afterIs028': after == '0.2.8',
                'helperLoggedSwap': 'swapped app ok' in log_text,
                'targetSignedValid': bool(sig and sig.returncode == 0),
                'noOldBackupLeft': not olds,
                'helperErrorsNone': 'failed' not in log_text.lower() and 'error' not in log_text.lower(),
            }, failures)

        if args.shots:
            shots = Path(args.shots)
            shots.mkdir(parents=True, exist_ok=True)
            print('\n== case 6: screenshots')
            r = launch('electron_updater_shot_modal.js', feed=f'{base}/update.json', current='0.2.7',
                       extra_env={'MC_UPDATE_INSTALL_DRY': '1'}, screenshot_dir=str(shots / 'modal'), tag='shot-modal')
            r2 = launch('electron_updater_shot_settings.js', feed=f'{base}/current.json', current='0.2.8',
                        no_python=False, screenshot_dir=str(shots / 'settings'), tag='shot-settings', test_wait=1.0)
            results['shot_modal'], results['shot_settings'] = r, r2
            modal_shot = str(shots / 'modal.png')
            settings_shot = str(shots / 'settings.png')
            if r['shot'] and Path(r['shot']).is_file():
                shutil.copyfile(r['shot'], modal_shot)
            if r2['shot'] and Path(r2['shot']).is_file():
                shutil.copyfile(r2['shot'], settings_shot)
            print('   modal shot:', modal_shot, '| result:', r['result'])
            print('   settings shot:', settings_shot, '| result:', r2['result'])
            check_group('screenshots', {
                'modalShot': Path(modal_shot).is_file() and Path(modal_shot).stat().st_size > 20000,
                'settingsShot': Path(settings_shot).is_file() and Path(settings_shot).stat().st_size > 20000,
            }, failures)

    finally:
        srv.shutdown()

    print('\n==== SUMMARY ====')
    if failures:
        print('FAILURES:')
        for f in failures:
            print(' -', f)
        return 1
    print('ALL PASS updater QA')
    return 0


if __name__ == '__main__':
    sys.exit(main())
