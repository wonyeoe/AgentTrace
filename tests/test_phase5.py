"""FIN-INS-02: 가상 원본과 최종 DB 실패 주입. 실제 Codex 호출 없음."""
from contextlib import redirect_stdout
import io
import json
import sqlite3
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
import agenttrace as cli
import agenttrace_web as web
from agenttrace_core.control import BusyError
from agenttrace_core.database import Database, RecordConflict
from agenttrace_core.queries import QueryService
import test_phase3 as phase3


class AnalysisStateTests(unittest.TestCase):
    setUp = phase3.AnalysisTests.setUp
    make_task = phase3.AnalysisTests.make_task
    mock_runner = phase3.AnalysisTests.mock_runner
    run_analysis = phase3.AnalysisTests.run_analysis

    def pending(self, failed=False):
        self.exit_code = 1 if failed else 0
        with patch.object(Database, "finish_analysis", side_effect=sqlite3.OperationalError("fixture")):
            with self.assertRaises(OSError):
                self.run_analysis(idempotency_key="pending-fixture")
        return next(self.service.root.iterdir()).name

    def snapshot(self):
        return {p.relative_to(self.data).as_posix(): p.read_bytes()
                for p in self.data.rglob("*") if p.is_file()}

    def check_final_pending(self, failed):
        aid = self.pending(failed)
        expected = "failed" if failed else "succeeded"
        before = self.snapshot()
        with Database(self.service.db_path, readonly=True) as db:
            self.assertEqual(json.loads(db.analysis(aid)["record_json"])["status"], "running")
        detail = self.service.show(aid)
        row = QueryService(self.data).tasks()["items"][0]
        self.assertEqual(detail["analysis"]["status"], expected)
        self.assertEqual(detail["persistence_status"], "pending")
        self.assertEqual(row["analysis_status"], expected)
        self.assertEqual(row["analysis_persistence_status"], "pending")
        self.assertEqual(row["coding_persistence_status"], "synced")
        for status in ("running", "succeeded", "failed"):
            self.assertEqual(QueryService(self.data).tasks(analysis_status=status)["total"], int(status == expected))
        self.assertEqual(QueryService(self.data).tasks(query="synthetic", analysis_status=expected)["total"], 1)
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(cli.main(["tasks", "--data-dir", str(self.data), "--analysis-status", expected]), 0)
        self.assertEqual(json.loads(out.getvalue())["items"][0], row)
        with TestClient(web.create_app(self.data, bootstrap="fixture-code"), base_url="http://127.0.0.1:8765") as client:
            client.post("/api/session", json={"code":"fixture-code"}, headers={"Origin":"http://127.0.0.1:8765"})
            self.assertEqual(client.get("/api/tasks", params={"analysis_status":expected}).json()["items"][0], row)
            self.assertEqual(client.get("/api/analyses/"+aid).json()["persistence_status"], "pending")
        self.assertEqual(self.snapshot(), before)

        with self.assertRaises(BusyError):
            self.run_analysis()
        self.assertEqual(self.run_analysis(idempotency_key="pending-fixture")["analysis"]["analysis_id"], aid)
        self.assertEqual(len(self.calls), 1)
        self.service.sync(aid)
        self.assertEqual(QueryService(self.data).tasks()["items"][0]["analysis_persistence_status"], "synced")
        self.assertEqual(self.run_analysis(idempotency_key="pending-fixture")["analysis"]["analysis_id"], aid)
        self.assertEqual(len(self.calls), 1)

    def test_succeeded_final_pending_cli_web_filters_and_sync(self):
        self.check_final_pending(False)

    def test_synced_tamper_stays_strict_and_list_is_unknown(self):
        aid = self.run_analysis()["analysis"]["analysis_id"]
        (self.service.root / aid / "output.txt").write_text("tampered fixture", encoding="utf-8")
        before = self.snapshot()
        with self.assertRaises(RecordConflict):
            self.service.show(aid)
        row = QueryService(self.data).tasks()["items"][0]
        self.assertEqual(row["analysis_status"], "unknown")
        self.assertEqual(row["analysis_persistence_status"], "unavailable")
        self.assertEqual(self.snapshot(), before)

    def test_failed_final_pending_cli_web_filters_and_sync(self):
        self.check_final_pending(True)

    def test_running_analysis_is_distinct_from_final_pending(self):
        original = self.service.runner
        def inspect_running(*args, **kwargs):
            row = QueryService(self.data).tasks(analysis_status="running")["items"][0]
            self.assertEqual(row["analysis_status"], "running")
            self.assertEqual(row["analysis_persistence_status"], "pending")
            self.assertEqual(row["analysis_status_source"], "raw")
            return original(*args, **kwargs)
        self.service.runner = inspect_running
        self.run_analysis()

    def test_unreadable_pending_source_is_unknown_not_running(self):
        aid = self.pending()
        (self.service.root / aid / "analysis.json").write_text("invalid", encoding="utf-8")
        before = self.snapshot()
        detail = self.service.show(aid)
        row = QueryService(self.data).tasks()["items"][0]
        self.assertEqual(detail["analysis"]["status"], "unknown")
        self.assertEqual(row["analysis_status"], "unknown")
        self.assertEqual(row["analysis_database_status"], "running")
        self.assertEqual(row["analysis_persistence_status"], "pending")
        self.assertTrue(row["analysis_warning"])
        self.assertEqual(QueryService(self.data).tasks(analysis_status="running")["total"], 0)
        self.assertEqual(QueryService(self.data).tasks(analysis_status="unknown")["total"], 1)
        self.assertEqual(self.snapshot(), before)

    def test_pending_wrong_task_or_invalid_status_is_not_used(self):
        aid = self.pending()
        path = self.service.root / aid / "analysis.json"
        original = json.loads(path.read_text(encoding="utf-8"))
        for change in ({"task_id":"other-task"}, {"status":"invented"}):
            with self.subTest(change=change):
                path.write_text(json.dumps(dict(original, **change)), encoding="utf-8")
                self.assertEqual(QueryService(self.data).tasks()["items"][0]["analysis_status"], "unknown")
