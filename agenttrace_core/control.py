"""CLI와 후속 웹 서비스가 공유할 프로세스 간 실행 잠금."""

import os
from pathlib import Path


class BusyError(OSError):
    pass


class ExecutionLock:
    """한 데이터 디렉터리에서 실행 하나만 허용한다. 파일의 존재는 잠금이 아니다."""

    def __init__(self, data):
        self.path = Path(data) / "execution.lock"
        self.stream = None

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        stream = self.path.open("a+b")
        try:
            if self.path.stat().st_size == 0:
                stream.write(b"\0")
                stream.flush()
            stream.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            stream.close()
            raise BusyError("같은 데이터 저장소에서 다른 작업이 실행 중입니다. 중복 실행을 거부했습니다.") from exc
        self.stream = stream
        return self

    def __exit__(self, *args):
        try:
            self.stream.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(self.stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.stream.fileno(), fcntl.LOCK_UN)
        finally:
            self.stream.close()
            self.stream = None
