# Phase 4 구현 및 검증 기록

## 상태와 수행 범위

착수 기준선은 사용자 승인된 Phase 3 `f977599`이며 당시 HEAD 일치·Working Tree Clean을 확인했다. **사용자 실제 검증·Rework 재검증 및 완료 요청에 따라 Phase 4 완료, 실행 동의 UI 결함 Closed**로 기록한다. 이후 사용자가 Phase 4 변경 28개를 커밋하여 현재 기준선은 `b63a9f4`다. 생략된 수동 검증과 기존 한계는 아래에 유지하며 Phase 5 착수를 뜻하지 않는다. Author는 실제 Coding/Analysis Agent 호출, 사용자 개인 실행 자료 열람/변경, 커밋·push·Phase 5 착수를 하지 않았다. 이번 완료 문서화에서도 기능 구현·전체 테스트 반복은 하지 않았다. 아래 과거 자동화·중단 재개 기록은 당시 결과로 보존한다.

### 중단 후 최종 점검 마무리

- 사용자는 28개 파일 스테이징 후 `git diff --cached --check` exit=0, 추가 코드·문서의 대표 민감정보 패턴 발견 없음, 커밋 `b63a9f4`, Working Tree Clean을 보고했다. 이는 사용자 수행 결과다.
- Author는 재개 시 HEAD=`b63a9f4`, 해당 커밋의 변경 파일 28개, `git status --short` 출력 없음(Clean)을 확인했다. 중단 전에 완료된 점검 출력을 회수했으며, 당시 후보 28개 전체의 대표 인증정보·개인 사용자 경로 패턴과 비공개 산출물 파일명 검사에서 발견 사항은 없었다. 추적 파일에도 검사 대상 DB·로그·인증 파일·비공개 데이터 디렉터리는 없었고 `data/`, `.venv/`, `.agenttrace-test/`는 제외됨을 확인했다. 신규 파일 보조 no-index 검사는 종료 코드만으로 통과 판정하지 않았으며, 최종 스테이징 공백 검사는 위 사용자 exit=0 결과를 근거로 한다.
- 위 검사는 대표 패턴·파일 목록 범위이며 전체 Git 이력 및 모든 형태의 민감정보 부재를 보증하는 감사가 아니다. 실제 비공개 로그·DB·인증 자료를 열람하거나 공개하지 않았고, 완료된 전체 테스트·민감정보 검사를 반복하지 않았다.
- 검증 결과·Closed·완료 상태는 이미 커밋 문서에 반영되어 있었다. 남은 미커밋 표현을 현재 기준선으로 바로잡고 이 점검 기록만 추가했다. 추가 변경은 AGENTS.md, README.md, development_plan.md, 본 문서의 4개이며 제품·테스트 변경은 없다. 기존 커밋 수정/amend·추가 commit/push는 하지 않는다.
- Phase 4 종료 근거는 갖추어졌으며 Phase 5는 사용자 별도 요청 시 착수 가능하다. 이번에는 Inspection을 시작하지 않고 INS-03 Deferred와 아래 후속 검증 항목을 인계한다.

기존 AGENTS.md의 Phase 3 문서화 전용·Phase 4 착수 금지는 이전 작업 범위이고 이번 사용자 요청이 Phase 4를 승인했다. 최초 설계안과 실제 API의 차이는 아래에 명시했다. 요구사항·우선순위를 삭제하거나 과거 마일스톤/Inspection 원문을 변경하지 않는다.

| 요구사항 | 구현 | 검증 범위 |
| --- | --- | --- |
| F-REQ-08 P0 | 승인·수정·거절, 원본/현재 내용·AI/사용자 출처·검토 이력, 낙관적 버전 검사·중복 키 | 가상 Decision/Evidence 원본 보존, 반복 검토, 잘못된 ID/Analysis/버전, 실패 롤백, CLI/새 프로세스 조회 |
| F-REQ-09 P0 | Dashboard/Task History, New Task, Task Detail, Analysis Preview·실행·시도 선택, Decision/Evidence·Git/Event 연결 | 모의 Agent 성공/실패, API·loopback HTTP·비차단 실행, CLI 잠금/중복, 미인증/Host/Origin/CSRF 검사. 사용자 실제 웹 Coding/Analysis 성공, 동의 UI 재검증 PASS·Closed, 서버 재시작 후 Task/Decision 검토 상태 보존 PASS. 생략 수동 항목은 아래 구분 |
| F-REQ-05 검토 저장 | SQLite v4 decision_revisions/reviews, 최초 분석 및 기존 테이블 보존 | v3 백업·DDL 실패 rollback·검토 쓰기 실패 rollback·재시작·검토 DB 백업 조회. 실제 개인 DB 장애 복원은 미검증 |
| F-REQ-10 P1 | 요청·응답·최초/현재 Decision 검색, 코딩/최신 분석/검토 상태 조합·빈 결과·페이지 이동 | 한국어/영문·원본/수정본 검색·SQL 주입 문자열·잘못된 필터·순서·페이지 검증. 대규모 성능은 미검증 |

## 설치와 실행

Author 환경: Windows, Python 3.14.6. FastAPI 0.168.0, Uvicorn 0.56.0, Starlette 1.10.0, Pydantic 2.14.4, HTTPX 0.29.0. 직접/전이 의존성은 requirements-web.txt와 requirements-test.txt에 고정했다. HTTPX는 테스트 전용이며 기존 CLI는 표준 라이브러리만으로 동작한다. 새 유료 API Key·외부 UI 프레임워크·CDN을 사용하지 않는다.

저장소 루트의 PowerShell에서 실행한다. `<...>`는 실제 비공개 경로로 바꾼다. 기존 Phase 3 데이터 디렉터리는 사용자가 알고 있는 경로를 직접 지정한다. 명령 예시에는 실제 개인 경로를 기록하지 않는다.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-web.txt
.\.venv\Scripts\python.exe -X utf8 agenttrace_web.py --data-dir '<Phase 3 비공개 데이터 폴더>' --port 8765
```

이미 준비한 .venv는 재생성하지 않아도 된다. 웹 주소는 `http://127.0.0.1:8765`다. 서버 터미널의 일회성 코드를 로그인 화면에 입력한다. 기본 data-dir은 기존 CLI와 같은 `data/`다. 서버는 `127.0.0.1`에만 bind하고 workers=1, proxy_headers=False, access_log=False로 시작한다. 외부 bind 옵션은 없다. 다른 uvicorn 명령으로 외부 공개/다중 worker를 구성하는 방식은 지원하지 않는다.

