"""真实 Windows PowerShell 5.1 安装入口。隔离路径，禁止联网安装引擎和模型。"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


@unittest.skipUnless(sys.platform == "win32", "需要 Windows PowerShell")
class SetupWindowsTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "测试 应用"
        scripts = self.root / "scripts"
        scripts.mkdir(parents=True)
        for filename in ("setup_windows.ps1", "configure_settings.py"):
            shutil.copy2(SCRIPTS / filename, scripts)
        (scripts / "download_models.py").write_text(
            "import os, pathlib\n"
            "pathlib.Path(os.environ['MUSIC_COVER_DATA'], 'downloaded').touch()\n"
            "raise SystemExit(int(os.environ['TEST_EXIT']))\n", encoding="utf-8",
        )
        self.workspace = self.root / "用户 工作区"
        self.workspace.mkdir()
        self.settings = self.workspace / "settings.json"
        self.settings.write_text('{"language":"en","custom":7}', encoding="utf-8")
        self.engines = self.root / "测试 引擎"

    def run_setup(self, *extra, python=True, code=0):
        # 跳过环境安装后只检查 uv --version，此处用 Python 充当版本命令。
        env = dict(os.environ, UV_BIN=sys.executable, TEST_EXIT=str(code),
                   MUSIC_COVER_DATA=str(self.root / "不应使用"))
        env["PATH"] = str(Path(sys.executable).parent) if python else os.environ["SystemRoot"]
        result = subprocess.run(
            [shutil.which("powershell.exe"), "-NoProfile", "-NonInteractive", "-ExecutionPolicy",
             "Bypass", "-File", str(self.root / "scripts/setup_windows.ps1"),
             "-EnginesDir", str(self.engines), "-WorkspaceDir", str(self.workspace),
             "-WithModels", "-Yes", "-NoUvInstall", "-SkipApp", "-SkipEngines", *extra],
            cwd=self.root, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            encoding="utf-8", errors="replace", timeout=45,
        )
        self.assertEqual(result.returncode, 0, result.stdout)
        return result.stdout

    def test_help(self):
        self.assertIn("-WorkspaceDir", self.run_setup("-Help"))
        self.assertFalse(self.engines.exists())

    def test_success_and_download_failure_keep_workspace_and_language(self):
        for code, expected in [(0, "下载完成（缺失项已安装）"), (1, "模型下载未全部成功")]:
            with self.subTest(code=code):
                self.assertIn(expected, self.run_setup(code=code))
                self.assertTrue(self.engines.is_dir())
                (self.workspace / "downloaded").unlink()
                settings = json.loads(self.settings.read_text("utf-8"))
                self.assertEqual(settings["language"], "en")
                self.assertEqual(settings["custom"], 7)
                self.assertEqual(Path(settings["uvr_models_dir"]), self.workspace / "models/uvr")
                self.assertFalse((self.root / "不应使用").exists())

    def test_no_python_is_nonfatal(self):
        self.assertIn("无法下载模型", self.run_setup(python=False))
        self.assertFalse((self.workspace / "downloaded").exists())
