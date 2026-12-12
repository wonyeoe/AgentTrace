"""기존 JSON/JSONL 저장 계약. SQLite 없이도 조회할 수 있다."""

import hashlib
import json
import os
from pathlib import Path
import uuid

from .events import reject_constant
from .paths import TASKS


def save_json(path, value):
    path = Path(path)
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=True, allow_nan=False, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


def save_task(directory, task):
    save_json(Path(directory) / "task.json", task)


def create_task(request, tasks=TASKS, *, saver=None):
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
        (saver or save_task)(directory, task)
    except OSError as exc:
        raise OSError(
            f"작업 {task_id} 최초 요약 저장 실패. Codex를 실행하지 않았으며 "
            f"저장 기록의 재조회는 보장할 수 없습니다: {exc}"
        ) from exc
    return directory, task


def validate_task_id(task_id):
    try:
        if not isinstance(task_id, str) or str(uuid.UUID(task_id)) != task_id:
            raise ValueError
    except (ValueError, AttributeError):
        raise ValueError("작업 ID는 정규 UUID 문자열이어야 합니다.") from None


def load_task(task_id, tasks=TASKS):
    validate_task_id(task_id)
    directory = Path(tasks) / task_id
    if directory.resolve().parent != Path(tasks).resolve():
        raise ValueError("작업 디렉터리가 저장소 경계를 벗어났습니다.")
    with (directory / "task.json").open(encoding="utf-8") as stream:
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


def file_hash(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def artifact_hashes(directory):
    """요청받은 한 작업만 검사한다. 과거 작업을 자동 순회하지 않는다."""
    directory = Path(directory)
    return {name: file_hash(directory / name) if (directory / name).is_file() else None
            for name in ("task.json", "events.jsonl", "stderr.log")}