로그인 코드: 10분, 1회, 최대 5회 시도. 세션: 8시간, HttpOnly·SameSite=Strict 쿠키. localhost HTTP이므로 Secure 쿠키는 사용하지 않는다. 새로고침은 기존 세션을 재사용한다. 로그아웃·코드 만료/한도 초과·서버 재시작 후에는 서버에서 발급한 새 코드로 로그인한다. 로그인 코드·세션은 URL이나 파일에 저장하지 않는다. 정상 서버 종료는 실행 중 Core 작업을 기다리므로 Agent 실행 중에는 강제 종료하지 않는다. 브라우저를 닫는 것은 취소가 아니다.

## 화면과 실제 API

화면은 개발 기록과 추적성 중심이며 대화형 AI 채팅 UI가 아니다. 한글/영어를 UTF-8로 표시하고 로딩/빈 결과/실패 메시지를 제공한다. 상태 라벨은 코딩, 분석 프로세스, 구조/참조 검증, 근거 충분성, 저장, Human Review를 분리한다. AI의 `semantic_status=human_review_required`는 원본 판정으로 보존하며 사용자 검토 상태를 별도로 보여준다.

| 화면 | 내용 |
| --- | --- |
| Dashboard / Task History | 검색 결과 수·현재 페이지 미검토 수, 프로젝트·권한·시각·코딩/최신 분석/검토/저장 상태, 검색·필터·페이지 이동 |
| New Task | 프로젝트 루트·기존 Git 변경 확인, 요청, read-only 기본, 작업별 workspace-write 동의 |
| Task Detail | 사용자 요청·응답·실패 원인, 실행 메타데이터, Git 전후 관측·구간 diff·한계, Event 페이지, 분석 시도 |
| Decision / Evidence | 최초 AI What/Why/How와 현재 사용자 검토 내용, 필드별 작성 출처, 근거 인용/해시/실제 Event/Change, 승인·수정·거절·이력 |

모든 API 조회는 인증이 필요하고 상태 변경/Preview POST는 동일 Origin과 세션 CSRF를 요구한다. `POST /api/session`은 bootstrap 코드로 인증하므로 로그인 전 CSRF 토큰은 요구하지 않지만 Host/Origin·JSON·시도 한도 검사는 동일하다. 원본 경로를 받는 다운로드/삭제/덮어쓰기 API는 없다.

| 메서드/경로 | 기능 |
| --- | --- |
| POST /api/session | 코드 로그인, CSRF 반환·세션 쿠키 |
| GET /api/session, DELETE /api/session | 현재 CSRF 조회, 로그아웃 |
| POST /api/projects/preflight | path → 검증된 canonical 프로젝트, 기존 Git 기준, 제외/한도, 5분 baseline_token |
| POST /api/tasks | project/request/mode/allow_write/baseline_token/idempotency_key → 202 job_id |
| GET /api/jobs/{job_id} | accepted/running/finished/failed, resource_id, 결과/오류 |
| GET /api/tasks | query/coding_status/analysis_status/review_status/page/page_size |
| GET /api/tasks/{task_id} | 공통 TaskService 상세·저장 정합성 |
| GET /api/tasks/{task_id}/events | after_sequence/limit 원본 이벤트 페이지 |
| GET /api/tasks/{task_id}/changes[/{change_id}] | 기존/구간 Git 관측·특정 Change, 타 작업 ID 거부 |
| POST /api/tasks/{task_id}/analysis-preview | event_sequences/change_ids/include_request → 기존 manifest/hash/omissions |
| POST /api/tasks/{task_id}/analyses | 선택 + expected_input_hash/allow_analysis/retry_of/idempotency_key → 202 job_id |
| GET /api/tasks/{task_id}/analyses | 이전 분석 시도 목록 |
| GET /api/analyses/{analysis_id} | 최초 분석·검증 결과·실패 상태 |
| GET/POST /api/analyses/{analysis_id}/decisions/{decision_id}/reviews | 원본·현재 상태·전체 이력 조회 / 검토 저장 |

초기 설계와 차이: 프로젝트 등록과 preflight를 단일 엔드포인트로 구체화했고 프로젝트 DB 등록은 기존 TaskService가 실행 시 담당한다. 초기 202 task_id/analysis_id 대신 먼저 job_id를 반환하고 Core 생성 콜백 이후 resource_id를 제공한다. 검토 경로에 analysis_id를 명시하여 소속 검사한다. 취소·보고서 API는 미구현이다. 오류는 code/message, HTTP 401/403/404/409/413/415/422/503으로 구분한다. 백그라운드 수락 이후 실패는 job 또는 Task/Analysis 실패 상태로 표시한다.

실행은 ThreadPoolExecutor 1개에서 처리하고 활성 실행 중 다른 요청을 대기열에 숨겨 넣지 않는다. 같은 웹 중복 키/본문은 기존 job, 다른 본문은 409다. Core의 영속 중복 키·공통 ExecutionLock과 미완료 실행 차단도 유지한다. 서버 재시작 시 job 메모리는 사라지지만 Task/Analysis/Review는 보존된다. 저장 목록에서 미완료를 확인하고 자동 재실행하지 않는다. 실행 시작 전 서버 강제 종료처럼 Core 기록이 아직 없는 구간은 job 재조회가 불가능하며 성공으로 간주하지 않는다. 여러 데이터 디렉터리/외부 도구 간 전역 잠금은 아니다.

프로젝트 동의 기준은 기존 Collector의 HEAD/index/working tree 상태·내용 해시와 제외/한도 투영이다. 프리뷰 UUID·시각·사본 경로는 해시에서 제외한다. TaskService가 실행 잠금 안에서 before 수집 후 재검사하며 다르면 Codex 시작 전 실패 Task로 남긴다. 기존 CLI 요청 해시는 baseline 인자가 없으면 그대로 유지한다. 수집 한도 밖 내용 및 검사 직후 외부 동시 변경은 완전 감지하지 못한다.

