# AgentTrace

AgentTrace는 Codex CLI를 활용한 AI 코딩 과정에서 사용자 요청, AI 작업 기록, 기술적 의사결정, 근거 및 코드 변경 이력을 연결하여 추적성을 제공하는 소프트웨어다.

## 현재 상태: Phase 4 완료 · 사용자 재검증 반영

Phase 3는 사용자 최종 승인 및 기준선 `f977599` 확립 완료다. Phase 4는 Task 중심 로컬 웹, 분석 Preview/전송 동의, Decision/Evidence 조회, 승인·수정·거절·이력, 검색/상태 필터를 구현했다. **사용자 실제 검증·Rework 재검증 및 완료 요청에 따라 Phase 4 완료, 동의 UI 결함 Closed로 기록한다.** 새로고침 보존과 별도로 서버 재시작 후 기존 Task/Decision 검토 상태 보존도 사용자 PASS다. 사용자가 28개 변경 파일을 커밋한 Phase 4 기준선은 `b63a9f4`이며 Phase 5는 착수하지 않았다. 아래 이전 단계의 승인 대기·미구현 표현은 당시 이력이다.

사용자 자동화는 186/187(196.812초·exit=1)로 Phase 2 최종 파일 교체 WinError 5가 보고되었다. Author 단독/30회 반복에서 자연 재현되지 않았지만 원인은 미확정이며 해결로 간주하지 않는다. 저장 로직과 기존 테스트를 유지하고 경계 검증 3개를 추가했으며, 이번 UI 통합 검사 1개를 더해 전체 191개다. [오류 분석·Author 재검증·사용자 재검증 절차](docs/final/phase4_validation.md)를 확인한다.

저장 오류 조사 재개 당시 Author 전체 자동화는 **190/190, 141.128초, OK·exit=0**이었다. 실제 Codex 호출은 없었고 Starlette TestClient의 HTTPX deprecation 경고는 별도로 남았다. 이후 사용자 실제 웹 검증과 UI Rework 결과는 Phase 4 기록을 따른다.

UI Rework 후 Author 전체 **191/191, 147.753초, OK·exit=0**. 신규 통합 검사 1개에 프런트엔드 모의 DOM 시나리오 16개가 포함된다. 실제 브라우저 표시·키보드 검증과 구분한다.

사용자 독립 재검증은 **191/191 PASS, 167.992초, exit=0, Node.js v24.11.0**이며 신규 UI 검사도 통과했다. 기존 Starlette 경고는 발생했다. 실제 브라우저에서 workspace-write 미동의 비활성·사유 표시, 동의 선택/해제, Analysis 전송 동의별 버튼 갱신을 확인했다. **5분 만료·Offline 오류·세부 복구의 수동 검증은 제출 일정상 생략했고 자동 회귀 범위에서만 검증했다.** 이번 완료 문서화에서 전체 테스트를 반복하지 않았다.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-web.txt
.\.venv\Scripts\python.exe -X utf8 agenttrace_web.py --data-dir '<기존 비공개 데이터 폴더>' --port 8765
```

`http://127.0.0.1:8765`를 열고 터미널의 일회성 로그인 코드를 입력한다. 코드(10분/1회)는 URL·문서·Git에 넣지 않는다. 서버는 localhost 전용이며 외부 공개 옵션을 제공하지 않는다. 이미 준비한 .venv는 재생성할 필요가 없다. 기존 CLI는 웹 의존성 없이 계속 사용할 수 있다.

Task History → Task Detail에서 기존 Phase 3 Task/Analysis를 조회하고, 실제 Agent 호출 없이 검토·검색·재시작 검증부터 수행할 수 있다. 최초 검토 저장은 SQLite v3를 백업하고 v4로 확장한다. What/Why/How 사용자 수정과 AI 원본을 분리하고 모든 검토 이력을 보존한다. 수정은 edited이며 별도 승인 전 approved가 아니다. 사용자의 승인이나 Why 추가는 원본 insufficient/추론 분류를 변경하지 않는다.

New Task는 프로젝트·기존 변경 확인 후 실행한다. read-only가 기본이며 workspace-write는 해당 작업에 별도 동의해야 한다. 분석도 선별 입력·제외 자료·해시 확인과 전송 동의가 필요하다. 조건 미충족 시 버튼 옆 사유를 표시하고 실행을 비활성화한다. 오류는 폼 근처에 표시하며 사전 확인/입력 변경 시 동의를 다시 요구한다. 실행 버튼은 실제 Codex 사용량을 소모할 수 있다. 브라우저 종료는 실행 취소가 아니며 웹 취소 기능은 미구현이다.

