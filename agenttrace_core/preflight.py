"""웹의 프로젝트·Git 기준 확인. 기존 Collector의 수집 한도를 그대로 사용한다."""

import tempfile
import uuid
from pathlib import Path

from .database import encode
from .evidence import digest
from .git_tracking import Collector
from .projects import validate_project


def baseline(capture):
    # 캡처 UUID·시각·사본 상대 경로를 제외한 내용/상태만 비교한다.
    files = {}
    for name, item in capture["files"].items():
        files[name] = {"status": item["status"]}
        for layer in ("head", "index", "worktree"):
            files[name][layer] = {k: v for k, v in item[layer].items() if k != "artifact"}
    return dict(head=capture["head"], branch=capture["branch"], status=capture["status"],
                files=files, issues=capture["issues"], limits=capture["limits"])


def inspect_project(path, data):
    project = validate_project(path)
    root = Path(data) / "preflights"
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as folder:
        capture = Collector(project["canonical_path"], folder, str(uuid.uuid4()), data=data).capture("before")
        if capture["status"] == "failed":
            raise ValueError("Git 사전 확인 실패. Agent를 실행하지 않습니다.")
        value = baseline(capture)
    return dict(project=project, baseline=value, baseline_hash=digest(encode(value)),
                notice="수집 한도 내 기준입니다. 제외·큰 파일·동시 변경 및 작성자 전체를 보장하지 않습니다.")
