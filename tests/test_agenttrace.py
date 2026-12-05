"""가상 이벤트와 모의 실행을 사용한다. 실제 Codex 검증을 대체하지 않는다."""

import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock
import uuid

import agenttrace as app


EVENTS = [
    {"type": "thread.started", "thread_id": "synthetic-session"},
    {"type": "turn.started"},
    {"type": "item.completed", "item": {"id": "item_0", "type": "agent_message", "text": "가상 응답"}},
    {"type": "turn.completed", "usage": {"input_tokens": 1, "cached_input_tokens": 0,
                                        "output_tokens": 1, "reasoning_output_tokens": 0}},
]


class TraceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.tasks = Path(self.temporary.name) / "tasks"

    def run_mock(self, events=None, code=0, request="한글 요청 & | % ! \" \n둘째 줄"):
        lines = [json.dumps(event, ensure_ascii=False) if not isinstance(event, str) else event
                 for event in (EVENTS if events is None else events)]
        script = (
            "import sys; request=sys.stdin.buffer.read().decode('utf-8'); "
            f"assert request == {request!r}; "
            "sys.stderr.buffer.write(b'fake diagnostic\\n'); "
            f"sys.stdout.buffer.write({(chr(10).join(lines) + chr(10)).encode('utf-8')!r}); "
            f"sys.exit({code})"
        )
        return app.run_task(request, self.tasks, command=[sys.executable, "-c", script])

    def test_success_and_response_order(self):
        extra = {"type": "item.completed", "item": {"id": "item_1", "type": "agent_message", "text": "다음 응답"}}
        task = self.run_mock(EVENTS[:-1] + [extra, EVENTS[-1]])
        self.assertEqual(task["status"], "succeeded")
        self.assertEqual(task["codex_session_id"], "synthetic-session")
        self.assertEqual(task["ai_responses"], ["가상 응답", "다음 응답"])
        directory = self.tasks / task["task_id"]
        records = [json.loads(line) for line in (directory / "events.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([row["sequence"] for row in records], list(range(1, 6)))
        self.assertTrue(all(row["task_id"] == task["task_id"] for row in records))
        self.assertEqual(json.loads(records[0]["raw_line"]), EVENTS[0])
        self.assertEqual((directory / "stderr.log").read_bytes(), b"fake diagnostic\n")
        self.assertEqual(app.load_task(task["task_id"], self.tasks), task)

    def test_uuid_collision_does_not_overwrite(self):
        directory, first = app.create_task("first", self.tasks)
        second_id = uuid.uuid4()
        with patch.object(app.uuid, "uuid4", side_effect=[uuid.UUID(first["task_id"]), second_id]):
            _, second = app.create_task("second", self.tasks)
        self.assertEqual(second["task_id"], str(second_id))
        self.assertEqual(app.load_task(first["task_id"], self.tasks)["user_request"], "first")

    def test_new_process_reload(self):
        # 수집 프로세스가 종료된 뒤 별도 조회 프로세스로 읽는다.
        script = ("import agenttrace as a, sys; "
                  f"t=a.run_task('test', {str(self.tasks)!r}, command=[sys.executable,'-c',"
                  f"{('print(' + repr(chr(10).join(json.dumps(e) for e in EVENTS)) + ')')!r}]); "
                  "print(t['task_id'])")
        result = subprocess.run([sys.executable, "-c", script], cwd=app.ROOT, capture_output=True, text=True, check=True)
        task_id = result.stdout.strip()
        script = f"import agenttrace as a; a.TASKS # import only\nimport json\nprint(json.dumps(a.load_task({task_id!r}, {str(self.tasks)!r})))"
        result = subprocess.run([sys.executable, "-c", script], cwd=app.ROOT, capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(result.stdout), app.load_task(task_id, self.tasks))

    def test_start_failure(self):
        task = app.run_task("test", self.tasks, executable=str(self.tasks / "missing.exe"))
        self.assertEqual(task["status"], "failed")
        self.assertIsNone(task["codex_session_id"])
        self.assertIsNone(task["exit_code"])
        self.assertEqual(task["ai_responses"], [])
        self.assertEqual(app.load_task(task["task_id"], self.tasks), task)

    def test_nonzero_exit(self):
        task = self.run_mock(code=7)
        self.assertEqual((task["status"], task["exit_code"]), ("failed", 7))

    def test_invalid_json_preserved(self):
        task = self.run_mock(EVENTS[:2] + ["{broken", {"type": "future.event"}] + EVENTS[2:])
        self.assertEqual(task["status"], "failed")
        records = [json.loads(line) for line in (self.tasks / task["task_id"] / "events.jsonl").read_text().splitlines()]
        self.assertEqual(records[2]["raw_line"], "{broken")
        self.assertIsNone(records[2]["event"])
        self.assertTrue(records[2]["parse_error"])
        self.assertEqual(records[3]["event"]["type"], "future.event")

    def assert_overflow_preserved(self, raw_line):
        task = self.run_mock(EVENTS[:2] + [raw_line] + EVENTS[2:])
        lines = (self.tasks / task["task_id"] / "events.jsonl").read_text(encoding="utf-8").splitlines()
        records = [json.loads(line, parse_constant=app.reject_constant) for line in lines]
        self.assertEqual(len(records), 5)
        self.assertEqual([row["sequence"] for row in records], [1, 2, 3, 4, 5])
        self.assertTrue(all(row["task_id"] == task["task_id"] for row in records))
        self.assertEqual(records[2]["raw_line"], raw_line)
        self.assertIsNone(records[2]["event"])
        self.assertIn("직렬화 실패", records[2]["parse_error"])
        self.assertEqual([row["event"] for row in records[3:]], EVENTS[2:])
        self.assertTrue(all(row["parse_error"] is None for row in records[3:]))
        self.assertEqual(task["ai_responses"], ["가상 응답"])
        self.assertEqual((task["status"], task["exit_code"]), ("failed", 0))
        self.assertIn("이벤트 3:", task["error"])
        self.assertEqual(app.load_task(task["task_id"], self.tasks), task)

    def test_overflow_event_preserves_raw_and_continues(self):
        for number in ("1e400", "-1e400"):
            with self.subTest(number=number):
                self.assert_overflow_preserved('{"type":"future.event","value":' + number + '}')

    def test_nested_overflow_objects_and_arrays(self):
        for raw_line in (
            '{"type":"future.event","value":{"nested":{"number":1e400}}}',
            '{"type":"future.event","value":[0,{"nested":[-1e400]}]}',
            '[1,[{"number":1e400}]]',
        ):
            with self.subTest(raw_line=raw_line):
                self.assert_overflow_preserved(raw_line)

    def test_unserializable_event_becomes_row_error(self):
        cyclic = []
        cyclic.append(cyclic)
        for event in ({"value": object()}, cyclic):
            with self.subTest(event_type=type(event).__name__):
                record = dict(task_id="synthetic-id", sequence=7, raw_line='{"type":"future.event"}',
                              event=event, parse_error=None)
                serialized = app.serialize_record(record)
                restored = json.loads(serialized, parse_constant=app.reject_constant)
                self.assertEqual(restored, record)
                self.assertEqual(restored["task_id"], "synthetic-id")
                self.assertEqual(restored["sequence"], 7)
                self.assertEqual(restored["raw_line"], '{"type":"future.event"}')
                self.assertIsNone(restored["event"])
                self.assertIn("직렬화 실패", restored["parse_error"])

    def test_initial_save_failure_cli_reports_id_without_codex(self):
        directory, existing = app.create_task("existing", self.tasks)
        before = (directory / "task.json").read_bytes()
        task_id = str(uuid.uuid4())
        script = f'''
import agenttrace as app
import sys
import uuid
from unittest.mock import patch
original = app.create_task
def create(request, tasks):
    return original(request, {str(self.tasks)!r})
with patch.object(app, "create_task", side_effect=create), \\
     patch.object(app.uuid, "uuid4", return_value=uuid.UUID({task_id!r})), \\
     patch.object(app, "save_task", side_effect=PermissionError("synthetic initial failure")), \\
     patch.object(app.subprocess, "Popen") as popen:
    code = app.main(["run", "synthetic request"])
    popen.assert_not_called()
raise SystemExit(code)
'''
        result = subprocess.run([sys.executable, "-X", "utf8", "-c", script], cwd=app.ROOT,
                                capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn(f"작업 {task_id} 최초 요약 저장 실패", result.stderr)
        self.assertIn("재조회는 보장할 수 없습니다", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertTrue((self.tasks / task_id).is_dir())
        self.assertFalse((self.tasks / task_id / "task.json").exists())
        self.assertEqual((directory / "task.json").read_bytes(), before)

    def test_unknown_event_allowed(self):
        task = self.run_mock(EVENTS[:2] + [{"type": "future.event", "extra": True}] + EVENTS[2:])
        self.assertEqual(task["status"], "succeeded")

    def test_missing_or_invalid_required_data(self):
        variants = [EVENTS[:-1], EVENTS[1:], EVENTS[:2] + EVENTS[-1:],
                    EVENTS + [{"type": "error", "message": "synthetic failure"}],
                    EVENTS + [{"type": "turn.failed", "error": {"message": "synthetic failure"}}],
                    EVENTS + [[], {"type": "thread.started", "thread_id": 123}],
                    EVENTS + [{"type": "item.completed", "item": {"type": "agent_message", "text": None}}],
                    EVENTS + ["NaN"], EVENTS[:-1] + [{"type": "turn.completed"}]]
        for events in variants:
            with self.subTest(events=events):
                self.assertEqual(self.run_mock(events)["status"], "failed")

    def test_bad_utf8_preserved(self):
        task = app.run_task("test", self.tasks, command=[sys.executable, "-c", "import sys; sys.stdout.buffer.write(b'\\xff\\n')"])
        self.assertEqual(task["status"], "failed")
        record = json.loads((self.tasks / task["task_id"] / "events.jsonl").read_text())
        self.assertEqual(record["raw_line"].encode("utf-8", "surrogateescape"), b"\xff")
        self.assertTrue(record["parse_error"])

    def test_missing_corrupt_and_traversal_lookup(self):
        with self.assertRaises(FileNotFoundError):
            app.load_task(str(uuid.uuid4()), self.tasks)
        with self.assertRaises(ValueError):
            app.load_task("../outside", self.tasks)
        directory, task = app.create_task("test", self.tasks)
        for content in ("{broken", "[]", '{}', '{"task_id": 1}'):
            (directory / "task.json").write_text(content, encoding="utf-8")
            with self.assertRaises(ValueError):
                app.load_task(task["task_id"], self.tasks)

    def test_atomic_save_failure_preserves_previous(self):
        directory, task = app.create_task("test", self.tasks)
        before = (directory / "task.json").read_bytes()
        with patch.object(app.os, "replace", side_effect=PermissionError("synthetic write failure")):
            with self.assertRaises(OSError):
                app.save_task(directory, dict(task, status="failed"))
        self.assertEqual((directory / "task.json").read_bytes(), before)

    def test_final_save_failure_is_not_success(self):
        original = app.save_task
        count = 0

        def fail_final(directory, task):
            nonlocal count
            count += 1
            if count > 1:
                raise PermissionError("synthetic write failure")
            original(directory, task)

        with patch.object(app, "save_task", side_effect=fail_final):
            with self.assertRaisesRegex(OSError, "최종 저장 실패"):
                self.run_mock()
        directory = next(self.tasks.iterdir())
        self.assertEqual(app.load_task(directory.name, self.tasks)["status"], "running")

    def test_interruption_and_cleanup(self):
        process = Mock()
        process.stdout = Mock()
        process.stdout.__iter__ = Mock(side_effect=KeyboardInterrupt)
        process.poll.return_value = None
        process.returncode = 1
        with patch.object(app.subprocess, "Popen", return_value=process):
            task = app.run_task("test", self.tasks, command=["synthetic"])
        self.assertEqual(task["status"], "interrupted")
        process.terminate.assert_called_once()
        process.stdout.close.assert_called()
        self.assertEqual(app.load_task(task["task_id"], self.tasks)["status"], "interrupted")

    def test_running_lookup_notice_and_cli_errors(self):
        _, task = app.create_task("test", self.tasks)
        output, error = io.StringIO(), io.StringIO()
        with patch.object(app, "load_task", return_value=task), contextlib.redirect_stdout(output), contextlib.redirect_stderr(error):
            self.assertEqual(app.main(["show", task["task_id"]]), 0)
        self.assertIn("미완료", error.getvalue())
        self.assertEqual(json.loads(output.getvalue())["status"], "running")
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(app.main(["show", "../bad"]), 1)
            self.assertEqual(app.main(["run", " "]), 1)

    def test_shell_false_and_stdin_prompt(self):
        original = app.subprocess.Popen
        with patch.object(app.subprocess, "Popen", wraps=original) as popen:
            self.run_mock()
        self.assertFalse(popen.call_args.kwargs["shell"])
        self.assertIsInstance(popen.call_args.args[0], list)

    def test_default_command_keeps_policies(self):
        process = Mock()
        process.stdout = io.BytesIO(("\n".join(json.dumps(e) for e in EVENTS) + "\n").encode())
        process.wait.return_value = process.poll.return_value = process.returncode = 0
        with patch.object(app, "resolve_codex", return_value="native.exe"), \
                patch.object(app.subprocess, "Popen", return_value=process) as popen:
            task = app.run_task("요청 & |", self.tasks)
        self.assertEqual(task["status"], "succeeded")
        self.assertEqual(popen.call_args.args[0], ["native.exe", "exec", "--json", "--sandbox", "read-only", "-"])
        self.assertNotIn("env", popen.call_args.kwargs)

    def test_event_write_failure_stops_child(self):
        process = Mock()
        process.stdout = io.BytesIO(b'{"type":"turn.started"}\n')
        process.poll.return_value = None
        process.returncode = 1
        original = Path.open

        def fail_events(path, *args, **kwargs):
            if path.name == "events.jsonl":
                stream = Mock()
                stream.__enter__ = Mock(return_value=stream)
                stream.__exit__ = Mock(return_value=False)
                stream.write.side_effect = OSError("synthetic disk full")
                return stream
            return original(path, *args, **kwargs)

        with patch.object(Path, "open", fail_events), patch.object(app.subprocess, "Popen", return_value=process):
            task = app.run_task("test", self.tasks, command=["synthetic"])
        self.assertEqual(task["status"], "failed")
        process.terminate.assert_called_once()

    def test_stop_timeout_uses_kill(self):
        process = Mock()
        process.poll.return_value = None
        process.wait.side_effect = [subprocess.TimeoutExpired("synthetic", 5), 1]
        process.returncode = 1
        self.assertEqual(app.stop_process(process), 1)
        process.kill.assert_called_once()

    @unittest.skipUnless(os.name == "nt", "Windows npm 경로 검증")
    def test_windows_npm_resolution(self):
        base = Path(self.temporary.name)
        wrapper = base / "codex.cmd"
        wrapper.write_text("synthetic wrapper")
        binary = base / "node_modules/@openai/codex/node_modules/@openai/codex-win32-x64/vendor/x86_64-pc-windows-msvc/bin/codex.exe"
        binary.parent.mkdir(parents=True)
        binary.write_bytes(b"synthetic")
        with patch.object(app.platform, "machine", return_value="AMD64"):
            self.assertEqual(app.resolve_codex(str(wrapper)), str(binary))
        self.assertEqual(app.resolve_codex(str(binary)), str(binary))
        other = base / "custom.cmd"
        other.parent.joinpath("elsewhere").mkdir()
        other = other.parent / "elsewhere" / "custom.cmd"
        other.write_text("synthetic")
        with self.assertRaises(ValueError):
            app.resolve_codex(str(other))

    def test_git_exclusions(self):
        paths = ["data/tasks/example/task.json", ".venv/Lib/example.py", "__pycache__/example.pyc", ".env", ".codex/auth.json"]
        result = subprocess.run(["git", "check-ignore", "--", *paths], cwd=app.ROOT, capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout.splitlines(), paths)
        result = subprocess.run(["git", "check-ignore", "--", "agenttrace.py", "README.md", "tests/test_agenttrace.py"], cwd=app.ROOT, capture_output=True)
        self.assertEqual(result.returncode, 1)


if __name__ == "__main__":
    unittest.main()
