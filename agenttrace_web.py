"""127.0.0.1 전용 FastAPI 대시보드. CLI는 이 의존성을 import하지 않는다."""

import argparse
from contextlib import asynccontextmanager
import hmac
from pathlib import Path
import secrets
import sqlite3
import threading
import time

from fastapi import FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from agenttrace_core.analysis import AnalysisService
from agenttrace_core.control import BusyError
from agenttrace_core.database import RecordConflict
from agenttrace_core.evidence import strict_json
from agenttrace_core.execution import validate_mode
from agenttrace_core.jobs import Jobs
from agenttrace_core.paths import DATA
from agenttrace_core.preflight import inspect_project
from agenttrace_core.queries import QueryService
from agenttrace_core.records import validate_task_id
from agenttrace_core.reviews import ReviewService
from agenttrace_core.services import TaskService

STATIC = Path(__file__).resolve().parent / "agenttrace_static"
COOKIE = "agenttrace_session"


def error(status, code, message):
    return JSONResponse(dict(code=code, message=message), status_code=status)


def same_secret(left, right):
    return hmac.compare_digest(left.encode("utf-8"), right.encode("utf-8"))


class Security:
    def __init__(self, bootstrap, port):
        self.bootstrap = bootstrap
        self.deadline = time.monotonic() + 600
        self.attempts = 0
        self.session = None
        self.csrf = None
        self.expires = 0
        self.hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        self.lock = threading.Lock()


class LocalBoundary:
    """스트리밍 본문에도 상한 적용. 인증 값/실행 기록을 로그에 쓰지 않는다."""
    def __init__(self, app, security):
        self.app, self.security = app, security

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        request = Request(scope)
        sec = self.security
        async def protected_send(message):
            if message["type"] == "http.response.start":
                message["headers"] = list(message["headers"]) + [
                    (b"cache-control", b"no-store"), (b"x-content-type-options", b"nosniff"),
                    (b"referrer-policy", b"no-referrer"), (b"x-frame-options", b"DENY"),
                    (b"content-security-policy", b"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")]
            await send(message)
        async def deny(status, code, message):
            await error(status, code, message)(scope, receive, protected_send)
        host = request.headers.get("host", "")
        if len(request.headers.getlist("host")) != 1 or host not in sec.hosts:
            return await deny(403, "host", "허용되지 않은 Host입니다.")
        origin = request.headers.get("origin")
        if origin is not None and origin != "http://" + host:
            return await deny(403, "origin", "허용되지 않은 Origin입니다.")
        if request.headers.get("sec-fetch-site") == "cross-site":
            return await deny(403, "cross_site", "외부 사이트 요청은 거부합니다.")
        mutation = request.method not in ("GET", "HEAD")
        if mutation and origin != "http://" + host:
            return await deny(403, "origin", "상태 변경에는 동일 Origin이 필요합니다.")
        public = request.method in ("GET", "HEAD") and request.url.path in ("/", "/app.js", "/style.css")
        login = request.method == "POST" and request.url.path == "/api/session"
        if not public and not login:
            cookie = request.cookies.get(COOKIE, "")
            with sec.lock:
                authenticated = bool(sec.session and time.monotonic() < sec.expires and same_secret(cookie, sec.session))
                valid_csrf = bool(sec.csrf and same_secret(request.headers.get("x-csrf-token", ""), sec.csrf))
            if not authenticated:
                return await deny(401, "session", "로컬 세션 로그인이 필요합니다.")
            if mutation and not valid_csrf:
                return await deny(403, "csrf", "CSRF 토큰이 없거나 일치하지 않습니다.")
        if mutation:
            if request.headers.get("content-type", "").split(";")[0] != "application/json":
                return await deny(415, "content_type", "JSON 요청만 허용합니다.")
            body = bytearray()
            while True:
                message = await receive()
                if message["type"] == "http.disconnect":
                    return
                body.extend(message.get("body", b""))
                if len(body) > 1048576:
                    return await deny(413, "body_limit", "요청은 최대 1 MiB입니다.")
                if not message.get("more_body", False):
                    break
            try:
                strict_json(body.decode("utf-8"))
            except (ValueError, UnicodeError, RecursionError):
                return await deny(422, "json", "중복 키·비정상 숫자·잘못된 JSON은 허용하지 않습니다.")
            async def replay():
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return await self.app(scope, replay, protected_send)
        await self.app(scope, receive, protected_send)


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Login(Input):
    code: str = Field(min_length=1, max_length=128)


class ProjectInput(Input):
    path: str = Field(min_length=1, max_length=32768)


