"""실행 대상과 분리된 로컬 저장 위치."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("AGENTTRACE_DATA_DIR", ROOT / "data")).resolve()
TASKS = DATA / "tasks"
