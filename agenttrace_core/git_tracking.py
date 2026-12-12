"""읽기 전용 Git 관측. 전후 차이는 작성자의 증거가 아니다."""

from dataclasses import asdict, dataclass
import difflib
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import subprocess
import tempfile
import time
import uuid

from .database import now, RecordConflict
from .records import file_hash, save_json


@dataclass(frozen=True)
class Limits:
    file_bytes: int = 262144
    total_bytes: int = 16777216
    command_bytes: int = 4194304
    files: int = 1000
    timeout: float = 10


class CollectionError(OSError):
    def __init__(self, message, *, command=None):
        super().__init__(message)
        self.command = command


def parse_status(raw):
    parts = raw.split(b"\0")
    if parts[-1] != b"":
        raise ValueError("불완전한 Git status 출력")
    result = {}
    position = 0
    while position < len(parts) - 1:
        value = parts[position]
        position += 1
        if len(value) < 4 or value[2:3] != b" ":
            raise ValueError("잘못된 Git status 출력")
        path = value[3:].decode("utf-8", "surrogateescape")
        item = {"index": chr(value[0]), "worktree": chr(value[1])}
        if "R" in item.values() or "C" in item.values():
            if position >= len(parts) - 1:
                raise ValueError("이름 변경 원본 경로 누락")
            item["old_path"] = parts[position].decode("utf-8", "surrogateescape")
            item["rename_basis"] = "git_similarity_hint"
            position += 1
        result[path] = item
    return result


def excluded(path):
    parts = PurePosixPath(path).parts
    names = {".git", ".codex", ".aws", ".azure", ".ssh", "secrets", "credentials"}
    return any(p.lower() in names or p.lower().startswith(".env")
               or p.lower() in {"auth.json", "credentials.json"}
               or p.lower().endswith((".key", ".pem", ".p12", ".pfx")) for p in parts)


