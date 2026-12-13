"""Phase 4: 가상 원본·모의 Agent·실제 SQLite/ASGI. 실제 Codex 호출 금지."""

from contextlib import closing, redirect_stdout
import io
import json
import http.client
from pathlib import Path
import sqlite3
import socket
import subprocess
import sys
import threading
import time
import unittest
from unittest.mock import patch
import uuid

from fastapi.testclient import TestClient
import agenttrace as cli
import agenttrace_web as web
from agenttrace_core.control import BusyError, ExecutionLock
from agenttrace_core.database import Database, RecordConflict
from agenttrace_core.jobs import Jobs
from agenttrace_core.preflight import inspect_project
from agenttrace_core.queries import QueryService
from agenttrace_core.reviews import ReviewService
from agenttrace_core.services import TaskService
import test_phase3 as phase3
from test_agenttrace import EVENTS


class Fixture:
    make_task = phase3.AnalysisTests.make_task
    mock_runner = phase3.AnalysisTests.mock_runner
    run_analysis = phase3.AnalysisTests.run_analysis
    original_bytes = phase3.AnalysisTests.original_bytes

    def setUp(self):
        phase3.AnalysisTests.setUp(self)
        # 실제 Codex 해석기를 모든 신규 테스트에서 차단한다.
        self.codex = patch("agenttrace_core.analysis.execution.resolve_codex", return_value="synthetic-native.exe")
        self.codex.start()
        self.addCleanup(self.codex.stop)
        self.payload["decisions"][0].update(why=None, limitations=["가상 근거 부족"])
        self.output = self.run_analysis()
        self.aid = self.output["analysis"]["analysis_id"]
        self.did = self.output["result"]["decisions"][0]["decision_id"]
        self.reviews = ReviewService(self.data)

    def submit(self, action="approve", **extra):
        view = self.reviews.show(self.aid, self.did)
        args = dict(action=action, expected_version=view["version"], revision_id=view["revision_id"],
                    idempotency_key=str(uuid.uuid4()), reason="가상 검토 의견")
        args.update(extra)
        return self.reviews.submit(self.aid, self.did, **args)

    def sql(self, statement, values=()):
        with closing(sqlite3.connect(self.service.db_path)) as db:
            with db:
                return db.execute(statement, values).fetchall()


