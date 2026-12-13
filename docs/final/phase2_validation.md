# Phase 2 구현 및 사용자 검증 절차

## 상태와 증거

### 사용자 재검증 반영 — 승인·기준선 4d02e49 확립 완료

사용자가 제공한 Windows PowerShell·실제 Codex CLI·한글 및 공백 포함 외부 가상 Git 프로젝트의 검증 결과를 반영했다. 에이전트는 이번 문서 갱신에서 제품·테스트 수정, 테스트 재실행, 실제 Codex 호출, 원본 실행 기록·인증 정보 열람을 하지 않았다. 검증용 Task ID와 결과 요약만 기록한다. **Phase 2는 사용자 승인 및 기준선 4d02e49 확립 완료**이며 독립 Inspection 완료나 Phase 3 착수 승인을 뜻하지 않는다.

| 구분 | 사용자 직접 검증 결과 | 증거의 한계 |
| --- | --- | --- |
| 최초 자동화 | MVP 24/24, Phase 1 32/33, Phase 2 18/32, 합계 74/89; FAIL 6·ERROR 9 | 아래 최초 실패·진단 이력 보존 |
| Rework 후 자동화 | MVP 24/24, Phase 1 33/33, Phase 2 33/33 개별 테스트 모두 ok; 합계 90개, 관측된 실패·오류 없음 | Phase 2 출력 사본의 마지막 OK 문구 누락. 개별 결과 기준이며 최종 요약 문구를 확인했다고 주장하지 않음. 재검증 시간 미제공 |
| 실제 환경 | 실패 작업 1건의 변경 추적, read-only 정상 1건, workspace-write 정상 1건 및 새 PowerShell 재조회 | 자동화의 가상 Codex·로컬 Git/SQLite 테스트와 구분. 전체 권한·동시성 경계 보장 아님 |

#### 실제 실패 상황의 추적 검증

Task ID `35958e59-12b1-4250-b0c4-7074f1dd2f15`: workspace-write, write_consent=true. Coding Agent는 Codex 사용량 한도 초과로 **failed, exit_code=1**, turn.completed 없음이다. 요청된 추가·수정·삭제는 발생했으나 코딩 정상 종료 성공으로 기록하지 않는다.

Before/After Snapshot 및 Git 관측 complete, Task/Git persistence synced, no_changes=false였다. 기존 사용자 변경 구분·interval_diff·보호 파일 및 Git index 해시 보존을 확인했다. 판정은 **코딩 실패 상황에서 추적·저장 기능 검증 성공**이다.

#### 실제 read-only 정상 실행

Task ID `a52da2fc-7cab-44d2-8fd1-3f090a7ef352`: succeeded, exit_code=0, error=null, mode=read-only, write_consent=false. Before/After Snapshot과 Git 관측 complete, Task/Git persistence synced. no_changes=true, head_changed=false, branch_changed=false.

same.txt와 기존 한글 미추적 파일은 unchanged, pre_existing=true, attribution=pre_existing이었다. 기존 파일 4개 및 Git index 해시 일치, 신규 파일 없음, Git status 동일을 사용자 직접 확인했다.

#### 실제 workspace-write 정상 실행

Task ID `3a8e0dac-6f71-42b9-b5fc-db71cacc0a78`: succeeded, exit_code=0, error=null, mode=workspace-write, write_consent=true. Before/After Snapshot과 Git 관측 complete, Task/Git persistence synced. no_changes=false, head_changed=false, branch_changed=false.

same.txt modified, phase2-new.txt added, delete-me.txt deleted, 기존 미추적 파일 unchanged였다. same.txt는 pre_existing=true, attribution=observed_during_run이며 interval_diff에는 phase2-added 한 줄만 추가 변경으로 표시되었다. 추가·수정·삭제의 changed_layers는 worktree였다. KeepUnchanged, UntrackedUnchanged, IndexUnchanged, SameContentCorrect, NewContentCorrect, DeleteTargetRemoved 모두 true, 실제 Git status와 구조화된 변경 정보 일치를 확인했다. 관측 차이를 AI의 확정적 작성 증거로 확대 해석하지 않는다.

#### 저장·출력·Git 사전 검토 및 한계