class Collector:
    def __init__(self, project, directory, task_id, *, data=None, limits=None):
        self.root = Path(project).resolve()
        self.directory = Path(directory)
        self.task_id = task_id
        self.data = Path(data).resolve() if data else None
        self.limits = limits or Limits()

    def capture(self, phase):
        capture_id = str(uuid.uuid4())
        folder = self.directory / capture_id
        folder.mkdir(parents=True, exist_ok=False)
        self.folder, self.used, self.serial = folder, 0, 0
        self.disabled_filters = []
        result = dict(capture_id=capture_id, task_id=self.task_id, phase=phase,
                      started_at=now(), status="complete", head=None, branch=None,
                      files={}, issues=[], commands=[], limits=asdict(self.limits))
        self.result = result
        try:
            # status/diff도 .gitattributes의 clean/process 필터를 실행할 수 있다.
            # 값(명령문)은 읽지 않고 이름만 조회해 이 프로세스에서 비활성화한다.
            keys = self._git(["config", "--null", "--name-only", "--get-regexp",
                              r"^filter\..*\.(clean|smudge|process|required)$"], accepted=(0, 1))
            for key in keys.decode("utf-8", "surrogateescape").split("\0"):
                if key:
                    self.disabled_filters.extend(["-c", key + ("=false" if key.endswith(".required") else "=")])
            head, branch = self._head()
            result.update(head=head, branch=branch)
            status_raw = self._git(["status", "--porcelain=v1", "-z", "--untracked-files=all",
                                    "--ignore-submodules=all"])
            statuses = parse_status(status_raw)
            index_raw = self._git(["ls-files", "--stage", "-z"])
            index = self._index(index_raw)
            tree = self._tree(self._git(["ls-tree", "-r", "-z", "--full-tree", head])) if head else {}
            # check-ignore --no-index also excludes tracked paths matching ignore rules.
            names = sorted(set(index) | set(tree) | set(statuses))
            ignored = set()
            if names:
                query = b"\0".join(p.encode("utf-8", "surrogateescape") for p in names) + b"\0"
                ignored = set(self._git(["check-ignore", "--no-index", "-z", "--stdin"],
                                       accepted=(0, 1), stdin=query).decode("utf-8", "surrogateescape").split("\0"))
            if len(names) > self.limits.files:
                self._issue("file_count_limit")
            for name in names[:self.limits.files]:
                item = {"status": statuses.get(name, {"index": " ", "worktree": " "})}
                result["files"][name] = item
                if excluded(name) or name in ignored or self._inside_data(name):
                    item.update(head={"state": "excluded"}, index={"state": "excluded"},
                                worktree={"state": "excluded"})
                    self._issue("excluded_content", name)
                    continue
                for layer, entry in (("head", tree.get(name)), ("index", index.get(name))):
                    item[layer] = self._blob(entry)
                item["worktree"] = self._working(name)
                for layer, args in (("staged_diff", ["diff", "--cached"]), ("unstaged_diff", ["diff"])):
                    left, right = (item["head"], item["index"]) if layer == "staged_diff" else (item["index"], item["worktree"])
                    if all(v["state"] in ("text", "missing") for v in (left, right)):
                        if left.get("sha256") != right.get("sha256"):
                            try:
                                patch = self._git(args + ["--no-ext-diff", "--no-textconv", "--no-color",
                                                         "--no-renames", "--", name])
                                item[layer] = self._store(patch, ".diff")
                            except CollectionError:
                                self._issue("diff_collection_failed", name)
            # 원자적 스냅샷이 아니므로 수집 중 index/status/HEAD 변화는 불완전 처리한다.
            if (self._head() != (head, branch)
                    or self._git(["ls-files", "--stage", "-z"]) != index_raw
                    or self._git(["status", "--porcelain=v1", "-z", "--untracked-files=all",
                                  "--ignore-submodules=all"]) != status_raw):
                self._issue("changed_during_capture")
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            result["status"] = "failed"
            issue = {"reason": "capture_failed", "error_type": type(exc).__name__}
            if isinstance(exc, CollectionError) and exc.command is not None:
                issue["command"] = exc.command
            result["issues"].append(issue)
        result["ended_at"] = now()
        save_json(folder / "manifest.json", result)
        return result

    def _issue(self, reason, path=None):
        self.result["issues"].append({"reason": reason, "path": path})
        if self.result["status"] != "failed":
            self.result["status"] = "partial"

    def _inside_data(self, name):
        return self.data is not None and (self.root / name).resolve().is_relative_to(self.data)

    def _store(self, value, suffix):
        if self.used + len(value) > self.limits.total_bytes:
            self._issue("total_bytes_limit")
            raise CollectionError("Git 저장 용량 제한")
        self.serial += 1
        name = f"{self.serial:06d}{suffix}"
        with (self.folder / name).open("xb") as stream:
            stream.write(value)
        self.used += len(value)
        return f"{self.folder.name}/{name}"

    def _git(self, args, *, accepted=(0,), stdin=None):
        env = os.environ.copy()
        for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE",
                    "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES"):
            env.pop(key, None)
        env.update(GIT_OPTIONAL_LOCKS="0", GIT_LITERAL_PATHSPECS="1", GIT_NO_LAZY_FETCH="1")
        if args[0] == "check-ignore":
            # check-ignore의 NUL stdin은 개별 경로이며 pathspec magic을 지원하지 않는다.
            # literal을 포함한 상속 pathspec 환경변수는 이 명령에 전달하지 않는다.
            for key in ("GIT_LITERAL_PATHSPECS", "GIT_GLOB_PATHSPECS",
                        "GIT_NOGLOB_PATHSPECS", "GIT_ICASE_PATHSPECS"):
                env.pop(key, None)
        command = ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", *self.disabled_filters,
                   "-C", str(self.root), *args]
        with tempfile.TemporaryFile(dir=self.folder) as out, tempfile.TemporaryFile(dir=self.folder) as err, tempfile.TemporaryFile(dir=self.folder) as inp:
            if stdin is not None:
                inp.write(stdin)
            inp.seek(0)
            process = subprocess.Popen(command, stdin=inp, stdout=out, stderr=err, shell=False, env=env)
            limited = False
            try:
                deadline = time.monotonic() + self.limits.timeout
                while process.poll() is None:
                    if (time.monotonic() >= deadline or os.fstat(out.fileno()).st_size > self.limits.command_bytes
                            or os.fstat(err.fileno()).st_size > self.limits.command_bytes):
                        limited = True
                        process.kill()
                        break
                    time.sleep(.01)
                process.wait(timeout=5)
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait(timeout=5)
            out.seek(0)
            err.seek(0)
            raw, errors = out.read(self.limits.command_bytes + 1), err.read(self.limits.command_bytes + 1)
        limited = limited or max(len(raw), len(errors)) > self.limits.command_bytes
        # cat-file contents are retained only by the content policy, not as raw command output.
        content = args[:2] == ["cat-file", "blob"]
        record = dict(args=args, exit_code=process.returncode, limited=limited)
        if not content:
            record["stdout"] = self._store(raw[:self.limits.command_bytes], ".stdout")
        record["stderr"] = self._store(errors[:self.limits.command_bytes], ".stderr")
        self.result["commands"].append(record)
        if limited or process.returncode not in accepted:
            raise CollectionError("Git 명령 실패 또는 출력/시간 제한", command=record)
        return raw

    def _head(self):
        branch = self._git(["symbolic-ref", "--quiet", "HEAD"], accepted=(0, 1)).strip().decode("utf-8", "surrogateescape") or None
        raw = self._git(["rev-parse", "--verify", "--quiet", "HEAD^{commit}"], accepted=(0, 1)).strip()
        if not raw:
            if not branch:
                raise CollectionError("HEAD 확인 실패")
            # Empty symbolic HEAD is unborn only when its reference really is absent.
            if self._git(["show-ref", "--verify", "--quiet", branch], accepted=(1,)):
                raise CollectionError("HEAD 확인 실패")
        return raw.decode("ascii") or None, branch

    @staticmethod
    def _index(raw):
        result = {}
        for row in raw.split(b"\0")[:-1]:
            info, name = row.split(b"\t", 1)
            mode, oid, stage = info.decode("ascii").split()
            name = name.decode("utf-8", "surrogateescape")
            result[name] = (mode, oid, stage) if stage == "0" and name not in result else (mode, oid, "conflict")
        if raw and not raw.endswith(b"\0"):
            raise ValueError("불완전한 index 목록")
        return result

    @staticmethod
    def _tree(raw):
        result = {}
        for row in raw.split(b"\0")[:-1]:
            info, name = row.split(b"\t", 1)
            mode, kind, oid = info.decode("ascii").split()
            result[name.decode("utf-8", "surrogateescape")] = (mode, oid, "0")
        if raw and not raw.endswith(b"\0"):
            raise ValueError("불완전한 HEAD 목록")
        return result

    def _blob(self, entry):
        if entry is None:
            return {"state": "missing"}
        mode, oid, stage = entry
        if stage != "0" or mode not in ("100644", "100755"):
            self._issue("unmerged_or_special_entry")
            return {"state": "unsupported", "oid": oid, "mode": mode}
        try:
            size = int(self._git(["cat-file", "-s", oid]))
            if size > self.limits.file_bytes:
                self._issue("file_bytes_limit")
                return {"state": "too_large", "oid": oid, "size": size, "mode": mode}
            result = self._content(self._git(["cat-file", "blob", oid]))
            result.update(oid=oid, mode=mode)
            return result
        except (OSError, ValueError):
            self._issue("blob_failed")
            return {"state": "unavailable", "oid": oid, "mode": mode}

    def _working(self, name):
        path = self.root / name
        try:
            # Never follow repository symlinks/junctions, even inside the repository.
            if PurePosixPath(name).is_absolute() or ".." in PurePosixPath(name).parts:
                raise ValueError("저장소 경계 밖 경로")
            current = path
            while current != self.root:
                if current.is_symlink() or (hasattr(current, "is_junction") and current.is_junction()):
                    raise ValueError("링크 경로 제외")
                current = current.parent
            if not path.resolve().is_relative_to(self.root):
                raise ValueError("저장소 경계 밖 경로")
            before = path.stat()
            if not stat.S_ISREG(before.st_mode):
                raise ValueError("일반 파일 아님")
            if before.st_size > self.limits.file_bytes:
                self._issue("file_bytes_limit", name)
                return {"state": "too_large", "size": before.st_size}
            with path.open("rb") as stream:
                raw = stream.read(self.limits.file_bytes + 1)
            after = path.stat()
            if (before.st_size, before.st_mtime_ns, before.st_ino) != (after.st_size, after.st_mtime_ns, after.st_ino):
                raise ValueError("읽는 동안 변경됨")
            return self._content(raw)
        except FileNotFoundError:
            return {"state": "missing"}
        except (OSError, ValueError):
            self._issue("worktree_unavailable", name)
            return {"state": "unavailable"}

    def _content(self, raw):
        if len(raw) > self.limits.file_bytes:
            self._issue("file_bytes_limit")
            return {"state": "too_large", "size": len(raw)}
        result = dict(sha256=hashlib.sha256(raw).hexdigest(), size=len(raw))
        try:
            raw.decode("utf-8")
            if b"\0" in raw:
                raise UnicodeError()
        except UnicodeError:
            self._issue("binary_content_omitted")
            return dict(result, state="binary")
        return dict(result, state="text", artifact=self._store(raw, ".txt"))