class TaskInput(Input):
    project: str = Field(min_length=1, max_length=32768)
    request: str = Field(min_length=1, max_length=65536)
    mode: str = "read-only"
    allow_write: bool = False
    baseline_token: str = Field(min_length=1, max_length=128)
    idempotency_key: str = Field(min_length=1, max_length=128)


class Selection(Input):
    event_sequences: list[int] | None = Field(default=None, max_length=200)
    change_ids: list[str] | None = Field(default=None, max_length=100)
    include_request: bool = False


class AnalysisInput(Selection):
    expected_input_hash: str = Field(min_length=64, max_length=64)
    allow_analysis: bool = False
    retry_of: str | None = None
    idempotency_key: str = Field(min_length=1, max_length=128)


class ReviewInput(Input):
    action: str
    expected_version: int = Field(ge=0)
    revision_id: str
    idempotency_key: str = Field(min_length=1, max_length=128)
    reason: str = Field(default="", max_length=8192)
    edited_content: dict | None = None


def create_app(data=DATA, *, port=8765, bootstrap=None, task_service=None, analysis_service=None):
    if type(port) is not int or not 1024 <= port <= 65535:
        raise ValueError("포트는 1024~65535입니다.")
    data = Path(data).resolve()
    security = Security(bootstrap or secrets.token_urlsafe(32), port)
    tasks = task_service or TaskService(data)
    analyses = analysis_service or AnalysisService(data)
    reviews, queries, jobs = ReviewService(data), QueryService(data), Jobs()
    preflights, preflight_lock = {}, threading.Lock()

    @asynccontextmanager
    async def lifespan(app):
        yield
        jobs.close()

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
    app.state.security, app.state.jobs = security, jobs
    app.add_middleware(LocalBoundary, security=security)

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return error(422, "input", "요청 필드·타입·길이를 확인하세요.")

    async def failure(request, exc):
        if isinstance(exc, FileNotFoundError):
            return error(404, "not_found", "요청한 저장 기록을 찾을 수 없습니다.")
        if isinstance(exc, (RecordConflict, BusyError)):
            return error(409, "conflict", str(exc))
        if isinstance(exc, ValueError):
            return error(422, "input", str(exc))
        return error(503, "storage", "저장소 접근에 실패했습니다. 원본은 삭제하지 않았습니다. CLI 조회와 동기화 상태를 확인하세요.")
    for cls in (ValueError, OSError, sqlite3.Error):
        app.add_exception_handler(cls, failure)

    @app.get("/")
    def index():
        return FileResponse(STATIC / "index.html", media_type="text/html")

    @app.get("/app.js")
    def script():
        return FileResponse(STATIC / "app.js", media_type="text/javascript")

    @app.get("/style.css")
    def style():
        return FileResponse(STATIC / "style.css", media_type="text/css")

    @app.post("/api/session")
    def login(body: Login):
        with security.lock:
            security.attempts += 1
            if security.attempts > 5 or time.monotonic() > security.deadline or not security.bootstrap or not same_secret(body.code, security.bootstrap):
                return error(401, "bootstrap", "코드 불일치·만료·재사용 또는 시도 한도 초과입니다. 필요하면 서버를 재시작하세요.")
            security.bootstrap = None
            security.session, security.csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
            security.expires = time.monotonic() + 28800
            response = JSONResponse(dict(csrf_token=security.csrf))
            response.set_cookie(COOKIE, security.session, httponly=True, samesite="strict", max_age=28800, path="/")
            return response

    @app.get("/api/session")
    def session():
        return dict(csrf_token=security.csrf)

    @app.delete("/api/session")
    def logout():
        with security.lock:
            security.session, security.csrf = None, None
        response = JSONResponse(dict(message="로그아웃했습니다. 재로그인에는 서버 재시작이 필요합니다."))
        response.delete_cookie(COOKIE, path="/")
        return response

    @app.post("/api/projects/preflight")
    def preflight(body: ProjectInput):
        result = inspect_project(body.path, data)
        token = secrets.token_urlsafe(32)
        with preflight_lock:
            for key in list(preflights):
                if preflights[key]["expires"] < time.monotonic():
                    del preflights[key]
            if len(preflights) >= 100:
                raise BusyError("사전 확인 요청 한도입니다. 5분 후 다시 시도하세요.")
            preflights[token] = dict(result=result, expires=time.monotonic() + 300)
        return dict(result, baseline_token=token, expires_in=300)

    @app.post("/api/tasks", status_code=202)
    def run(body: TaskInput):
        validate_mode(body.mode, body.allow_write)
        if not body.request.strip() or not body.idempotency_key.strip():
            raise ValueError("요청과 중복 키는 비어 있을 수 없습니다.")
        with preflight_lock:
            confirmed = preflights.get(body.baseline_token)
            if not confirmed or confirmed["expires"] < time.monotonic():
                raise RecordConflict("사전 확인이 만료되었습니다. 프로젝트를 다시 확인하세요.")
            preview = confirmed["result"]
        if body.project != preview["project"]["canonical_path"]:
            raise RecordConflict("사전 확인한 프로젝트와 실행 경로가 다릅니다.")
        args = body.model_dump(exclude={"baseline_token"})
        args["expected_baseline"] = preview["baseline_hash"]
        return jobs.submit("coding", body.idempotency_key, args,
            lambda created: tasks.run(**args, on_created=created))

    @app.get("/api/jobs/{job_id}")
    def job(job_id: str):
        validate_task_id(job_id)
        return jobs.show(job_id)

    @app.get("/api/tasks")
    def task_list(query: str = "", coding_status: str = "", analysis_status: str = "", review_status: str = "",
                  page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
        return queries.tasks(query=query, coding_status=coding_status, analysis_status=analysis_status,
                             review_status=review_status, page=page, page_size=page_size)

    @app.get("/api/tasks/{task_id}")
    def detail(task_id: str):
        return tasks.show(task_id)

    @app.get("/api/tasks/{task_id}/events")
    def events(task_id: str, after_sequence: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=100)):
        return queries.events(task_id, after_sequence=after_sequence, limit=limit)

    @app.get("/api/tasks/{task_id}/changes")
    def changes(task_id: str):
        return tasks.changes(task_id)

    @app.get("/api/tasks/{task_id}/changes/{change_id}")
    def change(task_id: str, change_id: str):
        validate_task_id(change_id)
        for item in tasks.changes(task_id)["changes"]:
            if item["change_id"] == change_id:
                return item
        raise FileNotFoundError()

    @app.get("/api/tasks/{task_id}/analyses")
    def analysis_list(task_id: str):
        return analyses.list(task_id)

    @app.post("/api/tasks/{task_id}/analysis-preview")
    def preview(task_id: str, body: Selection):
        return analyses.prepare(task_id, **body.model_dump())

    @app.post("/api/tasks/{task_id}/analyses", status_code=202)
    def analyze(task_id: str, body: AnalysisInput):
        validate_task_id(task_id)
        if not body.allow_analysis or not body.idempotency_key.strip():
            raise ValueError("선별 입력 확인 및 분석 전송 동의가 필요합니다.")
        args = body.model_dump()
        # 수락 전과 Core 실행 잠금 안에서 모두 확인한다.
        preview = analyses.prepare(task_id, **body.model_dump(include={"event_sequences", "change_ids", "include_request"}))
        if preview["input_hash"] != body.expected_input_hash:
            raise RecordConflict("분석 입력 해시가 다릅니다. 미리보기를 다시 확인하세요.")
        if body.retry_of is not None and analyses.show(body.retry_of)["analysis"]["task_id"] != task_id:
            raise ValueError("다른 Task의 Analysis를 재분석할 수 없습니다.")
        return jobs.submit("analysis", body.idempotency_key, dict(task_id=task_id, **args),
                           lambda created: analyses.run(task_id, **args, on_created=created))

    @app.get("/api/analyses/{analysis_id}")
    def analysis_detail(analysis_id: str):
        return analyses.show(analysis_id)

    @app.get("/api/analyses/{analysis_id}/decisions/{decision_id}/reviews")
    def review_history(analysis_id: str, decision_id: str):
        return reviews.show(analysis_id, decision_id)

    @app.post("/api/analyses/{analysis_id}/decisions/{decision_id}/reviews")
    def review(analysis_id: str, decision_id: str, body: ReviewInput):
        return reviews.submit(analysis_id, decision_id, **body.model_dump())

    return app


def main(argv=None):
    parser = argparse.ArgumentParser(description="AgentTrace 로컬 웹 대시보드")
    parser.add_argument("--data-dir", type=Path, default=DATA)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args(argv)
    app = create_app(args.data_dir, port=args.port)
    print(f"로컬 웹: http://127.0.0.1:{args.port}", flush=True)
    print("로그인 코드 (10분·1회, 공유하거나 URL에 넣지 마세요): " + app.state.security.bootstrap, flush=True)
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=args.port, workers=1, proxy_headers=False, access_log=False)


if __name__ == "__main__":
    main()
