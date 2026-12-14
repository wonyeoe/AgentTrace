"""CLI·웹 공통 목록, 필터 및 보존 이벤트 조회. 조회는 migration하지 않는다."""

import json
from pathlib import Path

from .database import Database
from .paths import DATA
from .records import load_task, validate_task_id
from .analysis import AnalysisService


class QueryService:
    def __init__(self, data=DATA):
        self.data = Path(data).resolve()
        self.db_path = self.data / "agenttrace.sqlite3"

    def tasks(self, *, query="", coding_status="", analysis_status="", review_status="", page=1, page_size=20):
        if coding_status not in ("", "running", "succeeded", "failed", "interrupted"):
            raise ValueError("잘못된 코딩 상태 필터")
        if analysis_status not in ("", "not_requested", "running", "succeeded", "failed", "interrupted", "unknown"):
            raise ValueError("잘못된 분석 상태 필터")
        if review_status not in ("", "unreviewed", "approved", "edited", "rejected"):
            raise ValueError("잘못된 검토 상태 필터")
        if type(page) is not int or page < 1 or type(page_size) is not int or not 1 <= page_size <= 100:
            raise ValueError("페이지는 양수, 크기는 1~100입니다.")
        if not isinstance(query, str) or len(query) > 512:
            raise ValueError("검색어는 최대 512자입니다.")
        rows, analyses, decisions, review_rows = [], {}, {}, {}
        if self.db_path.exists():
            with Database(self.db_path, readonly=True) as db:
                version = db.connection.execute("PRAGMA user_version").fetchone()[0]
                rows = [dict(r) for r in db.connection.execute("SELECT t.*,p.display_name,p.canonical_path FROM tasks t LEFT JOIN projects p ON t.project_id=p.project_id")]
                if version >= 3:
                    for row in db.connection.execute("SELECT * FROM analyses ORDER BY rowid"):
                        analyses.setdefault(row["task_id"], []).append(dict(row))
                    for row in db.connection.execute("SELECT a.task_id,d.* FROM decisions d JOIN analyses a ON a.analysis_id=d.analysis_id"):
                        decisions.setdefault(row["task_id"], []).append(dict(json.loads(row["record_json"]), analysis_id=row["analysis_id"]))
                if version >= 4:
                    for row in db.connection.execute("SELECT r.decision_id,r.record_json FROM reviews r WHERE r.version=(SELECT MAX(v.version) FROM reviews v WHERE v.decision_id=r.decision_id)"):
                        review_rows[row["decision_id"]] = json.loads(row["record_json"])
        ids = {r["task_id"] for r in rows}
        # 과거 파일 전용 기록도 강제 색인 없이 표시한다.
        root = self.data / "tasks"
        errors = []
        if root.exists():
            for folder in root.iterdir():
                if folder.name in ids or not folder.is_dir():
                    continue
                try:
                    task = load_task(folder.name, root)
                    rows.append(dict(task_id=folder.name, task_json=json.dumps(task), mode=None,
                        metadata_json=None, display_name=None, canonical_path=None, created_at="",
                        origin="unindexed", persistence_status="unindexed", lifecycle="unknown"))
                except (OSError, ValueError):
                    errors.append("조회할 수 없는 과거 작업 기록이 있습니다. CLI에서 원본을 확인하세요.")
        matches = []
        needle = query.casefold()
        for row in rows:
            task = json.loads(row["task_json"])
            attempts = analyses.get(row["task_id"], [])
            ds = decisions.get(row["task_id"], [])
            statuses = {review_rows[d["decision_id"]]["status"] if d["decision_id"] in review_rows else "unreviewed" for d in ds}
            texts = [task["user_request"], *task["ai_responses"]]
            matched_decisions = []
            for d in ds:
                review = review_rows.get(d["decision_id"])
                content = review["after"]["content"] if review else {}
                dt = [d.get(k) or "" for k in ("what", "why", "how")] + [content.get(k) or "" for k in ("what", "why", "how")]
                texts.extend(dt)
                status = review["status"] if review else "unreviewed"
                if (not needle or any(needle in t.casefold() for t in dt)) and (not review_status or status == review_status):
                    matched_decisions.append(dict(decision_id=d["decision_id"], analysis_id=d["analysis_id"], what=d["what"], review_status=status))
            latest, analysis_persistence, source, warning, database_status = "not_requested", "not_requested", None, None, None
            if attempts:
                latest_row = attempts[-1]
                try:
                    shown = AnalysisService(self.data).show(latest_row["analysis_id"])
                    if shown["analysis"]["task_id"] != row["task_id"]:
                        raise ValueError("분석 Task 참조 불일치")
                    latest = shown["analysis"]["status"]
                    analysis_persistence = shown["persistence_status"]
                    source, warning, database_status = shown["status_source"], shown["source_warning"], shown["database_status"]
                except (OSError, ValueError):
                    latest, analysis_persistence, source = "unknown", "unavailable", "unavailable"
                    database_status = json.loads(latest_row["record_json"])["status"]
                    warning = "분석 원본/DB 정합성을 확인할 수 없습니다. 상세 조회 오류를 확인하세요. DB 상태를 확정 결과로 사용하지 않습니다."
            if coding_status and task["status"] != coding_status:
                continue
            if analysis_status and latest != analysis_status:
                continue
            if review_status and review_status not in statuses:
                continue
            if needle and not any(needle in t.casefold() for t in texts):
                continue
            metadata = json.loads(row["metadata_json"]) if row["metadata_json"] else {}
            matches.append(dict(task_id=row["task_id"], request=task["user_request"], coding_status=task["status"],
                analysis_status=latest, review_statuses=sorted(statuses), pending_reviews=sum(1 for d in ds if d["decision_id"] not in review_rows),
                coding_persistence_status=row["persistence_status"], analysis_persistence_status=analysis_persistence,
                analysis_status_source=source, analysis_warning=warning, analysis_database_status=database_status,
                mode=row["mode"], project=row["display_name"], project_path=row["canonical_path"],
                started_at=metadata.get("started_at"), created_at=row["created_at"], lifecycle=row["lifecycle"],
                origin=row["origin"], persistence_status=row["persistence_status"], decisions=matched_decisions))
        matches.sort(key=lambda r: (r["started_at"] or r["created_at"], r["task_id"]), reverse=True)
        return dict(items=matches[(page-1)*page_size:page*page_size], total=len(matches), page=page, page_size=page_size,
                    warnings=sorted(set(errors)), scope="요청·응답·최초/현재 Decision 텍스트. 분석 필터는 최신 시도, 검토 필터는 모든 시도의 Decision. 원본 로그 전문 제외.")

    def events(self, task_id, *, after_sequence=0, limit=50):
        validate_task_id(task_id)
        load_task(task_id, self.data / "tasks")
        if type(after_sequence) is not int or after_sequence < 0 or type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("이벤트 위치·페이지 크기가 잘못되었습니다.")
        source = self.data / "tasks" / task_id / "events.jsonl"
        if not source.exists():
            return dict(items=[], next_sequence=None)
        items = []
        with source.open(encoding="utf-8") as stream:
            for sequence, line in enumerate(stream, 1):
                if sequence <= after_sequence:
                    continue
                record = json.loads(line)
                if record.get("task_id") != task_id or record.get("sequence") != sequence:
                    raise ValueError("이벤트 원본 ID/순서 불일치")
                items.append(record)
                if len(items) == limit:
                    break
        return dict(items=items, next_sequence=items[-1]["sequence"] if len(items) == limit else None)
