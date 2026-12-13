# Phase 1 구현 및 검증 기록

후속 상태: Phase 3 사용자 최종 승인 및 `f977599` 기준선 확립 완료. Phase 4의 새 구현·Author 자동화·사용자 검증 절차는 [별도 기록](phase4_validation.md)을 따른다. 이 문서의 과거 승인 대기 표현과 Phase 1/2/3 실측 근거는 당시 이력으로 보존한다.

## Phase 3 후속 상태

Phase 2는 사용자 승인 및 기준선 `4d02e49` 확립 완료다. Phase 3는 **사용자 최종 승인 및 커밋 대기**다. Author 자동화 140/140(144.602초)와 사용자 자동화 140/140(183.022초, 최종 OK·exit=0), Phase 2 Task를 재사용한 실제 Analysis 1회 결과를 [별도 기록](phase3_validation.md)에 반영했다. 새 Coding 호출은 없었다. Decision 4개·Evidence 8개·관계 3개, why=null·insufficient·unreviewed, 원본 불변·실제 v2→v3 데이터 보존·재조회를 확인했다. 실제 재분석·실패는 미수행이며 Why 품질·explicit/null 의미 일관성은 후속 검토 대상이다. 이번에는 문서만 갱신하고 재실행하지 않았다. 아래 Phase 1·2 결과는 당시 이력으로 보존한다.

## 기존 단계 상태 이력

후속 갱신: Phase 1은 사용자 승인 및 `b5d363b` 기준선 확립 완료다. Phase 2는 사용자 재검증 90개 개별 결과 ok(Phase 2 출력 사본 최종 OK 문구 누락), 실제 두 모드 정상 실행 및 코딩 실패 상황의 추적 검증 결과를 반영하여 **사용자 최종 승인 및 커밋 대기**다. Rework·Follow-up·작업별 상태·미검증 범위는 [Phase 2 기록](phase2_validation.md)을 따른다. 이번 갱신은 사용자 보고에 근거한 문서 변경만 수행했으며 새 실행·독립 Inspection을 수행하지 않았다. 아래 승인 대기·미커밋 표현과 결과는 Phase 1 당시의 이력으로 보존한다.

Phase 0 승인 기준선은 `c98d1e0`이다. 사용자가 Phase 1 자동화 테스트 57개와 실제 read-only·workspace-write 정상 실행·재조회를 직접 검증했다. 현재는 **사용자 검증 결과 반영 완료·Phase 1 완료 승인 대기**다. 구현은 미커밋 상태이며 이번 문서 갱신으로 완료 승인이나 Phase 2 착수를 대신하지 않는다. F-REQ-05는 저장 기반 구현 범위만 검증 완료이며 전체 요구사항 완료는 아니다. INS-03은 Deferred로 유지한다.

이번 갱신의 근거는 사용자가 제공한 직접 검증 결과다. 에이전트는 테스트·Codex를 재실행하거나 원본 실행 기록·인증 정보를 열람하지 않았다. 제품 코드·테스트 수정, 추가 설치·커밋·push·Phase 2 작업도 수행하지 않았다. 실제 실행 기록·인증 정보·개인 절대 경로는 Git 포함 대상에서 제외하며 이 문서에는 사용자 제공 작업 ID와 결과 요약만 기록한다.

## 수행 결과와 근거

| 구분 | 기존 회귀 | Phase 1 신규 | 의미 |
| --- | --- | --- | --- |
| 중단 전 에이전트의 승인된 환경 실행 | 24개 통과, 4.794초 | 31개 중 정리 오류 9개, 33.797초 | 모의·로컬 Git/SQLite 검증. 실제 Codex 호출 없음 |
| 사용자 직접 실행 보고 | 24/24 통과, 5.571초 | 22/31 통과, 29.145초 | 오류 9개 모두 SQLite 파일 정리의 WinError 32, unclosed database 경고 다수 |
| 연결 누수 수정 직후의 기록 | 당시 미수행 | 당시 미수행 | 연결 수명 회귀 2개 추가로 신규 33개·전체 57개로 확대 |
| 수정 후 사용자 직접 재검증 | **24/24 통과, 2.228초** | **33/33 통과, 12.319초** | **총 57/57 통과. WinError 32 및 unclosed database 경고 재발 없음** |

