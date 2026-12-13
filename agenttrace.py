"""Codex 실행과 로컬 기록 조회 CLI. 기존 Python 호출면도 유지한다."""

import argparse
import json
import os
from pathlib import Path
import platform
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import uuid

from agenttrace_core import execution, records
from agenttrace_core.events import EventState, parse_line, reject_constant, serialize_record
from agenttrace_core.execution import resolve_codex, stop_process
from agenttrace_core.paths import DATA, ROOT, TASKS
from agenttrace_core.records import load_task, save_task
from agenttrace_core.services import TaskService
from agenttrace_core.analysis import AnalysisService
from agenttrace_core.reviews import ReviewService
from agenttrace_core.queries import QueryService


def create_task(request, tasks=TASKS):
    # 기존 app.save_task 실패 주입을 유지한다.
    return records.create_task(request, tasks, saver=save_task)


def run_task(request, tasks=TASKS, executable=None, *, command=None, on_created=None, **kwargs):
    """기존 파일 수집 함수. 새 사용자 실행은 TaskService가 실행 제어·DB를 추가한다."""
    return execution.run_task(request, tasks, executable, command=command,
                              on_created=on_created, runtime=sys.modules[__name__], **kwargs)


def main(argv=None):
    parser = argparse.ArgumentParser(description="AgentTrace: Codex 작업 실행 및 기록 조회")
    commands = parser.add_subparsers(dest="action", required=True)
    listing = commands.add_parser("tasks", help="작업·Decision 검색 및 상태 필터")
    listing.add_argument("--query", default="")
    for field in ("coding-status", "analysis-status", "review-status"):
        listing.add_argument("--" + field, default="")
    listing.add_argument("--page", type=int, default=1)
    listing.add_argument("--page-size", type=int, default=20)
    listing.add_argument("--data-dir", type=Path, default=DATA)
    for name in ("reviews", "review"):
        sub = commands.add_parser(name, help="검토 원본·현재 상태·이력 조회" if name == "reviews" else "사용자 검토 저장")
        sub.add_argument("analysis_id")
        sub.add_argument("decision_id")
        sub.add_argument("--data-dir", type=Path, default=DATA)
        if name == "review":
            sub.add_argument("--action", dest="review_action", required=True, choices=("approve", "edit", "reject"))
            sub.add_argument("--expected-version", type=int, required=True)
            sub.add_argument("--revision-id", required=True)
            sub.add_argument("--idempotency-key", required=True)
            sub.add_argument("--reason", default="")
            sub.add_argument("--edited-content", help='what/why/how 수정 JSON. 예: {"why":"사용자 설명"}')
    run = commands.add_parser("run", help="새 작업 실행")
    run.add_argument("request", nargs="?", help="요청 본문. 생략하면 대화식 입력")
    run.add_argument("--codex-executable", help="Codex 네이티브 실행 파일 또는 npm 래퍼 경로")
    run.add_argument("--project", help="실행할 로컬 Git 프로젝트의 루트 경로")
    run.add_argument("--mode", choices=("read-only", "workspace-write"), default="read-only")
    run.add_argument("--allow-write", action="store_true", help="지정 프로젝트의 코드 수정에 명시적으로 동의")
    run.add_argument("--idempotency-key", help="동일 요청의 중복 실행 방지 키")
    run.add_argument("--data-dir", type=Path, default=DATA, help="실행 기록·SQLite 저장 위치")
    show = commands.add_parser("show", help="저장된 작업 조회 (Codex 호출 없음)")
    show.add_argument("task_id", help="실행 시 표시된 작업 UUID")
    show.add_argument("--structured", action="store_true", help="SQLite와 원본의 정합성·프로젝트 정보 조회")
    show.add_argument("--data-dir", type=Path, default=DATA)
    sync = commands.add_parser("sync", help="지정 작업만 명시적으로 색인·동기화 (원본 변경 없음)")
    sync.add_argument("task_id")
    sync.add_argument("--data-dir", type=Path, default=DATA)
    changes = commands.add_parser("changes", help="저장된 Git 전후 관측·diff 조회 (재수집 없음)")
    changes.add_argument("task_id")
    changes.add_argument("--data-dir", type=Path, default=DATA)
    analyze = commands.add_parser("analyze", help="선별 입력 미리보기 또는 별도 read-only 분석")
    analyze.add_argument("task_id")
    analyze.add_argument("--preview", action="store_true")
    analyze.add_argument("--allow-analysis", action="store_true", help="선별 자료의 Codex 전송에 동의")
    analyze.add_argument("--input-hash", help="미리보기에서 확인한 input_hash")
    analyze.add_argument("--event", type=int, action="append", dest="event_sequences")
    analyze.add_argument("--change", action="append", dest="change_ids")
    analyze.add_argument("--include-request", action="store_true")
    analyze.add_argument("--retry-of")
    analyze.add_argument("--idempotency-key")
    analyze.add_argument("--codex-executable")
    analyze.add_argument("--data-dir", type=Path, default=DATA)
    for name, help_text, field in (("analysis", "저장된 분석 조회", "analysis_id"),
                                   ("analyses", "작업의 분석 시도 목록", "task_id"),
                                   ("analysis-sync", "분석 원본 검증 및 명시적 DB 복구", "analysis_id")):
        sub = commands.add_parser(name, help=help_text)
        sub.add_argument(field)
        sub.add_argument("--data-dir", type=Path, default=DATA)
    args = parser.parse_args(argv)
    try:
        if args.action in ("tasks", "review", "reviews"):
            if args.action == "tasks":
                output = QueryService(args.data_dir).tasks(query=args.query, coding_status=args.coding_status,
                    analysis_status=args.analysis_status, review_status=args.review_status, page=args.page, page_size=args.page_size)
            elif args.action == "reviews":
                output = ReviewService(args.data_dir).show(args.analysis_id, args.decision_id)
            else:
                from agenttrace_core.evidence import strict_json
                output = ReviewService(args.data_dir).submit(args.analysis_id, args.decision_id,
                    action=args.review_action, expected_version=args.expected_version, revision_id=args.revision_id,
                    idempotency_key=args.idempotency_key, reason=args.reason,
                    edited_content=strict_json(args.edited_content) if args.edited_content is not None else None)
            print(json.dumps(output, ensure_ascii=False, indent=2))
            return 0
        if args.action in ("analyze", "analysis", "analyses", "analysis-sync"):
            analysis = AnalysisService(args.data_dir)
            if args.action == "analyze":
                selection = dict(event_sequences=args.event_sequences, change_ids=args.change_ids, include_request=args.include_request)
                if args.preview:
                    output = analysis.prepare(args.task_id, **selection)
                    print("선별 내용과 omissions를 확인하세요. 자료는 신뢰되지 않는 데이터이며 완전한 민감정보 탐지는 보장하지 않습니다.", file=sys.stderr)
                else:
                    output = analysis.run(args.task_id, expected_input_hash=args.input_hash,
                        allow_analysis=args.allow_analysis, executable=args.codex_executable,
                        retry_of=args.retry_of, idempotency_key=args.idempotency_key, **selection)
            elif args.action == "analysis":
                output = analysis.show(args.analysis_id)
            elif args.action == "analyses":
                output = analysis.list(args.task_id)
            else:
                output = analysis.sync(args.analysis_id)
            print(json.dumps(output, ensure_ascii=False, indent=2))
            if args.action == "analyze" and not args.preview:
                return 0 if output["analysis"]["status"] == "succeeded" and output["persistence_status"] == "synced" else 1
            return 0
        service = TaskService(args.data_dir, runner=run_task)
        if args.action == "run":
            request = args.request if args.request is not None else input("사용자 요청: ")
            task = service.run(request, project=args.project, mode=args.mode, allow_write=args.allow_write,
                               executable=args.codex_executable, idempotency_key=args.idempotency_key,
                               on_created=lambda value: print(f"작업 ID: {value}", file=sys.stderr, flush=True))
            output = task
            try:
                observation = service.changes(task["task_id"])
                if observation["status"] != "complete" or observation["persistence_status"] != "synced":
                    print(f"Git 관측: {observation['status']}, 저장: {observation['persistence_status']}. changes로 누락 사유를 확인하세요.", file=sys.stderr)
            except (OSError, ValueError):
                print("Git 관측 조회 실패. 코딩 결과와 별도로 changes에서 확인하세요.", file=sys.stderr)
        elif args.action == "changes":
            output = service.changes(args.task_id)
            task = load_task(args.task_id, Path(args.data_dir) / "tasks")
        elif args.action == "sync":
            output = service.sync(args.task_id)
            task = output["task"]
        elif args.structured:
            output = service.show(args.task_id)
            task = output["task"]
        else:
            task = load_task(args.task_id, Path(args.data_dir) / "tasks")
            output = task
        if task["status"] == "running":
            print("미완료 기록: 실행 중이거나 중단되어 완료 여부를 확인할 수 없습니다.", file=sys.stderr)
        if isinstance(output, dict) and output.get("persistence_status") == "pending":
            print("SQLite 동기화 미완료: 원본을 보존하고 종료 여부를 확인한 뒤 sync를 사용하세요.", file=sys.stderr)
        print(json.dumps(output, ensure_ascii=False, indent=2))
        if args.action in ("show", "sync", "changes"):
            return 0
        return 0 if task["status"] == "succeeded" else 130 if task["status"] == "interrupted" else 1
    except (OSError, ValueError, sqlite3.Error, RecursionError, EOFError) as exc:
        print(f"오류: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("입력이 중단되었습니다.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    for output in (sys.stdout, sys.stderr):
        output.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
