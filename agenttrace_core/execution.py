"""Codex 프로세스와 원본 파일 수집. 호출 정책은 공통 서비스에서 조정한다."""

import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

from .events import EventState, parse_line, serialize_record
from .paths import ROOT, TASKS
from .records import create_task, save_task


def validate_mode(mode, allow_write=False):
    if mode not in ("read-only", "workspace-write"):
        raise ValueError("실행 모드는 read-only 또는 workspace-write여야 합니다.")
    if mode == "workspace-write" and not allow_write:
        raise ValueError("workspace-write에는 대상 프로젝트 수정 동의(--allow-write)가 필요합니다.")
    if mode == "read-only" and allow_write:
        raise ValueError("--allow-write는 workspace-write에서만 사용할 수 있습니다.")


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


def stop_process(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)
    return process.returncode


def run_task(request, tasks=TASKS, executable=None, *, command=None, on_created=None,
             cwd=ROOT, mode="read-only", allow_write=False, on_started=None,
             on_stopped=None, runtime=None):
    """command는 모의 테스트용. runtime은 기존 CLI의 실패 주입 호출면을 보존한다."""
    if not isinstance(request, str) or not request.strip():
        raise ValueError("사용자 요청은 비어 있을 수 없습니다.")
    validate_mode(mode, allow_write)
    runtime = runtime or sys.modules[__name__]
    directory, task = runtime.create_task(request, tasks)
    state = EventState(task)
    process = None
    try:
        if on_created:
            on_created(task["task_id"])
        with (directory / "events.jsonl").open("w", encoding="utf-8", newline="\n") as events, \
                (directory / "stderr.log").open("wb") as stderr, \
                tempfile.TemporaryFile(mode="w+b", dir=directory) as prompt:
            prompt.write(request.encode("utf-8"))
            prompt.seek(0)
            args = command if command is not None else [
                runtime.resolve_codex(executable), "exec", "--json", "--sandbox", mode, "-"
            ]
            process = subprocess.Popen(args, stdin=prompt, stdout=subprocess.PIPE,
                                       stderr=stderr, shell=False, cwd=cwd)
            try:
                if on_started:
                    on_started(process.pid)
                for sequence, line in enumerate(process.stdout, 1):
                    raw_line = line.removesuffix(b"\n").removesuffix(b"\r")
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
                if process.poll() is not None:
                    process.stdout.close()
    except KeyboardInterrupt:
        task.update(status="interrupted", error="사용자가 실행을 중단했습니다.")
    except (OSError, ValueError, RecursionError) as exc:
        task.update(status="failed", error=f"실행 또는 기록 처리 실패: {exc}")
    finally:
        if process is not None:
            try:
                task["exit_code"] = runtime.stop_process(process)
            except (OSError, subprocess.TimeoutExpired) as exc:
                task.update(status="failed", error=f"프로세스 종료 실패: {exc}")
            finally:
                process.stdout.close()
        if on_stopped:
            on_stopped(process is None or process.poll() is not None)
    try:
        runtime.save_task(directory, task)
    except OSError as exc:
        raise OSError(f"작업 {task['task_id']} 최종 저장 실패. 저장 기록은 미완료일 수 있습니다: {exc}") from exc
    return task
