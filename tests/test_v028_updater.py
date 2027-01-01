"""v0.2.8 static checks: version bump 0.2.8, updater wiring (API 33 = 18 backend + 15 native),
renderer files, built dist assets and updater unit tests.

Run: python3 -m unittest tests.test_v028_updater -v
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _read(rel: str) -> str:
    return (REPO / rel).read_text("utf-8")


class V028UpdaterStaticTest(unittest.TestCase):
    def test_01_version_surfaces_028(self):
        pkg = json.loads(_read("package.json"))
        web = json.loads(_read("web/package.json"))
        self.assertEqual(pkg.get("version"), "0.2.8")
        self.assertEqual(web.get("version"), "0.2.8")
        m = re.search(r'def app_version\(\) -> str:\s*\n\s*return "([^"]+)"', _read("backend/config.py"))
        self.assertIsNotNone(m, "backend app_version() not found")
        self.assertEqual(m.group(1), "0.2.8")
        for rel, needle in (
            ("web/src/lib/store.ts", "version: '0.2.8'"),
            ("web/src/components/SidebarNav.vue", "'0.2.8'"),
            ("web/src/pages/SettingsPage.vue", "'0.2.8'"),
            ("web/src/App.vue", "MusicCover Studio v0.2.8"),
        ):
            self.assertIn(needle, _read(rel), f"{rel} missing {needle}")

    def test_02_api_counts_18_backend_15_native_33(self):
        pre = _read("electron/preload.js")

        def methods(const_name: str) -> list[str]:
            m = re.search(r"const " + const_name + r"\s*=\s*Object\.freeze\(\[(.*?)\]\)", pre, re.S)
            self.assertIsNotNone(m, f"preload {const_name} block not found")
            body = re.sub(r"//[^\n]*", "", m.group(1))
            return re.findall(r"'([a-z_]+)'", body)

        backend, native = methods("BACKEND_METHODS"), methods("NATIVE_METHODS")
        self.assertEqual(len(backend), 18, backend)
        self.assertEqual(len(native), 15, native)
        self.assertEqual(len(set(backend) | set(native)), 33)
        for name in ("update_check", "update_download", "update_install", "copy_text"):
            self.assertIn(name, native)
        main = _read("electron/main.js")
        for name in ("update_check", "update_download", "update_install"):
            self.assertIn(f"'{name}'", main, f"main.js whitelist missing {name}")
        self.assertIn("handleUpdateCheck", main)
        self.assertIn("handleUpdateDownload", main)
        self.assertIn("handleUpdateInstall", main)
        self.assertIn("mc:update-progress", main)
        self.assertIn("onUpdateProgress", pre)
        self.assertIn("offUpdateProgress", pre)
        tp = _read("tests/test_packaging.py")
        self.assertIn("len(native), 15", tp)
        self.assertIn("len(set(backend) | set(native)), 33", tp)
        self.assertIn('"update_check", "update_download", "update_install"', tp)

    def test_03_updater_files_and_ui_wiring(self):
        for rel in (
            "electron/updater.js",
            "web/src/lib/updater.ts",
            "web/src/lib/markdown.ts",
            "web/src/components/UpdateModal.vue",
            "web/src/lib/locales/en/update.ts",
            "tests/unit_updater.js",
            "tests/unit_markdown.test.mjs",
            "tests/run_updater_qa.py",
            "tests/update_mock_server.py",
            "tests/electron_updater_modal.js",
            "tests/electron_updater_swap.js",
            "tests/electron_reveal_copy.js",
            "tests/unit_path_guard.js",
            "tests/unit_clipboard.test.mjs",
            "electron/path_guard.js",
            "web/src/lib/clipboard.ts",
        ):
            self.assertTrue((REPO / rel).is_file(), f"missing {rel}")
        app = _read("web/src/App.vue")
        self.assertIn("UpdateModal", app)
        self.assertIn("scheduleStartupUpdateCheck", app)
        self.assertIn("bindUpdateProgress", app)
        settings = _read("web/src/pages/SettingsPage.vue")
        for needle in ('data-testid="settings-update"', 'data-testid="settings-check-update"', "checkForUpdate"):
            self.assertIn(needle, settings)
        modal = _read("web/src/components/UpdateModal.vue")
        for needle in ('data-testid="update-modal"', 'data-testid="update-primary"', 'data-testid="update-notes"', "强制升级", "立即升级", "退出应用", "正在安装更新并重启应用"):
            self.assertIn(needle, modal)
        i18n = _read("web/src/lib/i18n.ts")
        self.assertIn("enUpdate", i18n)
        upd = _read("web/src/lib/updater.ts")
        for needle in ("scheduleStartupUpdateCheck", "checkForUpdate", "startUpgrade", "update_check", "update_download", "update_install", "window_close"):
            self.assertIn(needle, upd)
        core = _read("electron/updater.js")
        for needle in ("/releases/latest", "sha256", "codesign", "ditto", "buildMacSwapScript", "buildWinSwapScript", "buildUpdateInfo", "downloadAndStage", "installUpdate"):
            self.assertIn(needle, core)
        self.assertNotIn("-x64-setup", core.split("function selectAsset")[1].split("function buildUpdateInfo")[0])
        # QA/test hooks live in main.js
        main_js = _read("electron/main.js")
        for needle in ("MC_UPDATE_FEED", "MC_UPDATE_CURRENT_VERSION", "MC_UPDATE_INSTALL_DRY", "MC_UPDATE_APP_PATH", "MC_UPDATE_RELAUNCH"):
            self.assertIn(needle, main_js)

    def test_04_web_dist_built_for_028(self):
        html = _read("web/dist/index.html")
        m = re.search(r'src="/assets/(index-[A-Za-z0-9_-]+\.js)"', html) or re.search(r'src="\./assets/(index-[A-Za-z0-9_-]+\.js)"', html)
        self.assertIsNotNone(m, "dist index.js script not found in web/dist/index.html")
        js_path = REPO / "web" / "dist" / "assets" / m.group(1)
        self.assertTrue(js_path.is_file(), f"missing built asset {js_path}")
        js = js_path.read_text("utf-8", "ignore")
        for needle in ("update_check", "update_download", "update_install", "强制升级", "settings-update", "update-modal", "已是最新版本"):
            self.assertIn(needle, js, f"built dist missing {needle}")
        css_files = list((REPO / "web" / "dist" / "assets").glob("style-*.css"))
        self.assertTrue(css_files, "no built style asset")
        css = "\n".join(p.read_text("utf-8", "ignore") for p in css_files)
        self.assertIn("upd-modal", css)
        self.assertIn("update-row", css)
        self.assertIn("upd-notes", css)

    def test_05_docs_updated(self):
        el = _read("docs/ELECTRON.md")
        for needle in ("v0.2.8", "原生方法（15", "API 33", "update_check", "update_download", "update_install", "5.8 v0.2.8", "MC_UPDATE_FEED"):
            self.assertIn(needle, el)
        inst = _read("docs/INSTALL.md")
        for needle in ("v0.2.8", "5.5 应用内更新", "logs/update.log", "强制升级弹窗"):
            self.assertIn(needle, inst)

    def test_06_unit_tests_node(self):
        for js in ("tests/unit_updater.js", "tests/unit_markdown.test.mjs", "tests/unit_path_guard.js", "tests/unit_clipboard.test.mjs"):
            r = subprocess.run(["node", js], cwd=str(REPO), capture_output=True, text=True, timeout=120)
            self.assertEqual(r.returncode, 0, f"{js} failed:\n{r.stdout[-800:]}\n{r.stderr[-800:]}")
            self.assertIn(("ALL PASS" if ("unit_updater" in js or "unit_markdown" in js or "unit_clipboard" in js) else "PASS"), r.stdout, js)

    def test_07_qa_harness_static(self):
        for py in ("tests/run_updater_qa.py", "tests/update_mock_server.py", "tests/test_v028_updater.py"):
            r = subprocess.run([sys.executable, "-m", "py_compile", py], cwd=str(REPO), capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
        qa = _read("tests/run_updater_qa.py")
        for needle in ("electron_updater_modal.js", "electron_updater_missing.js", "electron_updater_latest.js", "electron_updater_error.js", "electron_updater_swap.js"):
            self.assertIn(needle, qa)
        ms = _read("tests/update_mock_server.py")
        for needle in ("/update.json", "/current.json", "/missing.json", "/error", "/asset.zip", "digest"):
            self.assertIn(needle, ms)


if __name__ == "__main__":
    unittest.main(verbosity=2)