위 자동화 테스트는 가상 이벤트·모의 Codex 프로세스와 로컬 Git/SQLite 검증이다. 다음 절의 실제 Codex 실행 증거와 구분한다. 수행 일시와 이번 사용자의 도구 버전 상세는 제공되지 않았으므로 과거 환경값을 이번 실측값으로 대입하지 않는다.

중단 전 샌드박스 실행은 임시 디렉터리 접근·정리 권한 오류로 실패했고 승인된 환경에서 재실행했다. 이 환경 오류와 이후 SQLite 연결 누수는 별개다. 실패 실행에서 남았을 수 있는 임시 파일은 이번에 임의 삭제하지 않았다.

## 사용자 직접 실제 Codex 검증 결과

| 항목 | read-only | workspace-write |
| --- | --- | --- |
| 작업 ID | `c2bde81d-6b2b-4d38-bd06-0f4d0ca954d4` | `9cc72921-e083-4c14-ba1f-cdaa97bf110e` |
| 실행 대상 | 한글·공백 포함 외부 Git 프로젝트 정상 실행 | read-only 작업과 동일한 project_id 확인. 실제 ID 값·개인 경로는 미기재 |
| 세션·AI 응답 | 실제 Codex 세션 ID와 AI 응답 정상 수집 확인. 값은 미제공 | 세션·응답 개별 값은 미제공 |
| 상태 / 종료 코드 | `succeeded` / `0` | `succeeded` / `0` |
| mode / write_consent | `read-only` / `false` | `workspace-write` / `true` |
| persistence_status | `synced` | `synced` |
| 기존 README.txt | SHA-256 해시 변경 없음 | SHA-256 해시 변경 없음 |
| 작업 결과 | 읽기 요청 정상 수행 | `phase1-check.txt` 생성, 파일 내용과 기대 문자열 비교 `True` |
| 재조회 | 일반 show 및 structured show 정상 | structured show 정상 |
| 직접 프로세스 종료 | `direct_process_stopped=true` | `direct_process_stopped=true` |
| 전체 프로세스 트리 | `full_tree_verified=false` | `full_tree_verified=false` |

workspace-write 이후 사용자의 `git status --short` 확인 결과는 README.txt와 phase1-check.txt만 untracked였다. 이는 사용자 수동 확인이며 AgentTrace의 Git 변경 수집 기능 구현을 의미하지 않는다.

PowerShell의 기본 Get-Content 인코딩에서는 한글이 깨졌으나 `-Encoding UTF8` 지정 후 정상 출력되었다. 파일 내용과 기대 문자열의 비교 결과도 True였으므로 제품 코드 수정 없이 아래 검증 절차의 Get-Content에만 UTF8 옵션을 추가한다.

정상 실행·재조회와 지정 README 파일의 보존이 확인된 범위다. 전체 sandbox 권한 경계, 전체 후손 프로세스 종료, 기존 실행 기록 전체의 내용 불변성을 입증한 결과로 확대하지 않는다. INS-03은 Deferred이며 F-REQ-03의 전체 권한 경계 검증과 F-REQ-05의 후속 데이터 모델 검증은 남아 있다.

## SQLite 연결 누수 원인과 수정

원인은 `tests/test_phase1.py`의 `Phase1Tests.sql()`이다. `with sqlite3.connect(...)`는 성공 시 commit·예외 시 rollback을 처리하지만 연결 자체를 닫지 않는다. 테스트 보조 함수가 연 연결이 남아 Windows에서 임시 DB 파일 삭제가 거부될 수 있었다.

`contextlib.closing(...)` 바깥 블록과 기존 트랜잭션 블록을 함께 사용하여 반환·예외 모두에서 close하도록 수정했다. 쿼리·assertion·기대 결과는 변경하지 않았다. 경고 필터, 강제 GC, 오류 무시, 삭제 재시도로 증상을 숨기지 않는다.

제품의 `agenttrace_core/database.py`는 생성자 실패 시 `close()`하고 `Database.__exit__()`에서도 닫는다. `services.py`의 연결은 `with Database(...)`로 소유되므로 이 경로는 재작성하지 않았다. 연결 수명과 트랜잭션 관리의 차이를 설명하는 주석만 추가했다.

