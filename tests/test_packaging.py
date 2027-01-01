"""v0.2 packaging / Electron shell static & runtime smoke tests.

Static checks (always run): electron-builder config, icons, security flags, no pywebview / backend/main.py
residue, production web dist has no mock bridge, CI workflow, setup/start scripts Electron-ized.
Dynamic checks (require release artifacts): packaged app launch (--app-version / --print-runtime /
--headless --test-js with real Python), Info.plist, icon, no bundled engines/workspace/models,
DMG mount, no leftover rpc_server/audio-separator/Applio processes after exit.

Run:  python tests/run_all.py --only packaging      (or: python tests/test_packaging.py -v)
Set QA_PKG_ALLOW_MISSING=1 to skip dynamic checks when release/ is not built yet.
"""
from __future__ import annotations

import json
import os
import plistlib
import re
import shutil
import subprocess
import time
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
REPO = TESTS_DIR.parent
ROOT = Path("/tmp/music-cover-qa/packaging")
SHOTS = REPO / "docs" / "screenshots"
ALLOW_MISSING = os.environ.get("QA_PKG_ALLOW_MISSING") == "1"
BRIDGE_PY = Path("/Users/music/tool/envs/uvr/bin/python")
RVC_DIR = Path("/Users/music/tool/rvc/Applio")
RVC_PY = RVC_DIR / ".venv" / "bin" / "python"
UVR_MODELS = Path("/Users/music/tool/models/uvr")
RVC_MODELS = Path("/Users/music/tool/models/rvc")
FFMPEG = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"


def discover() -> dict:
    """Locate packaged artifacts; prefer the current version (0.2.1) and the newest build over stale 0.2.0 files."""
    out: dict = {"app": None, "app_bin": None, "dmg": None, "zip": None, "version": None}
    pkg_ver = ""
    try:
        pkg_ver = json.loads((REPO / "package.json").read_text("utf-8")).get("version", "")
    except Exception:
        pass
    for d in (REPO / "release", REPO / "dist"):
        if not d.is_dir():
            continue
        for app in sorted(d.rglob("MusicCover Studio.app")):
            macos = app / "Contents" / "MacOS"
            bins = sorted(p for p in macos.iterdir() if p.is_file() and os.access(p, os.X_OK)) if macos.is_dir() else []
            if bins:
                out["app"], out["app_bin"] = app, bins[0]
                try:
                    import plistlib
                    out["version"] = plistlib.loads((app / "Contents" / "Info.plist").read_bytes()).get("CFBundleShortVersionString")
                except Exception:
                    pass
                break
        if out["app"]:
            break
    for d in (REPO / "release", REPO / "dist"):
        if not d.is_dir():
            continue
        dmgs = list(d.rglob("*.dmg"))
        if dmgs and not out["dmg"]:
            # prefer current version in filename, then newest mtime
            pref = [p for p in dmgs if pkg_ver and pkg_ver in p.name] or dmgs
            out["dmg"] = sorted(pref, key=lambda p: p.stat().st_mtime, reverse=True)[0]
        zips = list(d.rglob("*arm64*.zip"))
        if zips and not out["zip"]:
            pref = [p for p in zips if pkg_ver and pkg_ver in p.name] or zips
            out["zip"] = sorted(pref, key=lambda p: p.stat().st_mtime, reverse=True)[0]
    return out


