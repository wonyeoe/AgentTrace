"""최초 AI 결과와 분리한 append-only Human Review 서비스."""

from contextlib import closing
import json
from pathlib import Path
import sqlite3
import uuid

from .analysis import AnalysisService
from .control import ExecutionLock
from .database import Database, RecordConflict, encode, now
from .evidence import digest
from .paths import DATA
from .records import validate_task_id


def enable_review_schema(db):
    version = db.connection.execute("PRAGMA user_version").fetchone()[0]
    if version == 4:
        return
    if version != 3:
        raise ValueError("검토에는 저장된 v3 분석이 필요합니다.")
    backup = db.path.with_name(db.path.name + ".v3-" + str(uuid.uuid4()) + ".sqlite3")
    with closing(sqlite3.connect(backup)) as destination:
        db.connection.backup(destination)
    try:
        db.connection.execute("BEGIN IMMEDIATE")
        db.connection.execute("""CREATE TABLE decision_revisions (
            revision_id TEXT PRIMARY KEY, decision_id TEXT NOT NULL REFERENCES decisions(decision_id),
            version INTEGER NOT NULL CHECK(version > 0), content_json TEXT NOT NULL,
            UNIQUE(decision_id,version))""")
        db.connection.execute("""CREATE TABLE reviews (
            review_id TEXT PRIMARY KEY, decision_id TEXT NOT NULL REFERENCES decisions(decision_id),
            revision_id TEXT NOT NULL UNIQUE REFERENCES decision_revisions(revision_id),
            version INTEGER NOT NULL CHECK(version > 0),
            action TEXT NOT NULL CHECK(action IN ('approve','edit','reject')),
            record_json TEXT NOT NULL, request_key TEXT NOT NULL UNIQUE, request_hash TEXT NOT NULL,
            UNIQUE(decision_id,version))""")
        for table in ("reviews", "decision_revisions"):
            for operation in ("UPDATE", "DELETE"):
                db.connection.execute(f"CREATE TRIGGER {table}_{operation.lower()} BEFORE {operation} ON {table} BEGIN SELECT RAISE(ABORT, 'append-only review'); END")
        db.connection.execute("PRAGMA user_version=4")
        db.connection.commit()
    except BaseException:
        db.connection.rollback()
        raise