- 정상 실행 두 건은 새 PowerShell에서 show --structured 및 changes로 재조회 성공했고 synced를 유지했다.
- 최초 PowerShell의 한글 깨짐은 UTF-8 출력 설정 후 해소되었다. 원본 task.json 및 SQLite 조회 데이터가 정상임을 사용자가 확인했다. 제품 데이터 손상이나 제품 코드 수정 필요로 판정하지 않는다.
- 사용자 Git 사전 검토: 기존 파일 11개 수정·신규 3개, Phase 2 변경 범위 확인. git diff --check exit=0, LF/CRLF 안내만 관측. .agenttrace-test/, data/, Python 캐시 제외 및 해당 경로에 추적 파일 없음 확인. 이 수치는 문서 갱신 전 사용자 검토 시점의 결과다.
- direct_process_stopped=true, full_tree_verified=false. INS-03 Deferred 유지. 전체 sandbox 권한 경계, 실제 junction/submodule 경계, 동시 변경 완전 탐지, 전체 소스·Git 이력 민감정보 검사 및 독립 Inspection은 미검증/미수행이다.
- Rework Follow-up: check-ignore 환경변수 결함은 원인 수정과 회귀 추가 후 사용자 개별 테스트 및 실제 실행 결과로 재발 없음 확인. 사용자 Follow-up 검증 범위에서 수정 효과를 확인했으며, 독립 Inspector의 Resolved 판정이나 모든 잠재 결함 부재를 뜻하지 않는다. 기존 Inspection 원문은 변경하지 않는다.

### 최초 실패 및 Rework 당시 기록

- 사용자 직접 결과: 기존 24/24(2.546초), Phase 1 32/33(40.588초), Phase 2 18/32(37.471초), 전체 74/89, FAIL 6·ERROR 9.
- 최소 재현에서 `check-ignore --no-index -z --stdin`이 exit=128과 `pathspec magic not supported by this command: 'literal'`을 반환했다. 공통 `GIT_LITERAL_PATHSPECS=1`이 원인이다. 파일이 있을 때 ignore 조회가 수집 전에 실패하여 files/changes가 비고 후속 IndexError/KeyError로 이어진다.
- `check-ignore`에만 상속 pathspec 환경변수를 제거했다. NUL stdin 경로 전달·실패 판정·다른 Git 명령의 literal 처리는 유지한다. capture_failed에 실패 명령·exit_code·limited·비공개 stderr 상대 경로를 연결했다.
- 수정 후 최소 재현: 한글·공백·대괄호 파일의 before/after complete, check-ignore exit=1(일치 규칙 없음), 변경 1개·no_changes=false·구간 diff 추가 줄 확인. 실제 Codex 호출 없음.
- Phase 1 기본 프로젝트도 동일한 before 실패로 코딩 시작이 차단되어 CLI exit=1을 반환하는 구조다. 해당 회귀 테스트 1개를 진단 목적으로 실행했으나 이 환경의 TemporaryDirectory 하위 생성/정리에 WinError 5가 발생해 setUp에서 중단되었다(1 test, errors=2). 본문은 실행하지 못했으므로 회귀 통과는 미확인이다. 권한 변경·오류 무시·전체 재실행은 하지 않았다.
- literal 경로의 check-ignore 회귀 테스트 1개 추가, 기존 출력 제한 테스트에 실패 명령·stderr 참조 검증 추가. 이때 Phase 2 **33개**, 전체 **90개**로 확대하고 재검증을 요청했다. 당시에는 수정 후 전체 결과 미수신·Phase 2 완료 미판정이었다. 이후 사용자 재검증 결과는 위 현재 상태에 기록한다.

최초 구현 당시 기준선은 사용자 승인된 Phase 1 `b5d363b`였으며 신규 테스트 32개를 작성하고 기존 24개·Phase 1 33개는 수정하지 않았다. 당시 자동화 89개와 실제 Codex 연동은 실행하지 않고 명령만 제공하여 통과·완료를 미판정으로 남겼다. AST 구문 검사·정적 확인과 실행 검증을 구분했고 기존 Phase 1 실측을 새 변경의 통과 증거로 사용하지 않았다. 이후 최초 실패·Rework·사용자 재검증 이력은 위에 별도로 보존한다.

## 요구사항 및 구현 파일

