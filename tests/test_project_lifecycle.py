"""用隔离工作区验证项目提交、删除、任务归属和模型安装。不需要 GPU 或网络。"""
import io
from pathlib import Path
import shutil
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import wave

from backend import bridge, config, diarization, downloads, mixer, rvc, separation, store
from backend.jobs import Job


class WorkspaceTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        paths = {key: self.root / key.split("_")[0].lower() for key in (
            "PROJECTS_DIR", "MODELS_DIR", "DATASETS_DIR", "UPLOADS_DIR", "LOGS_DIR", "EXPORTS_DIR",
        )}
        self.enterContext(patch.multiple(config, WORKSPACE=self.root, SETTINGS_FILE=self.root / "settings.json", **paths))
        self.enterContext(patch.object(store, "APP_STATE_FILE", self.root / "app_state.json"))
        config.ensure_workspace()
        self.api = bridge.Api()


class BackgroundTest(WorkspaceTest):
    def test_setup_checks_entire_queue_and_excludes_new_submissions(self):
        with patch("backend.jobs.threading.Thread.start"):
            self.api._manager.runners["test"] = lambda *args: {}
            for status in ("queued", "running"):
                job_id = self.api.submit("test", {"project_id": "p_00000001", "model_id": "demo",
                                                  "ephemeral": True, "path": "private"})["id"]
                job = self.api._manager._jobs[job_id]
                job.status = status
                for _ in range(25):
                    later = self.api.submit("test")["id"]
                    self.api._manager._jobs[later].status = "done"
                self.assertNotIn(job_id, [j["id"] for j in self.api.jobs()])
                summary, = self.api.jobs(1, True)
                for item in (summary, self.api.job(job_id)):
                    self.assertEqual(item["project_id"], "p_00000001")
                    self.assertEqual(item["model_id"], "demo")
                    self.assertTrue(item["ephemeral"])
                    self.assertNotIn("path", item)
                self.assertFalse(self.api.prepare_setup())
                job.status = "done"
            self.assertTrue(self.api.prepare_setup())
            with self.assertRaisesRegex(RuntimeError, "安装已在进行中"):
                self.api.submit("test")

    def test_interrupted_archive_and_invalid_mirror(self):
        dep = next(d for d in diarization.deps() if d["id"] == "diarization.segmentation")
        dest = Path(dep["dest"])
        marker = dest / dep["marker"]
        marker.parent.mkdir(parents=True)
        marker.touch()
        (dest / "README").write_bytes(b"keep")
        job = Job("j_test", "download_deps", {})

        def download(url, target, *args, **kwargs):
            data = b"ok" if url.endswith("valid") else b""
            with tarfile.open(target, "w:bz2") as archive:
                entry = tarfile.TarInfo("alternate/model.onnx")
                entry.size = len(data)
                archive.addfile(entry, io.BytesIO(data))
            return True

        dep["urls"] = ["https://test.invalid/empty"]
        with patch.object(downloads, "missing_deps", return_value=[dep]), \
                patch.object(downloads, "_download_to", side_effect=download) as transfer:
            with self.assertRaisesRegex(RuntimeError, "依赖下载失败"):
                downloads.download_missing(job)
            self.assertIsNone(diarization._seg_model_path())
            dep["urls"].append("https://test.invalid/valid")
            self.assertEqual(downloads.download_missing(job), [dep["id"]])
            self.assertEqual(diarization._seg_model_path(), marker.resolve())
            self.assertEqual(marker.read_bytes(), b"ok")
            self.assertEqual((dest / "README").read_bytes(), b"keep")
            self.assertEqual(downloads.download_missing(job), [])
            self.assertEqual(transfer.call_count, 3)