class ReviewTests(Fixture, unittest.TestCase):
    def test_unreviewed_read_does_not_migrate(self):
        view = self.reviews.show(self.aid, self.did)
        self.assertEqual((view["version"], view["review_status"]), (0, "unreviewed"))
        self.assertEqual(self.sql("PRAGMA user_version"), [(3,)])

    def test_approve_preserves_original_evidence_and_insufficiency(self):
        files = self.original_bytes()
        before = self.service.show(self.aid)
        self.submit()
        self.assertEqual(self.service.show(self.aid), before)
        view = self.reviews.show(self.aid, self.did)
        self.assertEqual(view["review_status"], "approved")
        self.assertEqual(view["original"]["evidence_status"], "insufficient")
        self.assertIsNone(view["original"]["why"])
        self.assertEqual(files, self.original_bytes())

    def test_edit_human_why_then_approve_then_reject_retains_history(self):
        self.submit("edit", edited_content={"why":"사용자 추가 이유"})
        self.assertEqual(self.reviews.show(self.aid,self.did)["review_status"], "edited")
        self.submit()
        self.submit("reject")
        view = ReviewService(self.data).show(self.aid,self.did)
        self.assertEqual([r["action"] for r in view["history"]], ["edit","approve","reject"])
        self.assertEqual(view["current"]["provenance"], dict(what="ai",why="human",how="ai"))
        self.assertIsNone(view["history"][0]["before"]["content"]["why"])
        self.assertEqual(view["history"][0]["after"]["content"]["why"], "사용자 추가 이유")
        self.assertEqual(view["original"]["review_status"], "unreviewed")

    def test_reject_can_be_edited_and_approved_again(self):
        self.submit("reject")
        self.submit("edit",edited_content={"what":"재검토", "how":None})
        self.submit()
        self.assertEqual(self.reviews.show(self.aid,self.did)["version"],3)

    def test_old_version_and_wrong_revision_rejected(self):
        self.submit()
        for extra in (dict(expected_version=0),dict(revision_id=str(uuid.uuid4()))):
            with self.subTest(extra=extra),self.assertRaises(RecordConflict):self.submit(**extra)
        self.assertEqual(self.reviews.show(self.aid,self.did)["version"],1)

    def test_idempotency_replay_returns_original_result_even_after_later_review(self):
        first=self.submit(idempotency_key="same")
        self.submit("reject")
        second=self.submit(expected_version=0,revision_id=self.did,idempotency_key="same")
        self.assertEqual(first,second)
        self.assertEqual(self.reviews.show(self.aid,self.did)["version"],2)

    def test_idempotency_changed_body_rejected(self):
        self.submit(idempotency_key="same")
        with self.assertRaises(RecordConflict):self.submit(idempotency_key="same")

    def test_wrong_analysis_missing_decision_and_path_rejected(self):
        for aid,did,exception in ((self.aid,str(uuid.uuid4()),FileNotFoundError),(str(uuid.uuid4()),self.did,FileNotFoundError),("../x",self.did,ValueError)):
            with self.subTest(aid=aid,did=did),self.assertRaises(exception):self.reviews.show(aid,did)
        second=self.run_analysis()
        with self.assertRaises(FileNotFoundError):self.reviews.show(second["analysis"]["analysis_id"],self.did)

    def test_invalid_action_types_reason_and_edit_fields(self):
        for values in (dict(action="clear"),dict(expected_version=True),dict(action="reject",reason=""),
                       dict(action="edit",edited_content={"evidence_status":"supported"}),
                       dict(action="edit",edited_content={"what":None}),dict(action="edit",edited_content={"why":False}),
                       dict(action="approve",edited_content={"what":"x"}),dict(idempotency_key="")):
            with self.subTest(values=values),self.assertRaises(ValueError):self.submit(**values)
        self.assertEqual(self.sql("PRAGMA user_version"),[(3,)])

    def test_migration_preserves_all_existing_tables_and_backup(self):
        tables=[r[0] for r in self.sql("SELECT name FROM sqlite_master WHERE type='table'")]
        before={t:self.sql('SELECT * FROM '+t) for t in tables}
        self.submit()
        self.assertEqual(before,{t:self.sql('SELECT * FROM '+t) for t in tables})
        backup=list(self.data.glob("*.v3-*.sqlite3"))
        self.assertEqual(len(backup),1)
        with Database(backup[0],readonly=True) as db:
            self.assertEqual(db.connection.execute("PRAGMA user_version").fetchone()[0],3)
            self.assertIsNotNone(db.analysis(self.aid))
        self.assertEqual(self.sql("PRAGMA foreign_key_check"),[])
        self.assertEqual(self.sql("PRAGMA integrity_check"),[("ok",)])

    def test_migration_failure_rolls_back_ddl(self):
        self.sql("CREATE TABLE reviews (fixture TEXT)")
        with self.assertRaises(sqlite3.OperationalError):self.submit()
        self.assertEqual(self.sql("PRAGMA user_version"),[(3,)])
        self.assertEqual(self.sql("SELECT name FROM sqlite_master WHERE name='decision_revisions'"),[])

    def test_backup_failure_does_not_migrate(self):
        connect=sqlite3.connect
        def fail_backup(path,*args,**kwargs):
            if ".v3-" in str(path):raise OSError("fixture backup failure")
            return connect(path,*args,**kwargs)
        with patch("sqlite3.connect",side_effect=fail_backup):
            with self.assertRaises(OSError):self.submit()
        self.assertEqual(self.sql("PRAGMA user_version"),[(3,)])

    def test_storage_failure_rolls_back_revision_and_current_state(self):
        self.submit()
        before=self.reviews.show(self.aid,self.did)
        self.sql("CREATE TRIGGER fail_review BEFORE INSERT ON reviews BEGIN SELECT RAISE(ABORT,'fixture full'); END")
        with self.assertRaises(sqlite3.IntegrityError):self.submit("edit",edited_content={"what":"새 내용"})
        self.assertEqual(self.reviews.show(self.aid,self.did),before)
        self.assertEqual(self.sql("SELECT count(*) FROM decision_revisions"),[(1,)])

    def test_append_only_triggers_reject_update_delete(self):
        self.submit()
        for table in ("reviews","decision_revisions"):
            for command in ("DELETE FROM "+table,"UPDATE "+table+" SET version=99"):
                with self.subTest(command=command),self.assertRaises(sqlite3.IntegrityError):self.sql(command)

    def test_reanalysis_after_v4_keeps_original_reviews_separate(self):
        self.submit()
        second=self.run_analysis(retry_of=self.aid)
        aid=second["analysis"]["analysis_id"];did=second["result"]["decisions"][0]["decision_id"]
        self.assertEqual(self.reviews.show(aid,did)["review_status"],"unreviewed")
        self.assertEqual(self.reviews.show(self.aid,self.did)["review_status"],"approved")
        self.assertEqual(len(self.service.list(self.task_id)),2)
        self.assertEqual(self.service.sync(self.aid)["persistence_status"],"synced")

    def test_v4_unfinished_analysis_still_blocks_coding(self):
        self.submit()
        self.sql("UPDATE analyses SET lifecycle='running' WHERE analysis_id=?",(self.aid,))
        with self.assertRaises(BusyError):TaskService(self.data).run("fixture")

    def test_cross_process_restart_reads_review_and_cli_search(self):
        self.submit("edit",edited_content={"why":"사용자 이유"})
        result=subprocess.run([sys.executable,"-B","-X","utf8",str(cli.ROOT/"agenttrace.py"),"reviews",self.aid,self.did,"--data-dir",str(self.data)],capture_output=True,text=True,encoding="utf-8",check=True)
        self.assertEqual(json.loads(result.stdout),self.reviews.show(self.aid,self.did))
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(cli.main(["tasks","--query","사용자 이유","--data-dir",str(self.data)]),0)
        self.assertEqual(json.loads(out.getvalue())["total"],1)

    def test_tampered_analysis_prevents_review(self):
        (self.service.root/self.aid/"output.txt").write_text("modified",encoding="utf-8")
        with self.assertRaises(RecordConflict):self.submit()

    def test_common_lock_prevents_review_during_execution(self):
        with ExecutionLock(self.data),self.assertRaises(BusyError):self.submit()

    def test_review_database_backup_can_be_read_without_rebuilding_history(self):
        self.submit("edit",edited_content={"why":"사용자 이유"})
        self.submit()
        copy=self.base/"review-backup.sqlite3"
        with Database(self.service.db_path,readonly=True) as db,closing(sqlite3.connect(copy)) as target:
            db.connection.backup(target)
        with Database(copy,readonly=True) as db:
            rows=db.connection.execute("SELECT record_json FROM reviews ORDER BY version").fetchall()
            self.assertEqual([json.loads(r[0]) for r in rows],self.reviews.show(self.aid,self.did)["history"])

    def test_cli_review_uses_shared_service(self):
        with redirect_stdout(io.StringIO()) as out:
            code=cli.main(["review",self.aid,self.did,"--action","approve","--expected-version","0",
                "--revision-id",self.did,"--idempotency-key","cli-review","--data-dir",str(self.data)])
        self.assertEqual(code,0)
        self.assertEqual(json.loads(out.getvalue()),self.reviews.show(self.aid,self.did)["history"][0])

    def test_concurrent_reviews_have_one_winner(self):
        barrier=threading.Barrier(2);results=[]
        def run():
            barrier.wait()
            try:results.append(self.submit(expected_version=0,revision_id=self.did))
            except (RecordConflict,BusyError) as exc:results.append(exc)
        threads=[threading.Thread(target=run) for _ in range(2)]
        for t in threads:t.start()
        for t in threads:t.join()
        self.assertEqual(sum(isinstance(r,dict) for r in results),1)
        self.assertEqual(self.reviews.show(self.aid,self.did)["version"],1)