## Human Review와 SQLite 정책

- 원본 `decisions`, `evidence_refs`, `decision_changes`, 분석 파일은 변경하지 않는다. what/why/how만 수정 가능하다. what은 비어 있지 않은 문자열, why/how는 문자열 또는 null, 문자열은 최대 8192자다. Evidence/참조, rationale_kind, evidence_status, validation_status는 편집하지 않는다.
- 필드별 provenance=ai/human을 별도 저장한다. 사용자 Why 추가는 원본 why=null이나 insufficient를 바꾸지 않는다. 사용자의 의미 검토는 자동 구조/참조 검사와 별도다. 정확한 인용이 의미를 뒷받침하는지 자동 판정하지 않는다.
- 초기 상태 unreviewed/버전 0이며 최초 revision_id는 Decision ID다. unreviewed/approved/edited/rejected 각각에서 approve/edit/reject를 새 이력으로 추가할 수 있다. 결과는 approved/edited/rejected다. 수정 후 자동 승인은 없고 별도 approve가 필요하다. 수정·거절은 의견 필수, 승인 의견은 선택이다. 검토 상태를 삭제하거나 unreviewed로 되돌리는 API는 없다.
- 매 검토마다 review_id/revision_id, parent_revision_id/previous_review_id, 버전, 유형, 의견, actor=local_user, UTC 시각, before/after 내용·필드 출처를 보존한다. local_user는 단일 로컬 검토자 표시이며 서명/개인 신원 증명은 아니다.
- expected_version과 revision_id가 현재 상태와 모두 일치해야 한다. 오래된 탭은 409이며 새로 조회 후 사람이 다시 판단한다. 동일 idempotency_key·동일 본문 재전송은 최초 결과를 반환하며 이력을 추가하지 않는다. 동일 키·다른 본문은 충돌이다.
- 첫 유효 Review 쓰기에서 SQLite backup API로 `agenttrace.sqlite3.v3-<uuid>.sqlite3`를 생성한 뒤 한 DDL 트랜잭션으로 v4를 만든다. 읽기만으로는 변환하지 않는다. v1/v2 기존 쓰기·v3 분석 정책도 유지한다. v4에서도 분석 목록/재분석/sync/미완료 잠금이 작동하도록 버전 분기를 확장했다.
- `decision_revisions(revision_id,decision_id,version,content_json)`, `reviews(review_id,decision_id,revision_id,version,action,record_json,request_key,request_hash)`를 추가한다. FK/UNIQUE/CHECK와 UPDATE/DELETE 거부 트리거를 적용한다. 모든 검토가 새 스냅샷을 가지며 최신 이력에서 현재 상태를 계산한다.
- 공통 실행 잠금과 BEGIN IMMEDIATE 안에서 버전을 다시 확인하고 revision/review를 함께 commit한다. 실패하면 둘 다 rollback한다. DDL 성공 후 검토 쓰기가 실패하면 v4 빈 테이블과 v3 백업은 남을 수 있지만 부분 Review는 남지 않는다. 백업 실패는 migration 중단, DDL 실패는 v3 유지다. 자동 복원/원본 덮어쓰기는 하지 않는다.
- 검토의 기준은 DB다. 원본 로그만으로 검토를 복원할 수 없다. 백업도 비공개로 유지하고 임의 삭제하지 않는다. 재분석은 새로운 Analysis/Decision ID이며 기존 Review를 승계하지 않는다.

CLI 공통 조회·검토 예시:

```powershell
python -X utf8 agenttrace.py tasks --query '검색어' --coding-status succeeded --review-status unreviewed --data-dir '<동일 데이터 폴더>'
python -X utf8 agenttrace.py reviews <Analysis-ID> <Decision-ID> --data-dir '<동일 데이터 폴더>'
python -X utf8 agenttrace.py review <Analysis-ID> <Decision-ID> --action approve --expected-version <현재 버전> --revision-id <현재 revision_id> --idempotency-key <새 키> --reason '사용자 검토 의견' --data-dir '<동일 데이터 폴더>'
```

검색은 요청·AI 응답·최초 및 최신 사용자 Decision what/why/how의 casefold 부분 문자열이다. 과거 중간 수정본·Event 전문·stderr·diff는 검색하지 않는다. 분석 필터는 최신 분석 시도, 검토 필터는 모든 분석 시도의 Decision 중 해당 상태가 있는 Task다. 검색 결과의 Decision은 각각 Analysis ID로 연결되며 재분석 이력을 혼합 저장하지 않는다. page_size=1~100, query 최대 512자, 시각+Task ID 내림차순이다. 대규모 DB 최적화/FTS는 구현하지 않았다. legacy 파일 기록은 강제 색인 없이 목록에 표시하고 알 수 없는 시각/권한은 추정하지 않는다.

## Author 자동화 결과