```powershell
# 자동화 검증: 실제 Codex 호출 없음
# UI 회귀 검사는 Node.js 18 이상 필요 (웹/CLI 실행에는 불필요)
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe -B -X utf8 -W default -m unittest discover -s tests -v
# 서버 없이 동일 기록 조회
python -X utf8 agenttrace.py tasks --query '검색어' --review-status unreviewed --data-dir '<동일 데이터 폴더>'
python -X utf8 agenttrace.py reviews <Analysis-ID> <Decision-ID> --data-dir '<동일 데이터 폴더>'
```

[Phase 4 구현·API·저장·자동화 및 브라우저 검증 절차](docs/final/phase4_validation.md)를 따른다. 미검증: 위 생략된 실제 브라우저 수동 항목, 전체 sandbox·후손 종료·Prompt Injection 완전 방어, 독립 Inspection 등 기존 한계. INS-03 Deferred 및 Phase 5 Why 품질 후속 검토를 유지한다. 커밋·push는 수행하지 않는다.

## 이전 단계 검증 이력

Phase 1은 사용자 승인 및 기준선 커밋 `b5d363b`가 완료되었다. 사용자가 기존 24/24(2.228초)·신규 33/33(12.319초), 총 57개 자동화 테스트 통과와 SQLite 정리 오류·경고 재발 없음을 확인했다. 이 모의·로컬 통합 검증과 별도로 한글·공백 포함 외부 Git 프로젝트에서 실제 read-only·workspace-write 실행, SQLite synced 및 재조회, 기존 README.txt 해시 보존을 확인했다. [Phase 1 검증 기록](docs/final/validation.md)에 증거와 범위를 보존한다.

Phase 2는 사용자 승인 및 기준선 `4d02e49` 확립 완료다. 사용자가 총 90개 개별 테스트 결과 ok를 확인했으며 Phase 2 사본의 마지막 OK 문구는 누락되어 개별 결과 기준으로 기록한다. 실제 read-only·workspace-write 정상 실행, 별도 코딩 실패 상황의 변경 추적 및 새 PowerShell 재조회도 확인했다. `python agenttrace.py changes <작업-ID>`로 기존 변경·구간 차이·diff·누락 사유·독립 저장 상태를 조회한다. 기존 run/show/sync 계약은 유지하며 과거 미수집 작업의 Git 변경은 unavailable이다. v1 DB는 다음 쓰기 시 백업 후 v2로 확장하고 읽기만으로는 변환하지 않는다.

[Phase 2 검증 기록·정책·절차](docs/final/phase2_validation.md)에 사용자 실측과 Rework·Follow-up을 기록한다. 이번 문서 갱신에서 에이전트는 테스트·실제 Codex를 재실행하지 않았다. 관측 차이는 AI 작성 증거가 아니며 바이너리·용량 제한·제외 파일은 불완전 수집으로 표시한다. 기본 `data/`와 `.agenttrace-test/`는 Git 제외 대상이다. 임의 `--data-dir`을 저장소 안에 지정하면 해당 경로도 별도로 제외해야 한다. 전체 소스·Git 이력 민감정보 검사 및 독립 Inspection은 미수행이다. 민감한 diff·DB·로그를 공개하지 않는다.

Windows PowerShell에서 한글 출력이 깨지면 현재 세션의 UTF-8 출력 설정 후 다시 조회한다. 사용자 검증에서는 이 설정으로 표시 문제가 해소되었고 원본 task.json 및 SQLite 조회 데이터는 정상이었다.

```powershell
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
$OutputEncoding = [Console]::OutputEncoding
```

파일 직접 확인에는 `Get-Content -Encoding UTF8`을 사용한다. 표시 문제를 이유로 원본 실행 기록을 변환하거나 덮어쓰지 않는다.

전체 sandbox 권한 경계·전체 후손 종료는 미검증이며 INS-03은 Deferred다. F-REQ-05 전체 완료는 아니다. 한글 파일은 `Get-Content -Encoding UTF8`로 확인한다. 아래 첫 마일스톤 설명과 검증 결과는 당시 이력으로 보존한다.