class WebFixture(Fixture):
    def setUp(self):
        super().setUp()
        self.app=web.create_app(self.data,bootstrap="fixture-code",analysis_service=self.service)
        self.client=TestClient(self.app,base_url="http://127.0.0.1:8765")
        self.client.__enter__()
        self.addCleanup(self.client.__exit__,None,None,None)
        self.origin={"Origin":"http://127.0.0.1:8765"}
        response=self.client.post("/api/session",json={"code":"fixture-code"},headers=self.origin)
        self.assertEqual(response.status_code,200)
        self.headers=dict(self.origin,**{"X-CSRF-Token":response.json()["csrf_token"]})

    def post(self,path,body):return self.client.post(path,json=body,headers=self.headers)

    def wait_job(self,response):
        self.assertEqual(response.status_code,202,response.text)
        job=response.json()
        end=time.monotonic()+10
        while job["status"] in ("accepted","running") and time.monotonic()<end:
            time.sleep(.01);job=self.client.get("/api/jobs/"+job["job_id"]).json()
        self.assertNotIn(job["status"],("accepted","running"))
        return job

    def analysis_body(self,**extra):
        body=dict(expected_input_hash=self.manifest["input_hash"],allow_analysis=True,idempotency_key=str(uuid.uuid4()))
        body.update(extra);return body


