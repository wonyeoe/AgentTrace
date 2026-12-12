"""Codex 실행과 로컬 기록 조회 CLI. 기존 Python 호출면도 유지한다."""

import argparse
import json
import os
from pathlib import Path
import platform
import shutil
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
    args = parser.parse_args(argv)
    try:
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
    except (OSError, ValueError, RecursionError, EOFError) as exc:
        print(f"오류: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("입력이 중단되었습니다.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    for output in (sys.stdout, sys.stderr):
        output.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
