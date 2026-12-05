"""Codex 실행과 로컬 작업 기록 조회 CLI."""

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


ROOT = Path(__file__).resolve().parent
TASKS = ROOT / "data" / "tasks"


def resolve_codex(executable=None):
    """npm 셸 래퍼 대신 설치된 네이티브 실행 파일을 선택한다."""
    found = executable or shutil.which("codex")
    if not found:
        raise FileNotFoundError("Codex를 찾지 못했습니다. PATH 또는 --codex-executable을 확인하세요.")
    path = Path(found).resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Codex 실행 파일이 없습니다: {path}")
    if os.name != "nt":
        return str(path)
    if path.suffix.lower() == ".exe":
        return str(path)
    architecture = {"amd64": ("x64", "x86_64"), "arm64": ("arm64", "aarch64")}.get(
        platform.machine().lower()
    )
    if architecture:
        package_arch, target_arch = architecture
        package = path.parent / "node_modules" / "@openai" / "codex"
        relative = Path("vendor") / f"{target_arch}-pc-windows-msvc" / "bin" / "codex.exe"
        candidates = [
            package / "node_modules" / "@openai" / f"codex-win32-{package_arch}" / relative,
            path.parent / "node_modules" / "@openai" / f"codex-win32-{package_arch}" / relative,
            package / relative,
        ]
        for candidate in candidates:
            if candidate.is_file():
                return str(candidate)
    raise ValueError("지원하는 npm 네이티브 실행 파일을 찾지 못했습니다. --codex-executable에 codex.exe 경로를 지정하세요.")


def save_task(directory, task):
    temporary = directory / "task.json.tmp"
    with temporary.open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(task, stream, ensure_ascii=True, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, directory / "task.json")


def create_task(request, tasks=TASKS):
    tasks = Path(tasks)
    tasks.mkdir(parents=True, exist_ok=True)
    while True:
        task_id = str(uuid.uuid4())
        directory = tasks / task_id
        try:
            directory.mkdir()
            break
        except FileExistsError:
            continue
    task = dict(task_id=task_id, user_request=request, codex_session_id=None,
                ai_responses=[], status="running", exit_code=None, error=None)
    try:
        save_task(directory, task)
    except OSError as exc:
        raise OSError(
            f"작업 {task_id} 최초 요약 저장 실패. Codex를 실행하지 않았으며 "
            f"저장 기록의 재조회는 보장할 수 없습니다: {exc}"
        ) from exc
    return directory, task


def reject_constant(value):
    raise ValueError(f"JSON에서 허용하지 않는 값: {value}")


def parse_line(raw_line, task_id, sequence):
    event, error = None, None
    try:
        event = json.loads(raw_line, parse_constant=reject_constant)
    except (ValueError, RecursionError) as exc:
        error = f"JSON 파싱 실패: {exc}"
    return dict(task_id=task_id, sequence=sequence, raw_line=raw_line,
                event=event, parse_error=error)


def serialize_record(record):
    """행 데이터 오류만 복구한다. 파일 쓰기 오류는 호출자가 처리한다."""
    try:
        return json.dumps(record, ensure_ascii=True, allow_nan=False)
    except (ValueError, TypeError, RecursionError) as exc:
        record.update(event=None, parse_error=f"이벤트 직렬화 실패 ({type(exc).__name__}): {exc}")
        return json.dumps(record, ensure_ascii=True, allow_nan=False)


class EventState:
    """Codex 0.174.0 exec_events.rs에서 확인한 최소 필드만 해석한다."""

    def __init__(self, task):
        self.task = task
        self.completed = False
        self.errors = []

    def accept(self, record):
        if record["parse_error"]:
            self.errors.append(f"이벤트 {record['sequence']}: {record['parse_error']}")
            return
        event = record["event"]
        if not isinstance(event, dict) or not isinstance(event.get("type"), str):
            self.errors.append("이벤트 객체 또는 type 문자열이 없습니다.")
            return
        kind = event["type"]
        if kind == "thread.started":
            session = event.get("thread_id")
            if not isinstance(session, str) or not session.strip():
                self.errors.append("thread.started의 thread_id가 올바르지 않습니다.")
            elif self.task["codex_session_id"] not in (None, session):
                self.errors.append("서로 다른 Codex 세션 ID가 수신되었습니다.")
            else:
                self.task["codex_session_id"] = session
        elif kind == "item.completed":
            item = event.get("item")
            if not isinstance(item, dict) or not isinstance(item.get("type"), str):
                self.errors.append("item.completed의 item이 올바르지 않습니다.")
            elif item["type"] == "agent_message":
                if isinstance(item.get("text"), str):
                    self.task["ai_responses"].append(item["text"])
                else:
                    self.errors.append("agent_message의 text가 올바르지 않습니다.")
        elif kind == "turn.completed":
            usage = event.get("usage")
            fields = ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens")
            if not isinstance(usage, dict) or not all(type(usage.get(key)) is int for key in fields):
                self.errors.append("turn.completed의 usage가 올바르지 않습니다.")
            else:
                self.completed = True
        elif kind in ("turn.failed", "error"):
            detail = event.get("error") if kind == "turn.failed" else event
            message = detail.get("message") if isinstance(detail, dict) else None
            self.errors.append(f"{kind}: {message if isinstance(message, str) else '오류 세부 정보 없음'}")

    def finish(self, exit_code):
        if exit_code != 0:
            self.errors.append(f"Codex 종료 코드: {exit_code}")
        if not self.completed:
            self.errors.append("turn.completed 이벤트가 없습니다.")
        if not self.task["codex_session_id"]:
            self.errors.append("Codex 세션 ID가 없습니다.")
        if not any(text.strip() for text in self.task["ai_responses"]):
            self.errors.append("AI 응답이 없습니다.")
        self.task.update(exit_code=exit_code, status="failed" if self.errors else "succeeded",
                         error="; ".join(self.errors) or None)