class WebTests(WebFixture,unittest.TestCase):
    def test_unauthenticated_all_data_endpoints_rejected(self):
        self.client.cookies.clear()
        for path in ("/api/tasks","/api/tasks/"+self.task_id,"/api/analyses/"+self.aid,"/data/agenttrace.sqlite3"):
            with self.subTest(path=path):self.assertEqual(self.client.get(path).status_code,401)
        self.assertEqual(self.client.get("/").status_code,200)

    def test_host_origin_csrf_and_cross_site_rejected(self):
        for headers in ({"Host":"attacker.invalid"},{"Origin":"https://attacker.invalid"},{"Sec-Fetch-Site":"cross-site"}):
            with self.subTest(headers=headers):self.assertEqual(self.client.get("/api/tasks",headers=headers).status_code,403)
        path=f"/api/tasks/{self.task_id}/analysis-preview"
        for headers in ({},self.origin,{"Origin":"null","X-CSRF-Token":self.headers["X-CSRF-Token"]}):
            with self.subTest(headers=headers):self.assertEqual(self.client.post(path,json={},headers=headers).status_code,403)

    def test_bootstrap_one_use_expiry_rate_and_cookie_flags(self):
        self.assertEqual(self.client.post("/api/session",json={"code":"fixture-code"},headers=self.origin).status_code,401)
        self.app.state.security.bootstrap="new"
        self.app.state.security.deadline=0
        self.assertEqual(self.client.post("/api/session",json={"code":"new"},headers=self.origin).status_code,401)
        self.app.state.security.deadline=time.monotonic()+60
        self.app.state.security.attempts=5
        self.assertEqual(self.client.post("/api/session",json={"code":"new"},headers=self.origin).status_code,401)
        cookie=next(iter(self.client.cookies.jar))
        self.assertIn("HttpOnly",cookie._rest)
        self.assertEqual(cookie._rest["SameSite"],"strict")

    def test_session_expiry_and_logout(self):
        self.assertEqual(self.client.get("/api/session").status_code,200)
        response=self.client.request("DELETE","/api/session",json={},headers=self.headers)
        self.assertEqual(response.status_code,200)
        self.assertEqual(self.client.get("/api/tasks").status_code,401)

    def test_expired_session_and_unicode_login_fail_closed(self):
        self.app.state.security.expires=0
        self.assertEqual(self.client.get("/api/tasks").status_code,401)
        self.app.state.security.bootstrap="fixture-new"
        self.assertEqual(self.client.post("/api/session",json={"code":"잘못된 코드"},headers=self.origin).status_code,401)

    def test_wrong_analysis_review_write_and_failed_analysis_rejected(self):
        second=self.run_analysis()
        aid=second["analysis"]["analysis_id"]
        body=dict(action="approve",expected_version=0,revision_id=self.did,idempotency_key="foreign")
        self.assertEqual(self.post(f"/api/analyses/{aid}/decisions/{self.did}/reviews",body).status_code,404)
        self.exit_code=1
        failed=self.run_analysis()["analysis"]["analysis_id"]
        self.assertEqual(self.post(f"/api/analyses/{failed}/decisions/{self.did}/reviews",body).status_code,409)

    def test_event_pagination_and_invalid_limits(self):
        self.assertEqual(self.client.get(f"/api/tasks/{self.task_id}/events?limit=1").json()["next_sequence"],1)
        self.assertEqual(self.client.get(f"/api/tasks/{self.task_id}/events?after_sequence=1").json()["items"],[])
        self.assertEqual(self.client.get(f"/api/tasks/{self.task_id}/events?limit=101").status_code,422)

    def test_order_stable_and_original_decision_search_after_edit(self):
        self.submit("edit",edited_content={"what":"새로운 현재 결정"})
        q=QueryService(self.data)
        self.assertEqual(q.tasks(query="SQLite")["total"],1)
        self.assertEqual(q.tasks(query="새로운")["total"],1)
        self.assertEqual(q.tasks(),q.tasks())

    def test_security_headers_no_cors_no_static_records(self):
        r=self.client.get("/")
        self.assertEqual(r.headers["cache-control"],"no-store")
        self.assertIn("frame-ancestors 'none'",r.headers["content-security-policy"])
        self.assertNotIn("access-control-allow-origin",r.headers)
        for path in ("/data/agenttrace.sqlite3","/static/../data","/openapi.json","/docs"):
            with self.subTest(path=path):self.assertEqual(self.client.get(path).status_code,404)

    def test_body_limit_strict_types_extra_fields_and_json_keys(self):
        path=f"/api/tasks/{self.task_id}/analysis-preview"
        for body in ({"include_request":"true"},{"event_sequences":[True]},{"command":"danger"}):
            with self.subTest(body=body):self.assertEqual(self.post(path,body).status_code,422)
        headers=dict(self.headers,**{"Content-Type":"application/json"})
        self.assertEqual(self.client.post(path,content='{"include_request":false,"include_request":true}',headers=headers).status_code,422)
        self.assertEqual(self.client.post(path,content='"'+"x"*1048576+'"',headers=headers).status_code,413)
        self.assertEqual(self.client.post(path,data={},headers=self.headers).status_code,415)

    def test_task_detail_events_changes_and_cli_consistency(self):
        self.assertEqual(self.client.get("/api/tasks/"+self.task_id).json(),TaskService(self.data).show(self.task_id))
        self.assertEqual(self.client.get(f"/api/tasks/{self.task_id}/events").json()["items"][0]["sequence"],1)
        changes=self.client.get(f"/api/tasks/{self.task_id}/changes").json()
        cid=changes["changes"][0]["change_id"]
        self.assertEqual(self.client.get(f"/api/tasks/{self.task_id}/changes/{cid}").status_code,200)
        self.assertEqual(self.client.get(f"/api/tasks/{self.task_id}/changes/{uuid.uuid4()}").status_code,404)

    def test_analysis_preview_and_consent_hash_rejections(self):
        before=len(self.calls)
        self.assertEqual(self.post(f"/api/tasks/{self.task_id}/analysis-preview",{}).json(),self.manifest)
        for body,status in ((self.analysis_body(allow_analysis=False),422),(self.analysis_body(expected_input_hash="0"*64),409)):
            self.assertEqual(self.post(f"/api/tasks/{self.task_id}/analyses",body).status_code,status)
        self.assertEqual(len(self.calls),before)

    def test_mock_analysis_success_and_failure_preserve_coding(self):
        before=self.original_bytes()
        for exit_code in (0,1):
            self.exit_code=exit_code
            job=self.wait_job(self.post(f"/api/tasks/{self.task_id}/analyses",self.analysis_body()))
            self.assertEqual(job["status"],"finished")
            self.assertEqual(job["result"]["analysis"]["status"],"failed" if exit_code else "succeeded")
        self.assertEqual(self.original_bytes(),before)

    def test_review_api_history_stale_and_foreign_analysis(self):
        path=f"/api/analyses/{self.aid}/decisions/{self.did}/reviews"
        body=dict(action="edit",expected_version=0,revision_id=self.did,idempotency_key="web-review",reason="가상",edited_content={"why":"<script>alert(1)</script> 한글"})
        self.assertEqual(self.post(path,body).status_code,200)
        view=self.client.get(path).json()
        self.assertEqual(view,self.reviews.show(self.aid,self.did))
        self.assertEqual(view["current"]["content"]["why"],body["edited_content"]["why"])
        body["idempotency_key"]="stale"
        self.assertEqual(self.post(path,body).status_code,409)
        self.assertEqual(self.client.get(f"/api/analyses/{uuid.uuid4()}/decisions/{self.did}/reviews").status_code,404)

    def test_storage_failure_api_no_partial_review(self):
        self.submit()
        self.sql("CREATE TRIGGER fail_review BEFORE INSERT ON reviews BEGIN SELECT RAISE(ABORT,'fixture'); END")
        view=self.reviews.show(self.aid,self.did)
        path=f"/api/analyses/{self.aid}/decisions/{self.did}/reviews"
        body=dict(action="reject",expected_version=1,revision_id=view["revision_id"],idempotency_key="fail",reason="가상")
        self.assertEqual(self.post(path,body).status_code,503)
        self.assertEqual(view,self.reviews.show(self.aid,self.did))

    def test_search_korean_combination_pagination_and_injection(self):
        self.submit("edit",edited_content={"why":"한국어 검색 Test"})
        result=self.client.get("/api/tasks",params=dict(query="한국어",coding_status="succeeded",analysis_status="succeeded",review_status="edited",page_size=1)).json()
        self.assertEqual(result["total"],1)
        self.assertEqual(result["items"][0]["decisions"][0]["decision_id"],self.did)
        for query in ("' OR 1=1 --","없는 검색어"):
            self.assertEqual(self.client.get("/api/tasks",params={"query":query}).json()["total"],0)
        self.assertEqual(self.client.get("/api/tasks?page=2&page_size=1").json()["items"],[])
        self.assertEqual(self.client.get("/api/tasks?coding_status=oops").status_code,422)

    def test_failed_and_legacy_tasks_in_list(self):
        failed=self.make_task("failed")
        _,legacy=cli.records.create_task("과거 기록",self.data/"tasks")
        result=QueryService(self.data).tasks()
        self.assertEqual(result["total"],3)
        self.assertEqual(QueryService(self.data).tasks(coding_status="failed")["items"][0]["task_id"],failed)
        self.assertIn(legacy["task_id"],[r["task_id"] for r in result["items"]])

    def test_frontend_uses_text_only_and_same_origin_resources(self):
        js=self.client.get("/app.js").text
        for unsafe in ("innerHTML","outerHTML","insertAdjacentHTML","document.write","eval("):
            self.assertNotIn(unsafe,js)
        self.assertIn("textContent",js)
        html=self.client.get("/").text
        self.assertNotIn("https://",html)
        for name in ("history","new-task","detail","analysis-consent","write-consent"):
            self.assertIn('id="'+name+'"',html)