실행 명령:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe -B -X utf8 -W default -m unittest discover -s tests -v
node --check agenttrace_static/app.js
.\.venv\Scripts\python.exe -m pip check
git diff --check
```

중단 전 Author 전체 실행은 **187/187, 221.176초, OK·exit=0**이었다. 실행 종료 결과를 확인했지만 문서에 수치를 반영하는 작업이 남아 있었다. 초기 신규 37개는 **37/37, 43.919초, OK**였고 이후 loopback HTTP·CLI 잠금·응답성·백업 재조회 등 10개를 추가했다. 기존 140개 테스트 파일은 수정하지 않았다. 실제 Codex를 호출하지 않고 기존 가상 원본·모의 Python 자식 프로세스를 사용했다. 이후 사용자 186/187 오류와 재개 후 검증은 다음 절에 별도 기록한다.

초기 샌드박스 실행은 임시 디렉터리 생성 후 접근·정리 WinError 5로 37개 모두 setup/cleanup 오류(74 errors)였고 제품 테스트 통과 근거로 사용하지 않는다. .venv ensurepip 및 pip 설치도 샌드박스 접근/패키지 조회 제한 후 승인받아 재실행했다. 모의 테스트의 샌드박스 밖 수행은 제품 Codex sandbox·승인 정책 변경이 아니다. 실패 때 남은 임시 폴더를 임의로 삭제하지 않았다.

Starlette 1.10 TestClient는 HTTPX 사용에 대해 `StarletteDeprecationWarning`을 출력한다. 경고를 숨기지 않았으며 테스트 클라이언트 의존성의 향후 전환 안내다. 현재 설치 조합의 실행 결과와 구분한다. 새 HTTPX2 의존성은 도입하지 않았다. `pip check`는 의존성 충돌 없음, JavaScript 구문 검사 및 `git diff --check`는 성공했다. Git의 LF→CRLF 안내는 공백 오류가 아니다.

## 중단 후 사용자 자동화와 오류 분석

사용자는 별도 PowerShell에서 Python 3.14.6·정상 .venv로 실행했다. `pip check`는 `No broken requirements found.`였다. **187개 중 186 PASS·1 ERROR, 196.812초·exit=1**이며 MVP 24/24, Phase 1 33/33, Phase 2 32/33, Phase 3 50/50, Phase 4 47/47이다. 사용자 보고를 근거로 기록하며 Author 실행으로 바꾸어 서술하지 않는다.

오류는 `test_phase2.Phase2Tests.test_baseline_failure_prevents_coding`에서 `records.save_json`의 `os.replace(task.json.tmp, task.json)`에 발생한 `PermissionError: [WinError 5]`이고, 실행기가 최종 저장 실패 OSError로 전달했다. 사용자 실행은 Codex 샌드박스 밖이므로 과거 샌드박스 setup/cleanup 권한 오류와 동일 원인이라고 단정하지 않는다.

### 재개 시 완료/미완료 상태

- 완료되어 유지한 항목: Phase 4 제품 구현, 기존 140개+신규 47개, 중단 전 Author 187/187, API·화면·검토/마이그레이션 정책과 브라우저 검증 절차 초안, 의존성 설치/고정. 전부 다시 작성하거나 설치하지 않았다.
- 남아 있던 항목: Author 최종 수치 반영, 사용자 오류 분석·재현, 저장 경계 보강 검증, 전체 재검증, 최종 변경 목록/완료 보고. 사용자 브라우저 검증·최종 승인도 아직 남아 있다.

### 조사 결과와 원인 판정

| 항목 | 확인된 사실 | 판단 한계 |
| --- | --- | --- |
| 기준선 비교 | `records.py`, `execution.py`, 기존 Phase 2 테스트는 `f977599`와 동일. 서비스의 새 expected_baseline 분기는 해당 테스트에서 None이고 before 수집 실패가 먼저 발생 | Phase 4가 해당 오류를 유발했다는 근거 없음. 모든 간접 회귀 가능성의 부재를 입증하는 것은 아님 |
| 내부 파일 핸들 | save_json은 with 종료·flush/fsync 후 replace. load_task·artifact_hashes도 with로 닫음. 추가 테스트로 해당 실패 경로의 Path.open 핸들이 교체 시/종료 시 닫힘을 확인 | 다른 프로세스·OS 필터의 핸들은 이 검사 대상이 아님 |
| 새 샌드박스 시도 | project.mkdir setup과 임시 폴더 cleanup에서 WinError 5, 1 test/2 errors | 사용자 오류의 최종 os.replace 위치와 다르며 사용자 오류 재현으로 세지 않음 |
| 샌드박스 밖 재현 | 기존 테스트 단독 1/1, 1.200초. 추가 반복 **30/30, 34.445초, OK** | 사용자와 같은 자연 발생 os.replace 오류는 재현되지 않음. 미재현은 해결 판정이 아님 |
| 통제된 Windows 파일 공유 충돌 | 가상 대상 파일을 열린 읽기 핸들로 유지하면 교체가 PermissionError로 거부됨. 핸들 닫기 후 명시적 재호출 성공 | 5/32 오류 범주의 파일 공유 경계 실험이며 당시 사용자의 점유 프로세스나 원인을 확인한 것은 아님 |
| 최종 저장 거부 주입 | 실패 예외 전달, 기존 running 요약과 failed 임시 파일 보존, SQLite pending/running 유지 및 후속 실행 차단 | 실제 사용자 장치·백신·ACL 상태의 재현이 아닌 결정적 실패 경계 검증 |

Windows는 열린 핸들의 공유 모드에 따라 이름 변경/삭제 접근을 거부할 수 있다([Microsoft CreateFileW](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew)). 파일 접근권·속성·외부 프로그램/보안 필터의 일시적 접근 충돌은 조사 후보이나 사용자 발생 시점의 핸들/OS 추적 증거가 없어 원인을 선택할 수 없다. 백신이나 특정 프로그램을 원인으로 단정하지 않는다.

**판정: 사용자 os.replace WinError 5의 원인은 미확정·자연 재현되지 않음. 해결 완료로 처리하지 않는다.** 확인된 제품 결함이 없으므로 저장 코드는 변경하지 않았다. 재시도/sleep/삭제/권한 완화/예외 무시를 추가하거나 기존 assertions를 완화하지 않았다. 제품 수정 Rework 대신 조사·문서화와 회귀 경계 테스트를 보강했다.

`tests/test_phase4_storage.py`에 3개를 추가했다: 내부 핸들 종료, 최종 replace 거부 시 원본/임시/DB 일관성, 통제된 Windows 읽기 핸들 충돌. 개별 **3/3, 0.881초, OK**. 기존 140개와 Phase 4 47개는 그대로 유지해 전체는 **190개**다. 이번 추가 3개는 사용자 오류 자체를 해결했다는 증거가 아니다.

재개 후 Author 최종 전체 결과: **190/190 PASS, 141.128초, 최종 OK·exit=0**. MVP 24 + Phase 1 33 + Phase 2 33 + Phase 3 50 + Phase 4 47 + 저장 경계 3개이며 skip은 없었다. Windows/Python 3.14.6의 동일 .venv에서 승인받은 샌드박스 밖 모의·로컬 통합 실행이다. 실제 Codex 호출은 없었고 사용자 오류 테스트도 통과했다. ResourceWarning·unclosed database·WinError 5/32는 관측되지 않았다. StarletteDeprecationWarning은 사용자·Author 모두의 테스트 클라이언트 경고로 별도 유지한다. 이를 WinError 5 원인이나 테스트 실패로 취급하지 않으며 의존성 교체·경고 숨김을 하지 않았다.

재개 후 `pip check`, JavaScript 구문 검사, `git diff --check`, 문서 내부 파일 링크 검사도 통과했다. 기존 마일스톤/Inspection 및 기존 테스트 파일의 기준선 대비 변경이 없음을 확인했다. 사용자 자연 발생 오류의 원인 미확정 판정은 유지하며, 이 Author 성공이 사용자 재검증·실제 브라우저 검증·Phase 4 최종 승인을 대신하지 않는다.

### 사용자 재검증과 재발 시 기록

먼저 동일 venv/저장소에서 아래를 수행한다. 임시 파일·실패 기록을 자동 삭제하거나 오류가 사라질 때까지 무한 반복하지 않는다.

```powershell
.\.venv\Scripts\python.exe -B -X utf8 -W default -m unittest discover -s tests -p test_phase2.py -k baseline_failure_prevents_coding -v
.\.venv\Scripts\python.exe -B -X utf8 -W default -m unittest discover -s tests -p test_phase4_storage.py -v
.\.venv\Scripts\python.exe -B -X utf8 -W default -m unittest discover -s tests -v
```

기대: 기존 187개+추가 3개=190개 최종 OK·exit=0. 재발하면 테스트명·전체 traceback·정확한 발생 시각/단계·WinError 번호와 다른 웹/테스트 프로세스 실행 여부를 구분해 기록한다. 실패 시점의 파일 속성·공유 핸들/OS 파일 접근 추적은 후속 조사 자료이며 현재 수집하지 않았다. 실제 원본·개인 경로는 공개 문서에 복사하지 않는다. 테스트 통과 여부와 별개로 사용자 브라우저 검증·최종 승인이 필요하다.

## 사용자 실제 웹 검증 및 동의 UI Rework

### 사용자 보고로 확인한 실제 결과

- 기존 Task, Decision/Evidence 조회, Human Review 승인·수정·거절, 이력 보존·재조회가 정상 동작했다.
- 외부 Git 프로젝트 사전 확인과 workspace-write 동의 후 실제 Coding 실행이 성공했다. Coding Task는 succeeded/synced, Git Observation은 complete/synced였다. 가상 프로젝트에 `todo.py`가 새로 생성되고 interval diff를 조회했다.
- Analysis 입력 미리보기·전송 동의 후 실제 분석이 succeeded, 구조·참조 passed, synced로 종료했다. 기술적 Decision 5개와 Evidence 10개, Event/Git Change 참조와 보존 출처를 조회했다. 이는 해당 실행 관측이며 일반적인 의미적 정확성 보장은 아니다.
- 최종 Decision 5개가 approved이고, 사용자 조작 실수에 따른 검토와 후속 검토도 이력으로 보존되었다. 해당 조작 이력은 제품 결함으로 분류하지 않는다.
- 사용자가 별도 PowerShell에서 외부 프로젝트의 `todo.py`만 신규 생성, 기존 `README.md`와 Git index 불변을 확인했다.
- **브라우저 새로고침** 후 Task/Git Observation/Analysis/Decision/Evidence/검토 상태·이력/최초 AI 결과가 유지되었다. 최초 보고에는 서버 재시작 결과가 없었으며, 아래 후속 재검증에서 **서버 재시작 후 기존 Task 및 Decision 검토 상태 보존 PASS**를 별도로 보고받았다. 새로고침 검증과 재시작 검증을 혼동하지 않는다.

이 결과는 사용자 직접 검증 보고다. Author가 실제 원본 로그·DB·개인 경로를 열어 재확인하거나 실제 Agent를 다시 호출한 결과가 아니다. 이전 사용자 자동화 186/187 및 WinError 5 원인 미확정 기록도 유지한다.

### 결함 원인과 수정 범위

결함 상태: **Closed — 사용자 Rework 재검증 통과 및 종료 요청**. 이전 Reworked/재검증 대기 상태에서 전환했다. 생략된 5분 만료·Offline 오류·세부 복구 수동 항목까지 실제 브라우저 PASS로 확대 해석하지 않는다.

1. 사전 확인 성공 시 프런트엔드가 실행 버튼을 무조건 활성화했다. 공통 오류 처리 `guard`의 finally도 preflight/preview 객체 존재만으로 버튼 상태를 복구했다. 요청·모드 변경 시 동의만 초기화하고 실행 조건은 다시 계산하지 않았으며 동의 체크박스 변경 처리도 없었다. 따라서 workspace-write 미동의여도 활성 버튼이 남았다. Analysis Preview 성공/오류 복구에도 같은 패턴이 있었다.
2. 기존 submit handler는 미동의를 거부했지만, 오류를 페이지 상단 공통 notice에만 표시했다. 실행 영역의 오류·실행 불가 사유·오류 위치로 포커스/스크롤 이동이 없어 긴 화면에서는 피드백을 놓칠 수 있었다. 당시 브라우저 콘솔/화면 위치/이벤트 추적은 없어 사용자가 오류를 보지 못한 단일 경로까지 확정하지 않는다. native required 검증이 submit을 선점하는 경우도 피드백 경로가 달라지므로 Task 폼은 novalidate와 명시적 입력 검사로 통일했다.
3. 사용자 확인에서 미동의 클릭은 Task 디렉터리·파일·Git 변경을 만들지 않았다. 기존 frontend/API/TaskService/execution 권한 거부는 유지하며, 이를 권한 우회로 분류하지 않는다.

수정은 `app.js`·`index.html`의 상태/오류 표시와 테스트·문서에 한정한다. 백엔드 권한·잠금·저장 로직 및 실제 기록은 변경하지 않았다.

- Task 버튼은 프로젝트 사전 확인·경로 일치·만료·요청·모드·쓰기 동의·진행 상태를 함께 검사한다. Analysis는 현재 Task의 미리보기·전송 동의·진행 상태를 검사한다. 실행 불가 사유는 버튼 옆에 항상 표시한다.
- 경로 변경은 사전 확인을, 요청/모드 변경은 쓰기 동의를, 분석 선택/요청 포함/재분석 대상 변경은 Preview·동의를 무효화한다. 사전 확인 5분 만료도 동의를 해제한다. 확인 중 입력이 바뀌면 늦게 도착한 이전 응답을 폐기한다.
- 오류는 해당 폼 인라인 alert에 안전한 텍스트로 표시하고 포커스·스크롤을 이동한다. 입력 수정/재확인 시 오류를 지우고 전체 조건을 다시 계산한다. 네트워크·비 JSON 응답도 안내한다. 409는 사전 확인/Preview를 다시 요구한다.
- 실행 요청·폴링 중 입력과 실행 버튼을 잠그고 같은 버튼의 중복 요청을 막는다. 상태 조회 통신 실패는 실행 중 여부를 미확정으로 유지하고 `실행 상태 다시 조회`로 기존 job을 GET 조회한다. 자동 Agent 재실행은 없다. 서버 재시작 등으로 job이 사라졌으면 저장 기록 확인을 안내한다.

### Rework 자동화

최종 Author 결과: **191/191, 147.753초, OK·exit=0**. 기존 190개와 신규 UI 통합 검사 1개가 모두 통과했다. 내부 Node 시나리오는 **16/16**이며 별도 직접 실행은 115.579ms·exit=0이었다. Node 16개는 unittest 총수에 다시 더하지 않는다. 실제 Coding/Analysis 호출은 없다. `node --check agenttrace_static/app.js`와 `git diff --check`도 통과했다. 기존 StarletteDeprecationWarning은 그대로 출력되며 의존성 변경이나 경고 억제를 하지 않았다.

기존 190개(최초 140+Phase 4 47+저장 경계 3)는 수정하지 않았다. `tests/test_phase4_ui.py`의 통합 검사 1개가 `tests/phase4_ui.test.cjs`를 실행한다. Node 내장 test/vm과 최소 DOM·fetch 모의만 사용하며 외부 npm 패키지나 실제 Agent 호출은 없다. **Node.js 18 이상이 테스트에 필요**하고 웹 서버/기존 CLI 실행 의존성은 아니다. Node가 없으면 검사를 생략하지 않고 실패로 안내한다.

```powershell
node --test tests/phase4_ui.test.cjs
.\.venv\Scripts\python.exe -B -X utf8 -W default -m unittest discover -s tests -v
```

추가 검사는 실제 `app.js`와 HTML ID를 사용해 버튼 조건, 동의 변경, 직접 submit/click 거부, 만료·사전 확인/Preview 무효화, 늦은 응답 폐기, 인라인 오류·포커스/스크롤 호출, 통신/409 복구, 중복 요청, job GET 재조회를 확인한다. 모의 DOM은 실제 브라우저의 레이아웃·native 이벤트·보조기술 동작을 재현하지 않는다. 샌드박스의 Node 자식 프로세스 실행은 EPERM으로 차단되어 승인받아 외부에서 검사했다. 제품 정책을 완화한 것은 아니다.

### 사용자 독립 재검증 결과와 Phase 4 완료

| 구분 | 사용자 보고 결과 |
| --- | --- |
| 환경 | Node.js v24.11.0 |
| 전체 자동화 | 191/191 PASS, 167.992초, exit=0 |
| 신규 UI 회귀 검사 | PASS (전체 191개에 포함된 통합 검사, 중복 합산하지 않음) |
| 경고 | 기존 Starlette 경고 발생; 테스트 실패와 별개이며 의존성 변경·경고 억제 없음 |
| 실제 서버 재시작 | 기존 Task 및 Decision 검토 상태 유지 PASS |
| 실제 workspace-write 미동의 | 실행 버튼 비활성화 및 사유 표시 PASS |
| 실제 쓰기 동의 선택·해제 | 버튼 상태 갱신 PASS |
| 실제 Analysis Preview 후 전송 동의 | 동의 여부에 따른 버튼 상태 갱신 PASS |
| 생략한 실제 브라우저 수동 항목 | 제출 일정상 5분 만료, Offline 오류, 세부 복구 동작 생략. 자동 회귀 테스트 범위에서만 검증 |

이 표는 사용자 독립 실행·직접 브라우저 검증 보고이며 Author 191/191(147.753초)와 구분한다. 이번 문서화에서 Author가 전체 테스트·실제 Agent·브라우저 시나리오를 다시 수행하지 않았다. 사용자 요청에 따라 UI 결함을 Closed, Phase 4를 완료로 기록한다. 서버 재시작 확인을 모든 세션/강제 종료/job 복구 상황의 검증으로 확대하지 않는다. 이전 사용자 조작 실수의 검토 이력은 결함이 아니며 보존한다. INS-03 Deferred, 과거 WinError 5 원인 미확정, Phase 5 Why 품질·rationale_kind 의미 일관성 등 기존 미검증 한계는 그대로 유지한다.

### 사용자 수동 재검증 절차 (수행 여부는 위 결과 표를 따름)

1. 실행 중 Agent가 없는 상태에서 서버를 새 코드로 시작하고 브라우저를 강력 새로고침한다. 기존 데이터 경로를 그대로 사용한다. 서버를 실제 재시작한 경우에만 재시작 검증으로 기록한다.
2. New Task에서 기존 가상 Git 경로를 사전 확인한다. 요청이 비거나 공백이면 버튼 비활성·요청 입력 안내, 정상 요청+read-only이면 활성인지 확인한다. 이 단계에서는 실행 버튼을 누르지 않는다.
3. workspace-write로 바꾸면 미동의 버튼 비활성·동의 필요 안내여야 한다. 동의 선택 시 활성, 해제 시 비활성, 다시 동의 후 요청/모드 변경 시 동의 초기화를 확인한다. 경로 변경은 사전 확인을 무효화해야 한다. 5분 만료 시 재확인 안내·동의 해제를 확인한다.
4. 미동의 상태에서 Enter 등 폼 제출을 시도해도 신규 Task/프로젝트 변경이 없어야 한다. 브라우저가 비활성 버튼 때문에 submit을 발생시키지 않더라도 버튼 옆 사유가 보여야 한다. 강제 이벤트의 인라인 오류 경로는 자동화에서 별도 검사한다.
5. 기존 Task에서 Analysis Preview만 생성한다. 미동의 시 비활성, 선택 시 활성, 해제 시 비활성인지 확인한다. Event/Change 선택·요청 포함·재분석 대상 변경 후 Preview 재생성과 새 동의가 필요해야 한다. **활성 분석 실행 버튼은 누르지 않는다.**
6. 브라우저 개발자 도구 Network를 Offline으로 놓고 사전 확인/Preview만 요청한다. 폼 근처 연결 오류가 보이고 오류 위치로 이동하는지 확인한다. Online 복구 후 다시 확인하면 정상 복구되고 동의를 새로 요구해야 한다. 잘못된 프로젝트 경로의 서버 오류도 인라인 표시되어야 한다. 실행 POST를 전송하여 오류를 일부러 만들지 않는다.
7. 느린 네트워크에서 사전 확인/Preview 요청 중 입력을 바꾸면 이전 응답이 새 입력의 실행을 활성화하지 않아야 한다. 실제 실행 중 중복 방지·조회 실패 복구는 모의 자동화로 확인했다. 실제 재검증이 필요하면 사용자가 별도로 호출에 동의한 경우에만 수행한다.
8. 기존 결과·검토 이력·AI 원본을 다시 조회한다. 새로고침 보존과 서버 재시작·새 로그인 후 보존을 각각 기록하고, 수정 결함의 재검증 결과를 보고한다. 실제 사용자 데이터/인증 코드/로그/DB는 공개 문서에 복사하지 않는다.

## 기존 사용자 브라우저 전체 검증 절차 (체크리스트; 전 항목 수행을 뜻하지 않음)

먼저 실제 Agent 호출 없이 기존 Phase 3 가상 프로젝트/Task/Analysis를 재사용한다. 작업 ID나 개인 원본을 이 문서에 복사하지 않는다. 아래 검토 저장은 기존 분석을 변경하지 않지만 새 Review 이력을 추가한다. 검증용 의견임을 명시한다.

1. 기존 데이터 경로로 서버를 시작하고 코드 로그인한다. 시크릿 창에서 로그인 없이 `/api/tasks` 조회가 401인지 확인한다. 잘못된 코드로는 로그인되지 않아야 한다. 정상 화면에서 한글/영어 및 빈 검색 결과가 읽혀야 한다.
2. Task History에서 Phase 3 Task를 열고 CLI `show --structured`, `changes`, `analyses`, `analysis`와 ID·코딩/분석/저장 상태를 비교한다. 기존 변경/실행 구간 차이·한계, 원본 Event와 Evidence 출처·인용 연결을 확인한다. failed Task가 있으면 실패 기록도 확인한다.
3. 분석 시도를 선택한다. 최초 AI Why=null, evidence_status=insufficient 사례는 그대로 보여야 한다. 구조/참조 passed와 미검토 상태가 별도로 표시되어야 한다.
4. Decision 하나를 두 탭에서 연다. 첫 탭에서 승인 저장 → approved·버전 1·이력 1개. 다른 탭의 오래된 버전 저장 → 409 오류, 이력 증가 없음. 다시 조회하고 검토한다.
5. 같은 Decision에서 수정 선택, Why에 가상의 사용자 이유와 의견을 입력한다. edited 상태, 현재 Why의 사용자 작성 표시, 최초 AI Why=null·insufficient 유지 확인. 이어 별도 승인·거절·다시 수정 순으로 검토하고 모든 전후 내용/유형/의견/시각/버전이 남는지 확인한다. 의견 없는 수정/거절은 거부되어야 한다.
6. 가상 검토 내용에 `<img src=x onerror=alert(1)>` 같은 문자열을 넣으면 문자 그대로 보이고 실행되지 않아야 한다. 한글 및 따옴표/개행도 확인한다. 이는 사용자 브라우저의 XSS 렌더링 검증이며 Author 정적 검사와 구분한다.
7. 사용자 Why·최초 What으로 검색하고 코딩/분석/검토 필터를 조합한다. 빈 결과·이전/다음 페이지를 확인한다. 검색 범위에 원본 로그 전문이 포함되지 않음을 확인한다.
8. Analysis 입력 미리보기만 생성한다. sources/selection/omissions/excluded_scope/input_hash를 확인한다. 요청 포함 옵션이나 Event/Change 선택을 바꾸면 기존 동의가 해제되고 새 미리보기가 필요해야 한다. **분석 실행 버튼을 누르지 않으면 실제 Codex 호출은 없다.**
9. 서버를 정상 종료하고 같은 데이터 경로로 재시작·새 코드 로그인한다. Task/Analysis/Review 상태·전체 이력과 CLI `reviews`가 동일해야 한다. 기존 세션은 무효이며 자동 Agent 재실행은 없어야 한다.
10. 첫 검토 직전과 이후 Task/Analysis 원본 파일 해시를 비교한다. v3 백업 존재, v4 현재 DB의 기존 테이블 레코드 보존, `PRAGMA integrity_check`/`foreign_key_check`를 별도 확인한다. DB 자체는 새 검토로 바뀌는 것이 정상이다. 실제 개인 DB 복원 실험/삭제는 하지 않는다.

원본 불변 확인용 PowerShell (사용자가 지정한 비공개 data 안의 tasks/analyses만 해시, DB 제외):

```powershell
$phase4Data = '<기존 비공개 데이터 폴더>'
$phase4Before = @{}
foreach ($part in @('tasks','analyses')) {
    $phase4Folder = Join-Path $phase4Data $part
    Get-ChildItem -LiteralPath $phase4Folder -Recurse -File | ForEach-Object {
        $phase4Before[$_.FullName] = (Get-FileHash -LiteralPath $_.FullName).Hash
    }
}
# 위의 검토·검색·재시작 확인 후 실행 (그 사이 새 Coding/Analysis는 실행하지 않음)
$phase4Unchanged = @($phase4Before.Keys | Where-Object {
    -not (Test-Path -LiteralPath $_) -or (Get-FileHash -LiteralPath $_).Hash -ne $phase4Before[$_]
}).Count -eq 0
$phase4Unchanged
```

기대값 True. 보고에는 확인 결과만 기록하고 `$phase4Before`의 개인 경로/원본 내용을 공개하지 않는다.

### 선택적 실제 웹 Agent 연동 (사용자 명시 동의 시만)

새 호출을 최소화하려면 위 1~10을 먼저 수행한다. 웹의 실제 Coding/Analysis 호출까지 확인하려면 별도로 실행한다. 미수행이면 웹 실제 연동 미검증으로 남기며 과거 CLI 성공을 대신 사용하지 않는다.

- New Task에 기존 가상 Git 프로젝트 루트를 입력하고 사전 확인한다. 기본 read-only·기존 변경·제외/한도를 확인한다. 동의 없는 workspace-write는 거부되어야 한다. 실제 실행에 동의하면 작은 읽기 요청 1회만 실행하고 진행 중 다른 목록 조회, 완료/실패, CLI 재조회를 확인한다.
- 쓰기 모드 실제 검증은 추가 호출이며 사용자가 선택할 때만 한다. 새 가상 파일 한 개만 만드는 요청과 명시 동의를 사용하고 기존 파일·Git index·기존 변경을 확인한다. 프로젝트/요청/모드 변경 시 새 동의가 필요하다.
- 실제 분석은 기존 Phase 3 Task의 Preview를 재사용할 수 있다. 표시한 자료의 전송에 동의한 경우만 분석 실행한다. 새 Analysis/Decision ID, 별도 read-only 상태, 실패 원인 또는 성공 결과, 기존 Review 비승계를 확인한다. 기존 분석/검토와 Coding 원본은 보존되어야 한다.
- 서버/브라우저 재조회로 결과가 보존되는지 확인한다. 취소·전체 후손 종료는 이번 실제 검증의 성공 조건으로 추측하지 않는다. 실제 실패를 억지로 유발하려고 권한/인증 정책을 바꾸지 않는다.

사용자 보고 항목: 수행 시각·Python/브라우저 버전, 자동화 총수/시간/최종 OK·종료 코드, 위 절차별 결과, 원본 불변·v4/백업 확인, 실제 Agent 호출 수(0이면 0), 오류 종류와 미수행 항목. 개인 경로·인증 값·프롬프트/응답/diff/DB는 Git에 포함하지 않는다.

## 보안 경계와 남은 범위

- 정확한 localhost/127.0.0.1 Host+실행 포트, 동일 Origin, 세션, CSRF를 검사한다. CORS 허용 없음, JSON 외 mutation 거부, 중복 JSON 키/비정상 숫자·타입·추가 필드 거부, 요청 1 MiB 상한이다. `textContent`/텍스트 노드 및 CSP를 사용하고 원본·DB는 정적 서빙하지 않는다.
- 기존 프로젝트 정규화·Git 루트 검사, shell=False·인자 목록·stdin, 기본 read-only·명시 쓰기 동의, 선별 분석 해시·전송 동의, 공통 실행 잠금을 유지한다. API에서 executable/command/data-dir 임의 변경을 허용하지 않는다.
- 같은 로컬 OS 계정의 악성 프로그램, 로컬 디스크/DB 직접 변조, 모든 비밀정보 패턴, 모든 sandbox·네트워크·후손 프로세스 경계를 방어한다고 주장하지 않는다. 로컬 자료와 백업은 평문이며 private data와 .venv/.agenttrace-test는 Git 제외다. 전체 소스/Git 이력 민감정보 감사와 독립 Inspection은 후속 범위다.
- 실제 웹 Coding/Analysis·핵심 조회/검토·브라우저 새로고침 보존 및 후속 서버 재시작 후 Task/Decision 검토 상태 보존, 동의별 버튼 상태는 사용자 확인 범위다. 5분 만료·Offline 오류·세부 복구는 실제 수동 검증을 생략하고 자동 회귀 범위에서만 확인했다. 그 밖의 브라우저 키보드/접근성 전반, 실제 쿠키/XSS 공격 검증, 실제 재분석·실패·개인 DB 장애 복원, 깨끗한 새 Windows 설치는 확인되지 않았다. Author ASGI·loopback·정적/모의 DOM 검사와 구분한다.
- F-REQ-12 내보내기(P2), 웹 취소 API, 고급 검색/FTS/대규모 성능, 다중 사용자/서버/외부 공개는 미구현이다. 기존 요구사항/계획은 유지하고 요청 밖 항목은 후속 범위 결정이 필요하다.
- INS-03은 **Deferred**다. Phase 3의 명시적 Why 추출 품질, rationale_kind explicit/why=null 의미 일관성, 작업 수행과 기술적 결정 구분은 Phase 5 Inspection 후속 항목으로 유지한다. 이번에 해결 처리하지 않는다.

## 변경 파일

기준선 대비 전체 28개(수정 13개·추가 15개). 아래 목록은 중단 전 변경과 저장 오류 조사, 이번 UI Rework를 포함한다.

```text
수정
AGENTS.md
README.md
agenttrace.py
agenttrace_core/analysis.py
agenttrace_core/database.py
agenttrace_core/services.py
docs/final/architecture.md
docs/final/decisions.md
docs/final/development_plan.md
docs/final/phase3_validation.md
docs/final/requirements.md
docs/final/validation.md
docs/final/validation_plan.md