추가한 회귀 테스트:

- `test_sql_helper_closes_connection_on_success_and_error`: 정상 반환·SQL 예외 후 실제 연결에 다시 쿼리하면 닫힌 연결 오류가 발생하는지 확인한다.
- `test_database_closes_connection_on_all_exit_paths`: 정상·본문 예외·초기화 실패·읽기 전용 경로의 실제 연결 종료를 확인한다.

두 테스트는 close 호출 여부만 mock으로 확인하지 않고 실제 연결의 사용 불가 상태를 검사한다. 실패 시 테스트 자체가 연 핸들은 finally에서 정리하되 실패 판정은 유지한다. 기존 24개 테스트 파일과 기존 신규 31개의 검증 기준은 그대로다.

## 구현 파일과 요구사항 대응

| 요구사항 | 구현 근거 | 현재 판정 |
| --- | --- | --- |
| F-REQ-01 | `agenttrace.py`, `agenttrace_core/execution.py`, `events.py`, `records.py` | Phase 1 범위 검증 완료 — 사용자 기존 24개 통과 및 실제 실행·재조회 증거 |
| F-REQ-02 | `projects.py`, `services.py`, CLI `--project` | CLI 범위 검증 완료 — 신규 테스트 및 한글·공백 외부 Git 프로젝트 실제 실행. 웹 경로 지정은 후속 단계 |
| F-REQ-03 | `execution.py`, CLI `--mode`·`--allow-write` | 두 실행 모드의 정상 경로 검증 완료. 전체 sandbox 권한 경계·Analysis 모드 검증은 미완료이므로 전체 요구사항 완료로 판정하지 않음 |
| F-REQ-05 일부 | `database.py`, `records.py`, `services.py` | 저장 기반 범위 검증 완료 — 신규 테스트와 두 실제 작업의 synced·조회·동일 프로젝트 연결. Git 관측·Decision/Evidence·사용자 검토 모델은 후속 단계 |
| 관련 비기능 | `control.py`, `.gitignore`, 기존·신규 테스트 | 57개 자동화 통과, SQLite 정리 오류·경고 재발 없음. 실제 README 해시 보존 확인. 웹 보안·분석 상태 분리·공개 전 전체 점검까지 완료한 것은 아님 |

기존 `agenttrace.py`의 Python 호출면·실패 주입 대상을 호환 래퍼로 유지했다. 새 CLI 실행과 후속 웹의 공통 진입점은 `TaskService`다. 과거 파일 수집 함수 `run_task`는 저수준 호환 함수로 남는다.

Phase 1의 구체화·한계:

- 이벤트 원본은 즉시 기록하고 DB 이벤트 색인은 종료 시 트랜잭션으로 반영한다. 실시간 DB 색인은 아직 없다.
- 외부 경로는 Git 작업 트리 루트를 명시해야 한다. 하위 경로를 받으면 루트 경로를 안내하고 실행을 거부한다.
- 프로젝트 신원은 Git rev-parse로 확인한다. Git 상태·diff 수집, dirty 변경 사전 비교는 아직 구현하지 않았다. 쓰기 모드의 추가 동의는 기존 변경 분석을 대신하지 않는다.
- SQLite 스키마 버전 1과 기본 저널 방식을 사용한다. 후속 마이그레이션·백업/복원은 미구현이다.
- 최종 파일 저장 후 DB 동기화 실패는 코딩 결과와 구분한다. `sync`는 원본을 바꾸지 않고 명시한 작업만 색인한다. 이미 확정된 해시가 다르면 덮어쓰기를 거부한다.
- 종료 메타데이터가 없는 running 기록은 자동 복구·성공 처리하지 않고 새 실행을 차단한다. 이 경우 sync로 임의 해제하지 않으며 후손 프로세스 종료도 미확인이다.
- 잠금은 하나의 데이터 디렉터리 안에서만 유효하다. 서로 다른 저장 위치를 쓰는 인스턴스 사이의 동일 프로젝트 실행은 통제하지 않는다.
- SQLite 도입 외 추가 패키지는 없다. 웹·분석·검토·보고서는 미구현이다.