class ExecutionWebTests(WebFixture,unittest.TestCase):
    def make_project(self):
        project=self.base/"외부 프로젝트";project.mkdir()
        subprocess.run(["git","init","--quiet",str(project)],check=True,capture_output=True)
        (project/"keep.txt").write_text("기존 변경",encoding="utf-8")
        return project

    def coding_body(self,project):
        r=self.post("/api/projects/preflight",dict(path=str(project)))
        self.assertEqual(r.status_code,200,r.text)
        return dict(project=r.json()["project"]["canonical_path"],request="synthetic & | request",baseline_token=r.json()["baseline_token"],idempotency_key=str(uuid.uuid4()))

    def test_preflight_modes_no_consent_no_command_api(self):
        project=self.make_project();body=self.coding_body(project)
        body.update(mode="workspace-write",allow_write=False)
        self.assertEqual(self.post("/api/tasks",body).status_code,422)
        body.update(mode="read-only",command=["cmd.exe"])
        self.assertEqual(self.post("/api/tasks",body).status_code,422)
        self.assertEqual(self.post("/api/projects/preflight",dict(path=str(project/"missing"))).status_code,422)

    def test_preflight_token_project_mismatch_and_missing_token(self):
        project=self.make_project();body=self.coding_body(project)
        body["project"]=str(self.base)
        self.assertEqual(self.post("/api/tasks",body).status_code,409)
        body["project"]=str(project.resolve());body["baseline_token"]="not-present"
        self.assertEqual(self.post("/api/tasks",body).status_code,409)

    def test_server_reads_remain_responsive_during_agent_job(self):
        started,release=threading.Event(),threading.Event()
        original=self.service.run
        def blocked(*args,**kwargs):
            started.set();release.wait(5)
            return original(*args,**kwargs)
        with patch.object(self.service,"run",side_effect=blocked):
            response=self.post(f"/api/tasks/{self.task_id}/analyses",self.analysis_body())
            try:
                self.assertEqual(response.status_code,202)
                self.assertTrue(started.wait(2))
                self.assertEqual(self.client.get("/api/tasks").status_code,200)
                self.assertEqual(self.post(f"/api/tasks/{self.task_id}/analyses",self.analysis_body()).status_code,409)
            finally:release.set()
            self.assertEqual(self.wait_job(response)["status"],"finished")

    def test_cli_lock_blocks_web_agent_without_second_runner(self):
        count=len(self.calls)
        with ExecutionLock(self.data):
            job=self.wait_job(self.post(f"/api/tasks/{self.task_id}/analyses",self.analysis_body()))
        self.assertEqual(job["status"],"failed")
        self.assertEqual(job["error"]["code"],"BusyError")
        self.assertEqual(len(self.calls),count)

    def test_actual_loopback_http_server_authentication_and_host(self):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1",0));port=probe.getsockname()[1]
        script=("import sys,uvicorn;from agenttrace_web import create_app;"
                "uvicorn.run(create_app(sys.argv[1],port=int(sys.argv[2]),bootstrap='synthetic-code'),"
                "host='127.0.0.1',port=int(sys.argv[2]),access_log=False,log_level='error',proxy_headers=False)")
        process=subprocess.Popen([sys.executable,"-B","-X","utf8","-c",script,str(self.data),str(port)],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        try:
            for _ in range(200):
                try:
                    conn=http.client.HTTPConnection("127.0.0.1",port,timeout=2)
                    conn.request("GET","/api/tasks");response=conn.getresponse();response.read();conn.close()
                    break
                except OSError:
                    conn.close();time.sleep(.02)
            else:self.fail("loopback 서버 시작 실패")
            self.assertEqual(response.status,401)
            conn=http.client.HTTPConnection("127.0.0.1",port,timeout=2)
            conn.request("GET","/",headers={"Host":"evil.invalid"});response=conn.getresponse();response.read();conn.close()
            self.assertEqual(response.status,403)
        finally:
            process.terminate();process.communicate(timeout=10)

    def test_mock_coding_success_failure_and_baseline_change(self):
        project=self.make_project()
        def runner(request,*args,**kwargs):
            script="import sys;sys.stdin.buffer.read();sys.stdout.buffer.write("+repr(("\n".join(json.dumps(e) for e in EVENTS)+"\n").encode())+");sys.exit("+str(self.exit_code)+")"
            kwargs["command"]=[sys.executable,"-c",script]
            return cli.execution.run_task(request,*args,**kwargs)
        # 별도 웹 인스턴스에도 실제 Core와 모의 Python 프로세스를 연결한다.
        with patch("agenttrace_core.services.collect_task",runner):
            app=web.create_app(self.data,bootstrap="second")
        with TestClient(app,base_url="http://127.0.0.1:8765") as client:
            login=client.post("/api/session",json={"code":"second"},headers=self.origin)
            headers=dict(self.origin,**{"X-CSRF-Token":login.json()["csrf_token"]})
            for exit_code in (0,1):
                self.exit_code=exit_code
                pre=client.post("/api/projects/preflight",json={"path":str(project)},headers=headers).json()
                body=dict(project=str(project.resolve()),request="fixture",baseline_token=pre["baseline_token"],idempotency_key=str(uuid.uuid4()))
                response=client.post("/api/tasks",json=body,headers=headers)
                job=response.json()
                for _ in range(1000):
                    job=client.get("/api/jobs/"+job["job_id"]).json()
                    if job["status"] not in ("accepted","running"):break
                    time.sleep(.01)
                self.assertEqual(job["status"],"finished",job)
                self.assertEqual(job["result"]["status"],"failed" if exit_code else "succeeded")
                self.assertEqual(TaskService(self.data).show(job["resource_id"])["task"],job["result"])
                self.assertEqual(client.post("/api/tasks",json=body,headers=headers).json()["job_id"],job["job_id"])
            pre=client.post("/api/projects/preflight",json={"path":str(project)},headers=headers).json()
            (project/"keep.txt").write_text("외부 변경",encoding="utf-8")
            body.update(baseline_token=pre["baseline_token"],idempotency_key=str(uuid.uuid4()))
            response=client.post("/api/tasks",json=body,headers=headers)
            for _ in range(1000):
                job=client.get("/api/jobs/"+response.json()["job_id"]).json()
                if job["status"] not in ("accepted","running"):break
                time.sleep(.01)
            self.assertEqual(job["result"]["status"],"failed")
            self.assertIn("기준",job["result"]["error"])

    def test_job_background_no_queue_and_duplicate_conflict(self):
        jobs=Jobs();release=threading.Event();started=threading.Event()
        def run(created):started.set();release.wait(5);return dict(task_id=str(uuid.uuid4()))
        try:
            first=jobs.submit("coding","same",{"request":"x"},run);self.assertTrue(started.wait(2))
            self.assertEqual(jobs.submit("coding","same",{"request":"x"},run)["job_id"],first["job_id"])
            with self.assertRaises(RecordConflict):jobs.submit("coding","same",{"request":"y"},run)
            with self.assertRaises(BusyError):jobs.submit("coding","other",{},run)
        finally:release.set();jobs.close()
        self.assertEqual(jobs.show(first["job_id"])["status"],"finished")


if __name__=="__main__":unittest.main()
