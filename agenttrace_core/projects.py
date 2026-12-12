"""외부 Git 작업 트리의 경로와 신원을 검증한다. diff는 수집하지 않는다."""

import os
from pathlib import Path
import subprocess
import uuid


def validate_project(path):
    text = os.fspath(path)
    if text.startswith(("\\\\", "//")):
        raise ValueError("UNC·장치·네트워크 프로젝트 경로는 지원하지 않습니다.")
    try:
        candidate = Path(text).resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise ValueError("프로젝트 경로가 없거나 확인할 수 없습니다.") from exc
    if not candidate.is_dir():
        raise ValueError("프로젝트 경로는 디렉터리여야 합니다.")
    # Git 위치 관련 상속 값으로 요청한 프로젝트가 다른 저장소로 바뀌지 않게 한다.
    git_env = dict(os.environ)
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE",
                "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES"):
        git_env.pop(key, None)

    def query(*args):
        try:
            result = subprocess.run(
                ["git", "--no-optional-locks", "-C", str(candidate), "rev-parse", *args],
                capture_output=True, timeout=10, shell=False, env=git_env,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise ValueError("Git 경로 검증에 실패했습니다. Git 설치·접근 권한을 확인하세요.") from exc
        if result.returncode:
            raise ValueError("사용 가능한 Git 작업 트리가 아닙니다. 경로·저장소 소유권을 확인하세요.")
        try:
            return result.stdout.decode("utf-8").strip()
        except UnicodeError as exc:
            raise ValueError("Git 프로젝트 경로를 UTF-8로 해석하지 못했습니다.") from exc

    if query("--is-inside-work-tree") != "true":
        raise ValueError("bare 저장소 등 작업 트리가 없는 프로젝트는 지원하지 않습니다.")
    root = Path(query("--show-toplevel")).resolve(strict=True)
    if root != candidate:
        raise ValueError(f"프로젝트 루트 경로를 명시하세요: {root}")
    common = Path(query("--path-format=absolute", "--git-common-dir")).resolve(strict=True)
    identity = os.path.normcase(str(root))
    return dict(project_id=str(uuid.uuid5(uuid.NAMESPACE_URL, identity)),
                canonical_path=str(root), git_common_dir=str(common), display_name=root.name)


def recheck_project(project):
    current = validate_project(project["canonical_path"])
    if current != project:
        raise ValueError("실행 직전 프로젝트 경로 또는 Git 저장소 신원이 변경되었습니다.")
