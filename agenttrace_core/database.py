"""프로젝트·작업·이벤트 색인. 원본 파일을 변경하지 않는다."""

from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from contextlib import closing
import uuid

from .events import reject_constant

SCHEMA_VERSION = 2


class RecordConflict(ValueError):
    pass


def now():
    return datetime.now(timezone.utc).isoformat()


def encode(value):
    return json.dumps(value, ensure_ascii=True, allow_nan=False, sort_keys=True)


class Database:
    """연결의 소유자. 내부 with connection은 트랜잭션, 이 클래스의 with는 연결 수명이다."""

    def __init__(self, path, *, readonly=False):
        self.path = Path(path)
        self.connection = None
        try:
            if readonly:
                self.connection = sqlite3.connect(self.path.resolve().as_uri() + "?mode=ro", uri=True, timeout=1)
            else:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                self.connection = sqlite3.connect(self.path, timeout=1)
            self.connection.row_factory = sqlite3.Row
            self.connection.execute("PRAGMA foreign_keys=ON")
            version = self.connection.execute("PRAGMA user_version").fetchone()[0]
            tables = self.connection.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            if version == 0 and not readonly and not tables:
                self._initialize()
                self._git_schema()
            elif version == 1:
                if not readonly:
                    backup = self.path.with_name(self.path.name + ".v1-" + str(uuid.uuid4()) + ".sqlite3")
                    with closing(sqlite3.connect(backup)) as destination:
                        self.connection.backup(destination)
                    self._git_schema()
            elif version not in (SCHEMA_VERSION, 3, 4):
                raise ValueError("지원하지 않는 SQLite 스키마 버전입니다. 자동 변환하지 않습니다.")
        except BaseException:
            self.close()
            raise

    def _git_schema(self):
        """기존 테이블 보존. 실패하면 v1과 이전 DB 백업을 보존한다."""
        try:
            self.connection.execute("BEGIN IMMEDIATE")
            self.connection.execute("CREATE TABLE git_observations (task_id TEXT PRIMARY KEY REFERENCES tasks(task_id), report_json TEXT NOT NULL)")
            self.connection.execute("CREATE TABLE git_captures (capture_id TEXT PRIMARY KEY, task_id TEXT NOT NULL REFERENCES tasks(task_id), phase TEXT NOT NULL, status TEXT NOT NULL, record_json TEXT NOT NULL)")
            self.connection.execute("CREATE TABLE file_changes (change_id TEXT PRIMARY KEY, task_id TEXT NOT NULL REFERENCES tasks(task_id), path TEXT NOT NULL, record_json TEXT NOT NULL)")
            self.connection.execute("PRAGMA user_version=2")
            self.connection.commit()
        except BaseException:
            self.connection.rollback()
            raise

    def git_report(self, task_id):
        if self.connection.execute("PRAGMA user_version").fetchone()[0] == 1:
            return None
        row = self.connection.execute("SELECT report_json FROM git_observations WHERE task_id=?", (task_id,)).fetchone()
        return json.loads(row[0]) if row else None

    def save_git(self, report):
        existing = self.git_report(report["task_id"])
        if existing is not None:
            if existing != report:
                raise RecordConflict("확정된 Git 관측과 원본이 다릅니다. 덮어쓰지 않습니다.")
            return
        with self.connection:
            self.connection.execute("INSERT INTO git_observations VALUES (?,?)", (report["task_id"], encode(report)))
            for capture in report.get("captures", []):
                self.connection.execute("INSERT INTO git_captures VALUES (?,?,?,?,?)", (
                    capture["capture_id"], report["task_id"], capture["phase"], capture["status"], encode(capture)))
            for change in report["changes"]:
                self.connection.execute("INSERT INTO file_changes VALUES (?,?,?,?)", (
                    change["change_id"], report["task_id"], change["path"], encode(change)))

    def _initialize(self):
        # 초기 스키마만 지원한다. 이후 버전은 명시적 migration으로 추가한다.
        self.connection.executescript("""
            BEGIN IMMEDIATE;
            CREATE TABLE projects (
                project_id TEXT PRIMARY KEY,
                canonical_path TEXT NOT NULL UNIQUE,
                git_common_dir TEXT NOT NULL,
                display_name TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE tasks (
                task_id TEXT PRIMARY KEY,
                project_id TEXT REFERENCES projects(project_id),
                mode TEXT CHECK(mode IN ('read-only','workspace-write') OR mode IS NULL),
                task_json TEXT NOT NULL,
                hashes_json TEXT NOT NULL,
                metadata_json TEXT,
                origin TEXT NOT NULL CHECK(origin IN ('native','legacy')),
                persistence_status TEXT NOT NULL CHECK(persistence_status IN ('pending','synced')),
                lifecycle TEXT NOT NULL CHECK(lifecycle IN ('running','finished','needs_attention')),
                request_key TEXT UNIQUE,
                request_hash TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE events (
                task_id TEXT NOT NULL REFERENCES tasks(task_id),
                sequence INTEGER NOT NULL CHECK(sequence > 0),
                record_json TEXT NOT NULL,
                PRIMARY KEY(task_id,sequence)
            );
            PRAGMA user_version=1;
            COMMIT;
        """)

    def close(self):
        if self.connection is not None:
            self.connection.close()
            self.connection = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def get_task(self, task_id):
        row = self.connection.execute("SELECT * FROM tasks WHERE task_id=?", (task_id,)).fetchone()
        return dict(row) if row else None

    def by_key(self, key):
        if key is None:
            return None
        row = self.connection.execute("SELECT * FROM tasks WHERE request_key=?", (key,)).fetchone()
        return dict(row) if row else None

    def unfinished(self):
        tasks = [row[0] for row in self.connection.execute(
            "SELECT task_id FROM tasks WHERE lifecycle != 'finished'"
        )]
        if self.connection.execute("PRAGMA user_version").fetchone()[0] >= 3:
            tasks.extend(row[0] for row in self.connection.execute(
                "SELECT analysis_id FROM analyses WHERE lifecycle != 'finished'"))
        return tasks

    def enable_analysis_schema(self):
        """첫 분석 쓰기에만 v2→v3. 기존 코딩 전용 v1→v2 계약은 유지한다."""
        if self.connection.execute("PRAGMA user_version").fetchone()[0] >= 3:
            return
        backup = self.path.with_name(self.path.name + ".v2-" + str(uuid.uuid4()) + ".sqlite3")
        with closing(sqlite3.connect(backup)) as destination:
            self.connection.backup(destination)
        try:
            self.connection.execute("BEGIN IMMEDIATE")
            self.connection.execute("CREATE TABLE analyses (analysis_id TEXT PRIMARY KEY, task_id TEXT NOT NULL REFERENCES tasks(task_id), lifecycle TEXT NOT NULL, record_json TEXT NOT NULL, hashes_json TEXT NOT NULL, persistence_status TEXT NOT NULL, request_key TEXT UNIQUE, request_hash TEXT NOT NULL)")
            self.connection.execute("CREATE TABLE decisions (decision_id TEXT PRIMARY KEY, analysis_id TEXT NOT NULL REFERENCES analyses(analysis_id), record_json TEXT NOT NULL)")
            self.connection.execute("CREATE TABLE evidence_refs (evidence_id TEXT PRIMARY KEY, decision_id TEXT NOT NULL REFERENCES decisions(decision_id), task_id TEXT NOT NULL REFERENCES tasks(task_id), record_json TEXT NOT NULL)")
            self.connection.execute("CREATE TABLE decision_changes (decision_id TEXT NOT NULL REFERENCES decisions(decision_id), change_id TEXT NOT NULL REFERENCES file_changes(change_id), PRIMARY KEY(decision_id,change_id))")
            self.connection.execute("PRAGMA user_version=3")
            self.connection.commit()
        except BaseException:
            self.connection.rollback()
            raise

    def analysis(self, analysis_id=None, *, key=None):
        if self.connection.execute("PRAGMA user_version").fetchone()[0] < 3:
            return None
        field, value = ("request_key", key) if key is not None else ("analysis_id", analysis_id)
        row = self.connection.execute(f"SELECT * FROM analyses WHERE {field}=?", (value,)).fetchone()
        return dict(row) if row else None

    def begin_analysis(self, record, hashes):
        with self.connection:
            self.connection.execute("INSERT INTO analyses VALUES (?,?,?,?,?,?,?,?)", (
                record["analysis_id"], record["task_id"], record["lifecycle"], encode(record), encode(hashes),
                "pending", record["request_key"], record["request_hash"]))

    def finish_analysis(self, record, hashes, result):
        row = self.analysis(record["analysis_id"])
        if row is None:
            raise RecordConflict("분석 시작 색인이 없습니다.")
        if row["persistence_status"] == "synced":
            if row["record_json"] != encode(record) or row["hashes_json"] != encode(hashes):
                raise RecordConflict("확정된 분석 원본과 다릅니다.")
            return
        initial = json.loads(row["record_json"])
        if any(initial[key] != record[key] for key in ("analysis_id", "task_id", "input_hash", "request_key", "request_hash", "retry_of", "schema_version", "prompt_version", "started_at")):
            raise RecordConflict("분석 시작 메타데이터 불일치")
        with self.connection:
            for decision in result.get("decisions", []) if result else []:
                self.connection.execute("INSERT INTO decisions VALUES (?,?,?)", (decision["decision_id"], record["analysis_id"], encode(decision)))
                for ref in decision["evidence_refs"]:
                    self.connection.execute("INSERT INTO evidence_refs VALUES (?,?,?,?)", (ref["evidence_id"], decision["decision_id"], record["task_id"], encode(ref)))
                for change_id in decision["code_change_refs"]:
                    change = self.connection.execute("SELECT task_id FROM file_changes WHERE change_id=?", (change_id,)).fetchone()
                    if change is None or change[0] != record["task_id"]:
                        raise RecordConflict("다른 작업 또는 미색인 변경 참조")
                    self.connection.execute("INSERT INTO decision_changes VALUES (?,?)", (decision["decision_id"], change_id))
            self.connection.execute("UPDATE analyses SET lifecycle=?,record_json=?,hashes_json=?,persistence_status='synced' WHERE analysis_id=?", (
                record["lifecycle"], encode(record), encode(hashes), record["analysis_id"]))

    def begin(self, task, project, metadata, hashes, request_key, request_hash):
        timestamp = now()
        with self.connection:
            if project:
                self._register_project(project)
            self.connection.execute("INSERT INTO tasks VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", (
                task["task_id"], project["project_id"] if project else None, metadata["mode"], encode(task), encode(hashes),
                encode(metadata), "native", "pending", "running", request_key, request_hash,
                timestamp, timestamp))

    def _register_project(self, project):
        existing = self.connection.execute("SELECT * FROM projects WHERE project_id=?",
                                           (project["project_id"],)).fetchone()
        if existing:
            if any(existing[key] != project[key] for key in ("canonical_path", "git_common_dir")):
                raise RecordConflict("등록된 프로젝트 신원과 현재 저장소가 다릅니다.")
        else:
            self.connection.execute("INSERT INTO projects VALUES (?,?,?,?,?)", (
                project["project_id"], project["canonical_path"], project["git_common_dir"],
                project["display_name"], now()))

    def attach_project(self, task_id, project, metadata):
        with self.connection:
            self._register_project(project)
            self.connection.execute("UPDATE tasks SET project_id=?,metadata_json=? WHERE task_id=?",
                                    (project["project_id"], encode(metadata), task_id))

    def finish(self, task, hashes, metadata, directory):
        """파일 확정 후 하나의 DB 트랜잭션으로 요약과 이벤트 색인을 확정한다."""
        task_id = task["task_id"]
        row = self.get_task(task_id)
        if row is None:
            raise RecordConflict("SQLite에 작업 시작 기록이 없습니다. 원본은 보존했습니다.")
        if row["persistence_status"] == "synced":
            if row["hashes_json"] != encode(hashes) or row["task_json"] != encode(task):
                raise RecordConflict("이미 확정된 파일과 SQLite 내용이 다릅니다. 덮어쓰지 않습니다.")
            return
        lifecycle = "finished" if metadata["direct_process_stopped"] else "needs_attention"
        with self.connection:
            self._index_events(task_id, directory)
            self.connection.execute(
                "UPDATE tasks SET task_json=?,hashes_json=?,metadata_json=?,persistence_status='synced',"
                "lifecycle=?,updated_at=? WHERE task_id=?",
                (encode(task), encode(hashes), encode(metadata), lifecycle, now(), task_id))

    def index_legacy(self, task, hashes, directory):
        """명시적으로 요청받은 작업만 색인한다. 불명 필드를 추측하지 않는다."""
        existing = self.get_task(task["task_id"])
        if existing:
            if existing["hashes_json"] != encode(hashes):
                raise RecordConflict("기존 색인과 원본이 다릅니다. 덮어쓰지 않습니다.")
            return
        with self.connection:
            timestamp = now()
            self.connection.execute("INSERT INTO tasks VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", (
                task["task_id"], None, None, encode(task), encode(hashes), None, "legacy", "synced",
                "finished", None, None, timestamp, timestamp))
            self._index_events(task["task_id"], directory)

    def _index_events(self, task_id, directory):
        source = Path(directory) / "events.jsonl"
        if not source.exists():
            return
        with source.open(encoding="utf-8") as stream:
            for sequence, line in enumerate(stream, 1):
                record = json.loads(line, parse_constant=reject_constant)
                required = {"task_id", "sequence", "raw_line", "event", "parse_error"}
                if (not isinstance(record, dict) or not required <= record.keys()
                        or record["task_id"] != task_id or type(record["sequence"]) is not int
                        or record["sequence"] != sequence or not isinstance(record["raw_line"], str)
                        or not (record["parse_error"] is None or isinstance(record["parse_error"], str))):
                    raise RecordConflict("원본 이벤트의 작업 ID·순서·필드가 올바르지 않습니다.")
                serialized = encode(record)
                previous = self.connection.execute(
                    "SELECT record_json FROM events WHERE task_id=? AND sequence=?", (task_id, sequence)
                ).fetchone()
                if previous and previous[0] != serialized:
                    raise RecordConflict("같은 이벤트 ID에 다른 내용이 있습니다. 덮어쓰지 않습니다.")
                if not previous:
                    self.connection.execute("INSERT INTO events VALUES (?,?,?)", (task_id, sequence, serialized))

    def project(self, project_id):
        row = self.connection.execute("SELECT * FROM projects WHERE project_id=?", (project_id,)).fetchone()
        return dict(row) if row else None