추가
agenttrace_core/jobs.py
agenttrace_core/preflight.py
agenttrace_core/queries.py
agenttrace_core/reviews.py
agenttrace_static/app.js
agenttrace_static/index.html
agenttrace_static/style.css
agenttrace_web.py
docs/final/phase4_validation.md
requirements-test.txt
requirements-web.txt
tests/test_phase4.py
tests/test_phase4_storage.py
tests/test_phase4_ui.py
tests/phase4_ui.test.cjs
```

기존 마일스톤/Inspection 원문과 기존 140개 테스트 파일은 무수정이다. 중단 당시 Phase 4 테스트 47개와 저장 경계 3개도 유지했다. 이번 UI Rework 변경 파일은 app.js, index.html, 신규 UI 테스트 2개, AGENTS.md, README.md, 본 문서, development_plan.md, validation_plan.md의 9개다.

구현 시 참고한 공식 자료: [FastAPI 테스트](https://fastapi.tiangolo.com/tutorial/testing/), [비동기 테스트/ASGITransport](https://fastapi.tiangolo.com/advanced/async-tests/), [Uvicorn 설정](https://uvicorn.dev/settings/). 도구 정의·설치 버전 및 실제 자동화 결과를 함께 확인하며 문서 열람을 실행 검증으로 대신하지 않는다.