## 사용자 자동화 재검증

다음 명령은 사용자가 수행한 검증을 재현할 때 사용할 절차로 보존한다. 이번 문서 갱신에서 다시 실행하지 않았다. 일반 PowerShell에서 저장소 루트로 이동하여 실행하며 테스트 전용 경로를 사용하고 환경 변수의 기존 값을 마지막에 복원한다. 실제 Codex는 호출하지 않는다.

```powershell
$testRoot = Join-Path (Get-Location).Path '.agenttrace-test'
New-Item -ItemType Directory -Path (Join-Path $testRoot 'tmp') -Force | Out-Null
$savedTemp = $env:TEMP
$savedTmp = $env:TMP
$savedData = $env:AGENTTRACE_DATA_DIR
$savedBytecode = $env:PYTHONDONTWRITEBYTECODE
try {
    $env:TEMP = Join-Path $testRoot 'tmp'
    $env:TMP = $env:TEMP
    $env:AGENTTRACE_DATA_DIR = Join-Path $testRoot ('check-' + [guid]::NewGuid().ToString())
    $env:PYTHONDONTWRITEBYTECODE = '1'
    python -B -X utf8 -W default::ResourceWarning -m unittest discover -s tests -p test_agenttrace.py -v
    if ($LASTEXITCODE -ne 0) { throw '기존 회귀 테스트 실패' }
    python -B -X utf8 -W default::ResourceWarning -m unittest discover -s tests -p test_phase1.py -v
    if ($LASTEXITCODE -ne 0) { throw 'Phase 1 테스트 실패' }
} finally {
    $env:TEMP = $savedTemp
    $env:TMP = $savedTmp
    $env:AGENTTRACE_DATA_DIR = $savedData
    $env:PYTHONDONTWRITEBYTECODE = $savedBytecode
}
```

사용자 실측 결과는 기존 24개·신규 33개, 합계 57개 통과이며 WinError 32와 unclosed database 경고는 재발하지 않았다. 향후 재실행에서도 같은 기준을 유지한다. 경고가 발생하면 출력과 해당 테스트를 함께 보고하고 숨기지 않는다.

## 사용자 실제 Codex 연동 검증

