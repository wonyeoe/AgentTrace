"""웹 요청 수명과 실행 수명 분리. 실행 잠금·중복 원장은 Core 서비스가 소유한다."""

from concurrent.futures import ThreadPoolExecutor
import copy
import threading
import uuid

from .control import BusyError
from .database import RecordConflict, encode


class Jobs:
    def __init__(self):
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="agenttrace")
        self.lock = threading.Lock()
        self.items = {}
        self.keys = {}

    def submit(self, kind, key, body, operation):
        fingerprint = encode(dict(kind=kind, body=body))
        with self.lock:
            if key in self.keys:
                old = self.items[self.keys[key]]
                if old["fingerprint"] != fingerprint:
                    raise RecordConflict("동일 중복 키에 다른 요청입니다.")
                return self._public(old)
            if any(j["status"] in ("accepted", "running") for j in self.items.values()):
                raise BusyError("웹에서 실행 중입니다. 대기열에 추가하지 않습니다.")
            if len(self.items) >= 1000:
                raise BusyError("이 서버의 실행 요청 한도입니다. 기록을 확인한 뒤 서버를 재시작하세요.")
            job_id = str(uuid.uuid4())
            job = dict(job_id=job_id, kind=kind, status="accepted", resource_id=None, result=None, error=None, fingerprint=fingerprint)
            self.items[job_id] = job
            self.keys[key] = job_id
            self.executor.submit(self._run, job_id, operation)
            return self._public(job)

    @staticmethod
    def _public(job):
        return copy.deepcopy({k: v for k, v in job.items() if k != "fingerprint"})

    def _run(self, job_id, operation):
        def created(resource_id):
            with self.lock:
                self.items[job_id]["resource_id"] = resource_id
        with self.lock:
            self.items[job_id]["status"] = "running"
        try:
            result = operation(created)
            resource = result.get("task_id") or result.get("analysis", {}).get("analysis_id")
            with self.lock:
                self.items[job_id].update(status="finished", result=result, resource_id=resource)
        except Exception as exc:
            with self.lock:
                self.items[job_id].update(status="failed", error=dict(code=type(exc).__name__,
                    message="실행 요청에 실패했습니다. Task/Analysis 기록과 저장·잠금 상태를 확인하세요."))

    def show(self, job_id):
        with self.lock:
            if job_id not in self.items:
                raise FileNotFoundError("서버 실행 요청을 찾을 수 없습니다. 저장된 Task/Analysis 목록을 확인하세요.")
            return self._public(self.items[job_id])

    def close(self):
        # 정상 종료는 실행 중인 Core 호출을 기다린다. 강제 종료 시 기존 미완료 정책 유지.
        self.executor.shutdown(wait=True)