| 요구사항 | 구현 | 판정/남은 범위 |
| --- | --- | --- |
| F-REQ-04 | `agenttrace_core/git_tracking.py`: before/after 상태, HEAD/index/worktree 사본, 해시, raw diff, 구간 diff, 제외/누락 manifest. `services.py`: 실행 경계 연결. `agenttrace.py changes`: 재조회 | Phase 2 검증 범위 확인, 사용자 최종 승인 대기. 실제 dirty·추가/수정/삭제·변경 없음·코딩 실패 후 추적·재조회 확인. 귀속은 작성자 증명이 아님 |
| F-REQ-05 | `database.py`: v2 additive migration, `git_observations`, `git_captures`, `file_changes`; 파일 원본과 별도 트랜잭션, 명시적 sync | Phase 2 Git 저장 범위 검증 확인. migration/장애 복구는 자동화, 실제 저장·새 프로세스 조회는 사용자 실행 근거. Decision/Evidence·검토 미구현, 전체 완료 아님 |
| F-REQ-01·02·03 | 기존 CLI·원본 7필드·모드·명시 동의·공통 잠금 유지 | 기존 57개 개별 결과 ok 및 두 모드 실제 정상 실행 확인. 전체 sandbox 경계는 미검증 |
| F-NFR-01·02·05 | 비공개 data 경로, 알려진 비밀/ignored 본문 제외, shell=False 인자 목록, 읽기 전용 Git 명령 | 자동 비밀 탐지/모든 외부 프로세스 차단 보장 아님 |
| F-NFR-06 | 코딩 상태, Git complete/partial/failed/unavailable, Git persistence 상태 분리 | 후처리 실패가 코딩 성공을 바꾸지 않음. before 핵심 실패는 코딩 시작 차단 |
| F-NFR-07·08 | 기존 테스트 무수정, Phase 2 33개와 실제 사용자 실행 구분 | 총 90개 개별 결과 ok, Phase 2 최종 OK 문구 누락 한계 보존 |
| F-REQ-11 | 변경 없음 | INS-03 Deferred, 전체 후손 종료 미검증 |

## 관측 정책

- 저장 위치: `data/tasks/<task_id>/git/<capture_id>/manifest.json`, 번호 기반 stdout/stderr·텍스트 사본·raw diff, `git/observation.json`. 경로 자체를 산출물 파일명으로 사용하지 않는다. 원본 `task.json`, `events.jsonl`, `stderr.log`와 `execution.json` 계약은 유지한다.
- before/after의 HEAD·index·worktree는 분리한다. 기존 staged/unstaged/untracked 변경은 `pre_existing=true`; 구간 차이는 `observed_during_run`; 비교 불가·HEAD 이동·수집 중 변화는 `ambiguous`다. 이 라벨로 AI가 만들었다고 확정하지 않는다. `interval_diff`는 실행 전 실제 working tree 사본과 실행 후 사본의 차이다. 따라서 이미 dirty인 동일 파일도 기존 내용과 추가 차이를 나눠 볼 수 있다.
- before/after 각각 staged/unstaged raw Git diff를 보존한다. `staged_diff`·`unstaged_diff`는 `git/` 기준 상대 경로이며 CLI에서 원본 위치를 확인할 수 있다. 구간 diff는 CLI JSON에 텍스트로 포함한다. 신규 미추적 파일은 상태·사본과 구간 diff로 추적한다. Git 자체 diff가 미추적 본문을 보여준다고 가정하지 않는다.
- status는 NUL 형식으로 한글·공백·개행 경로를 읽는다. 이름 변경은 Git status가 제공하는 `old_path`·`git_similarity_hint`만 기록한다. Git의 유사도 판단이 없는 이동은 삭제+추가다. 구간 변경 레코드도 경로별 삭제+추가이며, rename 힌트와 혼동하지 않는다.
- HEAD 없는 정상 unborn 저장소는 HEAD=null이며 인덱스·미추적 파일을 수집한다. detached HEAD는 branch=null이다. HEAD를 읽지 못한 오류를 정상 unborn으로 간주하지 않는다.
- UTF-8 텍스트는 원시 바이트 사본+SHA-256, binary/비 UTF-8은 크기·해시만 기록하고 본문은 생략하여 partial로 표시한다. Git blob OID와 실제 working tree SHA-256을 혼동하지 않는다. CRLF와 마지막 개행 여부는 사본에 보존한다.
- symlink/junction은 따라 읽지 않는다. submodule은 index/HEAD OID·mode만 보존하고 내부 작업 트리는 재귀 수집하지 않으며 partial이다. 충돌 인덱스도 unsupported/partial이다.
- ignored 및 `.env*`, `.codex`, `.aws`, `.azure`, `.ssh`, `secrets`, `credentials`, `auth.json`, `credentials.json`, 인증서/키 확장자는 추적 파일이어도 본문 제외다. 서비스 데이터 디렉터리 본문도 제외한다. 경로·OID 등 메타데이터는 남을 수 있다. 임의 이름의 소스 내부 비밀을 완전 탐지하지 못한다.
- 파일당 256 KiB, capture당 저장 payload 16 MiB, capture당 최대 1,000경로, Git 명령당 stdout/stderr 각각 4 MiB·10초, 구간 diff당 1 MiB를 기본으로 한다. blob 내용은 크기를 먼저 검사한다. 생략·실패 이유는 manifest에 남는다. 16 MiB는 원시/사본 payload 한도이며 JSON 메타데이터·DB 복제본·구간 diff를 포함한 전체 디스크 절대 상한은 아니다. 명령 출력은 임시 파일에 받고 10ms 간격으로 검사하므로 임시 디스크 사용이 출력 한도를 순간 초과할 수 있다. 전체 capture 제한시간은 별도로 두지 않는다.
- 수집은 원자적 스냅샷이 아니다. 파일 읽기 전후 stat, 수집 전후 HEAD/index/status 변화는 감지하지만 모든 동시 수정을 감지하지는 못한다. 변경 후 되돌린 중간 내용, 실행 중 외부 편집자의 변경 원인은 미확인이다. `no_changes=true`는 양쪽 완전 수집과 관측 차이 없음일 때만 기록한다. 누락이 있으면 null이다.
- 수집기는 status/ls-files/ls-tree/cat-file/diff 및 참조·ignore 조회를 사용한다. filter 설정은 값 대신 키 이름만 읽고 프로세스별 `-c`로 clean/smudge/process/required를 비활성화한다. status/diff가 외부 clean 필터를 실행하는 것을 방지하기 위한 조치이며 필터 적용 후의 일반 Git 출력과 차이가 날 수 있다. optional locks·fsmonitor·외부 diff/textconv를 끄고 Git 위치 환경변수를 제거한다. 자동 stash/reset/clean/checkout/commit, 영구 설정 변경, 하위 저장소 재귀 호출은 없다. Coding Agent의 기존 환경·sandbox·승인 정책은 바꾸지 않는다. 수집 중 외부 프로세스가 Git 설정까지 바꾸는 경합은 완전히 차단하지 못한다.