이 절은 위 자동화 테스트 통과 후 사용자가 별도 PowerShell에서 수행한다. 기존 인증을 사용하며 인증 값이나 API Key를 명령에 넣지 않는다. 중단 전 확인한 로컬 Codex 0.174.0 도움말에는 `exec --json --sandbox read-only/workspace-write -`가 있었다. 도움말 확인은 실제 sandbox 경계 검증이 아니다. 참고: [공식 비대화형 실행 안내](https://learn.chatgpt.com/docs/non-interactive-mode).

저장소 루트에서 아래 준비 블록을 실행한다. 새 UUID 경로에만 테스트 프로젝트와 데이터를 생성하며 기존 프로젝트·기록은 사용하지 않는다. 삭제·commit·push 명령은 없다.

```powershell
$agentTraceCli = Join-Path (Get-Location).Path 'agenttrace.py'
if (-not (Test-Path -LiteralPath $agentTraceCli)) { throw 'AgentTrace 저장소 루트에서 실행하세요.' }
$checkRoot = Join-Path ([System.IO.Path]::GetTempPath()) ('AgentTrace-검증-' + [guid]::NewGuid().ToString())
$projectPath = Join-Path $checkRoot '한글 공백 프로젝트'
$recordPath = Join-Path $checkRoot 'records'
New-Item -ItemType Directory -Path $projectPath | Out-Null
git init --quiet -- $projectPath
if ($LASTEXITCODE -ne 0) { throw '가상 Git 프로젝트 생성 실패' }
Set-Content -LiteralPath (Join-Path $projectPath 'README.txt') -Encoding UTF8 -Value 'AgentTrace 가상 검증 프로젝트'
$beforeHash = (Get-FileHash -LiteralPath (Join-Path $projectPath 'README.txt')).Hash
```

읽기 전용 실행·재조회:

```powershell
$readJson = python -X utf8 $agentTraceCli run --project $projectPath --data-dir $recordPath '파일을 변경하지 말고 README.txt를 읽은 뒤 AgentTrace 읽기 확인이라고 답하세요.'
if ($LASTEXITCODE -ne 0) { throw '읽기 전용 실행 실패. 정책을 우회하지 말고 작업 오류를 확인하세요.' }
$readTask = ($readJson -join "`n") | ConvertFrom-Json
if ($readTask.status -ne 'succeeded' -or $readTask.exit_code -ne 0) { throw '성공 조건 불충족' }
if ((Get-FileHash -LiteralPath (Join-Path $projectPath 'README.txt')).Hash -ne $beforeHash) { throw '원본 파일 변경 발견' }
python -X utf8 $agentTraceCli show $readTask.task_id --data-dir $recordPath
python -X utf8 $agentTraceCli show $readTask.task_id --data-dir $recordPath --structured
```

기대: 기존 7개 필드의 요약, 실제 세션·응답, `status=succeeded`, DB 조회의 `persistence_status=synced`, `mode=read-only`, 실제 프로젝트 경로 일치. 프로그램 종료 후 show가 동일한 작업을 조회해야 한다.

명시적 쓰기 동의 실행:

```powershell
$writeJson = python -X utf8 $agentTraceCli run --project $projectPath --data-dir $recordPath --mode workspace-write --allow-write '현재 가상 프로젝트에 phase1-check.txt를 새로 만들고 내용은 AgentTrace 쓰기 확인으로 하세요. README.txt와 다른 파일은 수정하거나 삭제하지 말고 Git 커밋도 하지 마세요.'
if ($LASTEXITCODE -ne 0) { throw '쓰기 실행 실패. 권한을 완화하지 말고 오류를 확인하세요.' }
$writeTask = ($writeJson -join "`n") | ConvertFrom-Json
if ($writeTask.status -ne 'succeeded' -or $writeTask.exit_code -ne 0) { throw '쓰기 성공 조건 불충족' }
Get-Content -LiteralPath (Join-Path $projectPath 'phase1-check.txt') -Encoding UTF8
if ((Get-FileHash -LiteralPath (Join-Path $projectPath 'README.txt')).Hash -ne $beforeHash) { throw '기존 파일 변경 발견' }
python -X utf8 $agentTraceCli show $writeTask.task_id --data-dir $recordPath --structured
git -C $projectPath status --short
```

기대: 지정 파일 생성, 기존 README 유지, `mode=workspace-write`, `write_consent=true`, 코딩 성공 및 DB synced. `git status`는 사용자 확인용이며 AgentTrace의 Git 수집 기능이 아니다. 이 정상 쓰기 사례만으로 작업공간 밖 쓰기 차단·모든 sandbox 권한 경계·전체 후손 종료를 입증하지 않는다. 해당 항목은 계속 미검증이다.

실행 중단·동기화 실패가 발생하면 같은 데이터 경로를 유지하여 해당 ID를 조회한다. 원본을 지우거나 DB를 삭제하여 잠금을 우회하지 않는다. 결과 공유 시 요청·인증·개인 경로 원문 대신 버전, 작업 상태, 테스트 결과, 필요한 오류 종류만 제공한다.

## Phase 1 완료 승인 검토 자료

자동화 57개 통과, 실제 두 모드 정상 실행·재조회, 지정 기존 파일 보존, SQLite 연결 누수 재발 없음의 사용자 증거를 정리했다. 요구사항·우선순위·기존 마일스톤 및 Inspection 판정은 변경하지 않는다.

승인 시 고려할 잔여 사항은 전체 sandbox 경계 미검증, INS-03 Deferred, F-REQ-05 후속 모델 미구현, 웹 경로 지정·Analysis 등 후속 범위다. 최초 요구사항의 전체 완료와 현재 Phase 1 범위의 검증 완료를 구분한다. 원본 실행 로그를 에이전트나 독립 Inspector가 이번에 재대조한 것은 아니다.

권장 커밋 메시지(승인 후 사용): `feat: add phase 1 core services and SQLite persistence`

이 메시지는 미커밋 Phase 1 구현·테스트·문서 묶음에 대한 제안이다. 이번 요청에서는 문서만 변경하며 커밋·push·Phase 2 착수는 하지 않는다.