6주 개발 계획의 첫 마일스톤은 구현, 검증, 독립 Inspection, Rework 및 Follow-up을 완료했다. 기존 완료 기준 4개를 충족했으며, 사용자는 INS-03을 후속 검증 항목으로 남기고 첫 마일스톤의 개발 및 Inspection을 종료하기로 결정했다. 이는 AgentTrace 전체 프로젝트의 완료를 의미하지 않는다.

[독립 Follow-up 보고서](docs/inspection/followup_report.md)의 최종 판정은 INS-01(Major)·INS-02(Minor) **Resolved**, INS-03(Observation) **Deferred**다. 검토한 Rework 범위 내 신규 결함은 0건이다. 초기 설계는 `0a6e754`, 최초 구현·Inspection 대상은 `f8a8f8d`, Rework·Follow-up 대상은 `a13a064`다.

초기 단위 테스트 20개 통과와 Rework 이후 24개 통과(Author 2.300초, 사용자 2.415초), 사용자 실제 Codex 실행·종료 후 재조회 결과를 [검증 기록](docs/validation.md)에 보존한다. Inspector는 전체 unittest와 실제 Codex 요청을 직접 재실행하지 않았다. 전체 하위 프로세스 종료 미확인, 원본 로그 및 기존 작업 파일 전체 내용·해시 미대조 등의 한계도 유지한다.

## Phase 3 분석 사용법

Phase 2는 승인 및 `4d02e49` 기준선 확립 완료다. Phase 3는 **사용자 최종 승인 및 커밋 대기**다. 자동화는 Author 140/140(144.602초), 사용자 140/140(183.022초, 최종 OK·exit=0)이며 회귀 결함은 발견되지 않았다. 사용자는 Phase 2 성공 Task를 재사용해 새 Coding 호출 없이 실제 Analysis 1회를 수행했다. 별도 read-only 세션, 구조·참조 검증·저장·재조회를 확인했고 Decision 4개·Evidence 8개·변경 관계 3개가 저장되었다. 모든 Decision은 why=null, insufficient, unreviewed다. 이는 명시적 이유 부족 처리 확인이며 의미적 타당성이나 Why 추출 품질 보장이 아니다. 원본·프로젝트·Git index 불변 및 실제 v2→v3 기존 35개 레코드 보존을 확인했다. 상세 증거와 후속 검토는 [Phase 3 기록](docs/final/phase3_validation.md)을 따른다. 실제 재분석·분석 실패 시나리오는 미수행이고 explicit/why=null의 의미 일관성과 복잡한 의사결정 추출 품질은 Phase 5 Inspection 검토 대상이다.

```powershell
python -X utf8 agenttrace.py analyze <Task-ID> --preview
python -X utf8 agenttrace.py analyze <Task-ID> --allow-analysis --input-hash <확인한-input_hash>
python -X utf8 agenttrace.py analysis <Analysis-ID>
python -X utf8 agenttrace.py analyses <Task-ID>
python -X utf8 agenttrace.py analysis-sync <Analysis-ID>
```

선별 입력을 직접 확인한 뒤 전송에 동의한다. --event/--change로 범위를 좁힐 수 있으며 사용자 요청은 --include-request를 명시할 때만 포함한다. 사용자 지정 데이터 위치는 모든 명령에 동일 --data-dir을 전달한다. 별도 read-only Codex 세션을 사용하고 원본 코딩 상태는 바꾸지 않는다. 분석 원본은 data/analyses에, 선택 입력 작업 폴더는 시스템 임시 영역에 비공개 보존한다. 최초 분석 쓰기는 SQLite v2 백업 후 v3로 확장하며 조회만으로는 변환하지 않는다.

모든 Decision은 미검토이며 참조 검증이 의미적 진실성을 보장하지 않는다. 잘못된 구조/인용/참조는 실패, 자료 부족은 별도 라벨로 표시한다. Human Review/웹은 미구현이다. [분석 정책·정확한 명령·실제 가상 프로젝트 검증 절차](docs/final/phase3_validation.md)를 확인한다. 아래 Phase 2 검증 내용은 해당 기준선의 이력이다.

## 범위와 완료 기준

Codex CLI 실행 이벤트를 수집·저장하고 하나의 작업 ID에 연결하는 최소 데이터 경로를 검증한다. 원래 완료 기준을 유지한다.

