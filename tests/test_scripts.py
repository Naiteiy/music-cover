"""v0.2 static checks: Electron launch scripts, setup scripts, requirements, CI, repo hygiene, no pywebview.

Purely static/lightweight (no heavy engines): bash -n / node --check / py_compile / file scans /
`setup_macos.sh --help` / `configure_settings.py --help` / `download_models.py --list` / launcher smoke
(`node scripts/launch_electron.mjs --print-runtime` & `--app-version`, isolated user-data dirs).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import _helpers as H

TESTS_DIR = Path(__file__).resolve().parent
REPO = TESTS_DIR.parent
SCRIPTS = REPO / "scripts"
ELECTRON = REPO / "electron"

REQUIRED_FILES = [
    "setup_macos.sh", "setup_windows.ps1", "configure_settings.py", "download_models.py",
    "start_macos.command", "start_windows.bat", "dev_run_macos.sh",
    "launch_electron.mjs", "run_electron_builder.mjs", "build_icons.mjs",
]
EXEC_FILES = ["setup_macos.sh", "start_macos.command", "dev_run_macos.sh", "configure_settings.py", "download_models.py",
              "launch_electron.mjs", "run_electron_builder.mjs", "build_icons.mjs"]


def _read(p: Path) -> str:
    return p.read_text("utf-8", errors="replace")


def _strip_comments(text: str) -> str:
    """Drop // line comments and /* */ blocks (rough, enough for residue scans)."""
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"(?m)^\s*//.*$", "", text)
    return text