def compare(directory, task_id, before, after):
    """비교 불가능한 항목은 unknown/ambiguous로 남긴다."""
    report = dict(schema_version=1, task_id=task_id, status="failed", captures=[v for v in (before, after) if v],
                  changes=[], no_changes=None, attribution_notice="전후 관측 차이이며 Agent 작성 증거가 아닙니다.")
    if before and after:
        report["status"] = "complete" if before["status"] == after["status"] == "complete" else "partial"
        if "failed" in (before["status"], after["status"]):
            report["status"] = "failed"
        ambiguous = before["head"] != after["head"] or any(
            i["reason"] == "changed_during_capture" for c in (before, after) for i in c["issues"])
        report["head_changed"] = before["head"] != after["head"]
        report["branch_changed"] = before["branch"] != after["branch"]
        for path in sorted(before["files"].keys() | after["files"].keys()):
            old, new = before["files"].get(path), after["files"].get(path)
            changed, unknown = [], False
            for layer in ("head", "index", "worktree"):
                a = old.get(layer, {"state": "unavailable"}) if old else {"state": "missing" if before["status"] == "complete" else "unavailable"}
                b = new.get(layer, {"state": "unavailable"}) if new else {"state": "missing" if after["status"] == "complete" else "unavailable"}
                comparable = all(v["state"] in ("text", "binary", "missing") for v in (a, b))
                if not comparable:
                    unknown = True
                elif (a.get("sha256"), a.get("mode")) != (b.get("sha256"), b.get("mode")):
                    changed.append(layer)
            prior = old and old["status"] != {"index": " ", "worktree": " "}
            if not (changed or unknown or prior):
                continue
            a = old.get("worktree", {"state": "unavailable"}) if old else {"state": "missing"}
            b = new.get("worktree", {"state": "unavailable"}) if new else {"state": "missing"}
            kind = "unknown" if unknown else "added" if a["state"] == "missing" else "deleted" if b["state"] == "missing" else "modified" if "worktree" in changed else "state_only" if changed else "unchanged"
            change = dict(change_id=str(uuid.uuid4()), task_id=task_id, path=path, kind=kind,
                          pre_existing=bool(prior), before=old, after=new, changed_layers=changed,
                          attribution="ambiguous" if unknown or ambiguous else "observed_during_run" if changed else "pre_existing",
                          completeness="partial" if unknown else "complete", interval_diff=None)
            if "worktree" in changed and all(v["state"] in ("text", "missing") for v in (a, b)):
                def lines(value):
                    return (Path(directory) / value["artifact"]).read_bytes().decode("utf-8").splitlines(keepends=True) if value["state"] == "text" else []
                patch = "".join(line if line.endswith("\n") else line + "\n\\ No newline at end of file\n"
                                for line in difflib.unified_diff(lines(a), lines(b), fromfile="before/" + path, tofile="after/" + path))
                if len(patch.encode("utf-8", "surrogatepass")) <= 1048576:
                    change["interval_diff"] = patch
                else:
                    change["completeness"] = "partial"
                    change["diff_omission"] = "diff_bytes_limit"
                    report["status"] = "partial"
            report["changes"].append(change)
        if report["status"] == "complete":
            report["no_changes"] = not (report["head_changed"] or report["branch_changed"] or any(c["changed_layers"] for c in report["changes"]))
    return report


