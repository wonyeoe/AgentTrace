"""원본 행 보존과 첫 마일스톤의 완료 판정 계약."""

import json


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
    """Codex 0.174.0에서 확인한 최소 필드를 해석한다."""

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