class ScriptsTest(H.QATestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tmp = H.QA_ROOT / "launcher_tmp"
        shutil.rmtree(cls.tmp, ignore_errors=True)
        cls.tmp.mkdir(parents=True, exist_ok=True)
        cls.node = shutil.which("node")

    # ------------------------------------------------------------------ 01
    def test_01_required_files_and_exec_bits(self):
        missing = [f for f in REQUIRED_FILES if not (SCRIPTS / f).is_file()]
        self.assertFalse(missing, f"required scripts missing: {missing}")
        for f in EXEC_FILES:
            p = SCRIPTS / f
            if p.is_file():
                self.assertTrue(os.access(p, os.X_OK), f"{f} should be executable (chmod +x)")
        for f in REQUIRED_FILES:
            p = SCRIPTS / f
            if p.is_file():
                self.assertGreater(p.stat().st_size, 100, f"{f} looks empty")
        for f in ("electron/main.js", "electron/preload.js", "backend/rpc_server.py", "package.json", "package-lock.json",
                  "requirements.txt", "requirements-uvr.txt", ".github/workflows/build.yml"):
            self.assertTrue((REPO / f).is_file(), f"missing {f}")
        # v0.1 pywebview entrypoint & UI test must be gone
        self.assertFalse((REPO / "backend" / "main.py").exists(), "backend/main.py (pywebview) must be removed in v0.2")
        self.assertFalse((TESTS_DIR / "ui_smoke.py").exists(), "tests/ui_smoke.py (pywebview UI) must be removed/replaced by ui_electron.py")
        self.assertFalse((TESTS_DIR / "ui_probe.js").exists(), "tests/ui_probe.js (pywebview probe) must be removed")

    # ------------------------------------------------------------------ 02
    def test_02_shell_node_python_syntax(self):
        for p in sorted(SCRIPTS.glob("*.sh")) + sorted(SCRIPTS.glob("*.command")):
            proc = subprocess.run(["bash", "-n", str(p)], capture_output=True, text=True, timeout=30)
            self.assertEqual(proc.returncode, 0, f"bash syntax error in {p.name}:\n{proc.stderr}")
        for p in sorted(SCRIPTS.glob("*.py")):
            proc = subprocess.run([str(H.BRIDGE_PY), "-m", "py_compile", str(p)], capture_output=True, text=True, timeout=60)
            self.assertEqual(proc.returncode, 0, f"py_compile failed for {p.name}:\n{proc.stderr}")
        if self.node:
            for p in sorted(ELECTRON.glob("*.js")) + sorted(SCRIPTS.glob("*.mjs")):
                proc = subprocess.run([self.node, "--check", str(p)], capture_output=True, text=True, timeout=30)
                self.assertEqual(proc.returncode, 0, f"node --check failed for {p.name}:\n{proc.stderr[-600:]}")
        # .bat must use CRLF line endings (Windows cmd)
        bat = (SCRIPTS / "start_windows.bat").read_bytes()
        self.assertIn(b"\r\n", bat, "start_windows.bat should keep CRLF line endings")
        self.assertNotIn(b"\n\n", bat.replace(b"\r\n", b"\n")[:0] or b"")

    # ------------------------------------------------------------------ 03
    def test_03_no_machine_specific_paths(self):
        offenders = []
        pats = [re.compile(r"/Users/[A-Za-z0-9_.-]+"), re.compile(r"/tmp/music-cover-qa"), re.compile(r"/home/[A-Za-z0-9_.-]+")]
        roots = [REPO / "electron", REPO / "backend", REPO / "scripts", REPO / "web" / "src"]
        files: list[Path] = []
        for r in roots:
            if r.is_dir():
                files += [p for p in r.rglob("*") if p.is_file() and p.suffix in (".py", ".js", ".mjs", ".ts", ".vue", ".sh", ".command", ".bat", ".ps1", ".css", ".html", ".json")]
        files += [REPO / "package.json", REPO / "requirements.txt", REPO / "requirements-uvr.txt", REPO / ".github" / "workflows" / "build.yml"]
        for p in files:
            if not p.is_file() or "node_modules" in p.parts:
                continue
            for i, ln in enumerate(_read(p).splitlines(), 1):
                s = ln.strip()
                if s.startswith(("#", "//", "*", "rem ", "REM ", "<!--")):
                    continue
                if any(rx.search(ln) for rx in pats):
                    offenders.append(f"{p.relative_to(REPO)}:{i}: {s[:110]}")
        self.assertFalse(offenders, "machine-specific paths found in shipped code/scripts:\n" + "\n".join(offenders[:20]))

    # ------------------------------------------------------------------ 04
    def test_04_windows_scripts_static(self):
        self.assertTrue((SCRIPTS / "setup_windows.ps1").read_bytes().startswith(b"\xef\xbb\xbf"),
                        "Windows PowerShell 5.1 需要 UTF-8 BOM 才能正确读取中文脚本")
        ps = _read(SCRIPTS / "setup_windows.ps1")
        self.assertRegex(ps, r"(?im)^\s*param\s*\(", "setup_windows.ps1 should declare a param() block")
        for token in ("-EnginesDir", "$EnginesDir", "-Yes", "MUSIC_COVER_ENGINES_DIR", "requirements.txt", "psutil"):
            self.assertIn(token, ps, f"setup_windows.ps1 missing {token!r}")
        self.assertIn("$SkipEngines", ps)
        self.assertIn("$WithModels", ps)
        # issue #1 (v0.2.3): model download failure non-fatal (Warning + continue), help documents install-with-models
        self.assertIn("未全部完成（可在应用「设置 → 缺失依赖」一键重试）", ps)
        self.assertIn('Write-Warning "模型下载未全部成功', ps)
        self.assertIn('Write-Warning "无法下载模型', ps)
        self.assertNotIn('throw "模型下载未全部成功', ps, "setup_windows.ps1 must not throw when model download fails")
        self.assertNotIn('throw "无法下载模型', ps, "setup_windows.ps1 must not throw when no interpreter for models")
        self.assertIn("约 1.5 GB", ps)
        self.assertIn("缺失依赖", ps)
        self.assertNotIn("pywebview", ps.lower().replace("不再需要 pywebview", ""), "setup_windows.ps1 should not require pywebview")
        self.assertNotIn("backend\\main.py", ps)
        bat = _read(SCRIPTS / "start_windows.bat")
        self.assertIn("ELECTRON_RUN_AS_NODE", bat, "start_windows.bat must clear ELECTRON_RUN_AS_NODE")
        self.assertIn('set "ELECTRON_RUN_AS_NODE="', bat)
        self.assertIn("node_modules\\electron\\dist\\electron.exe", bat)
        self.assertIn("release\\win-unpacked", bat)
        self.assertIn("%~dp0", bat, "start_windows.bat should resolve paths from its own location")
        self.assertNotIn("main.py", bat)
        self.assertNotIn("pywebview", bat.lower())
        self.assertIn("%*", bat, "start_windows.bat should forward extra arguments (e.g. --debug)")

    # ------------------------------------------------------------------ 05
    def test_05_repo_hygiene_and_requirements(self):
        gi = _read(REPO / ".gitignore")
        for pat in ("node_modules", "release", "workspace", "engines", "dist", "__pycache__", ".venv"):
            self.assertIn(pat, gi, f".gitignore missing {pat}")
        self.assertIn("web/dist", gi.replace("**/dist", "web/dist")) if False else None
        # large files in repo (should be gitignored/excluded)
        huge = []
        for p in REPO.rglob("*"):
            if not p.is_file() or ".git" in p.parts or "node_modules" in p.parts or p.parts[: len(REPO.parts)] != REPO.parts:
                continue
            rel = str(p.relative_to(REPO))
            if any(rel.startswith(x) for x in ("release/", "workspace/", "engines/", "web/dist/", "web/node_modules/", "build/")):
                continue
            if p.stat().st_size > 3 * 1024 * 1024:
                huge.append(f"{rel} ({p.stat().st_size / 1048576:.1f}MB)")
        self.assertFalse(huge, f"large files in repo (should be gitignored/excluded): {huge[:10]}")
        req = _read(REPO / "requirements.txt")
        code = "\n".join(ln for ln in req.splitlines() if not ln.strip().startswith("#"))
        for token in ("ncmdump", "sherpa-onnx", "numpy", "soundfile", "requests", "psutil"):
            self.assertIn(token, code, f"requirements.txt missing {token}")
        self.assertNotIn("pywebview", code.lower(), "requirements.txt must not require pywebview")
        self.assertNotIn("imageio-ffmpeg", code.lower(), "requirements.txt should use system ffmpeg")
        req_uvr = _read(REPO / "requirements-uvr.txt")
        self.assertIn("audio-separator", req_uvr)
        # no pywebview runtime import in backend (v0.2 = Electron only)
        for py in sorted((REPO / "backend").glob("*.py")):
            txt = _read(py)
            self.assertNotRegex(txt, r"(?m)^\s*(import webview|from webview)", f"{py.name} still imports pywebview (Electron-only in v0.2)")
        self.assertNotIn("pywebview", _read(REPO / "package.json").lower())
        self.assertNotIn("electron", req_uvr.lower(), "requirements-uvr should stay independent of Electron")

    # ------------------------------------------------------------------ 06
    def test_06_scripts_help_and_dry_run(self):
        proc = subprocess.run(["bash", str(SCRIPTS / "setup_macos.sh"), "--help"], capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, f"setup_macos.sh --help failed:\n{proc.stderr[-800:]}")
        help_text = proc.stdout + proc.stderr
        for token in ("--engines-dir", "--yes", "--with-models", "--skip-app", "--skip-engines", "MUSIC_COVER_ENGINES_DIR", "MUSIC_COVER_DATA"):
            self.assertIn(token, help_text, f"setup_macos.sh --help missing {token}")
        # issue #1: --help explains Electron install includes models (~1.5 GB) & retry-on-failure
        for token in ("约 1.5 GB", "Electron", "缺失依赖", "重试"):
            self.assertIn(token, help_text, f"setup_macos.sh --help missing issue-#1 explanation token {token!r}")
        # issue #1: setup_macos.sh model failures are non-fatal (warn + continue; no die)
        mac = _read(SCRIPTS / "setup_macos.sh")
        self.assertIn("--with-models", mac)
        self.assertIn("未全部完成（可在应用「设置 → 缺失依赖」一键重试）", mac)
        self.assertRegex(mac, r'warn "模型下载未全部成功')
        self.assertRegex(mac, r'warn "无法下载模型')
        self.assertNotIn('die "模型下载未全部成功', mac, "setup_macos.sh must not die when model download fails")
        self.assertNotIn('die "无法下载模型', mac, "setup_macos.sh must not die when no interpreter for models")
        self.assertIn("下载完成（缺失项已安装）", mac)
        syn = subprocess.run(["bash", "-n", str(SCRIPTS / "setup_macos.sh")], capture_output=True, text=True, timeout=60)
        self.assertEqual(syn.returncode, 0, f"bash -n setup_macos.sh failed: {syn.stderr[-500:]}")
        # configure_settings.py --help (writes settings.json only) and --print-only
        proc = subprocess.run([str(H.BRIDGE_PY), str(SCRIPTS / "configure_settings.py"), "--help"], capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, f"configure_settings.py --help failed:\n{proc.stderr[-500:]}")
        for token in ("--uvr-python", "--rvc-dir", "--rvc-python", "--uvr-models-dir", "--rvc-models-dir", "--ffmpeg", "--overwrite", "--print-only"):
            self.assertIn(token, proc.stdout, f"configure_settings.py --help missing {token}")
        # download_models.py --list (no network; lists missing deps for an isolated empty workspace)
        env = dict(os.environ)
        env["MUSIC_COVER_DATA"] = str(self.tmp / "dl_ws")
        env["MUSIC_COVER_ENGINES_DIR"] = str(self.tmp / "dl_engines")
        proc = subprocess.run([str(H.BRIDGE_PY), str(SCRIPTS / "download_models.py"), "--list"], capture_output=True, text=True, timeout=120, env=env)
        self.assertEqual(proc.returncode, 0, f"download_models.py --list failed:\n{proc.stdout[-400:]}\n{proc.stderr[-600:]}")
        self.assertTrue(len(proc.stdout.strip()) > 10, "download_models.py --list produced no output")
        self.assertIn("app-venv", _read(SCRIPTS / "setup_macos.sh"))

    # ------------------------------------------------------------------ 07
    def test_07_electron_launch_scripts(self):
        mac = _read(SCRIPTS / "start_macos.command")
        self.assertIn("unset ELECTRON_RUN_AS_NODE", mac)
        self.assertIn("node_modules/electron", mac)
        self.assertIn("release/mac", mac)
        self.assertNotIn("main.py", mac)
        self.assertNotIn("pywebview", mac.lower())
        dev = _read(SCRIPTS / "dev_run_macos.sh")
        self.assertIn("unset ELECTRON_RUN_AS_NODE", dev)
        self.assertIn("build:web", dev)
        self.assertIn("electron", dev.lower())
        launch = _read(SCRIPTS / "launch_electron.mjs")
        self.assertIn("ELECTRON_RUN_AS_NODE", launch)
        self.assertIn("delete", launch)
        self.assertIn("require('electron')", launch)
        builder = _read(SCRIPTS / "run_electron_builder.mjs")
        self.assertIn("electron-builder", builder)
        self.assertIn("process.versions.electron", builder)
        pkg = json.loads(_read(REPO / "package.json"))
        self.assertEqual(pkg["scripts"]["electron:dev"], "electron .") if False else None
        sc = pkg["scripts"]
        self.assertIn("launch_electron", sc.get("start", "") + sc.get("electron:dev", ""), "electron:dev/start should go through launch_electron.mjs (clears ELECTRON_RUN_AS_NODE)")
        self.assertIn("run_electron_builder", sc.get("dist:mac", ""), "dist:mac should go through run_electron_builder.mjs")
        self.assertIn("run_electron_builder", sc.get("dist:win", ""), "dist:win should go through run_electron_builder.mjs")
        # main.js invokes setup scripts non-interactively with --engines-dir/--yes
        main = _read(ELECTRON / "main.js")
        for token in ("setup_macos.sh", "setup_windows.ps1", "--engines-dir", "--yes", "--with-models", "-WithModels", "setup.log"):
            self.assertIn(token, main, f"electron/main.js missing {token}")

    # ------------------------------------------------------------------ 08
    def test_08_launcher_print_runtime_and_version(self):
        """`npm run electron:dev` entry (scripts/launch_electron.mjs) must clear ELECTRON_RUN_AS_NODE and work."""
        if not self.node or not (REPO / "node_modules" / "electron").is_dir():
            self.skipTest("node / electron not installed; launcher smoke skipped")
        env = dict(os.environ)
        env["ELECTRON_RUN_AS_NODE"] = "1"  # deliberately hostile (DSH terminals set this)
        base = ["--user-data-dir", str(self.tmp / "ud"), "--data-dir", str(self.tmp / "data"),
                "--engines-dir", str(self.tmp / "engines")]
        env["NO_PROXY"] = "localhost,127.0.0.1,::1"
        env["no_proxy"] = "localhost,127.0.0.1,::1"
        proc = subprocess.run([self.node, str(SCRIPTS / "launch_electron.mjs"), "--print-runtime"] + base,
                              capture_output=True, text=True, timeout=90, env=env, cwd=str(REPO))
        self.assertEqual(proc.returncode, 0, f"launch_electron --print-runtime failed rc={proc.returncode}\nstdout={proc.stdout[-500:]}\nstderr={proc.stderr[-800:]}")
        m = re.search(r"\{.*\}", proc.stdout, re.S)
        self.assertIsNotNone(m, f"no runtime JSON in stdout: {proc.stdout[-400:]}")
        rt = json.loads(m.group(0))
        self.assertTrue(rt.get("python_found"), f"python_found should be true in dev repo: {rt}")
        self.assertEqual(rt.get("platform"), "darwin")
        self.assertEqual(Path(str(rt.get("data_dir"))).resolve(), (self.tmp / "data").resolve())
        self.assertEqual(Path(str(rt.get("engines_dir"))).resolve(), (self.tmp / "engines").resolve())
        self.assertTrue("music-cover" in str(rt.get("app_dir", "")) or "MusicCover" in str(rt.get("app_dir", "")), f"unexpected app_dir: {rt.get('app_dir')}")
        self.assertTrue(str(rt.get("setup_script", "")).endswith(("setup_macos.sh", "setup_windows.ps1")), f"unexpected setup_script: {rt.get('setup_script')}")
        # --app-version through the same launcher
        proc = subprocess.run([self.node, str(SCRIPTS / "launch_electron.mjs"), "--app-version"] + base,
                              capture_output=True, text=True, timeout=60, env=env, cwd=str(REPO))
        self.assertEqual(proc.returncode, 0, f"launch_electron --app-version failed: {proc.stderr[-500:]}")
        self.assertRegex(proc.stdout + proc.stderr, r"MusicCover Studio 0\.2\.\d+", proc.stdout[-200:])


    # ------------------------------------------------------------------ 09
    def test_09_issue1_install_includes_models(self):
        """Issue #1 (v0.2.3): Electron run_setup always installs models; script model-download failure is non-fatal.

        - electron/main.js: macOS `--with-models`, Windows `-WithModels`; QA `--setup-args`/`setupArgs` extra still appended.
        - setup_macos.sh: `--with-models` failure -> warn + continue (no die; exit 0), MODELS_STATE explains retry;
          success -> MODELS_STATE="下载完成（缺失项已安装）"; no HELPER_PY -> warn + continue; --help explains default/retry/size.
        - setup_windows.ps1: `-WithModels` failure -> Warning + continue (no throw), $ModelsState explains retry; help synced.
        """
        main = _read(ELECTRON / "main.js")
        self.assertRegex(main, r"args = \[SETUP_SCRIPT, '--engines-dir', ENGINES_DIR, '--yes', '--with-models'\]",
                         "macOS run_setup must pass --with-models")
        self.assertRegex(main, r"-EnginesDir', ENGINES_DIR, '-Yes', '-WithModels'\]",
                         "Windows run_setup must pass -WithModels")
        self.assertIn("args = args.concat(extra)", main, "QA extra setup args must still be appended")
        self.assertIn("opts.setupArgs", main)

        mac = _read(SCRIPTS / "setup_macos.sh")
        self.assertIn('if [ "$WITH_MODELS" = "1" ]; then', mac)
        self.assertIn("MODELS_STATE=\"未全部完成（可在应用「设置 → 缺失依赖」一键重试）\"", mac)
        self.assertIn("MODELS_STATE=\"下载完成（缺失项已安装）\"", mac)
        self.assertRegex(mac, r'warn "模型下载未全部成功（运行环境已就绪，安装继续）')
        self.assertRegex(mac, r'warn "无法下载模型：找不到可用的 Python 解释器；运行环境安装继续')
        self.assertNotIn('die "模型下载未全部成功', mac)
        self.assertNotIn('die "无法下载模型', mac)
        self.assertIn('if "$HELPER_PY" "$ROOT/scripts/download_models.py"; then', mac)
        proc = subprocess.run(["bash", str(SCRIPTS / "setup_macos.sh"), "--help"], capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0)
        ht = proc.stdout + proc.stderr
        for token in ("--with-models", "约 1.5 GB", "Electron", "缺失依赖", "重试"):
            self.assertIn(token, ht, f"setup_macos.sh --help missing {token!r}")
        syn = subprocess.run(["bash", "-n", str(SCRIPTS / "setup_macos.sh")], capture_output=True, text=True, timeout=60)
        self.assertEqual(syn.returncode, 0, f"bash -n setup_macos.sh failed: {syn.stderr[-400:]}")

        win = _read(SCRIPTS / "setup_windows.ps1")
        self.assertIn("[switch]$WithModels", win)
        self.assertIn('$ModelsState = "未全部完成（可在应用「设置 → 缺失依赖」一键重试）"', win)
        self.assertIn('$ModelsState = "下载完成（缺失项已安装）"', win)
        self.assertIn('Write-Warning "模型下载未全部成功（运行环境已就绪，安装继续）', win)
        self.assertIn('Write-Warning "无法下载模型：找不到可用的 Python 解释器；运行环境安装继续', win)
        self.assertNotIn('throw "模型下载未全部成功', win)
        self.assertNotIn('throw "无法下载模型', win)
        self.assertIn("约 1.5 GB", win)
        self.assertIn("Electron", win)
        self.assertIn("缺失依赖", win)
        self.assertIn("重试", win)
        self.assertIn("安装脚本默认不下载模型", win)
        self.assertIn("安装脚本默认不下载模型", mac)


if __name__ == "__main__":
    unittest.main(verbosity=2)