class ReviewService:
    def __init__(self, data=DATA):
        self.data = Path(data).resolve()
        self.analysis = AnalysisService(self.data)
        self.db_path = self.analysis.db_path

    def _original(self, analysis_id, decision_id):
        validate_task_id(analysis_id)
        validate_task_id(decision_id)
        shown = self.analysis.show(analysis_id)
        if shown["persistence_status"] != "synced" or shown["analysis"]["status"] != "succeeded":
            raise RecordConflict("정합성이 확인된 저장 분석만 검토할 수 있습니다.")
        for decision in (shown["result"] or {}).get("decisions", []):
            if decision["decision_id"] == decision_id:
                return decision
        raise FileNotFoundError("해당 Analysis에 Decision이 없습니다.")

    @staticmethod
    def _view(db, analysis_id, original):
        decision_id = original["decision_id"]
        stored = db.connection.execute("SELECT analysis_id,record_json FROM decisions WHERE decision_id=?", (decision_id,)).fetchone()
        if stored is None or stored[0] != analysis_id or json.loads(stored[1]) != original:
            raise RecordConflict("Decision 원본과 SQLite가 일치하지 않습니다.")
        history = []
        if db.connection.execute("PRAGMA user_version").fetchone()[0] >= 4:
            history = [json.loads(r[0]) for r in db.connection.execute(
                "SELECT record_json FROM reviews WHERE decision_id=? ORDER BY version", (decision_id,))]
        initial = dict(content={k: original[k] for k in ("what", "why", "how")},
                       provenance={k: "ai" for k in ("what", "why", "how")})
        current = history[-1]["after"] if history else initial
        return dict(analysis_id=analysis_id, decision_id=decision_id, original=original,
                    current=current, version=len(history), revision_id=history[-1]["revision_id"] if history else decision_id,
                    review_status=history[-1]["status"] if history else "unreviewed", history=history)

    def show(self, analysis_id, decision_id):
        original = self._original(analysis_id, decision_id)
        with Database(self.db_path, readonly=True) as db:
            return self._view(db, analysis_id, original)

    def submit(self, analysis_id, decision_id, *, action, expected_version, revision_id,
               idempotency_key, reason="", edited_content=None):
        if action not in ("approve", "edit", "reject"):
            raise ValueError("검토 유형은 approve/edit/reject입니다.")
        if type(expected_version) is not int or expected_version < 0:
            raise ValueError("검토 버전은 0 이상의 정수입니다.")
        validate_task_id(revision_id)
        if not isinstance(idempotency_key, str) or not idempotency_key.strip() or len(idempotency_key) > 128:
            raise ValueError("중복 키는 1~128자입니다.")
        if not isinstance(reason, str) or len(reason) > 8192 or (action != "approve" and not reason.strip()):
            raise ValueError("수정·반려에는 검토 의견이 필요하며 최대 8192자입니다.")
        if action == "edit":
            if not isinstance(edited_content, dict) or not edited_content or not edited_content.keys() <= {"what", "why", "how"}:
                raise ValueError("수정 가능한 필드는 what/why/how입니다.")
            for key, value in edited_content.items():
                if value is None and key != "what":
                    continue
                if not isinstance(value, str) or not value.strip() or len(value) > 8192:
                    raise ValueError("수정 내용은 1~8192자이며 why/how만 null이 가능합니다.")
        elif edited_content is not None:
            raise ValueError("승인·반려에 수정 내용을 포함할 수 없습니다.")
        request_hash = digest(encode(dict(analysis_id=analysis_id, decision_id=decision_id, action=action,
            expected_version=expected_version, revision_id=revision_id, reason=reason, edited_content=edited_content)))
        with ExecutionLock(self.data):
            original = self._original(analysis_id, decision_id)
            with Database(self.db_path) as db:
                # 잘못된 대상·버전은 migration 전에 거부한다.
                view = self._view(db, analysis_id, original)
                if db.connection.execute("PRAGMA user_version").fetchone()[0] == 4:
                    previous = db.connection.execute("SELECT request_hash,record_json FROM reviews WHERE request_key=?", (idempotency_key,)).fetchone()
                    if previous:
                        if previous[0] != request_hash:
                            raise RecordConflict("같은 검토 중복 키에 다른 요청입니다.")
                        return json.loads(previous[1])
                if view["version"] != expected_version or view["revision_id"] != revision_id:
                    raise RecordConflict("다른 검토가 저장되었습니다. 새로 조회한 뒤 검토하세요.")
                enable_review_schema(db)
                try:
                    db.connection.execute("BEGIN IMMEDIATE")
                    view = self._view(db, analysis_id, original)
                    if view["version"] != expected_version or view["revision_id"] != revision_id:
                        raise RecordConflict("검토 버전 충돌")
                    after = json.loads(encode(view["current"]))
                    if action == "edit":
                        after["content"].update(edited_content)
                        after["provenance"].update({k: "human" for k in edited_content})
                    record = dict(review_id=str(uuid.uuid4()), decision_id=decision_id, analysis_id=analysis_id,
                        revision_id=str(uuid.uuid4()), parent_revision_id=revision_id,
                        previous_review_id=view["history"][-1]["review_id"] if view["history"] else None,
                        version=expected_version + 1, action=action, status={"approve":"approved", "edit":"edited", "reject":"rejected"}[action],
                        reason=reason, actor="local_user", created_at=now(), before=view["current"], after=after)
                    db.connection.execute("INSERT INTO decision_revisions VALUES (?,?,?,?)", (
                        record["revision_id"], decision_id, record["version"], encode(after)))
                    db.connection.execute("INSERT INTO reviews VALUES (?,?,?,?,?,?,?,?)", (
                        record["review_id"], decision_id, record["revision_id"], record["version"], action,
                        encode(record), idempotency_key, request_hash))
                    db.connection.commit()
                except BaseException:
                    db.connection.rollback()
                    raise
        return record
