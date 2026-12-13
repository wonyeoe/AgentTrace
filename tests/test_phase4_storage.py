"""사용자 WinError 5 보고 후 저장 경계 검증. 원인 확정이나 자동 재시도가 아니다."""

import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from agenttrace_core import records
from agenttrace_core.control import BusyError
from agenttrace_core.database import Database
from agenttrace_core.git_tracking import Collector
import test_phase2 as phase2


class StorageBoundaryTests(unittest.TestCase):
    # 기존 fixture만 재사용하며 기존 테스트와 검증 기준은 변경하지 않는다.
    setUp = phase2.Phase2Tests.setUp
    git = phase2.Phase2Tests.git
    run_task = phase2.Phase2Tests.run_task

    @staticmethod
    def fail_before(collector, args, **kwargs):
        raise OSError("synthetic baseline failure")

    def test_baseline_failure_closes_owned_handles_before_replace(self):
        opened = []
        replacements = []
        original_open, original_replace = Path.open, os.replace

        def tracked_open(path, *args, **kwargs):
            stream = original_open(path, *args, **kwargs)
            opened.append((path, stream))
            return stream

        def checked_replace(source, target):
            source, target = Path(source), Path(target)
            for path, stream in opened:
                if path in (source, target):
                    self.assertTrue(stream.closed, f"교체 시 내부 핸들이 열림: {path.name}")
            if target.name == "task.json":
                replacements.append(target.exists())
            return original_replace(source, target)

        with patch.object(Path, "open", tracked_open), patch.object(os, "replace", checked_replace), \
                patch.object(Collector, "_git", self.fail_before):
            task = self.run_task("Path('should-not-exist').write_text('bad'); ")
        self.assertEqual(replacements, [False, True])
        self.assertEqual(task["status"], "failed")
        self.assertTrue(all(stream.closed for _, stream in opened))
        self.assertFalse((self.project / "should-not-exist").exists())

    def test_final_replace_denial_preserves_old_summary_tmp_and_pending_database(self):
        original_replace = os.replace
        captured = {}

        def deny_final(source, target):
            source, target = Path(source), Path(target)
            if target.name == "task.json" and target.exists():
                captured.update(path=target, old=target.read_bytes(), temporary=source.read_bytes())
                raise PermissionError(13, "synthetic replacement denied", str(source), 5, str(target))
            return original_replace(source, target)

        with patch.object(os, "replace", deny_final), patch.object(Collector, "_git", self.fail_before):
            with self.assertRaisesRegex(OSError, "최종 저장 실패") as caught:
                self.run_task("Path('should-not-exist').write_text('bad'); ")
        self.assertIsInstance(caught.exception.__cause__, PermissionError)
        target = captured["path"]
        self.assertEqual(target.read_bytes(), captured["old"])
        self.assertEqual(target.with_name("task.json.tmp").read_bytes(), captured["temporary"])
        self.assertEqual(json.loads(captured["old"])["status"], "running")
        self.assertEqual(json.loads(captured["temporary"])["status"], "failed")
        self.assertFalse((self.project / "should-not-exist").exists())
        with Database(self.service.db_path, readonly=True) as db:
            row = db.get_task(target.parent.name)
            self.assertEqual((row["persistence_status"], row["lifecycle"]), ("pending", "running"))
        with self.assertRaises(BusyError):
            self.run_task()

    @unittest.skipUnless(os.name == "nt", "Windows 파일 공유 모드 경계 검증")
    def test_windows_open_reader_blocks_replace_until_explicit_close(self):
        target = self.base / "synthetic-summary.json"
        records.save_json(target, {"state": "original"})
        original = target.read_bytes()
        with target.open("rb") as reader:
            with self.assertRaises(PermissionError) as caught:
                records.save_json(target, {"state": "new"})
            self.assertIn(caught.exception.winerror, (5, 32))
            self.assertEqual(reader.read(), original)
            self.assertEqual(target.read_bytes(), original)
        self.assertTrue(target.with_name(target.name + ".tmp").exists())
        # 원인을 통제한 fixture에서만 명시적 재호출. 제품의 자동 재시도가 아니다.
        records.save_json(target, {"state": "new"})
        self.assertEqual(json.loads(target.read_text(encoding="utf-8")), {"state": "new"})


if __name__ == "__main__":
    unittest.main()