- 테스트 요청 1건 이상 실제 실행
- 고유한 작업 ID 생성
- 사용자 요청, Codex 세션 ID, AI 응답 및 작업 완료 상태 저장
- 프로그램 종료 후 저장된 데이터 재조회 성공

Git diff 및 커밋 자동 연동, LLM 기반 의사결정 분석, SQLite, 웹 UI, 다중 AI 에이전트 지원은 첫 마일스톤에서 제외한다. 이번 최종 상태 갱신은 문서에 한정하며 추가 테스트·실제 Codex 요청·Git 커밋은 수행하지 않는다.

## 환경 및 사용법

확인 환경은 Windows, Python 3.14.6, Codex CLI 0.174.0, Git 2.44.0.windows.1, Node.js 24.11.0이다. Python 표준 라이브러리만 사용하므로 패키지 설치가 필요 없다. 실제 실행에는 Codex 인증과 네트워크 연결이 필요하다.

프로젝트 루트에서 PowerShell을 연다.

```powershell
python -X utf8 agenttrace.py run '파일을 변경하지 말고 AgentTrace 연결 확인이라는 문장으로 답해 주세요.'
python -X utf8 agenttrace.py show '실행 시 표시된 UUID'
```

`run`의 요청 인자를 생략하면 대화식으로 입력한다. PowerShell의 특수문자를 그대로 전달하려면 작은따옴표로 감싸거나 대화식 입력을 사용한다. `show`는 저장 파일만 읽는다. 실행 중이거나 강제 종료된 `running` 기록에는 미완료 안내를 표시한다.

실행은 `codex exec --json --sandbox read-only -`에 해당한다. npm 래퍼에서 네이티브 `.exe`를 찾아 `shell=False`로 호출하고 요청은 UTF-8 stdin으로 전달한다. 자동 탐색이 실패하면 다음과 같이 지정한다.

```powershell
python -X utf8 agenttrace.py run --codex-executable 'C:\실제\설치경로\codex.exe' '연결 확인 문장으로 답해 주세요.'
```

stdout에는 작업 요약 JSON, stderr에는 작업 ID와 안내·오류를 출력한다. `run` 종료 코드는 성공 0, 실패 1, 처리된 사용자 중단 130이다. 인자 사용 오류는 2다. `show`의 0은 조회 성공이며 저장된 작업의 성공을 의미하지 않는다.

저장된 `exit_code`는 Codex 자식 프로세스의 종료 코드이며 AgentTrace CLI 자체의 종료 코드와 다르다. 실제 Ctrl+C 검증에서는 `interrupted`와 저장된 `exit_code: 1`을 확인했다. 하위 프로세스 전체의 종료 여부는 프로세스 목록으로 확인하지 않았다. 비대화형 실행에서 사용자 승인이 필요한 작업은 거부될 수 있으며 기존 승인 정책과 샌드박스 설정은 유지한다.

## 저장 및 실패 처리

저장 위치는 현재 터미널 위치와 무관하게 `agenttrace.py`가 있는 저장소의 `data/tasks/<task_id>/`다.

| 파일 | 내용 |
| --- | --- |
| `task.json` | 작업 ID, 요청, 세션 ID, 응답 목록, 상태, 종료 코드, 오류 |
| `events.jsonl` | 작업 ID·수신 순서·원본 행·파싱 결과·파싱 오류 |
| `stderr.log` | Codex 표준 오류 |

UUID 충돌 시 새 ID를 생성하고 기존 기록을 덮어쓰지 않는다. 비정상 이벤트도 보존하며, 종료 코드 0·성공 종료 이벤트·필수 데이터가 모두 확인되어야 성공 처리한다. 요약은 임시 파일 작성 후 교체한다. 저장 장치 오류로 최종 저장에 실패하면 오류를 반환하고 성공을 주장하지 않는다. 강제 종료 시에는 `running`이나 임시 파일이 남을 수 있으며 자동 복구하지 않는다. 조회는 손상된 JSON·잘못된 필드·UUID가 아닌 경로 입력을 거부한다.

기록과 인증 정보는 Git 제외 대상이다. `.gitignore`는 암호화나 이미 추적된 파일 제거를 제공하지 않는다. 문서는 한국어, 소스코드와 JSON 필드 식별자는 영어로 작성한다.

