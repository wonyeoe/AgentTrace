"""가상 Codex와 임시 Git 저장소를 사용하는 Phase 2 검증. 실제 Codex 호출 없음."""

from contextlib import closing
import io
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import uuid

import agenttrace as app
from agenttrace_core.database import Database, RecordConflict
from agenttrace_core.git_tracking import Collector, Limits, compare, parse_status, read_report, write_report
from agenttrace_core.services import TaskService
from test_agenttrace import EVENTS


class Phase2Tests(unittest.TestCase):
    def setUp(self):
        root = app.ROOT / ".agenttrace-test"
        root.mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=root)
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.project = self.base / "한글 공백 프로젝트"
        self.project.mkdir()
        self.git("init", "--quiet")
        self.data = self.base / "data"
        self.service = TaskService(self.data)
        self.task_id = str(uuid.uuid4())
        self.directory = self.base / "observations"
        self.collector = Collector(self.project, self.directory, self.task_id, data=self.data)

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.project), *args], check=True, capture_output=True).stdout

    def put(self, name, text):
        target = self.project / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text.encode("utf-8") if isinstance(text, str) else text)

    def baseline(self):
        self.put("file.txt", "base\n")
        self.git("add", "--", "file.txt")
        # 사용자 저장소가 아닌 매 테스트의 새 임시 저장소에만 fixture commit 생성.
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "-c", "commit.gpgSign=false", "commit", "--quiet", "-m", "fixture")

    def observe(self, action=lambda: None):
        before = self.collector.capture("before")
        action()
        after = self.collector.capture("after")
        return compare(self.directory, self.task_id, before, after)

    def run_task(self, script=""):
        code = "import sys; from pathlib import Path; sys.stdin.buffer.read(); " + script
        code += f"\nsys.stdout.buffer.write({(chr(10).join(json.dumps(e) for e in EVENTS) + chr(10)).encode()!r})"
        return self.service.run("fixture", project=self.project, command=[sys.executable, "-c", code])

    def test_unborn_head_and_no_changes(self):
        report = self.observe()
        self.assertEqual(report["status"], "complete")
        self.assertTrue(report["no_changes"])
        self.assertIsNone(report["captures"][0]["head"])

    def test_clean_tracked_baseline_detects_modification(self):
        self.baseline()
        report = self.observe(lambda: self.put("file.txt", "base\nnew\n"))
        change = report["changes"][0]
        self.assertFalse(change["pre_existing"])
        self.assertEqual(change["attribution"], "observed_during_run")
        self.assertIn("+new", change["interval_diff"])

    def test_dirty_staged_unstaged_and_untracked_preserved(self):
        self.baseline()
        self.put("file.txt", "staged\n")
        self.git("add", "--", "file.txt")
        self.put("file.txt", "staged\nuser\n")
        self.put("기존 파일.txt", "user\n")
        index = (self.project / ".git" / "index").read_bytes()
        report = self.observe()
        self.assertTrue(report["no_changes"])
        item = report["captures"][0]["files"]["file.txt"]
        self.assertEqual(item["status"], {"index": "M", "worktree": "M"})
        self.assertIn("staged_diff", item)
        self.assertIn("unstaged_diff", item)
        self.assertTrue(all(c["pre_existing"] for c in report["changes"]))
        self.assertEqual(index, (self.project / ".git" / "index").read_bytes())
        self.assertEqual((self.project / "file.txt").read_bytes(), b"staged\nuser\n")

    def test_same_dirty_file_additional_change_has_separate_diff(self):
        self.baseline()
        self.put("file.txt", "base\nuser\n")
        report = self.observe(lambda: self.put("file.txt", "base\nuser\nadditional\n"))
        change = report["changes"][0]
        self.assertTrue(change["pre_existing"])
        self.assertIn("+additional", change["interval_diff"])
        self.assertNotIn("+user", change["interval_diff"])

    def test_new_and_deleted_files(self):
        self.baseline()
        def action():
            (self.project / "file.txt").unlink()
            self.put("new.txt", "new\n")
        report = self.observe(action)
        self.assertEqual({c["path"]: c["kind"] for c in report["changes"]}, {"file.txt": "deleted", "new.txt": "added"})

    def test_untracked_same_file_comparison(self):
        self.put("한글 공백.txt", "before\n")
        report = self.observe(lambda: self.put("한글 공백.txt", "after\n"))
        self.assertTrue(report["changes"][0]["pre_existing"])
        self.assertIn("-before", report["changes"][0]["interval_diff"])

    def test_staging_only_is_observed(self):
        self.baseline()
        self.put("file.txt", "user\n")
        report = self.observe(lambda: self.git("add", "--", "file.txt"))
        self.assertEqual(report["changes"][0]["kind"], "state_only")
        self.assertIn("index", report["changes"][0]["changed_layers"])

    def test_staged_rename_is_git_hint(self):
        self.baseline()
        def action():
            (self.project / "file.txt").rename(self.project / "이름 변경.txt")
            self.git("add", "-A")
        report = self.observe(action)
        hint = report["captures"][1]["files"]["이름 변경.txt"]["status"]
        self.assertEqual(hint["old_path"], "file.txt")
        self.assertEqual(hint["rename_basis"], "git_similarity_hint")

    def test_status_parser_preserves_newline_spaces_and_rename(self):
        parsed = parse_status("R  새 이름\n.txt\0옛 이름.txt\0?? 공백.txt\0".encode())
        self.assertEqual(parsed["새 이름\n.txt"]["old_path"], "옛 이름.txt")
        with self.assertRaises(ValueError):
            parse_status(b"?? truncated")

    def test_binary_hash_without_body_or_false_no_changes(self):
        self.put("binary.bin", b"a\0b")
        report = self.observe(lambda: self.put("binary.bin", b"a\0c"))
        self.assertEqual(report["status"], "partial")
        self.assertIsNone(report["no_changes"])
        item = report["captures"][0]["files"]["binary.bin"]["worktree"]
        self.assertEqual(item["state"], "binary")
        self.assertIn("sha256", item)
        self.assertNotIn("artifact", item)

    def test_large_file_and_file_count_limits(self):
        self.collector.limits = Limits(file_bytes=4, files=1)
        self.put("a.txt", "too large")
        self.put("b.txt", "b")
        report = self.observe()
        reasons = {i["reason"] for i in report["captures"][0]["issues"]}
        self.assertTrue({"file_bytes_limit", "file_count_limit"} <= reasons)
        self.assertIsNone(report["no_changes"])

    def test_command_output_limit_is_failed_not_empty(self):
        self.collector.limits = Limits(command_bytes=1)
        report = self.observe()
        self.assertEqual(report["status"], "failed")
        self.assertIsNone(report["no_changes"])
        issue = next(i for i in report["captures"][0]["issues"] if i["reason"] == "capture_failed")
        self.assertTrue(issue["command"]["limited"])
        self.assertIn("exit_code", issue["command"])
        self.assertTrue((self.directory / issue["command"]["stderr"]).is_file())

    def test_check_ignore_accepts_literal_filenames_without_pathspec_magic(self):
        self.put("한글 [1] 공백.txt", "fixture\n")
        report = self.observe()
        self.assertEqual(report["status"], "complete")
        self.assertTrue(report["no_changes"])
        for capture in report["captures"]:
            self.assertEqual(capture["files"]["한글 [1] 공백.txt"]["worktree"]["state"], "text")
            checks = [c for c in capture["commands"] if c["args"][0] == "check-ignore"]
            self.assertEqual(len(checks), 1)
            self.assertEqual(checks[0]["exit_code"], 1)  # 일치하는 ignore 규칙 없음

    def test_total_storage_limit_is_explicit(self):
        self.collector.limits = Limits(total_bytes=1)
        report = self.observe()
        self.assertEqual(report["status"], "failed")
        self.assertIsNone(report["no_changes"])

    def test_tracked_secrets_and_ignored_files_excluded(self):
        self.put(".env", "synthetic-secret")
        self.put(".gitignore", "ignored.txt\n")
        self.put("ignored.txt", "synthetic-ignored")
        self.git("add", "-f", "--", ".env", "ignored.txt")
        report = self.observe()
        for name in (".env", "ignored.txt"):
            self.assertEqual(report["captures"][0]["files"][name]["index"]["state"], "excluded")
        for file in self.directory.rglob("*"):
            if file.is_file():
                self.assertNotIn(b"synthetic-secret", file.read_bytes())
                self.assertNotIn(b"synthetic-ignored", file.read_bytes())

    def test_git_failure_is_failed(self):
        with patch("agenttrace_core.git_tracking.subprocess.Popen", side_effect=OSError("fixture")):
            report = self.observe()
        self.assertEqual(report["status"], "failed")
        self.assertIsNone(report["no_changes"])

    def test_baseline_failure_prevents_coding(self):
        original = Collector._git
        def fail(collector, args, **kwargs):
            if collector.result["phase"] == "before":
                raise OSError("fixture")
            return original(collector, args, **kwargs)
        with patch.object(Collector, "_git", fail):
            task = self.run_task("Path('should-not-exist').write_text('bad'); ")
        self.assertEqual(task["status"], "failed")
        self.assertFalse((self.project / "should-not-exist").exists())
        self.assertEqual(self.service.changes(task["task_id"])["status"], "failed")

    def test_after_failure_does_not_change_coding_success(self):
        original = Collector._git
        def fail(collector, args, **kwargs):
            if collector.result["phase"] == "after":
                raise OSError("fixture")
            return original(collector, args, **kwargs)
        with patch.object(Collector, "_git", fail):
            task = self.run_task()
        self.assertEqual(task["status"], "succeeded")
        self.assertEqual(self.service.changes(task["task_id"])["status"], "failed")

    def test_coding_failure_still_has_after_capture(self):
        task = self.run_task("sys.exit(7); ")
        self.assertEqual(task["status"], "failed")
        self.assertEqual(len(self.service.changes(task["task_id"])["captures"]), 2)

    def test_git_db_failure_and_idempotent_sync(self):
        with patch.object(Database, "save_git", side_effect=sqlite3.OperationalError("fixture")):
            task = self.run_task()
        self.assertEqual(task["status"], "succeeded")
        self.assertEqual(self.service.changes(task["task_id"])["persistence_status"], "pending")
        raw = {p.name: p.read_bytes() for p in (self.service.tasks / task["task_id"]).iterdir() if p.is_file()}
        self.service.sync(task["task_id"])
        self.service.sync(task["task_id"])
        self.assertEqual(self.service.changes(task["task_id"])["persistence_status"], "synced")
        self.assertEqual(raw, {p.name: p.read_bytes() for p in (self.service.tasks / task["task_id"]).iterdir() if p.is_file()})
        with Database(self.service.db_path, readonly=True) as db:
            self.assertEqual(db.connection.execute("SELECT count(*) FROM git_captures").fetchone()[0], 2)

    def test_raw_artifact_tamper_rejected(self):
        report = self.observe()
        write_report(self.directory, report)
        relative = next(iter(report["artifact_hashes"]))
        (self.directory / relative).write_bytes(b"tampered")
        with self.assertRaises(RecordConflict):
            read_report(self.directory, self.task_id)

    def test_observation_db_mismatch_rejected(self):
        task = self.run_task()
        path = self.service.tasks / task["task_id"] / "git" / "observation.json"
        report = json.loads(path.read_text(encoding="utf-8"))
        report["no_changes"] = False
        path.write_text(json.dumps(report), encoding="utf-8")
        with self.assertRaises(RecordConflict):
            self.service.changes(task["task_id"])

    def test_cli_retrieves_without_git_or_codex(self):
        task = self.run_task()
        with patch("subprocess.Popen", side_effect=AssertionError("조회 중 프로세스 호출")), patch("sys.stdout", new_callable=io.StringIO) as out:
            code = app.main(["changes", task["task_id"], "--data-dir", str(self.data)])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out.getvalue())["task_id"], task["task_id"])

    def make_v1(self):
        self.data.mkdir()
        with patch.object(Database, "_git_schema"):
            with Database(self.service.db_path) as db:
                db.connection.execute("INSERT INTO projects VALUES ('p','fixture','fixture','fixture','fixture')")
                db.connection.commit()

    def test_v1_readonly_does_not_migrate(self):
        self.make_v1()
        with Database(self.service.db_path, readonly=True) as db:
            self.assertIsNone(db.git_report(self.task_id))
            self.assertEqual(db.connection.execute("PRAGMA user_version").fetchone()[0], 1)
        self.assertEqual(list(self.data.glob("*.v1-*.sqlite3")), [])

    def test_v1_migration_preserves_data_and_readable_backup(self):
        self.make_v1()
        with Database(self.service.db_path) as db:
            self.assertEqual(db.connection.execute("PRAGMA user_version").fetchone()[0], 2)
            self.assertEqual(db.project("p")["display_name"], "fixture")
        backups = list(self.data.glob("*.v1-*.sqlite3"))
        self.assertEqual(len(backups), 1)
        with Database(backups[0], readonly=True) as db:
            self.assertEqual(db.connection.execute("PRAGMA user_version").fetchone()[0], 1)
            self.assertEqual(db.project("p")["display_name"], "fixture")

    def test_migration_failure_rolls_back_and_retry_preserves_data(self):
        self.make_v1()
        with closing(sqlite3.connect(self.service.db_path)) as db:
            db.execute("CREATE TABLE file_changes (fixture TEXT)")
            db.commit()
        with self.assertRaises(sqlite3.OperationalError):
            Database(self.service.db_path)
        with closing(sqlite3.connect(self.service.db_path)) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 1)
            self.assertIsNone(db.execute("SELECT name FROM sqlite_master WHERE name='git_captures'").fetchone())
            self.assertEqual(db.execute("SELECT display_name FROM projects").fetchone()[0], "fixture")
            db.execute("DROP TABLE file_changes")  # 이 테스트의 임시 DB에 주입한 장애만 제거
            db.commit()
        with Database(self.service.db_path) as db:
            self.assertIsNotNone(db.project("p"))

    def test_legacy_task_has_no_invented_observation(self):
        task = app.run_task("fixture", self.service.tasks, command=[sys.executable, "-c", "print('invalid')"])
        self.assertEqual(self.service.changes(task["task_id"])["status"], "unavailable")

    def test_head_change_marks_attribution_ambiguous(self):
        self.baseline()
        before = self.collector.capture("before")
        self.put("file.txt", "new\n")
        after = self.collector.capture("after")
        after["head"] = "synthetic-other-head"
        report = compare(self.directory, self.task_id, before, after)
        self.assertEqual(report["changes"][0]["attribution"], "ambiguous")

    def test_command_policy_has_no_mutating_git_commands(self):
        self.baseline()
        self.put("file.txt", "changed\n")
        self.put(".gitattributes", "*.txt filter=fixture\n")
        self.git("config", "filter.fixture.clean", "missing-agenttrace-fixture-program")
        self.git("config", "filter.fixture.required", "true")
        report = self.observe()
        self.assertEqual(report["status"], "complete")
        allowed = {"config", "symbolic-ref", "rev-parse", "show-ref", "status", "ls-files", "ls-tree", "check-ignore", "cat-file", "diff"}
        for capture in report["captures"]:
            for command in capture["commands"]:
                self.assertIn(command["args"][0], allowed)
                if command["args"][0] == "config":
                    self.assertIn("--name-only", command["args"])
                    self.assertIn("--get-regexp", command["args"])
                if command["args"][0] == "diff":
                    self.assertIn("--no-ext-diff", command["args"])
                    self.assertIn("--no-textconv", command["args"])

    def test_missing_final_newline_is_explicit_in_interval_diff(self):
        self.put("file.txt", "before")
        report = self.observe(lambda: self.put("file.txt", "after"))
        patch_text = report["changes"][0]["interval_diff"]
        self.assertIn("-before\n\\ No newline", patch_text)
        self.assertIn("+after\n\\ No newline", patch_text)

    def test_incomplete_capture_is_not_legacy_or_no_changes(self):
        self.directory.mkdir()
        report = read_report(self.directory, self.task_id)
        self.assertEqual(report["status"], "failed")
        self.assertIsNone(report["no_changes"])

    def test_symlink_policy_does_not_read_body(self):
        self.put("file.txt", "synthetic-body")
        original = Path.is_symlink
        def symbolic(path):
            return path == self.project / "file.txt" or original(path)
        with patch.object(Path, "is_symlink", symbolic):
            report = self.observe()
        self.assertEqual(report["captures"][0]["files"]["file.txt"]["worktree"]["state"], "unavailable")

    def test_capture_concurrent_status_change_is_partial(self):
        original = Collector._git
        calls = 0
        def changed(collector, args, **kwargs):
            nonlocal calls
            raw = original(collector, args, **kwargs)
            if args[0] == "status":
                calls += 1
                if calls == 2:
                    return b"?? concurrent.txt\0"
            return raw
        with patch.object(Collector, "_git", changed):
            capture = self.collector.capture("before")
        self.assertEqual(capture["status"], "partial")
        self.assertIn("changed_during_capture", {i["reason"] for i in capture["issues"]})


if __name__ == "__main__":
    unittest.main()