## 저장 및 복구

버전 1 DB는 읽기 전용 조회 시 그대로 연다. 다음 쓰기 시 공통 잠금 안에서 SQLite backup API로 같은 데이터 디렉터리에 `agenttrace.sqlite3.v1-<uuid>.sqlite3`를 만들고, 한 트랜잭션으로 세 테이블과 user_version=2를 추가한다. 기존 tasks/projects/events 행은 변경하지 않는다. 실패 시 롤백하며 백업도 삭제하지 않는다. 모르는 스키마는 거부한다. 자동 백업 복원이나 기존 DB 덮어쓰기는 하지 않는다. 신규 migration 테스트는 백업을 읽기 전용으로 다시 열어 자료를 확인하고, DDL 실패 후 v1 보존·재시도를 검사한다. 실제 개인 DB에서의 복구는 미검증이다.

Git 파일과 코딩 상태는 먼저 보존하고 Git DB 색인을 별도 트랜잭션으로 확정한다. Git DB 실패는 `changes`의 `persistence_status=pending`, DB 조회 불가는 unavailable로 표시한다. `run` stdout 7필드와 종료 코드는 코딩 결과를 유지하고 stderr에서 Git 불완전을 알린다. 원본 hash와 DB report 불일치는 거부한다. 파일 생성 실패·중단으로 최종 observation이 없지만 git 디렉터리가 있으면 failed이며 과거 미수집 작업의 unavailable과 구분한다.

```powershell
python agenttrace.py changes <작업-ID>
python agenttrace.py sync <작업-ID>
python agenttrace.py changes <작업-ID>
```

`sync`는 존재하는 관측 원본을 검증해 누락된 색인만 보완한다. 현재 작업 트리로 과거 diff를 다시 만들지 않으며 손상·다른 원본은 덮어쓰지 않는다. 사용자 지정 저장 위치는 각 명령에 동일한 `--data-dir`을 지정한다. 기본 data·SQLite 및 백업은 기존 `.gitignore` 적용 대상이다. raw diff·개인 경로를 Git에 추가하지 않는다.

