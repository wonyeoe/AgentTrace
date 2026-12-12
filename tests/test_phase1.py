"""Phase 1 가상 자료·로컬 Git/SQLite/프로세스 검증. 실제 Codex는 호출하지 않는다."""

import contextlib
import io
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

import agenttrace as app
from agenttrace_core import execution, records
from agenttrace_core.control import BusyError, ExecutionLock
from agenttrace_core.database import Database, RecordConflict
from agenttrace_core.projects import validate_project
from agenttrace_core.services import TaskService
from test_agenttrace import EVENTS


class Phase1Tests(unittest.TestCase):
    def setUp(self):
        test_root = app.ROOT / ".agenttrace-test"
        test_root.mkdir(exist_ok=True)
        self.temporary = tempfile.TemporaryDirectory(dir=test_root)
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name).resolve()
        self.assertTrue(self.base.is_relative_to(test_root.resolve()))
        self.project = self.base / "한글 공백 프로젝트"
        self.project.mkdir()
        subprocess.run(["git", "init", "--quiet", str(self.project)], check=True, capture_output=True)
        self.data = self.base / "local-data"
        self.service = TaskService(self.data)

    def command(self, *, wait_for=None):
        script = "import os,sys,time; from pathlib import Path; sys.stdin.buffer.read(); "
        script += f"assert Path.cwd() == Path({str(self.project)!r}); "
        if wait_for:
            script += f"\nwhile not Path({str(wait_for)!r}).exists(): time.sleep(0.01)\n"
        script += f"sys.stdout.buffer.write({(chr(10).join(json.dumps(e) for e in EVENTS) + chr(10)).encode()!r})"
        return [sys.executable, "-c", script]

    def run_task(self, **kwargs):
        values = dict(project=self.project, command=self.command())
        values.update(kwargs)
        return self.service.run("가상 요청 & | % !", **values)

    def sql(self, statement, params=()):
        # Connection의 with는 트랜잭션만 관리한다. 정상·예외 모두 명시적으로 닫는다.
        with contextlib.closing(sqlite3.connect(self.service.db_path)) as connection:
            with connection:
                return connection.execute(statement, params).fetchall()

    def test_sql_helper_closes_connection_on_success_and_error(self):
        self.data.mkdir()
        for statement in ("SELECT 1", "SELECT * FROM missing_table"):
            with self.subTest(statement=statement):
                connection = sqlite3.connect(self.service.db_path)
                try:
                    with patch.object(sqlite3, "connect", return_value=connection):
                        if statement == "SELECT 1":
                            self.assertEqual(self.sql(statement), [(1,)])
                        else:
                            with self.assertRaises(sqlite3.OperationalError):
                                self.sql(statement)
                    with self.assertRaises(sqlite3.ProgrammingError):
                        connection.execute("SELECT 1")
                finally:
                    # 회귀 발생 시에도 테스트가 연 핸들은 정리한다. 위 실패 판정은 유지한다.
                    connection.close()

    def test_database_closes_connection_on_all_exit_paths(self):
        original_connect = sqlite3.connect
        for scenario in ("normal", "body_error", "init_error", "readonly"):
            with self.subTest(scenario=scenario):
                path = self.base / (scenario + ".sqlite3")
                if scenario == "readonly":
                    with Database(path):
                        pass
                opened = []

                def connect(*args, **kwargs):
                    connection = original_connect(*args, **kwargs)
                    opened.append(connection)
                    return connection

                try:
                    with patch.object(sqlite3, "connect", side_effect=connect):
                        if scenario == "init_error":
                            with patch.object(Database, "_initialize", side_effect=sqlite3.OperationalError("가상 초기화 실패")):
                                with self.assertRaises(sqlite3.OperationalError):
                                    Database(path)
                        elif scenario == "body_error":
                            with self.assertRaisesRegex(ValueError, "가상 본문 실패"):
                                with Database(path):
                                    raise ValueError("가상 본문 실패")
                        else:
                            with Database(path, readonly=scenario == "readonly") as database:
                                self.assertEqual(database.connection.execute("SELECT 1").fetchone()[0], 1)
                    self.assertEqual(len(opened), 1)
                    for connection in opened:
                        with self.assertRaises(sqlite3.ProgrammingError):
                            connection.execute("SELECT 1")
                finally:
                    for connection in opened:
                        connection.close()

    def fake_native(self):
        process = Mock()
        process.pid = 123456
        process.stdout = io.BytesIO(("\n".join(json.dumps(e) for e in EVENTS) + "\n").encode())
        process.poll.return_value = process.wait.return_value = process.returncode = 0
        original = subprocess.Popen
        captured = []

        def spawn(args, **kwargs):
            if args[0] == "synthetic-native.exe":
                captured.append((args, kwargs.copy(), kwargs["stdin"].read()))
                return process
            return original(args, **kwargs)

        return spawn, captured

    def test_external_project_with_korean_spaces(self):
        result = validate_project(self.project)
        self.assertEqual(Path(result["canonical_path"]), self.project)
        self.assertEqual(Path(result["git_common_dir"]), self.project / ".git")
        self.assertEqual(validate_project(self.project), result)

    def test_missing_file_non_git_bare_and_network_paths(self):
        regular = self.base / "file.txt"
        regular.write_text("synthetic", encoding="utf-8")
        ordinary = self.base / "ordinary"
        ordinary.mkdir()
        bare = self.base / "bare.git"
        subprocess.run(["git", "init", "--bare", "--quiet", str(bare)], check=True, capture_output=True)
        for path in (self.base / "absent", regular, ordinary, bare, r"\\server\share", r"\\?\C:\example"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                validate_project(path)

    def test_subdirectory_requires_explicit_root(self):
        child = self.project / "src"
        child.mkdir()
        with self.assertRaisesRegex(ValueError, "루트"):
            validate_project(child)

    def test_git_environment_cannot_redirect_project(self):
        with patch.dict(os.environ, {"GIT_DIR": str(self.base / "absent"), "GIT_WORK_TREE": str(self.base)}):
            result = validate_project(self.project)
            self.assertEqual(os.environ["GIT_WORK_TREE"], str(self.base))
        self.assertEqual(Path(result["canonical_path"]), self.project)

    def test_project_recheck_failure_prevents_coding(self):
        with patch("agenttrace_core.services.recheck_project", side_effect=ValueError("가상 경로 변경")):
            task = self.run_task()
        self.assertEqual(task["status"], "failed")
        self.assertIsNone(task["codex_session_id"])
        self.assertIsNone(self.service.show(task["task_id"])["execution"]["child_pid"])

    def test_invalid_modes_and_missing_consent_create_no_tasks(self):
        for mode, consent in (("invalid", False), ("danger-full-access", True),
                              ("workspace-write", False), ("read-only", True)):
            with self.subTest(mode=mode, consent=consent), self.assertRaises(ValueError):
                self.run_task(mode=mode, allow_write=consent)
        self.assertFalse(self.data.exists())

    def test_default_readonly_args_stdin_and_cwd(self):
        spawn, captured = self.fake_native()
        with patch.object(execution, "resolve_codex", return_value="synthetic-native.exe"), \
                patch.object(subprocess, "Popen", side_effect=spawn):
            task = self.service.run("가상 & | 요청\n둘째 줄", project=self.project)
        args, kwargs, prompt = captured[0]
        self.assertEqual(args, ["synthetic-native.exe", "exec", "--json", "--sandbox", "read-only", "-"])
        self.assertEqual(kwargs["cwd"], self.project)
        self.assertFalse(kwargs["shell"])
        self.assertNotIn("env", kwargs)
        self.assertEqual(prompt.decode("utf-8"), "가상 & | 요청\n둘째 줄")
        self.assertEqual(task["status"], "succeeded")

    def test_workspace_write_only_with_explicit_consent(self):
        spawn, captured = self.fake_native()
        with patch.object(execution, "resolve_codex", return_value="synthetic-native.exe"), \
                patch.object(subprocess, "Popen", side_effect=spawn):
            task = self.service.run("가상 수정 요청", project=self.project,
                                    mode="workspace-write", allow_write=True)
        self.assertEqual(captured[0][0], ["synthetic-native.exe", "exec", "--json", "--sandbox", "workspace-write", "-"])
        stored = self.service.show(task["task_id"])
        self.assertEqual(stored["execution"]["mode"], "workspace-write")
        self.assertTrue(stored["execution"]["write_consent"])
        self.assertFalse(stored["execution"]["full_tree_verified"])

    def test_sqlite_task_event_and_project_persistence(self):
        task = self.run_task()
        result = self.service.show(task["task_id"])
        self.assertEqual(result["task"], task)
        self.assertEqual(result["stored_task"], task)
        self.assertEqual(result["persistence_status"], "synced")
        self.assertEqual(result["origin"], "native")
        self.assertEqual(result["project"]["canonical_path"], str(self.project))
        self.assertEqual(self.sql("SELECT COUNT(*) FROM events"), [(4,)])
        self.assertEqual(task["codex_session_id"], "synthetic-session")
        self.assertNotEqual(task["task_id"], task["codex_session_id"])

    def test_new_process_reads_sqlite_without_codex(self):
        task = self.run_task()
        script = ("from agenttrace_core.services import TaskService; import json; "
                  f"print(json.dumps(TaskService({str(self.data)!r}).show({task['task_id']!r})))")
        result = subprocess.run([sys.executable, "-B", "-c", script], cwd=app.ROOT,
                                capture_output=True, text=True, check=True)
        stored = json.loads(result.stdout)
        self.assertEqual(stored["task"], task)
        self.assertEqual(stored["stored_task"], task)

    def test_idempotency_returns_same_task_without_new_process(self):
        first = self.run_task(idempotency_key="same-request")
        with patch.object(self.service, "runner", side_effect=AssertionError("중복 실행")):
            second = self.run_task(idempotency_key="same-request")
        self.assertEqual(first, second)
        self.assertEqual(len(list(self.service.tasks.iterdir())), 1)
        self.assertEqual(self.sql("SELECT COUNT(*) FROM tasks"), [(1,)])
        self.assertEqual(self.sql("SELECT COUNT(*) FROM events"), [(4,)])

    def test_idempotency_conflicting_payload_is_rejected(self):
        self.run_task(idempotency_key="same-request")
        with self.assertRaises(RecordConflict):
            self.service.run("다른 요청", project=self.project, idempotency_key="same-request", command=self.command())
        self.assertEqual(self.sql("SELECT COUNT(*) FROM tasks"), [(1,)])

    def test_multiple_tasks_reuse_project_without_overwriting(self):
        first = self.run_task()
        before = records.artifact_hashes(self.service.tasks / first["task_id"])
        second = self.run_task()
        self.assertNotEqual(first["task_id"], second["task_id"])
        self.assertEqual(self.sql("SELECT COUNT(*) FROM projects"), [(1,)])
        self.assertEqual(self.sql("SELECT COUNT(*) FROM tasks"), [(2,)])
        self.assertEqual(before, records.artifact_hashes(self.service.tasks / first["task_id"]))

    def test_sqlite_initialization_failure_does_not_start_runner(self):
        with patch.object(Database, "_initialize", side_effect=sqlite3.OperationalError("가상 DB 실패")), \
                patch.object(self.service, "runner") as runner, self.assertRaises(OSError):
            self.run_task()
        runner.assert_not_called()

    def test_sqlite_begin_failure_preserves_failed_raw_task(self):
        with patch.object(Database, "begin", side_effect=sqlite3.OperationalError("가상 초기 실패")), \
                self.assertRaisesRegex(OSError, "동기화 미완료"):
            self.run_task()
        directory = next(self.service.tasks.iterdir())
        task = records.load_task(directory.name, self.service.tasks)
        self.assertEqual(task["status"], "failed")
        self.assertIsNone(task["codex_session_id"])
        self.assertEqual(self.service.sync(directory.name)["persistence_status"], "synced")

    def test_final_db_failure_preserves_coding_success_and_explicit_sync(self):
        with patch.object(Database, "finish", side_effect=sqlite3.OperationalError("가상 최종 실패")), \
                self.assertRaisesRegex(OSError, "동기화 미완료"):
            self.run_task()
        directory = next(self.service.tasks.iterdir())
        before = {p.name: p.read_bytes() for p in directory.iterdir() if p.is_file()}
        self.assertEqual(records.load_task(directory.name, self.service.tasks)["status"], "succeeded")
        self.assertEqual(self.service.show(directory.name)["persistence_status"], "pending")
        with self.assertRaises(BusyError):
            self.run_task()
        result = self.service.sync(directory.name)
        self.assertEqual(result["persistence_status"], "synced")
        self.assertEqual(before, {p.name: p.read_bytes() for p in directory.iterdir() if p.is_file()})
        self.assertEqual(self.run_task()["status"], "succeeded")

    def test_event_index_transaction_rolls_back_and_retry_is_idempotent(self):
        original = Database._index_events

        def fail_after_index(database, task_id, directory):
            original(database, task_id, directory)
            raise sqlite3.OperationalError("가상 트랜잭션 실패")

        with patch.object(Database, "_index_events", new=fail_after_index), self.assertRaises(OSError):
            self.run_task()
        self.assertEqual(self.sql("SELECT COUNT(*) FROM events"), [(0,)])
        task_id = next(self.service.tasks.iterdir()).name
        self.service.sync(task_id)
        self.service.sync(task_id)
        self.assertEqual(self.sql("SELECT COUNT(*) FROM events"), [(4,)])

    def test_summary_mismatch_rejected_without_overwriting_database(self):
        task = self.run_task()
        before = self.sql("SELECT task_json,hashes_json FROM tasks")
        records.save_task(self.service.tasks / task["task_id"], dict(task, user_request="가상 외부 수정"))
        for action in (self.service.show, self.service.sync):
            with self.assertRaises(RecordConflict):
                action(task["task_id"])
        self.assertEqual(self.sql("SELECT task_json,hashes_json FROM tasks"), before)

    def test_event_or_stderr_mismatch_is_detected(self):
        task = self.run_task()
        directory = self.service.tasks / task["task_id"]
        for name in ("events.jsonl", "stderr.log"):
            original = (directory / name).read_bytes()
            (directory / name).write_bytes(original + b"synthetic tamper\n")
            with self.subTest(file=name), self.assertRaises(RecordConflict):
                self.service.show(task["task_id"])
            (directory / name).write_bytes(original)

    def test_legacy_lookup_and_explicit_index_do_not_modify_raw_files(self):
        task = app.run_task("가상 legacy", self.service.tasks, command=self.command(), cwd=self.project)
        directory = self.service.tasks / task["task_id"]
        before = {p.name: p.read_bytes() for p in directory.iterdir()}
        self.assertEqual(self.service.show(task["task_id"])["origin"], "unindexed")
        self.assertFalse(self.service.db_path.exists())
        result = self.service.sync(task["task_id"])
        self.assertEqual(result["origin"], "legacy")
        self.assertIsNone(result["project"])
        self.assertIsNone(result["execution"])
        self.assertEqual(before, {p.name: p.read_bytes() for p in directory.iterdir()})

    def test_corrupt_legacy_events_roll_back_index(self):
        directory, task = records.create_task("가상 legacy", self.service.tasks)
        (directory / "events.jsonl").write_text('{"task_id":"wrong"}\n', encoding="utf-8")
        with self.assertRaises(RecordConflict):
            self.service.sync(task["task_id"])
        self.assertEqual(self.sql("SELECT COUNT(*) FROM tasks"), [(0,)])

    def test_unsupported_schema_is_not_migrated(self):
        with Database(self.service.db_path) as database:
            database.connection.execute("PRAGMA user_version=999")
        with self.assertRaisesRegex(ValueError, "스키마"):
            self.run_task()
        self.assertEqual(self.sql("PRAGMA user_version"), [(999,)])

    def test_start_failure_is_stored_without_inventing_session(self):
        task = self.service.run("가상 실행 실패", project=self.project,
                                executable=str(self.base / "missing.exe"))
        self.assertEqual(task["status"], "failed")
        self.assertIsNone(task["codex_session_id"])
        self.assertEqual(self.service.show(task["task_id"])["persistence_status"], "synced")

    def test_lock_prevents_second_service(self):
        with ExecutionLock(self.data), patch.object(self.service, "runner") as runner:
            with self.assertRaises(BusyError):
                self.run_task()
        runner.assert_not_called()
        self.assertEqual(self.run_task()["status"], "succeeded")

    def test_lock_prevents_other_python_process(self):
        script = ("from agenttrace_core.control import ExecutionLock; import sys; "
                  f"lock=ExecutionLock({str(self.data)!r}); lock.__enter__(); "
                  "print('ready',flush=True); sys.stdin.readline(); lock.__exit__()")
        process = subprocess.Popen([sys.executable, "-B", "-c", script], cwd=app.ROOT,
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            self.assertEqual(process.stdout.readline().strip(), "ready")
            with self.assertRaises(BusyError):
                self.run_task()
        finally:
            process.communicate("release\n", timeout=10)
        self.assertEqual(process.returncode, 0)

    def test_running_duplicate_returns_original_id_and_new_key_is_blocked(self):
        ready = threading.Event()
        release = self.base / "release.marker"
        command = self.command(wait_for=release)
        results, errors = [], []

        def runner(*args, **kwargs):
            started = kwargs["on_started"]

            def signal(pid):
                started(pid)
                ready.set()

            kwargs["on_started"] = signal
            return execution.run_task(*args, **kwargs)

        service = TaskService(self.data, runner=runner)

        def work():
            try:
                results.append(service.run("가상 동시 요청", project=self.project,
                                           command=command, idempotency_key="running"))
            except BaseException as exc:
                errors.append(exc)
                ready.set()

        thread = threading.Thread(target=work)
        thread.start()
        try:
            self.assertTrue(ready.wait(15))
            self.assertFalse(errors)
            duplicate = self.service.run("가상 동시 요청", project=self.project,
                                         command=command, idempotency_key="running")
            self.assertEqual(duplicate["status"], "running")
            with self.assertRaises(BusyError):
                self.run_task(idempotency_key="another")
        finally:
            release.write_text("release", encoding="utf-8")
            thread.join(15)
        self.assertFalse(thread.is_alive())
        self.assertFalse(errors)
        self.assertEqual(duplicate["task_id"], results[0]["task_id"])
        self.assertEqual(self.sql("SELECT COUNT(*) FROM tasks"), [(1,)])

    def test_unfinished_record_blocks_new_run_and_cannot_be_auto_synced(self):
        with patch.object(execution, "save_task", side_effect=OSError("가상 최종 파일 실패")), \
                self.assertRaisesRegex(OSError, "최종 저장 실패"):
            self.run_task()
        task_id = next(self.service.tasks.iterdir()).name
        self.assertEqual(records.load_task(task_id, self.service.tasks)["status"], "running")
        with self.assertRaises(BusyError):
            self.run_task()
        with self.assertRaises(RecordConflict):
            self.service.sync(task_id)

    def test_cli_keeps_default_command_and_plain_json_contract(self):
        spawn, captured = self.fake_native()
        output = io.StringIO()
        with patch.object(app, "resolve_codex", return_value="synthetic-native.exe"), \
                patch.object(subprocess, "Popen", side_effect=spawn), \
                contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            code = app.main(["run", "가상 기본 요청", "--data-dir", str(self.data)])
        self.assertEqual(code, 0)
        task = json.loads(output.getvalue())
        self.assertEqual(set(task), {"task_id", "user_request", "codex_session_id", "ai_responses", "status", "exit_code", "error"})
        self.assertEqual(captured[0][1]["cwd"], app.ROOT)
        self.assertEqual(captured[0][0][-2:], ["read-only", "-"])
        shown = io.StringIO()
        with contextlib.redirect_stdout(shown):
            self.assertEqual(app.main(["show", task["task_id"], "--data-dir", str(self.data)]), 0)
        self.assertEqual(json.loads(shown.getvalue()), task)

    def test_cli_rejects_unsupported_mode(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as raised:
            app.main(["run", "가상 요청", "--mode", "danger-full-access", "--data-dir", str(self.data)])
        self.assertEqual(raised.exception.code, 2)
        self.assertFalse(self.data.exists())

    def test_plain_show_survives_database_corruption(self):
        task = self.run_task()
        self.service.db_path.write_bytes(b"synthetic invalid database")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(app.main(["show", task["task_id"], "--data-dir", str(self.data)]), 0)
        with self.assertRaises(OSError):
            self.service.show(task["task_id"])

    def test_sqlite_sidecars_and_test_artifacts_are_ignored(self):
        paths = ["local.sqlite3", "local.sqlite3-wal", "local.sqlite3-shm", "local.sqlite-journal",
                 ".agenttrace-test/example", "data/agenttrace.sqlite3"]
        result = subprocess.run(["git", "check-ignore", "--", *paths], cwd=app.ROOT,
                                capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout.splitlines(), paths)


if __name__ == "__main__":
    unittest.main()