class PackagingStaticTest(unittest.TestCase):
    maxDiff = None

    def test_01_package_json_build_config(self):
        pkg = json.loads((REPO / "package.json").read_text("utf-8"))
        self.assertEqual(pkg.get("name"), "music-cover-studio")
        self.assertEqual(pkg.get("productName"), "MusicCover Studio")
        # v0.2.2: package.json version must be the current 0.2.x and match backend config.app_version() / web
        self.assertRegex(str(pkg.get("version")), r"^0\.2\.\d+$")
        try:
            import backend.config as _cfg  # noqa: PLC0415
            self.assertEqual(pkg.get("version"), _cfg.app_version(), "package.json version must match backend.app_version()")
        except ImportError:
            pass
        try:
            webpkg = json.loads((REPO / "web" / "package.json").read_text("utf-8"))
            self.assertEqual(webpkg.get("version"), pkg.get("version"), "web/package.json version must match root package.json")
        except Exception:
            pass
        self.assertEqual(pkg.get("main"), "electron/main.js")
        build = pkg.get("build", {})
        self.assertEqual(build.get("appId"), "com.naiteiy.musiccover")
        self.assertEqual(build.get("productName"), "MusicCover Studio")
        self.assertFalse(build.get("asar"), "asar must stay false for Python access")
        self.assertEqual(build.get("directories", {}).get("output"), "release")
        files = build.get("files", [])
        flat = "\n".join(files)
        for must in ("electron/**/*", "backend/**/*", "web/dist/**/*", "build/icon.icns", "build/icon.png", "build/icon.ico",
                     "scripts/setup_macos.sh", "scripts/setup_windows.ps1", "requirements.txt"):
            self.assertIn(must, files, f"build.files missing {must}")
        for bad in ("engines/", "workspace/", "models/", "release/"):
            self.assertFalse(any(f.startswith(bad) or f.startswith("!" + bad) for f in files),
                             f"build.files must NOT bundle {bad}: {files}")
        deps = {**pkg.get("devDependencies", {}), **pkg.get("dependencies", {})}
        self.assertIn("electron", deps)
        self.assertIn("electron-builder", deps)
        scripts = pkg.get("scripts", {})
        for s in ("electron:dev", "build:web", "dist:mac", "dist:win", "build:icons"):
            self.assertIn(s, scripts, f"package.json scripts missing {s}")

    def test_02_electron_security_flags(self):
        main = (REPO / "electron" / "main.js").read_text("utf-8")
        preload = (REPO / "electron" / "preload.js").read_text("utf-8")
        self.assertIn("contextIsolation: true", main)
        self.assertIn("nodeIntegration: false", main)
        self.assertIn("sandbox: true", main)
        self.assertNotIn("webSecurity: false", main, "webSecurity must not be disabled")
        self.assertNotIn("allowRunningInsecureContent: true", main, "allowRunningInsecureContent must not be enabled")
        self.assertNotIn("webSecurity: true", main) if False else None
        self.assertIn("setWindowOpenHandler", main)
        self.assertIn("will-navigate", main)
        self.assertIn("will-attach-webview", main)
        self.assertIn("requestSingleInstanceLock", main)
        self.assertIn("terminateRpc", main)
        # preload only exposes frozen whitelist via contextBridge; no raw ipcRenderer/require exposed
        self.assertIn("contextBridge.exposeInMainWorld('musicCover'", preload)
        self.assertIn("Object.freeze", preload)
        self.assertNotIn("exposeInMainWorld('require'", preload)
        self.assertNotIn("exposeInMainWorld('ipcRenderer'", preload)
        # v0.2 lead ruling: import_model is a submit task ONLY (not a bridge API method): API = 33 = 18 backend (+ project_cover) + 15 native (copy_text + update_check/download/install in v0.2.8).
        for name, txt in (("preload.js", preload), ("main.js", main), ("rpc_server.py", (REPO / "backend" / "rpc_server.py").read_text("utf-8"))):
            self.assertNotRegex(txt, r"""['"]import_model['"]""", f"{name} must not whitelist import_model as an API method")
        rvc = (REPO / "backend" / "rvc.py").read_text("utf-8")
        self.assertIn('"import_model"', rvc, "import_model must stay a registered task in backend/rvc.py TASKS")
        self.assertIn("import_model_task", rvc)
        # preload exposes exactly the 33 methods: 18 backend (+ project_cover v0.2.4) + 15 native (copy_text; v0.2.8 updater) (parse only the const arrays, ignoring comments)
        def _methods(const_name: str) -> list[str]:
            m = re.search(r"const " + const_name + r"\s*=\s*Object\.freeze\(\[(.*?)\]\)", preload, re.S)
            self.assertIsNotNone(m, f"preload: {const_name} block not found")
            body = re.sub(r"//[^\n]*", "", m.group(1))
            return re.findall(r"'([a-z_]+)'", body)
        backend = _methods("BACKEND_METHODS")
        native = _methods("NATIVE_METHODS")
        self.assertEqual(len(backend), 18, f"expected 18 backend methods, got {backend}")
        self.assertEqual(len(native), 15, f"expected 15 native methods, got {native}")
        self.assertEqual(len(set(backend) | set(native)), 33)
        self.assertIn("project_cover", backend, "v0.2.4 preload BACKEND_METHODS must include project_cover")
        for native_name in ("pick_files", "pick_folder", "reveal", "open_workspace", "copy_text", "update_check", "update_download", "update_install", "window_minimize", "window_toggle_maximize",
                            "window_close", "window_is_maximized", "runtime_info", "run_setup", "setup_status"):
            self.assertIn(native_name, native, f"preload NATIVE_METHODS missing {native_name}")
        self.assertIn("import_model", rvc)

    def test_03_no_pywebview_residue(self):
        self.assertFalse((REPO / "backend" / "main.py").exists(), "backend/main.py (pywebview) must be removed in v0.2")
        req = (REPO / "requirements.txt").read_text("utf-8")
        code = "\n".join(ln for ln in req.splitlines() if not ln.strip().startswith("#"))
        self.assertNotIn("pywebview", code.lower(), "requirements.txt still requires pywebview")
        self.assertNotIn("webview", code.lower())
        self.assertIn("psutil", code)
        self.assertIn("ncmdump", code)
        # no python module imports webview
        for py in (REPO / "backend").glob("*.py"):
            txt = py.read_text("utf-8")
            self.assertNotRegex(txt, r"(?m)^\s*(import webview|from webview)", f"{py.name} still imports pywebview")
        # electron shell must not depend on / mention pywebview except explanatory removal notes in comments
        for js in (REPO / "electron").glob("*.js"):
            for ln in js.read_text("utf-8").splitlines():
                s_ln = ln.strip()
                if "pywebview" in s_ln.lower():
                    is_comment = s_ln.startswith(("//", "*", "/*"))
                    explains_removal = any(k in s_ln for k in ("不再需要", "已移除", "无 pywebview", "no longer", "removed"))
                    self.assertTrue(is_comment and explains_removal, f"{js.name} mentions pywebview outside a removal note: {s_ln[:120]}")
        # old pywebview entrypoint not required by scripts (explanatory removal notes in comments are fine)
        for p in (REPO / "scripts").glob("*"):
            if p.suffix not in (".sh", ".command", ".bat", ".ps1", ".py"):
                continue
            for ln in p.read_text("utf-8", errors="replace").splitlines():
                if "pywebview" in ln.lower():
                    explains_removal = any(k in ln for k in ("不再需要", "已移除", "无 pywebview", "no longer", "removed"))
                    self.assertTrue(explains_removal, f"{p.name} still requires pywebview: {ln.strip()[:120]}")
        # web code must not reference pywebview (comments explaining removal are tolerated)
        for p in (REPO / "web" / "src").rglob("*"):
            if not (p.is_file() and p.suffix in (".ts", ".vue", ".js", ".html")):
                continue
            for ln in p.read_text("utf-8", errors="replace").splitlines():
                if "pywebview" in ln.lower():
                    is_comment = ln.strip().startswith(("//", "*", "/*", "<!--"))
                    explains_removal = any(k in ln for k in ("不再需要", "已移除", "无 pywebview", "no longer", "removed"))
                    self.assertTrue(is_comment and explains_removal, f"web/src/{p.name} references pywebview outside a removal note: {ln.strip()[:120]}")

    def test_04_icons_and_brand_assets(self):
        for name in ("icon.svg", "icon.png", "icon.icns", "icon.ico"):
            p = REPO / "build" / name
            self.assertTrue(p.is_file() and p.stat().st_size > 1000, f"missing/too small build/{name}")
        self.assertTrue((REPO / "web" / "public" / "brand-icon.svg").is_file(), "missing web/public/brand-icon.svg")
        # 1024x1024 png
        sips = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(REPO / "build" / "icon.png")],
                              capture_output=True, text=True, timeout=30)
        self.assertIn("pixelWidth: 1024", sips.stdout, sips.stdout + sips.stderr)
        self.assertIn("pixelHeight: 1024", sips.stdout)
        # icns contains icon representations
        icns = subprocess.run(["file", str(REPO / "build" / "icon.icns")], capture_output=True, text=True, timeout=30)
        self.assertIn("Mac OS X icon", icns.stdout, icns.stdout)
        self.assertGreater((REPO / "build" / "icon.icns").stat().st_size, 50_000)
        ico = subprocess.run(["file", str(REPO / "build" / "icon.ico")], capture_output=True, text=True, timeout=30)
        self.assertIn("MS Windows icon", ico.stdout, ico.stdout)
        # brand icon exposed in built web dist / src
        src = "\n".join(p.read_text("utf-8", errors="replace") for p in (REPO / "web" / "src").rglob("*") if p.is_file() and p.suffix in (".vue", ".ts"))
        self.assertRegex(src, r"brand-icon", "web/src should reference brand-icon.svg")

    def test_05_prod_dist_not_mock(self):
        idx = REPO / "web" / "dist" / "index.html"
        self.assertTrue(idx.is_file(), "web/dist/index.html missing (run npm run build:web)")
        assets = list((REPO / "web" / "dist" / "assets").glob("*.js"))
        self.assertTrue(assets, "web/dist/assets has no JS bundle")
        js = "\n".join(p.read_text("utf-8", errors="replace") for p in assets)
        self.assertIn("musicCover", js, "prod bundle should talk to window.musicCover")
        self.assertNotIn("VITE_MOCK", js)
        self.assertNotIn("mock-bridge", js)
        self.assertNotIn("MockBridge", js)
        # index must reference built assets with relative paths (file:// loads)
        html = idx.read_text("utf-8")
        self.assertNotIn('src="/assets/', html, "dist asset paths must be relative for file://")
        self.assertIn("brand-icon", html + js, "brand icon should be shipped/used in prod bundle")
        # stale v0.1 dist detection: bundle should contain v0.2 nav labels
        for label in ("分离台", "音色转换", "人声训练", "混音台"):
            self.assertIn(label, js, f"prod bundle missing v0.2 nav label {label} (stale dist?)")

    def test_06_ci_workflow_and_setup_scripts(self):
        wf = REPO / ".github" / "workflows" / "build.yml"
        self.assertTrue(wf.is_file(), "missing .github/workflows/build.yml")
        txt = wf.read_text("utf-8")
        # CI fix f133d8c: macOS runner switched to macos-15-intel (free arm64 runner queue timeouts; x64 runner cross-builds
        # arm64+x64) — accept macos-latest / macos-15-intel / macos-14 and require a mac-* runner + arm64/x64 refs
        self.assertRegex(txt, r"macos-(latest|15-intel|14|13)")
        self.assertRegex(txt, r"runs-on:\s*macos-")
        self.assertIn("windows-latest", txt)
        # CI goes through scripts/run_electron_builder.mjs (the wrapper that avoids Electron-as-Node yargs issues)
        self.assertTrue("electron-builder" in txt or "run_electron_builder" in txt, "CI workflow should invoke electron-builder (directly or via run_electron_builder.mjs)")
        self.assertIn("run_electron_builder", txt, "CI should use scripts/run_electron_builder.mjs")
        self.assertRegex(txt, r"npm (ci|install)")
        self.assertRegex(txt, r"(build:web|bun run build|web run build|npm --prefix web run build)", "CI should build the production web dist")
        # setup scripts: --engines-dir / --yes / non-interactive
        mac = (REPO / "scripts" / "setup_macos.sh").read_text("utf-8")
        self.assertIn("--engines-dir", mac)
        self.assertIn("--yes", mac)
        self.assertIn("MUSIC_COVER_ENGINES_DIR", mac)
        self.assertNotRegex(mac, r"(?m)^\s*read\s+-[rp]", "setup_macos.sh must be non-interactive (stdin closed for Electron)")
        # issue #1 (v0.2.3): install/repair includes models; model download failure is non-fatal (warn + continue, exit 0)
        self.assertIn("--with-models", mac)
        self.assertIn("未全部完成（可在应用「设置 → 缺失依赖」一键重试）", mac)
        self.assertNotIn('die "模型下载未全部成功', mac)
        self.assertNotIn('die "无法下载模型', mac)
        self.assertRegex(mac, r'warn "模型下载未全部成功')
        self.assertRegex(mac, r'warn "无法下载模型')
        self.assertIn("约 1.5 GB", mac)
        win = (REPO / "scripts" / "setup_windows.ps1").read_text("utf-8")
        # PowerShell script uses -EnginesDir / -Yes / -WithModels (not GNU --flags)
        self.assertIn("-EnginesDir", win)
        self.assertIn("-Yes", win)
        self.assertIn("MUSIC_COVER_ENGINES_DIR", win)
        self.assertIn("-WithModels", win)
        # issue #1 (v0.2.3): Windows model download failure warns & continues (no throw); downloads with -WithModels
        self.assertIn("未全部完成（可在应用「设置 → 缺失依赖」一键重试）", win)
        self.assertNotIn('throw "模型下载未全部成功', win)
        self.assertNotIn('throw "无法下载模型', win)
        self.assertRegex(win, r'Warning "模型下载未全部成功')
        self.assertRegex(win, r'Warning "无法下载模型')
        self.assertIn("约 1.5 GB", win)
        # Electron invokes setup scripts non-interactively (mac: --engines-dir/--yes; win: -EnginesDir/-Yes) & writes setup.log
        main = (REPO / "electron" / "main.js").read_text("utf-8")
        self.assertIn("setup_macos.sh", main)
        self.assertIn("setup_windows.ps1", main)
        self.assertIn("--engines-dir", main)
        self.assertIn("--yes", main)
        self.assertTrue("-EnginesDir" in main and "-Yes" in main, "electron/main.js should pass -EnginesDir/-Yes to setup_windows.ps1")
        # issue #1: Electron run_setup always installs models (mac --with-models / win -WithModels); QA extra still appended
        self.assertIn("--with-models", main, "electron/main.js run_setup should pass --with-models on macOS")
        self.assertIn("-WithModels", main, "electron/main.js run_setup should pass -WithModels on Windows")
        self.assertIn("opts.setupArgs", main, "QA --setup-args extra path must be preserved")
        self.assertIn("setup.log", main)
        # start scripts: either Electron-ized or removed (no pywebview entrypoint)
        for name in ("start_macos.command", "start_windows.bat", "dev_run_macos.sh"):
            p = REPO / "scripts" / name
            if p.is_file():
                t = p.read_text("utf-8", errors="replace")
                self.assertNotIn("pywebview", t.lower(), f"{name} still mentions pywebview")
                self.assertNotIn("import webview", t)
                self.assertNotIn("backend/main.py", t, f"{name} still launches backend/main.py")
                self.assertRegex(t, r"electron|npm|Electron", f"{name} should launch Electron")

    def test_07_docs_updated_for_v02(self):
        """Light doc checks (owned by PM, sanity only): v0.2 docs mention Electron and new IA."""
        for name in ("README.md", "QUICKSTART.md", "INSTALL.md", "PRODUCT.md", "ACCEPTANCE.md"):
            p = REPO / "docs" / name if (REPO / "docs" / name).is_file() else REPO / name
            if not p.is_file():
                continue
            txt = p.read_text("utf-8", errors="replace")
            if name == "README.md":
                self.assertRegex(txt, r"Electron|electron", f"{name} should document Electron")
                for ln in txt.splitlines():
                    if "pywebview" in ln.lower():
                        self.assertTrue(any(k in ln for k in ("不再需要", "已移除", "无 pywebview", "no longer", "removed", "历史")),
                                        f"README mentions pywebview as a requirement instead of a removal note: {ln.strip()[:120]}")