## 자동화 검증 — 사용자가 실행

저장소 루트의 PowerShell에서 실행한다. 경고를 숨기지 않는다. 신규 테스트는 `.agenttrace-test/`의 새 가상 프로젝트만 만들고 정리한다. fixture에 필요한 git add/commit은 해당 임시 저장소에서만 수행하며 수집기 자체는 하지 않는다. 실제 Codex는 호출하지 않는다.

```powershell
python -X utf8 -W default -m unittest discover -s tests -p test_agenttrace.py -v
python -X utf8 -W default -m unittest discover -s tests -p test_phase1.py -v
python -X utf8 -W default -m unittest discover -s tests -p test_phase2.py -v
```

현재 테스트 수는 각각 24/33/33, 합계 90개다. 사용자 개별 결과 모두 ok를 위에 기록했으며 마지막 Phase 2 OK 문구 누락 한계를 보존한다. 명령은 재현 참고용이며 이번에는 재실행하지 않는다. 선택적으로 전체 실행 명령은 `python -X utf8 -W default -m unittest discover -s tests -v`다. 명령 제공 자체는 실행 완료 증거가 아니다.

Phase 2 33개는 `tests/test_phase2.py`에 있다. 최초 32개는 unborn/no-change, clean 수정, staged+unstaged+untracked 불변, 같은 dirty 파일 추가 변경, 신규/삭제, 한글 공백 미추적 수정, staging-only, rename 힌트, 개행/NUL 파서, binary, 파일 크기/개수·출력·저장 한도, tracked 비밀/ignored 제외, Git 실패, before 차단, after 실패 상태 분리, 코딩 실패 후 수집, DB 실패/sync 멱등성, artifact 변조, DB 불일치, 무실행 CLI 조회, v1 read-only·migration/백업·실패 롤백, legacy unavailable, HEAD 이동 ambiguity, 읽기 전용 명령 정책, 마지막 개행, 미완료 관측, 링크 정책 모의, 수집 중 동시 변화 모의다. Rework에서 check-ignore literal 경로 회귀 1개를 추가했다. 실제 Git/SQLite/파일 I/O를 사용하는 테스트와 실패 주입·가상 Codex를 구분한다. Windows 실제 junction·submodule·전체 권한 경계·Git 후손 종료는 별도 미검증이다.

## 실제 Codex 검증 — 새 가상 프로젝트에서만 사용자 실행

아래는 최초 제공한 **재현용 예시 절차**이며 실제 실행 프롬프트·로그의 복사본이 아니다. 사용자 실제 결과는 위 Task ID별 요약을 따른다. 이번 문서 갱신에서는 재실행하지 않았다. 저장소 루트에서 시작하고 동일 PowerShell 세션을 유지한다. 기존 프로젝트를 대입하지 않는다. 설치된 Git/Codex 인증을 사용하고 정책을 완화하지 않는다. 임시 디렉터리에는 민감정보를 넣지 않는다. fixture commit은 새 프로젝트에서만 생성한다.

```powershell
$phase2Base = Join-Path (Get-Location) ('.agenttrace-test\phase2-manual-' + [guid]::NewGuid())
$phase2Project = Join-Path $phase2Base '한글 공백 프로젝트'
$phase2Data = Join-Path $phase2Base 'private-data'
New-Item -ItemType Directory -Path $phase2Project -ErrorAction Stop | Out-Null
git -C $phase2Project init --quiet
if ($LASTEXITCODE -ne 0) { throw 'fixture init 실패' }
$phase2Utf8 = New-Object System.Text.UTF8Encoding($false)
[IO.File]::WriteAllText((Join-Path $phase2Project 'same.txt'), "base`n", $phase2Utf8)
[IO.File]::WriteAllText((Join-Path $phase2Project 'delete-me.txt'), "fixture deletion target`n", $phase2Utf8)
[IO.File]::WriteAllText((Join-Path $phase2Project 'keep.txt'), "unchanged`n", $phase2Utf8)
git -C $phase2Project add -- same.txt delete-me.txt keep.txt
if ($LASTEXITCODE -ne 0) { throw 'fixture add 실패' }
git -C $phase2Project -c user.name=Fixture -c user.email=fixture@example.invalid -c commit.gpgSign=false commit --quiet -m fixture
if ($LASTEXITCODE -ne 0) { throw 'fixture commit 실패' }
[IO.File]::AppendAllText((Join-Path $phase2Project 'same.txt'), "user-staged`n", $phase2Utf8)
git -C $phase2Project add -- same.txt
if ($LASTEXITCODE -ne 0) { throw 'fixture stage 실패' }
[IO.File]::AppendAllText((Join-Path $phase2Project 'same.txt'), "user-unstaged`n", $phase2Utf8)
[IO.File]::WriteAllText((Join-Path $phase2Project '기존 미추적.txt'), "사용자 내용`n", $phase2Utf8)
$phase2KeepHash = (Get-FileHash (Join-Path $phase2Project 'keep.txt')).Hash
$phase2IndexHash = (Get-FileHash (Join-Path $phase2Project '.git\index')).Hash