def write_report(directory, report):
    directory = Path(directory)
    report["artifact_hashes"] = {p.relative_to(directory).as_posix(): file_hash(p)
                                  for p in directory.rglob("*") if p.is_file() and p.name != "observation.json"}
    save_json(directory / "observation.json", report)


def read_report(directory, task_id):
    directory = Path(directory)
    source = directory / "observation.json"
    if not source.exists():
        return dict(task_id=task_id, status="failed" if directory.exists() else "unavailable", no_changes=None, changes=[])
    if not source.resolve().is_relative_to(directory.resolve()):
        raise RecordConflict("Git 관측 파일 경계 불일치")
    report = json.loads(source.read_text(encoding="utf-8"))
    if (not isinstance(report, dict) or report.get("task_id") != task_id or report.get("schema_version") != 1
            or not isinstance(report.get("artifact_hashes"), dict) or not isinstance(report.get("captures"), list)
            or not isinstance(report.get("changes"), list) or report.get("status") not in ("complete", "partial", "failed")):
        raise RecordConflict("Git 관측 ID 또는 스키마 불일치")
    for relative, expected in report["artifact_hashes"].items():
        target = (directory / relative).resolve()
        if not target.is_relative_to(directory.resolve()) or not target.is_file() or file_hash(target) != expected:
            raise RecordConflict("Git 원본 누락 또는 해시 불일치")
    return report