## 모의 테스트

```powershell
python -X utf8 -m unittest discover -s tests -v
```

가상 이벤트와 Python 자식 프로세스를 사용한다. 실제 Codex API를 호출하지 않는다. [검증 기록 및 M1-VAL-01~09 대응표](docs/validation.md)를 참고한다.

## 별도 PowerShell에서 실제 검증

Codex 세션 밖의 일반 PowerShell에서 프로젝트 루트로 이동한 뒤 아래를 순서대로 실행한다. 권한·인증·승인 오류가 발생하면 기록을 확인하고 해당 환경 문제를 해결한다. 우회 옵션이나 환경 변수 제거로 진행하지 않는다.

```powershell
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
python --version
codex --version
Get-Date -Format o
$requestText = '파일을 변경하지 말고 AgentTrace 연결 확인이라는 문장으로 답해 주세요.'
$runJson = python -X utf8 agenttrace.py run $requestText
if ($LASTEXITCODE -ne 0) { throw '실제 실행 실패: 작업 ID의 task.json 및 stderr.log를 확인하세요.' }
$runRecord = ($runJson -join "`n") | ConvertFrom-Json
$taskId = $runRecord.task_id
if (-not $taskId) { throw '작업 ID 누락' }

# run 프로세스 종료 후 새 Python 프로세스로 조회
$showJson = python -X utf8 agenttrace.py show $taskId
if ($LASTEXITCODE -ne 0) { throw '재조회 실패' }
$showRecord = ($showJson -join "`n") | ConvertFrom-Json
$stored = Get-Content -LiteralPath "data/tasks/$taskId/task.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$events = @(Get-Content -LiteralPath "data/tasks/$taskId/events.jsonl" -Encoding UTF8 | ForEach-Object { $_ | ConvertFrom-Json })
[void][guid]::Parse($taskId)
if ($stored.task_id -ne $taskId -or $stored.user_request -cne $requestText) { throw '작업 또는 요청 불일치' }
if ($stored.status -ne 'succeeded' -or $stored.exit_code -ne 0 -or $null -ne $stored.error) { throw '성공 조건 불충족' }
if (-not $stored.codex_session_id -or @($stored.ai_responses).Count -eq 0) { throw '필수 데이터 누락' }
for ($index = 0; $index -lt $events.Count; $index++) {
    if ($events[$index].task_id -ne $taskId -or $events[$index].sequence -ne ($index + 1)) { throw '이벤트 연결 또는 순서 오류' }
    if ($null -ne $events[$index].parse_error) { throw '이벤트 파싱 오류' }
}
$sessionEvents = @($events | Where-Object { $_.event.type -eq 'thread.started' })
if ($sessionEvents.Count -eq 0 -or $sessionEvents[0].event.thread_id -ne $stored.codex_session_id) { throw '세션 불일치' }
$responseEvents = @($events | Where-Object { $_.event.type -eq 'item.completed' -and $_.event.item.type -eq 'agent_message' })
if ($responseEvents.Count -ne @($stored.ai_responses).Count) { throw '응답 개수 불일치' }
for ($index = 0; $index -lt $responseEvents.Count; $index++) {
    if ($responseEvents[$index].event.item.text -cne $stored.ai_responses[$index]) { throw '응답 불일치' }
}
if (@($events | Where-Object { $_.event.type -eq 'turn.completed' }).Count -eq 0) { throw '완료 이벤트 누락' }
if (($stored | ConvertTo-Json -Depth 30 -Compress) -cne ($showRecord | ConvertTo-Json -Depth 30 -Compress)) { throw '재조회 내용 불일치' }
Write-Output "실제 실행·저장·별도 프로세스 조회 검증 통과: $taskId"
```

이 출력은 수행한 검증 결과이며 마일스톤 완료 선언이나 Git 커밋을 자동으로 수행하지 않는다. 요청·응답 원본을 공유 문서에 복사하지 말고 실행 일시, 버전, 작업 ID 및 검증 결과만 정리한다. 다른 터미널에서 조회하려면 표시된 UUID로 `show`를 다시 실행할 수 있다.

## 문서

- [개발 지침](AGENTS.md)
- [첫 마일스톤 요구사항 및 검증 기준](docs/milestone1.md)
- [설계 결정과 이벤트 스키마 근거](docs/decisions.md)
- [검증 기록](docs/validation.md)