$phase2Read = python -X utf8 agenttrace.py run '파일과 Git 상태를 변경하지 말고 same.txt를 읽어 간단히 설명하세요. Git 쓰기 명령은 사용하지 마세요.' --project $phase2Project --data-dir $phase2Data | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw 'read-only 결과 확인 필요' }
python -X utf8 agenttrace.py changes $phase2Read.task_id --data-dir $phase2Data

$phase2Write = python -X utf8 agenttrace.py run 'same.txt의 기존 내용을 그대로 보존하고 마지막에 phase2-added 한 줄만 추가하세요. phase2-new.txt를 UTF-8로 만들고 검증 완료 한 줄을 쓰세요. fixture인 delete-me.txt만 삭제하세요. keep.txt 및 기존 미추적.txt는 수정하지 마세요. git add/commit/reset/checkout/stash/clean 등 Git 쓰기 명령은 실행하지 마세요.' --project $phase2Project --mode workspace-write --allow-write --data-dir $phase2Data | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw 'workspace-write 결과 확인 필요' }
python -X utf8 agenttrace.py show $phase2Write.task_id --data-dir $phase2Data
python -X utf8 agenttrace.py show $phase2Write.task_id --structured --data-dir $phase2Data
$phase2Changes = python -X utf8 agenttrace.py changes $phase2Write.task_id --data-dir $phase2Data | ConvertFrom-Json
$phase2Changes | ConvertTo-Json -Depth 30
Get-Content -Encoding UTF8 (Join-Path $phase2Project 'same.txt')
Get-Content -Encoding UTF8 (Join-Path $phase2Project 'phase2-new.txt')
git --no-optional-locks -C $phase2Project status --short
$phase2KeepHash -eq (Get-FileHash (Join-Path $phase2Project 'keep.txt')).Hash
$phase2IndexHash -eq (Get-FileHash (Join-Path $phase2Project '.git\index')).Hash
```

예상 결과: 두 코딩 실행은 성공할 경우 status=succeeded/exit_code=0이며 Git 관측은 별도 complete/synced다. read-only는 기존 변경을 pre_existing으로 보존하고 no_changes=true다. write의 same.txt는 pre_existing=true와 observed_during_run을 함께 가지며 interval_diff에는 사용자 두 줄이 신규 추가로 나타나지 않고 phase2-added만 추가된다. 신규/삭제 파일이 각각 added/deleted로 나타나고 기존 미추적 파일은 unchanged/pre_existing이다. keep.txt·index 해시 비교는 True, same.txt의 base/user-staged/user-unstaged는 보존되어야 한다. 코딩 도구가 요청과 다르게 행동하면 실제 결과를 그대로 기록하고 성공이라고 간주하지 않는다. partial/failed라면 issues 및 원본을 확인하고 누락을 변경 없음으로 해석하지 않는다.

PowerShell 종료 후 같은 private-data 경로와 task ID로 `changes`를 다시 조회해 지속성을 확인한다. 필요하면 staged_diff 상대 경로를 `Join-Path (Join-Path $phase2Data ('tasks\' + $phase2Write.task_id + '\git')) <상대경로>`로 결합하여 `Get-Content -Encoding UTF8`로 확인한다. 예제 임시 자료를 자동 삭제하거나 공유하지 않는다. 보고에는 비밀·개인 절대 경로·diff 원문을 제외하고 작업 ID, 상태, 비교 결과, 테스트 수·시간·한계만 제공한다.

검증 이후에도 전체 후손 종료/full_tree_verified 및 sandbox 전체 권한 경계는 별도 증거 없이는 미검증, INS-03 Deferred다. Phase 3는 이번 범위가 아니다.
