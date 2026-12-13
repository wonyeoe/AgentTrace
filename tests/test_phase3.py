"""Phase 3 가상 자료·모의 Codex 검증. 실제 Codex 사용량을 소모하지 않는다."""

from contextlib import closing, redirect_stdout
from copy import deepcopy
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
from agenttrace_core import execution, records
from agenttrace_core.analysis import AnalysisService, InputLimits
from agenttrace_core.control import BusyError, ExecutionLock
from agenttrace_core.database import Database, RecordConflict
from agenttrace_core.evidence import digest, validate_output
from agenttrace_core.events import parse_line


def fixture_manifest():
    task_id, change_id = str(uuid.uuid4()), str(uuid.uuid4())
    return dict(task_id=task_id, omissions=[], sources=[
        dict(task_id=task_id, source_id="event:1", source_type="event", event_sequence=1,
             change_id=None, source_locator="/event/item/text", text="SQLite: transactions preserve consistency.",
             source_hash=digest("SQLite: transactions preserve consistency.")),
        dict(task_id=task_id, source_id="change:" + change_id, source_type="change", event_sequence=None,
             change_id=change_id, source_locator="/interval_diff", text="+sqlite3\n", source_hash=digest("+sqlite3\n")),
    ])


def fixture_output(manifest):
    refs = []
    for index, source in enumerate(manifest["sources"]):
        refs.append(dict({k: source[k] for k in ("task_id", "source_id", "source_type", "event_sequence", "change_id", "source_locator", "source_hash")},
                         local_id=f"e{index}", quote=source["text"]))
    return dict(schema_version=1, task_id=manifest["task_id"], limitations=[], decisions=[dict(
        local_id="d1", what="Use SQLite", why="Transactions preserve consistency.", how="Use sqlite3",
        rationale_kind="explicit", evidence_status="supported", evidence_refs=refs,
        code_change_refs=[s["change_id"] for s in manifest["sources"] if s["source_type"] == "change"], limitations=[])])


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.manifest = fixture_manifest()
        self.output = fixture_output(self.manifest)
        self.analysis_id = str(uuid.uuid4())

    def validate(self):
        return validate_output(json.dumps(self.output), self.manifest, self.analysis_id)

    def test_valid_multiple_evidence(self):
        result = self.validate()
        decision = result["decisions"][0]
        self.assertEqual(len(decision["evidence_refs"]), 2)
        self.assertEqual(decision["evidence_status"], "supported")
        self.assertEqual(decision["review_status"], "unreviewed")
        self.assertEqual(result["semantic_status"], "human_review_required")

    def test_foreign_top_level_task(self):
        self.output["task_id"] = str(uuid.uuid4())
        with self.assertRaisesRegex(ValueError, "foreign_task"):
            self.validate()

    def test_foreign_evidence_task(self):
        self.output["decisions"][0]["evidence_refs"][0]["task_id"] = str(uuid.uuid4())
        with self.assertRaisesRegex(ValueError, "foreign_task"):
            self.validate()

    def test_nonexistent_event(self):
        self.output["decisions"][0]["evidence_refs"][0]["source_id"] = "event:999"
        with self.assertRaisesRegex(ValueError, "unknown_or_omitted_source"):
            self.validate()

    def test_wrong_event_sequence_and_locator_and_hash(self):
        for key, value in (("event_sequence", 9), ("source_locator", "/not-present"), ("source_hash", "bad")):
            with self.subTest(key=key):
                self.output = fixture_output(self.manifest)
                self.output["decisions"][0]["evidence_refs"][0][key] = value
                with self.assertRaisesRegex(ValueError, "reference_mismatch"):
                    self.validate()

    def test_nonexistent_change_relationship(self):
        self.output["decisions"][0]["code_change_refs"] = [str(uuid.uuid4())]
        with self.assertRaisesRegex(ValueError, "invalid_change_relationship"):
            self.validate()

    def test_nonexistent_change_evidence(self):
        self.output["decisions"][0]["evidence_refs"][1]["source_id"] = "change:missing"
        with self.assertRaisesRegex(ValueError, "unknown_or_omitted_source"):
            self.validate()

    def test_wrong_quote(self):
        self.output["decisions"][0]["evidence_refs"][0]["quote"] = "invented explanation"
        with self.assertRaisesRegex(ValueError, "quote_mismatch"):
            self.validate()

    def test_duplicate_decision_ids(self):
        self.output["decisions"].append(deepcopy(self.output["decisions"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate_id"):
            self.validate()

    def test_duplicate_evidence_ids(self):
        refs = self.output["decisions"][0]["evidence_refs"]
        refs[1]["local_id"] = refs[0]["local_id"]
        with self.assertRaisesRegex(ValueError, "duplicate_id"):
            self.validate()

    def test_duplicate_change_relationship(self):
        links = self.output["decisions"][0]["code_change_refs"]
        links.append(links[0])
        with self.assertRaisesRegex(ValueError, "invalid_change_relationship"):
            self.validate()

    def test_required_fields_and_extra_fields(self):
        for key in list(self.output):
            copy = deepcopy(self.output)
            del copy[key]
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_output(json.dumps(copy), self.manifest, self.analysis_id)
        self.output["unexpected"] = True
        with self.assertRaises(ValueError):
            self.validate()

    def test_invalid_types_and_enum(self):
        for key, value in (("what", 1), ("why", False), ("rationale_kind", "certain"), ("evidence_status", "approved"), ("evidence_refs", {})):
            with self.subTest(key=key):
                self.output = fixture_output(self.manifest)
                self.output["decisions"][0][key] = value
                with self.assertRaises(ValueError):
                    self.validate()

    def test_boolean_schema_version_is_not_integer(self):
        self.output["schema_version"] = True
        with self.assertRaises(ValueError):
            self.validate()

    def test_invalid_json_and_duplicate_json_keys(self):
        for text in ("```json\n{}\n```", "{", '{"task_id":"a","task_id":"b"}', "NaN"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                validate_output(text, self.manifest, self.analysis_id)

    def test_inference_stays_inferred_and_unreviewed(self):
        self.output["decisions"][0]["rationale_kind"] = "inferred"
        decision = self.validate()["decisions"][0]
        self.assertEqual(decision["rationale_kind"], "inferred")
        self.assertEqual(decision["semantic_status"], "human_review_required")

    def test_missing_reason_is_insufficient_not_invalid_reference(self):
        self.output["decisions"][0].update(why=None, how=None, evidence_refs=[], code_change_refs=[], limitations=["Reason not recorded."])
        result = self.validate()
        self.assertEqual(result["validation_status"], "passed")
        self.assertEqual(result["evidence_status"], "insufficient")

    def test_explicit_reason_cannot_be_based_on_git_only(self):
        self.output["decisions"][0]["evidence_refs"].pop(0)
        with self.assertRaisesRegex(ValueError, "explicit_reason_requires_event_quote"):
            self.validate()

    def test_omitted_input_downgrades_supported_to_unverifiable(self):
        self.manifest["omissions"] = [dict(reason="limit")]
        self.output["decisions"][0]["limitations"] = ["Input incomplete."]
        self.assertEqual(self.validate()["evidence_status"], "unverifiable")

    def test_no_decisions_is_valid_with_reason(self):
        self.output.update(decisions=[], limitations=["No meaningful decision recorded."])
        self.assertEqual(self.validate()["decisions"], [])

    def test_no_decisions_without_reason_is_invalid(self):
        self.output.update(decisions=[], limitations=[])
        with self.assertRaisesRegex(ValueError, "empty_decisions_require_reason"):
            self.validate()

    def test_no_code_changes_requires_explanation(self):
        self.output["decisions"][0]["code_change_refs"] = []
        with self.assertRaises(ValueError):
            self.validate()
        self.output["decisions"][0]["limitations"] = ["No code change connection."]
        self.assertEqual(self.validate()["decisions"][0]["code_change_refs"], [])

    def test_service_ids_are_stable_per_attempt_and_different_on_retry(self):
        first = self.validate()
        self.assertEqual(first, self.validate())
        second = validate_output(json.dumps(self.output), self.manifest, str(uuid.uuid4()))
        self.assertNotEqual(first["decisions"][0]["decision_id"], second["decisions"][0]["decision_id"])

    def test_output_size_limit(self):
        with self.assertRaisesRegex(ValueError, "output_bytes_limit"):
            validate_output("x" * 262145, self.manifest, self.analysis_id)


class AnalysisTests(unittest.TestCase):
    def setUp(self):
        root = app.ROOT / ".agenttrace-test"
        root.mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=root)
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.assertTrue(self.base.is_relative_to(root.resolve()))
        self.data = self.base / "data"
        self.workspace = self.base / "isolated"
        self.task_id = self.make_task()
        self.service = AnalysisService(self.data, runner=self.mock_runner, workspace_root=self.workspace)
        self.manifest = self.service.prepare(self.task_id)
        self.payload = fixture_output(self.manifest)
        self.exit_code = 0
        self.malformed_events = False
        self.calls = []

    def make_task(self, status="succeeded", request="synthetic user request"):
        directory, task = records.create_task(request, self.data / "tasks")
        task.update(status=status, exit_code=0 if status == "succeeded" else 1,
                    codex_session_id="coding-fixture", ai_responses=["SQLite: transactions preserve consistency."],
                    error=None if status == "succeeded" else "fixture coding failure")
        records.save_task(directory, task)
        event = dict(type="item.completed", item=dict(type="agent_message", text=task["ai_responses"][0]))
        record = parse_line(json.dumps(event), task["task_id"], 1)
        (directory / "events.jsonl").write_text(json.dumps(record) + "\n", encoding="utf-8")
        (directory / "stderr.log").write_bytes(b"")
        metadata = dict(mode="read-only", lifecycle="finished", direct_process_stopped=True, full_tree_verified=False)
        records.save_json(directory / "execution.json", metadata)
        with Database(self.data / "agenttrace.sqlite3") as db:
            hashes = records.artifact_hashes(directory)
            db.begin(task, None, metadata, hashes, None, "fixture")
            db.finish(task, hashes, metadata, directory)
            change_id = str(uuid.uuid4())
            change = dict(task_id=task["task_id"], change_id=change_id, path="sample.py", kind="modified",
                          pre_existing=True, attribution="observed_during_run", completeness="complete",
                          changed_layers=["worktree"], interval_diff="+sqlite3\n")
            report = dict(schema_version=1, task_id=task["task_id"], status="complete", captures=[],
                          changes=[change], no_changes=False, artifact_hashes={})
            (directory / "git").mkdir()
            records.save_json(directory / "git" / "observation.json", report)
            db.save_git(report)
        return task["task_id"]

    def mock_runner(self, request, **kwargs):
        self.calls.append((request, dict(kwargs)))
        text = self.payload if isinstance(self.payload, str) else json.dumps(self.payload)
        events = [dict(type="thread.started", thread_id="analysis-" + str(uuid.uuid4())),
                  dict(type="item.completed", item=dict(type="agent_message", text=text)),
                  dict(type="turn.completed", usage=dict(input_tokens=1, cached_input_tokens=0, output_tokens=1, reasoning_output_tokens=0))]
        raw = "invalid\n" if self.malformed_events else "\n".join(json.dumps(e) for e in events) + "\n"
        script = f"import sys; sys.stdin.buffer.read(); sys.stdout.buffer.write({raw.encode()!r}); sys.exit({self.exit_code})"
        kwargs["command"] = [sys.executable, "-c", script]
        return execution.run_task(request, **kwargs)

    def run_analysis(self, **kwargs):
        with patch("agenttrace_core.analysis.execution.resolve_codex", return_value="synthetic-native.exe"):
            return self.service.run(self.task_id, expected_input_hash=self.manifest["input_hash"], allow_analysis=True, **kwargs)

    def original_bytes(self):
        return {p.relative_to(self.data / "tasks").as_posix(): p.read_bytes() for p in (self.data / "tasks").rglob("*") if p.is_file()}

    def test_normal_storage_and_new_service_query(self):
        original = self.original_bytes()
        output = self.run_analysis()
        self.assertEqual(output["analysis"]["status"], "succeeded")
        self.assertEqual(output["persistence_status"], "synced")
        other = AnalysisService(self.data)
        self.assertEqual(other.show(output["analysis"]["analysis_id"]), output)
        self.assertEqual(len(other.list(self.task_id)), 1)
        self.assertEqual(self.original_bytes(), original)
        with Database(self.service.db_path, readonly=True) as db:
            self.assertEqual(db.connection.execute("SELECT count(*) FROM evidence_refs").fetchone()[0], 2)
            self.assertEqual(db.connection.execute("SELECT count(*) FROM decision_changes").fetchone()[0], 1)

    def test_readonly_separate_workspace_schema_and_session(self):
        output = self.run_analysis()
        request, args = self.calls[0]
        self.assertEqual(args["mode"], "read-only")
        self.assertFalse(args["allow_write"])
        self.assertIn("--output-schema", args["command"])
        self.assertIn("--skip-git-repo-check", args["command"])
        self.assertNotIn("--dangerously-bypass-approvals-and-sandbox", args["command"])
        self.assertTrue(Path(args["cwd"]).is_relative_to(self.workspace))
        self.assertNotEqual(output["analysis"]["session_id"], "coding-fixture")
        self.assertIn("신뢰할 수 없는 데이터", request)
        self.assertEqual(set(p.name for p in Path(args["cwd"]).iterdir()), {"input.json", "output.schema.json"})

    def test_preview_does_not_migrate_or_call_runner(self):
        self.assertEqual(self.calls, [])
        with Database(self.service.db_path, readonly=True) as db:
            self.assertEqual(db.connection.execute("PRAGMA user_version").fetchone()[0], 2)
        self.assertFalse(self.service.root.exists())

    def test_consent_and_stale_hash_prevent_execution(self):
        with self.assertRaises(ValueError):
            self.service.run(self.task_id, expected_input_hash=self.manifest["input_hash"])
        with self.assertRaises(RecordConflict):
            self.service.run(self.task_id, expected_input_hash="stale", allow_analysis=True)
        self.assertEqual(self.calls, [])

    def test_source_input_scope_and_missing_selection(self):
        self.assertIsNone(self.manifest["request"])
        self.assertNotIn("coding-fixture", json.dumps(self.manifest))
        missing = self.service.prepare(self.task_id, event_sequences=[999], change_ids=[str(uuid.uuid4())])
        self.assertEqual(missing["sources"], [])
        self.assertEqual(len(missing["omissions"]), 2)

    def test_input_size_limit_records_omissions(self):
        service = AnalysisService(self.data, limits=InputLimits(source_bytes=2))
        manifest = service.prepare(self.task_id)
        self.assertEqual(manifest["sources"], [])
        self.assertTrue(all(o["reason"] == "source_bytes_limit" for o in manifest["omissions"]))

    def test_sensitive_request_is_omitted(self):
        task_id = self.make_task(request="api_key=synthetic-fixture-value")
        manifest = self.service.prepare(task_id, include_request=True)
        self.assertIsNone(manifest["request"])
        self.assertIn(dict(source_id="request", reason="sensitive_pattern"), manifest["omissions"])
        self.assertNotIn("synthetic-fixture-value", json.dumps(manifest))

    def test_process_failure_preserves_coding_result(self):
        original = self.original_bytes()
        self.exit_code = 1
        output = self.run_analysis()
        self.assertEqual(output["analysis"]["status"], "failed")
        self.assertEqual(output["analysis"]["error_category"], "process")
        self.assertIsNone(output["result"])
        self.assertEqual(self.original_bytes(), original)

    def test_malformed_event_stream_fails(self):
        self.malformed_events = True
        self.assertEqual(self.run_analysis()["analysis"]["status"], "failed")

    def test_invalid_json_preserves_raw_output_but_not_decisions(self):
        self.payload = "not JSON"
        output = self.run_analysis()
        self.assertEqual(output["analysis"]["validation_status"], "failed")
        directory = self.service.root / output["analysis"]["analysis_id"]
        self.assertEqual((directory / "output.txt").read_text(encoding="utf-8"), self.payload)
        self.assertFalse((directory / "validated.json").exists())
        with Database(self.service.db_path, readonly=True) as db:
            self.assertEqual(db.connection.execute("SELECT count(*) FROM decisions").fetchone()[0], 0)

    def test_failed_coding_task_can_be_analyzed(self):
        self.task_id = self.make_task("failed")
        self.manifest = self.service.prepare(self.task_id)
        self.payload = fixture_output(self.manifest)
        original = self.original_bytes()
        self.assertEqual(self.run_analysis()["analysis"]["status"], "succeeded")
        self.assertEqual(self.original_bytes(), original)

    def test_reanalysis_keeps_first_attempt(self):
        first = self.run_analysis()
        original = {p.name: p.read_bytes() for p in (self.service.root / first["analysis"]["analysis_id"]).iterdir() if p.is_file()}
        second = self.run_analysis(retry_of=first["analysis"]["analysis_id"])
        self.assertNotEqual(first["analysis"]["analysis_id"], second["analysis"]["analysis_id"])
        self.assertEqual(original, {p.name: p.read_bytes() for p in (self.service.root / first["analysis"]["analysis_id"]).iterdir() if p.is_file()})

    def test_idempotency_is_not_reanalysis(self):
        first = self.run_analysis(idempotency_key="same")
        second = self.run_analysis(idempotency_key="same")
        self.assertEqual(first, second)
        self.assertEqual(len(self.calls), 1)

    def test_idempotency_conflict(self):
        self.run_analysis(idempotency_key="same")
        with self.assertRaises(RecordConflict):
            self.service.run(self.task_id, expected_input_hash="other", allow_analysis=True, idempotency_key="same")

    def test_coding_lock_blocks_analysis(self):
        with ExecutionLock(self.data), self.assertRaises(BusyError):
            self.run_analysis()

    def test_analysis_unfinished_blocks_coding(self):
        with patch.object(self.service, "_execute", side_effect=OSError("fixture crash")):
            with self.assertRaises(OSError):
                self.run_analysis()
        with self.assertRaises(BusyError):
            self.service.tasks.run("fixture", command=[sys.executable, "-c", "pass"])

    def test_migration_backup_and_original_task_preserved(self):
        original = self.original_bytes()
        self.run_analysis()
        backups = list(self.data.glob("*.v2-*.sqlite3"))
        self.assertEqual(len(backups), 1)
        with Database(backups[0], readonly=True) as db:
            self.assertEqual(db.connection.execute("PRAGMA user_version").fetchone()[0], 2)
            self.assertIsNotNone(db.get_task(self.task_id))
        with Database(self.service.db_path, readonly=True) as db:
            self.assertEqual(db.connection.execute("PRAGMA user_version").fetchone()[0], 3)
        self.assertEqual(self.original_bytes(), original)

    def test_migration_ddl_failure_rolls_back(self):
        with closing(sqlite3.connect(self.service.db_path)) as db:
            db.execute("CREATE TABLE decisions (fixture TEXT)")
            db.commit()
        with self.assertRaises(sqlite3.OperationalError):
            self.run_analysis()
        with closing(sqlite3.connect(self.service.db_path)) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 2)
            self.assertIsNone(db.execute("SELECT name FROM sqlite_master WHERE name='analyses'").fetchone())
        self.assertEqual(self.calls, [])

    def test_db_finish_failure_recovers_without_rerunning(self):
        original = self.original_bytes()
        with patch.object(Database, "finish_analysis", side_effect=sqlite3.OperationalError("fixture")):
            with self.assertRaises(OSError):
                self.run_analysis()
        analysis_id = next(self.service.root.iterdir()).name
        self.assertEqual(self.service.show(analysis_id)["persistence_status"], "pending")
        self.assertEqual(self.service.sync(analysis_id)["persistence_status"], "synced")
        self.service.sync(analysis_id)
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(self.original_bytes(), original)

    def test_analysis_artifact_mismatch_is_not_overwritten(self):
        output = self.run_analysis()
        analysis_id = output["analysis"]["analysis_id"]
        (self.service.root / analysis_id / "output.txt").write_text("tampered", encoding="utf-8")
        with self.assertRaises(RecordConflict):
            self.service.show(analysis_id)

    def test_begin_storage_failure_never_starts_agent(self):
        with patch.object(Database, "begin_analysis", side_effect=sqlite3.OperationalError("fixture")):
            with self.assertRaises(OSError):
                self.run_analysis()
        self.assertEqual(self.calls, [])
        analysis_id = next(self.service.root.iterdir()).name
        self.assertEqual(self.service.show(analysis_id)["analysis"]["error_category"], "storage")
        self.assertEqual(self.service.sync(analysis_id)["persistence_status"], "synced")

    def test_pending_analysis_rejects_inconsistent_raw_events(self):
        with patch.object(Database, "finish_analysis", side_effect=sqlite3.OperationalError("fixture")):
            with self.assertRaises(OSError):
                self.run_analysis()
        analysis_id = next(self.service.root.iterdir()).name
        (self.service.root / analysis_id / "events.jsonl").write_text("", encoding="utf-8")
        with self.assertRaisesRegex(RecordConflict, "이벤트 재검증"):
            self.service.sync(analysis_id)

    def test_source_change_during_analysis_is_rejected(self):
        original = self.service.runner
        def changing(request, **kwargs):
            result = original(request, **kwargs)
            (self.data / "tasks" / self.task_id / "stderr.log").write_bytes(b"external change")
            return result
        self.service.runner = changing
        output = self.run_analysis()
        self.assertEqual(output["analysis"]["status"], "failed")
        self.assertEqual(output["analysis"]["error_category"], "validation")
        self.assertIsNone(output["result"])

    def test_no_decision_analysis_stores_empty_validated_result(self):
        self.payload = dict(schema_version=1, task_id=self.task_id, decisions=[], limitations=["No meaningful decision."])
        output = self.run_analysis()
        self.assertEqual(output["analysis"]["status"], "succeeded")
        self.assertEqual(output["result"]["decisions"], [])
        self.assertEqual(output["result"]["evidence_status"], "insufficient")

    def test_new_python_process_reads_analysis_without_codex(self):
        output = self.run_analysis()
        result = subprocess.run([sys.executable, "-B", "-X", "utf8", str(app.ROOT / "agenttrace.py"),
                                 "analysis", output["analysis"]["analysis_id"], "--data-dir", str(self.data)],
                                capture_output=True, text=True, encoding="utf-8", check=True)
        self.assertEqual(json.loads(result.stdout), output)

    def test_cli_preview_and_query_never_call_codex(self):
        output = self.run_analysis()
        analysis_id = output["analysis"]["analysis_id"]
        with patch("subprocess.Popen", side_effect=AssertionError("unexpected subprocess")):
            for args in (["analyze", self.task_id, "--preview"], ["analysis", analysis_id], ["analyses", self.task_id]):
                with self.subTest(args=args), redirect_stdout(io.StringIO()) as stream:
                    self.assertEqual(app.main(args + ["--data-dir", str(self.data)]), 0)
                    self.assertIsNotNone(json.loads(stream.getvalue()))


if __name__ == "__main__":
    unittest.main()