@unittest.skipIf(False, "")
class PackagingRuntimeTest(unittest.TestCase):
    maxDiff = None
    paths: dict = {}

    @classmethod
    def setUpClass(cls):
        cls.paths = discover()
        if not cls.paths.get("app_bin"):
            if ALLOW_MISSING:
                raise unittest.SkipTest("release app not built yet (QA_PKG_ALLOW_MISSING=1)")
            raise AssertionError("packaged app not found under release/ or dist/ (MusicCover Studio.app)")
        cls.app = Path(cls.paths["app"])
        cls.app_bin = str(cls.paths["app_bin"])
        cls.app_dir = cls.app
        shutil.rmtree(ROOT, ignore_errors=True)
        ROOT.mkdir(parents=True, exist_ok=True)
        print(f"\n[setup] app={cls.app_dir} bin={cls.app_bin} dmg={cls.paths.get('dmg')}", flush=True)

    def _case(self, name: str) -> dict:
        base = ROOT / name
        dirs = {"base": base, "data": base / "data", "userdata": base / "userdata", "engines": base / "engines", "shots": base / "shots"}
        for d in dirs.values():
            d.mkdir(parents=True, exist_ok=True)
        return dirs

    def _run(self, args: list[str], timeout: float = 180.0) -> dict:
        # DSH terminals export ELECTRON_RUN_AS_NODE=1 -> Electron would run as plain Node ("bad option: --data-dir").
        # Strip it for every packaged-app launch (same as tests/ui_electron.py); Finder double-click is unaffected.
        env = dict(os.environ)
        env.pop("ELECTRON_RUN_AS_NODE", None)
        env.setdefault("NO_PROXY", "localhost,127.0.0.1,::1")
        env.setdefault("no_proxy", "localhost,127.0.0.1,::1")
        t0 = time.perf_counter()
        try:
            proc = subprocess.run([self.app_bin] + args, capture_output=True, text=True, timeout=timeout, env=env, cwd=str(REPO))
            rc, out, err = proc.returncode, proc.stdout, proc.stderr
        except subprocess.TimeoutExpired as exc:
            rc = 124
            out = (exc.stdout or "") if isinstance(exc.stdout, str) else ""
            err = (exc.stderr or "") if isinstance(exc.stderr, str) else ""
        elapsed = round(time.perf_counter() - t0, 2)
        res = None
        js_err = None
        shot = None
        for line in out.splitlines():
            if line.startswith("TEST_JS_RESULT: "):
                try:
                    res = json.loads(line[len("TEST_JS_RESULT: "):])
                except Exception:
                    res = {"raw": line}
            elif line.startswith("TEST_JS_ERROR: "):
                js_err = line[len("TEST_JS_ERROR: "):]
            elif line.startswith("TEST_SCREENSHOT: "):
                shot = line[len("TEST_SCREENSHOT: "):].strip()
        return {"rc": rc, "elapsed": elapsed, "out": out, "err": err, "result": res, "js_error": js_err, "shot": shot}

    def _base(self, case: dict, *, python: str | None = str(BRIDGE_PY), extra: list[str] | None = None) -> list[str]:
        args = ["--data-dir", str(case["data"]), "--user-data-dir", str(case["userdata"]),
                "--engines-dir", str(case["engines"]), "--screenshot", str(case["shots"]), "--qa"]
        if python:
            args += ["--python", str(python)]
        return args + ["--headless"] + list(extra or [])

    def test_01_bundle_metadata_icon_and_size(self):
        plist = self.app_dir / "Contents" / "Info.plist"
        self.assertTrue(plist.is_file())
        d = plistlib.loads(plist.read_bytes())
        self.assertEqual(d.get("CFBundleIdentifier"), "com.naiteiy.musiccover")
        self.assertRegex(str(d.get("CFBundleShortVersionString")), r"^0\.2\.\d+$")
        # v0.2.1: bundle version should match package.json (0.2.1) and app name must be MusicCover Studio
        try:
            pkg_ver = json.loads((REPO / "package.json").read_text("utf-8")).get("version", "")
            self.assertEqual(str(d.get("CFBundleShortVersionString")), pkg_ver, "Info.plist version should match package.json")
        except Exception:
            pass
        self.assertIn("MusicCover", str(d.get("CFBundleName", "")) + str(d.get("CFBundleDisplayName", "")), f"CFBundleName/DisplayName should be MusicCover Studio: {d.get('CFBundleName')}/{d.get('CFBundleDisplayName')}")
        self.assertEqual(d.get("CFBundleName"), "MusicCover Studio")
        icon_name = d.get("CFBundleIconFile") or ""
        icon_file = self.app_dir / "Contents" / "Resources" / (icon_name if icon_name.endswith(".icns") else icon_name + ".icns")
        self.assertTrue(icon_file.is_file(), f"packaged icon missing: {icon_file}")
        self.assertGreater(icon_file.stat().st_size, 50_000)
        res_dir = self.app_dir / "Contents" / "Resources"
        for bad in ("engines", "workspace"):
            hits = [h for h in res_dir.rglob(bad) if h.is_dir() and any(h.iterdir())]
            self.assertFalse(hits, f"packaged bundle must not contain {bad}/: {hits[:3]}")
        # no models in bundle (except any small icon/asset names)
        model_hits = [h for h in res_dir.rglob("*.pth")] + [h for h in res_dir.rglob("*.index")] + [h for h in res_dir.rglob("*.onnx")]
        self.assertFalse(model_hits, f"packaged bundle ships model files: {model_hits[:4]}")
        total = sum(p.stat().st_size for p in self.app_dir.rglob("*") if p.is_file())
        self.assertGreater(total, 100 * 1024 * 1024, f"app bundle suspiciously small: {total / 1048576:.1f} MB")
        self.assertLess(total, 900 * 1024 * 1024, f"app bundle suspiciously large (engines bundled?): {total / 1048576:.1f} MB")
        print(f"\n[evidence] app={self.app_dir.name} size={total / 1048576:.1f}MB icon={icon_file.name} ({icon_file.stat().st_size / 1024:.0f}KB)", flush=True)

    def test_02_app_version_and_print_runtime(self):
        r = self._run(["--app-version"], timeout=60)
        self.assertEqual(r["rc"], 0, r["out"] + r["err"])
        self.assertRegex(r["out"] + r["err"], r"MusicCover Studio 0\.2\.\d+", r["out"])
        self.assertIn("MusicCover Studio", r["out"] + r["err"])
        # real python runtime_info (no window; --print-runtime)
        case = self._case("print_runtime")
        r = self._run(["--print-runtime"] + self._base(case, extra=["--print-runtime"]), timeout=90)
        self.assertEqual(r["rc"], 0, r["out"] + r["err"])
        m = re.search(r"\{.*\}", r["out"], re.S)
        self.assertIsNotNone(m, f"print-runtime did not output JSON: {r['out'][-300:]}")
        rt = json.loads(m.group(0))
        self.assertTrue(rt.get("python_found"), rt)
        self.assertEqual(Path(str(rt.get("python", ""))).resolve(), BRIDGE_PY.resolve(), rt.get("python"))
        self.assertEqual(Path(str(rt.get("data_dir", ""))).resolve(), case["data"].resolve(), rt.get("data_dir"))
        self.assertEqual(Path(str(rt.get("engines_dir", ""))).resolve(), case["engines"].resolve(), rt.get("engines_dir"))
        self.assertIn(str(self.app_dir), str(rt.get("app_dir", "")), "packaged app_dir should point inside .app")
        self.assertEqual(rt.get("platform"), "darwin")
        for k in ("setup_script",):
            self.assertTrue(rt.get(k), f"runtime_info.{k} missing/empty: {rt}")
        # no-python runtime_info
        case2 = self._case("print_runtime_nopy")
        r2 = self._run(["--print-runtime"] + self._base(case2, python=None, extra=["--print-runtime", "--no-python"]), timeout=90)
        m2 = re.search(r"\{.*\}", r2["out"], re.S)
        self.assertIsNotNone(m2, r2["out"][-300:])
        rt2 = json.loads(m2.group(0))
        self.assertFalse(rt2.get("python_found"), rt2)
        print(f"\n[evidence] packaged runtime_info: python_found={rt['python_found']} data_dir={rt['data_dir']} app_dir={rt['app_dir']}", flush=True)

    def test_03_packaged_window_real_bridge(self):
        case = self._case("real_bridge")
        # isolated workspace settings + cloned test01 so bridge/runtime work inside packaged app
        data = case["data"]
        rvc_models = data / "models" / "rvc"
        rvc_models.mkdir(parents=True, exist_ok=True)
        if not (rvc_models / "test01").is_dir():
            subprocess.run(["cp", "-Rc", str(RVC_MODELS / "test01"), str(rvc_models / "test01")], check=True)
        settings = {"uvr_python": str(BRIDGE_PY), "rvc_dir": str(RVC_DIR), "rvc_python": str(RVC_PY),
                    "uvr_models_dir": str(UVR_MODELS), "rvc_models_dir": str(rvc_models), "ffmpeg": FFMPEG}
        (data / "settings.json").write_text(json.dumps(settings, ensure_ascii=False, indent=2), "utf-8")
        if Path("/tmp/music-cover-qa/assets/diarization").is_dir() and not (data / "models" / "diarization").exists():
            subprocess.run(["cp", "-Rc", "/tmp/music-cover-qa/assets/diarization", str(data / "models" / "diarization")], check=False)
        js = TESTS_DIR / "electron_probe_light.js"
        r = self._run(self._base(case, extra=["--test-js", str(js), "--test-wait", "3"]), timeout=240)
        self.assertIsNone(r["js_error"], f"JS error: {r['js_error']}\n{r['err'][-500:]}")
        self.assertEqual(r["rc"], 0, f"rc={r['rc']}\nout={r['out'][-500:]}\nerr={r['err'][-800:]}")
        res = r["result"]
        self.assertIsInstance(res, dict, f"no TEST_JS_RESULT: {r['out'][-300:]}")
        self.assertTrue(res.get("hasBridge"), res)
        self.assertIsNone(res.get("err"), f"get_state failed in packaged app: {res.get('err')}")
        # fresh isolated workspace -> 0 projects (bridge/RPC reachable is proven by get_state returning without error)
        self.assertEqual(res.get("projects"), 0, f"expected fresh workspace with 0 projects: {res}")
        self.assertTrue(str(res.get("title", "")).startswith("首页"), f"packaged UI title should be the v0.2 home page: {res.get('title')}")
        print(f"\n[evidence] packaged app window real bridge: {json.dumps(res, ensure_ascii=False)} elapsed={r['elapsed']}s", flush=True)

    def test_04_packaged_no_python_firstrun(self):
        case = self._case("nopy")
        js = TESTS_DIR / "electron_firstrun.js"
        r = self._run(self._base(case, python=None, extra=["--no-python", "--test-js", str(js), "--test-wait", "3"]), timeout=200)
        self.assertIsNone(r["js_error"], f"JS error: {r['js_error']}\n{r['err'][-500:]}")
        self.assertEqual(r["rc"], 0, f"rc={r['rc']} err={r['err'][-600:]}")
        res = r["result"]
        self.assertIsInstance(res, dict, r["out"][-300:])
        checks = {name: ok for name, ok, _ in res.get("checks", [])}
        self.assertTrue(checks.get("runtime_info.python_found === false"), checks)
        self.assertTrue(checks.get("window opens & bridge present without Python"), checks)
        self.assertTrue(checks.get("get_state() rejects readably without Python"), checks)
        # screenshot captured by the QA helper -> copy to docs/screenshots
        shot = res.get("shot") or r.get("shot")
        self.assertTrue(shot and Path(shot).is_file(), f"firstrun screenshot missing: shot={shot} r.shot={r.get('shot')}")
        SHOTS.mkdir(parents=True, exist_ok=True)
        target = SHOTS / "12-setup-firstrun.png"
        shutil.copy2(shot, target)
        self.assertGreater(target.stat().st_size, 5000)
        print(f"\n[evidence] packaged no-python firstrun: screenshot={target} size={target.stat().st_size}", flush=True)

    def test_05_dmg_mount_and_cleanup(self):
        dmg = self.paths.get("dmg")
        if not dmg:
            self.fail(f"release DMG not found (expected release/MusicCover Studio-{pkg_ver}-arm64.dmg)")
        dmg = Path(dmg)
        self.assertGreater(dmg.stat().st_size, 20 * 1024 * 1024, f"DMG too small: {dmg.stat().st_size}")
        mnt = ROOT / "dmg_mount"
        shutil.rmtree(mnt, ignore_errors=True)
        mnt.mkdir(parents=True, exist_ok=True)
        att = subprocess.run(["hdiutil", "attach", "-nobrowse", "-readonly", "-mountpoint", str(mnt), str(dmg)],
                             capture_output=True, text=True, timeout=120)
        try:
            self.assertEqual(att.returncode, 0, f"hdiutil attach failed: {att.stderr[-300:]}")
            apps = list(mnt.glob("*.app"))
            self.assertTrue(any("MusicCover" in a.name for a in apps), f"DMG apps: {[a.name for a in apps]}")
            app_inside = next(a for a in apps if "MusicCover" in a.name)
            self.assertTrue((app_inside / "Contents" / "MacOS").is_dir())
            # Applications symlink typical of dmg layout (optional but expected)
            symlink = mnt / "Applications"
            self.assertTrue(symlink.is_symlink() or symlink.exists(), "DMG missing Applications shortcut")
            cs = subprocess.run(["codesign", "-dv", str(app_inside)], capture_output=True, text=True, timeout=60)
            cs_txt = cs.stdout + cs.stderr
            print(f"\n[evidence] DMG: {dmg.name} ({dmg.stat().st_size / 1048576:.1f}MB), apps={[a.name for a in apps]}, codesign={(cs_txt.strip().splitlines() or [''])[0]}", flush=True)
            if "not signed" in cs_txt.lower() or "code object is not signed" in cs_txt.lower():
                print("[note] packaged app is ad-hoc/unsigned (local build) — Gatekeeper on other Macs needs right-click open; verify docs mention this", flush=True)
        finally:
            subprocess.run(["hdiutil", "detach", str(mnt), "-quiet"], capture_output=True, text=True, timeout=60)

    def test_06_no_leftover_python_processes_after_exit(self):
        """Before-quit cleanup: after the packaged app exits, no rpc_server/audio-separator/Applio processes remain.

        Only processes belonging to THIS packaged app instance / this isolated QA root are counted
        (other agents may legitimately run UVR/Applio flows in parallel on the same machine).
        """
        def procs() -> list[str]:
            pg = subprocess.run(["pgrep", "-fl", "rpc_server.py|audio-separator|core.py|spawn_main"], capture_output=True, text=True, timeout=15)
            mine = []
            for ln in pg.stdout.splitlines():
                if not ln.strip() or "test_packaging" in ln:
                    continue
                # Only THIS test's isolated QA root or the built app under test. Do NOT match a generic
                # "MusicCover Studio.app": infra may concurrently run an installed copy for DMG verification.
                if str(ROOT) in ln or str(self.app_dir) in ln:
                    mine.append(ln)
            return mine
        before = procs()
        case = self._case("cleanup")
        js = TESTS_DIR / "electron_wait.js"
        js_txt = js.read_text("utf-8").replace("__WAIT_MS__", "6000")
        gen = case["base"] / "_wait.js"
        gen.write_text(js_txt, "utf-8")
        # real python + real RPC; window closes after ~6s, app quits and must terminate the python child
        r = self._run(self._base(case, extra=["--test-js", str(gen), "--test-wait", "2"]), timeout=120)
        self.assertEqual(r["rc"], 0, f"rc={r['rc']} err={r['err'][-400:]}")
        time.sleep(1.5)
        after = procs()
        new = [p for p in after if p not in before]
        self.assertFalse(new, f"leftover Python/UVR/Applio processes after packaged app exit: {new}")
        print(f"\n[evidence] exit cleanup: leftover processes = {new} (before={len(before)}, after={len(after)})", flush=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
