"""CLI와 향후 웹이 호출하는 실행·조회·명시적 색인 서비스."""

import hashlib
import json
import os
from pathlib import Path
import sqlite3

from .control import BusyError, ExecutionLock
from .database import Database, RecordConflict, encode, now
from .events import reject_constant
from .execution import run_task as collect_task, validate_mode
from .paths import DATA, ROOT
from .projects import recheck_project, validate_project
from .records import artifact_hashes, load_task, save_json, validate_task_id
from .git_tracking import Collector, compare, read_report, write_report


class TaskService:
    def __init__(self, data=DATA, *, runner=None):
        self.data = Path(data).resolve()
        self.tasks = self.data / "tasks"
        self.db_path = self.data / "agenttrace.sqlite3"
        self.runner = runner or collect_task

    def run(self, request, *, project=None, mode="read-only", allow_write=False,
            executable=None, idempotency_key=None, on_created=None, command=None, expected_baseline=None):
        if not isinstance(request, str) or not request.strip():
            raise ValueError("사용자 요청은 비어 있을 수 없습니다.")
        validate_mode(mode, allow_write)
        if idempotency_key is not None and (
                not isinstance(idempotency_key, str) or not idempotency_key.strip() or len(idempotency_key) > 128):
            raise ValueError("중복 방지 키는 1~128자의 문자열이어야 합니다.")
        project_path = os.fspath(project if project is not None else ROOT)
        request_data = dict(
            request=request, project=os.path.normcase(str(Path(project_path).resolve())), mode=mode,
            executable=os.fspath(executable) if executable else None, command=command,
        )
        if expected_baseline is not None:
            request_data["expected_baseline"] = expected_baseline
        request_hash = hashlib.sha256(encode(request_data).encode("utf-8")).hexdigest()
        try:
            with ExecutionLock(self.data):
                with Database(self.db_path) as database:
                    duplicate = database.by_key(idempotency_key)
                    if duplicate:
                        return self._repeat(duplicate, request_hash)
                    if database.unfinished():
                        raise BusyError("미완료 실행 기록이 있어 새 실행을 차단했습니다. structured 조회와 sync 안내를 확인하세요.")
                    return self._run_locked(database, request, project_path, mode, allow_write,
                                            executable, idempotency_key, request_hash, on_created, command, expected_baseline)
        except BusyError:
            if idempotency_key and self.db_path.is_file():
                with Database(self.db_path, readonly=True) as database:
                    duplicate = database.by_key(idempotency_key)
                    if duplicate:
                        return self._repeat(duplicate, request_hash)
            raise
        except sqlite3.Error as exc:
            raise OSError("SQLite 작업 저장에 실패했습니다. 원본 파일은 삭제하지 않았습니다.") from exc

    def _repeat(self, row, request_hash):
        if row["request_hash"] != request_hash:
            raise RecordConflict("같은 중복 방지 키에 다른 요청·프로젝트·모드가 전달되었습니다.")
        if row["lifecycle"] == "needs_attention":
            raise BusyError("이 작업의 프로세스 종료 여부를 확인할 수 없습니다.")
        result = self.show(row["task_id"])
        if result["persistence_status"] == "pending" and result["task"]["status"] != "running":
            raise RecordConflict("종료한 작업의 DB 동기화가 미완료입니다. sync를 먼저 실행하세요.")
        return result["task"]

    def _run_locked(self, database, request, project_path, mode, allow_write,
                    executable, key, request_hash, on_created, command, expected_baseline=None):
        context = {"metadata": None, "directory": None, "stopped": False, "collector": None, "before": None}

        def created(task_id):
            directory = self.tasks / task_id
            context["directory"] = directory
            metadata = dict(schema_version=1, task_id=task_id, requested_project=project_path,
                            project=None, mode=mode, write_consent=allow_write,
                            started_at=now(), ended_at=None, owner_pid=os.getpid(), child_pid=None,
                            lifecycle="running", direct_process_stopped=False,
                            full_tree_verified=False, request_key=key, request_hash=request_hash)
            context["metadata"] = metadata
            if expected_baseline is not None:
                metadata["consent_baseline_hash"] = expected_baseline
            if on_created:
                on_created(task_id)
            save_json(directory / "execution.json", metadata)
            try:
                database.begin(load_task(task_id, self.tasks), None, metadata,
                               artifact_hashes(directory), key, request_hash)
                validated = validate_project(project_path)
                metadata["project"] = validated
                database.attach_project(task_id, validated, metadata)
                save_json(directory / "execution.json", metadata)
                recheck_project(validated)
                collector = Collector(validated["canonical_path"], directory / "git", task_id, data=self.data)
                context["collector"] = collector
                context["before"] = collector.capture("before")
                if context["before"]["status"] == "failed":
                    raise OSError("Git 실행 전 기준 수집 실패: Codex를 시작하지 않습니다.")
                if expected_baseline is not None:
                    from .preflight import baseline
                    actual = hashlib.sha256(encode(baseline(context["before"])).encode("utf-8")).hexdigest()
                    if actual != expected_baseline:
                        raise ValueError("확인 이후 Git 기준이 변경되었습니다. 사전 확인과 동의를 다시 수행하세요.")
            except sqlite3.Error as exc:
                raise OSError("실행 전 SQLite 저장에 실패하여 Codex를 시작하지 않았습니다.") from exc

        def started(pid):
            context["metadata"]["child_pid"] = pid
            save_json(context["directory"] / "execution.json", context["metadata"])

        def stopped(confirmed):
            context["stopped"] = confirmed

        task = self.runner(request, self.tasks, executable, command=command, on_created=created,
                           cwd=Path(project_path).resolve(), mode=mode, allow_write=allow_write,
                           on_started=started, on_stopped=stopped)
        metadata = context["metadata"]
        directory = context["directory"]
        git_report = None
        if context["collector"]:
            try:
                after = context["collector"].capture("after") if context["stopped"] else None
                git_report = compare(directory / "git", task["task_id"], context["before"], after)
                write_report(directory / "git", git_report)
            except (OSError, ValueError, RecursionError):
                git_report = None
        hashes = artifact_hashes(directory)
        metadata.update(ended_at=now(), direct_process_stopped=context["stopped"],
                        lifecycle="finished" if context["stopped"] else "needs_attention", hashes=hashes)
        try:
            save_json(directory / "execution.json", metadata)
            database.finish(task, hashes, metadata, directory)
        except (OSError, sqlite3.Error, ValueError, RecursionError) as exc:
            raise OSError(f"작업 {task['task_id']} SQLite 동기화 미완료. 원본과 코딩 상태는 보존했으며 sync가 필요합니다: {exc}") from exc
        if not context["stopped"]:
            raise BusyError(f"작업 {task['task_id']} 직접 프로세스 종료 미확인. 새 실행을 차단합니다.")
        if git_report is not None:
            try:
                database.save_git(git_report)
            except (sqlite3.Error, ValueError):
                pass  # changes의 pending 상태로 표시하며 명시적 sync로 복구
        return task

    def changes(self, task_id):
        load_task(task_id, self.tasks)
        report = read_report(self.tasks / task_id / "git", task_id)
        persistence = "unindexed"
        if self.db_path.exists():
            try:
                with Database(self.db_path, readonly=True) as database:
                    stored = database.git_report(task_id)
                if stored is not None and stored != report:
                    raise RecordConflict("Git 파일과 SQLite가 일치하지 않습니다.")
                persistence = "synced" if stored is not None else "pending" if "captures" in report else "unindexed"
            except sqlite3.Error:
                persistence = "unavailable"
        return dict(report, persistence_status=persistence)

    def _sync_git(self, database, task_id):
        report = read_report(self.tasks / task_id / "git", task_id)
        if "captures" in report:
            database.save_git(report)

    def show(self, task_id):
        task = load_task(task_id, self.tasks)
        result = dict(task=task, project=None, execution=None, origin="unindexed",
                      persistence_status="unindexed", stored_task=None)
        if not self.db_path.is_file():
            return result
        try:
            with Database(self.db_path, readonly=True) as database:
                row = database.get_task(task_id)
                if row is None:
                    return result
                hashes = artifact_hashes(self.tasks / task_id)
                if row["persistence_status"] == "synced" and (
                        row["hashes_json"] != encode(hashes) or row["task_json"] != encode(task)):
                    raise RecordConflict("원본 파일과 SQLite가 일치하지 않습니다. 자동으로 덮어쓰지 않습니다.")
                result.update(project=database.project(row["project_id"]),
                              execution=json.loads(row["metadata_json"]) if row["metadata_json"] else None,
                              stored_task=json.loads(row["task_json"]), origin=row["origin"],
                              persistence_status=row["persistence_status"])
                return result
        except sqlite3.Error as exc:
            raise OSError("SQLite 조회 실패. 기존 show 명령으로 원본 요약을 별도 조회할 수 있습니다.") from exc

    def sync(self, task_id):
        """명시적 단일 작업 색인/복구. 원본·execution.json은 쓰지 않는다."""
        validate_task_id(task_id)
        with ExecutionLock(self.data):
            task = load_task(task_id, self.tasks)
            directory = self.tasks / task_id
            hashes = artifact_hashes(directory)
            try:
                with Database(self.db_path) as database:
                    row = database.get_task(task_id)
                    if row and row["persistence_status"] == "synced":
                        if row["hashes_json"] != encode(hashes) or row["task_json"] != encode(task):
                            raise RecordConflict("확정된 색인과 원본이 다릅니다. 덮어쓰지 않습니다.")
                        self._sync_git(database, task_id)
                        return self.show(task_id)
                    metadata_path = directory / "execution.json"
                    if metadata_path.exists():
                        with metadata_path.open(encoding="utf-8") as stream:
                            metadata = json.load(stream, parse_constant=reject_constant)
                        if (not isinstance(metadata, dict) or metadata.get("schema_version") != 1
                                or metadata.get("task_id") != task_id or metadata.get("lifecycle") != "finished"
                                or metadata.get("direct_process_stopped") is not True
                                or metadata.get("hashes") != hashes or task["status"] == "running"):
                            raise RecordConflict("실행 종료·원본 해시를 확인할 수 없어 자동 복구하지 않습니다.")
                        if row is None:
                            database.begin(task, metadata.get("project"), metadata, hashes,
                                           metadata.get("request_key"), metadata.get("request_hash"))
                        elif json.loads(row["task_json"])["user_request"] != task["user_request"]:
                            raise RecordConflict("최초 요청과 원본이 달라 복구하지 않습니다.")
                        database.finish(task, hashes, metadata, directory)
                    elif row is not None:
                        raise RecordConflict("실행 메타데이터가 없어 복구하지 않습니다.")
                    else:
                        database.index_legacy(task, hashes, directory)
                    self._sync_git(database, task_id)
            except sqlite3.Error as exc:
                raise OSError("SQLite 색인 실패. 원본 기록은 변경하지 않았습니다.") from exc
        return self.show(task_id)