def stop_process(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)
    return process.returncode


def run_task(request, tasks=TASKS, executable=None, *, command=None, on_created=None):
    """command는 모의 프로세스 테스트용이며 CLI에 노출하지 않는다."""
    if not request.strip():
        raise ValueError("사용자 요청은 비어 있을 수 없습니다.")
    directory, task = create_task(request, tasks)
    if on_created:
        on_created(task["task_id"])
    state = EventState(task)
    process = None
    try:
        with (directory / "events.jsonl").open("w", encoding="utf-8", newline="\n") as events, \
                (directory / "stderr.log").open("wb") as stderr, \
                tempfile.TemporaryFile(mode="w+b", dir=directory) as prompt:
            # 파일 기반 stdin으로 큰 요청의 파이프 쓰기/읽기 교착을 피한다.
            prompt.write(request.encode("utf-8"))
            prompt.seek(0)
            args = command if command is not None else [
                resolve_codex(executable), "exec", "--json", "--sandbox", "read-only", "-"
            ]
            process = subprocess.Popen(args, stdin=prompt, stdout=subprocess.PIPE,
                                       stderr=stderr, shell=False, cwd=ROOT)
            try:
                for sequence, line in enumerate(process.stdout, 1):
                    raw_line = line.removesuffix(b"\n").removesuffix(b"\r")
                    # 잘못된 UTF-8도 JSON의 이스케이프 문자열로 손실 없이 보존한다.
                    text = raw_line.decode("utf-8", errors="surrogateescape")
                    record = parse_line(text, task["task_id"], sequence)
                    if any(0xDC80 <= ord(char) <= 0xDCFF for char in text):
                        record.update(event=None, parse_error="UTF-8 디코딩 실패")
                    serialized = serialize_record(record)
                    events.write(serialized + "\n")
                    events.flush()
                    state.accept(record)
                state.finish(process.wait())
            finally:
                # 예외 시에는 아래 처리에서 종료한 뒤 파이프를 닫는다.
                if process.poll() is not None:
                    process.stdout.close()
    except KeyboardInterrupt:
        task.update(status="interrupted", error="사용자가 실행을 중단했습니다.")
    except (OSError, ValueError, RecursionError) as exc:
        task.update(status="failed", error=f"실행 또는 기록 처리 실패: {exc}")
    finally:
        if process is not None:
            try:
                task["exit_code"] = stop_process(process)
            except (OSError, subprocess.TimeoutExpired) as exc:
                task.update(status="failed", error=f"프로세스 종료 실패: {exc}")
            finally:
                process.stdout.close()
    try:
        save_task(directory, task)
    except OSError as exc:
        raise OSError(f"작업 {task['task_id']} 최종 저장 실패. 저장 기록은 미완료일 수 있습니다: {exc}") from exc
    return task


def load_task(task_id, tasks=TASKS):
    try:
        if str(uuid.UUID(task_id)) != task_id:
            raise ValueError
    except ValueError:
        raise ValueError("작업 ID는 정규 UUID 문자열이어야 합니다.") from None
    with (Path(tasks) / task_id / "task.json").open(encoding="utf-8") as stream:
        task = json.load(stream, parse_constant=reject_constant)
    if not isinstance(task, dict):
        raise ValueError("작업 기록이 JSON 객체가 아닙니다.")
    required = {"task_id", "user_request", "codex_session_id", "ai_responses", "status", "exit_code", "error"}
    if not required <= task.keys() or task["task_id"] != task_id:
        raise ValueError("작업 기록의 필수 필드 또는 ID가 올바르지 않습니다.")
    if (task["status"] not in ("running", "succeeded", "failed", "interrupted")
            or not isinstance(task["user_request"], str)
            or not isinstance(task["ai_responses"], list)
            or not all(isinstance(value, str) for value in task["ai_responses"])
            or not (task["codex_session_id"] is None or isinstance(task["codex_session_id"], str))
            or not (task["error"] is None or isinstance(task["error"], str))
            or not (task["exit_code"] is None or type(task["exit_code"]) is int)):
        raise ValueError("작업 기록의 필드 형식이 올바르지 않습니다.")
    if task["status"] == "succeeded" and (
            task["exit_code"] != 0 or not task["codex_session_id"]
            or not any(text.strip() for text in task["ai_responses"]) or task["error"] is not None):
        raise ValueError("성공 상태와 저장 필드가 일치하지 않습니다.")
    return task


def main(argv=None):
    parser = argparse.ArgumentParser(description="AgentTrace: Codex 작업 실행 및 기록 조회")
    commands = parser.add_subparsers(dest="action", required=True)
    run = commands.add_parser("run", help="새 작업 실행")
    run.add_argument("request", nargs="?", help="요청 본문. 생략하면 대화식 입력")
    run.add_argument("--codex-executable", help="Codex 네이티브 실행 파일 또는 npm 래퍼 경로")
    show = commands.add_parser("show", help="저장된 작업 조회 (Codex 호출 없음)")
    show.add_argument("task_id", help="실행 시 표시된 작업 UUID")
    args = parser.parse_args(argv)
    try:
        if args.action == "run":
            request = args.request if args.request is not None else input("사용자 요청: ")
            task = run_task(request, executable=args.codex_executable,
                            on_created=lambda value: print(f"작업 ID: {value}", file=sys.stderr, flush=True))
        else:
            task = load_task(args.task_id)
        if task["status"] == "running":
            print("미완료 기록: 실행 중이거나 중단되어 완료 여부를 확인할 수 없습니다.", file=sys.stderr)
        print(json.dumps(task, ensure_ascii=False, indent=2))
        if args.action == "show":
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