class ProjectTest(WorkspaceTest):
    def setUp(self):
        super().setUp()
        self.pid = "p_00000001"
        self.directory = store.project_dir(self.pid)
        self.stems = self.directory / "stems"
        self.stems.mkdir(parents=True)
        self.project = {"id": self.pid, "name": "回归", "stems": []}
        self.job = Job("j_test", "separate", {})
        self.add_track("instrumental")
        self.source = self.add_track("vocals")
        self.old = self.add_track("converted", model_id="test", source_stem_id=self.source["id"])
        store.save_project(self.project)
        self.before = self.files()

    def add_track(self, kind, **extra):
        path = self.stems / (kind + ".wav")
        with wave.open(str(path), "wb") as wav:
            wav.setparams((1, 2, 44100, 0, "NONE", "NONE"))
            wav.writeframes(b"\0" * 44100)
        return store.add_stem(self.project, kind=kind, label=kind, rel="stems/" + path.name,
                              duration=0.5, channels=1, sample_rate=44100, **extra)

    def files(self):
        return {f.name: f.read_bytes() for f in self.stems.iterdir()}

    def assert_intact(self):
        self.assertEqual(store.get_project(self.pid), self.project)
        self.assertEqual(self.files(), self.before)
        self.assertFalse(list(self.directory.glob("project.json.tmp*")))
        self.assertFalse(list(self.directory.glob(".tmp_convert_*")))

    def separate(self):
        entries = []
        for stem in self.project["stems"][:2]:
            src = self.directory / Path(stem["rel"]).name
            shutil.copyfile(self.directory / stem["rel"], src)
            entries.append(dict(stem, name=src.name, src=src))
        with patch.object(separation.media, "probe", return_value=self.source):
            return separation._finalize_stems(self.job, self.pid, self.directory, {}, entries)

    def test_second_move_and_json_replace_failures(self):
        replace = Path.replace
        for name in ("vocals.wav", "project.json"):
            def fail(path, dst):
                if path.name == name or Path(dst).name == name:
                    raise PermissionError(name)
                return replace(path, dst)
            with self.subTest(name=name), patch.object(Path, "replace", fail):
                with self.assertRaises(PermissionError):
                    self.separate()
                self.assert_intact()
        stems = self.separate()
        self.assertEqual(store.get_project(self.pid)["stems"], stems)
        self.assertEqual(set(self.files()), {Path(s["rel"]).name for s in stems})
        self.assertEqual(len(stems), 2)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "需要 FFmpeg")
    def test_conversion_batch_failure_then_export_old_project(self):
        (self.directory / "new.pth").write_bytes(b"test")
        model = {"dir": str(self.directory), "id": "test", "name": "test",
                 "checkpoints": [{"id": "c_bbbbbbbb", "rel": "new.pth", "label": "new"}]}

        def infer(args, **kwargs):
            shutil.copyfile(self.directory / self.source["rel"], args[args.index("--output-path") + 1])
            return {"returncode": 0, "lines": []}

        params = dict(project_id=self.pid, model_id="test", checkpoint_id="c_bbbbbbbb",
                      stem_ids=[self.source["id"], "s_ffffffff"])
        with patch.object(rvc, "get_model", return_value=model), \
                patch.object(rvc, "require_rvc_env", return_value=(self.directory, sys.executable, self.directory)), \
                patch.object(rvc, "run_applio", side_effect=infer):
            with self.assertRaisesRegex(RuntimeError, "源音轨不存在"):
                rvc.convert_task(self.job, params)
            self.assert_intact()
            params["stem_ids"].pop()
            with patch.object(store, "save_project", side_effect=OSError("保存失败")):
                with self.assertRaisesRegex(OSError, "保存失败"):
                    rvc.convert_task(self.job, params)
            self.assert_intact()
            result = mixer.export_mix_task(self.job, {"project_id": self.pid, "format": "wav",
                                                      "tracks": [{"stem_id": self.old["id"]}]})
            self.assertGreater(Path(result["path"]).stat().st_size, 44)
            rvc.convert_task(self.job, params)
            self.assertFalse((self.directory / self.old["rel"]).exists())
            self.assertEqual(len(self.files()), 3)
            # 同一保存点重试也不能覆盖项目仍在引用的文件。
            current = store.get_project(self.pid)
            current_files = self.files()
            with patch.object(store, "save_project", side_effect=OSError("保存失败")):
                with self.assertRaisesRegex(OSError, "保存失败"):
                    rvc.convert_task(self.job, params)
            self.assertEqual(store.get_project(self.pid), current)
            self.assertEqual(self.files(), current_files)

    def test_cascade_delete_only_after_json_commit(self):
        with patch.object(store, "save_project", side_effect=OSError("保存失败")):
            with self.assertRaises(OSError):
                self.api.delete_stem(self.pid, self.source["id"])
            self.assert_intact()
        self.api.delete_stem(self.pid, self.source["id"])
        self.assertEqual(set(self.files()), {"instrumental.wav"})
        self.assertEqual(store.get_project(self.pid)["stems"], self.project["stems"][:1])

    def test_locked_project_keeps_all_files_and_active_pointer(self):
        store.set_active_project(self.pid)
        lock = (store.project_file(self.pid).open("rb") if sys.platform == "win32"
                else patch.object(Path, "rename", side_effect=PermissionError("busy")))
        with lock, self.assertRaisesRegex(RuntimeError, "占用"):
            self.api.delete_project(self.pid)
        self.assert_intact()
        self.assertEqual(store.get_active_project(), self.project)
        self.assertTrue(self.api.delete_project(self.pid))
        self.assertIsNone(store.get_active_project())

    def test_cleanup_failure_is_reported_and_retryable(self):
        self.project["ephemeral"] = True
        store.save_project(self.project)
        with patch.object(shutil, "rmtree", side_effect=PermissionError("busy")):
            result = self.api.cleanup_tool_projects()
        self.assertEqual(result["deleted"], 0)
        self.assertIn("busy", result["failed"][0])
        self.assertEqual(store.list_projects(), [])
        self.assertEqual(store.pending_deletions(), [self.pid])
        # 重试仅能清理待删除目录，即使相同 ID 出现新项目也不会误删。
        store.save_project(self.project)
        store.set_active_project(self.pid)
        self.assertTrue(self.api.delete_project(self.pid, pending_only=True))
        self.assertEqual(store.pending_deletions(), [])
        self.assertEqual(store.get_active_project(), self.project)
