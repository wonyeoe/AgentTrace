# AgentTrace 최종 개발 아키텍처

## Phase 5 Rework의 조회·화면 맥락 계약

`d967902`의 독립 정적 Inspection 후 FIN-INS-01·02를 수정했다. Task/Analysis 요청 세대와 Decision별 고정 ID 맥락을 사용하고 관련 비동기 응답 후 화면 반영 전에 재검사한다. 전환 뒤 오래된 동작은 차단하지만 이미 접수한 Review POST의 저장을 취소했다고 주장하지 않는다. 기존 검토 버전·중복 키·append-only 계약은 유지한다.

최신 분석 목록/필터는 상세와 같은 AnalysisService.show 정책을 사용한다. pending이면 확인 가능한 원본 실행 상태와 DB 저장 상태를 분리하고, 원본 확인 실패는 unknown으로 표시한다. synced 정합성 오류의 상세 거부는 유지한다. CLI/웹 목록에 coding_persistence_status·analysis_persistence_status·analysis_status_source·analysis_database_status·analysis_warning을 추가하며 기존 persistence_status는 코딩 저장 상태로 유지한다. 조회에 암묵적 sync·Agent 실행은 없다. 세부 상태표와 한계는 [Rework 기록](phase5_rework.md)을 따른다. 독립 정적 Follow-up·사용자 최종 회귀 및 승인으로 두 결함은 Closed이며 실제 브라우저 지연/장애 재현은 생략했다([종료 기록](phase5_followup.md)).

## Phase 4 구현 연결 (사용자 검증·완료 후)

Phase 3 승인 기준선은 `f977599`다. `agenttrace_web.py`는 FastAPI·127.0.0.1 단일 worker 서버이고 `agenttrace_static/`의 세 파일만 정적으로 제공한다. `TaskService`/`AnalysisService`를 백그라운드 Jobs에서 호출하며 `ReviewService`/`QueryService`는 CLI와 웹이 공유한다. 아래 API/모델 표는 최초 설계안이고 실제 경로·차이는 [Phase 4 기록](phase4_validation.md)을 따른다.

검토는 `decision_revisions`/`reviews` 추가만으로 v3→v4를 확장한다. 첫 유효 검토 요청에서 v3 백업 후 transactional DDL을 수행하며 읽기만으로는 migration하지 않는다. 검토마다 content/provenance 스냅샷과 action/reason/시각/버전/전후 내용을 한 트랜잭션에 추가한다. 현재 상태는 마지막 이력으로 계산하여 별도 가변 상태 행과의 불일치를 피한다. 최초 revision 식별자는 Decision ID이며 이후 매 검토 UUID를 발급한다. 동일 중복 키는 최초 응답, 오래된 버전은 충돌이다. 원본 Evidence/참조는 편집 대상이 아니다.

웹 프로젝트 확인은 `POST /api/projects/preflight`로 경로 검증·Collector 기준/기존 변경 표시·5분 토큰을 제공한다. 실행 시 해당 canonical path와 기준을 TaskService 실행 잠금 내부에서 다시 검사한다. 기존 CLI의 baseline 인자 생략 계약은 유지한다. Collector의 제외/크기 한도 밖 변경과 검사 직후 외부 변경의 완전 탐지는 보장하지 않는다.

웹은 202 job_id를 먼저 반환하고 실제 Task/Analysis 생성 콜백으로 resource_id를 제공한다. job 상태는 서버 메모리이며 원본 Task/Analysis는 기존 저장 계약으로 지속된다. 재시작 후 job을 자동 재실행하지 않고 저장 목록에서 미완료를 확인한다. 대기열 없이 활성 웹 요청을 거부하며 CLI 충돌은 공통 ExecutionLock으로 차단한다. 초기 설계의 202 즉시 task_id 방식과 이 차이를 명시한다.

일회성 코드 10분/5회 시도, HttpOnly·SameSite=Strict 8시간 세션, 정확한 Host/Origin·CSRF·본문 1 MiB 검사, CSP/no-store, textContent 렌더링을 적용한다. 코드·세션은 메모리만 사용하고 access log는 끈다. Phase 4의 실제 웹 실행·검토·동의 UI·새로고침·서버 재시작 검증은 사용자 완료 범위이며, 생략된 만료/Offline/세부 복구 수동 검증과 이번 Rework 실제 브라우저 검증은 별도로 남는다. 악성 로컬 사용자/전체 sandbox 방어 보장은 아니다. 검색은 바인딩 SQL로 읽은 필드의 Python casefold 부분 문자열 비교이며 로컬 규모의 전체 스캔이다. 전체 로그 검색/FTS/원격 공개/취소/내보내기는 이번 구현 밖이다.

`rationale_kind=explicit`은 기록에 표현된 선택/설명이라는 모델 분류이며 명시적 WHY가 검증되었다는 뜻은 아니다. why=null과 공존할 수 있고 이 경우 근거 부족으로 처리한다. why가 있는 explicit은 Event 인용을 요구하지만 인용 존재/문자열 정합성이 WHY의 의미적 충분성을 보장하지 않는다. 추출 품질·작업 내용과 결정 구분·Human Review는 별도이며 원본 분류를 자동 재작성하지 않는다.

## 상태와 설계 범위

Phase 0 사용자 승인 기준선이다. 아래 모듈·테이블·API는 기준선 확립 당시 아직 구현되지 않았다. Phase 1 착수는 승인되었으며 기술 확인 항목은 그대로 유지한다. 요구사항 기준은 [requirements.md](requirements.md), 결정·가정은 [decisions.md](decisions.md), 검증은 [validation_plan.md](validation_plan.md)다. 기존 기획서 원문은 저장소에서 확인하지 못했으며 사용자 제공 요구사항과 현재 소스를 바탕으로 설계했다.

현재 `agenttrace.py`의 실행 파일 탐색, UUID, 행 파싱·직렬화, EventState, 파일 저장·조회, 프로세스 종료, CLI를 분리하되 기존 CLI와 테스트 호출면을 유지한다. 소스 이동만으로 기존 테스트의 patch 대상이 무효화되는 문제도 회귀 검증 대상이다.

## Phase 3 구현 연결

`analysis.AnalysisService`가 CLI와 향후 웹의 공통 분석 서비스다. prepare → 선별 입력 미리보기/해시/동의 → 공통 ExecutionLock → 종료 확인·입력 재검증 → SQLite v3 준비 → 독립 runner → evidence 검증 → 원본과 검증 결과/DB 분리 저장 순서다. 입력은 agent_message text와 저장된 Change의 interval_diff/명시된 요약 투영으로 제한하며 요청 포함은 선택 사항이다. 다른 Task·생략된 출처를 근거로 수용하지 않는다.

기존 execution.run_task의 정책·이벤트 계약은 runtime adapter로 재사용한다. Coding Task 폴더 대신 analyses/<analysis_id>에 runner.json/events.jsonl/stderr.log/output.txt/analysis.json을 쓰고, 시스템 임시 영역의 새 cwd에는 input.json/output.schema.json만 둔다. 별도 read-only exec에 --output-schema를 전달하며 --skip-git-repo-check는 Git 없는 선별 작업 폴더를 위한 옵션이다. 인증/승인/sandbox를 완화하지 않는다.

SQLite는 코딩 전용 v1→v2 계약을 유지하고 첫 분석 쓰기에서 v2 백업 후 v3 DDL 트랜잭션을 적용한다. analyses, decisions, evidence_refs, decision_changes를 추가하며 기존 테이블 행은 보존한다. 데이터 모델 필드·한도·입력 provenance·공통 잠금·명시적 analysis-sync/원본 이벤트 재검증은 [Phase 3 기록](phase3_validation.md)에 명시한다. 분석 미완료 행도 Database.unfinished에서 코딩/분석 새 실행을 막는다.

구조/참조 검증과 의미 검토를 분리한다. validation passed와 evidence insufficient/unverifiable는 공존할 수 있으며 모든 Decision은 unreviewed다. 영속 UUID는 서비스가 발급하고 모델 local_id는 관계·중복 검사에만 사용한다. 사용자는 Phase 2 Task 재사용 분석 1회에서 별도 read-only 세션, 구조·참조 검증, 원본 불변, 실제 v2→v3 기존 데이터 보존 및 새 PowerShell 재조회를 확인했다. Phase 3는 최종 승인 및 커밋 대기다. 모든 실제 Decision의 why=null·insufficient는 명시 이유 부족 처리 사례이며 의미적 타당성 증명이 아니다. 실제 결과의 rationale_kind=explicit과 why=null 동시 발생 및 작업 수행 내용에 가까운 Decision은 Phase 5 Inspection의 의미 일관성·추출 품질 검토 대상이다. 이번에 스키마를 변경하거나 해결 처리하지 않는다. 실제 재분석·분석 실패는 미수행이고 전체 sandbox·후손 종료·Prompt Injection 완전 방어는 미검증이다. Human Review 동작과 웹 API는 Phase 4 범위를 유지한다.

## 구성과 모듈 책임

```mermaid
flowchart TD
    CLI[CLI 호환 진입점] --> S[공통 서비스]
    UI[로컬 웹 대시보드] --> API[FastAPI 로컬 API]
    API --> S
    S --> P[프로젝트 검증과 실행 조정]
    P --> C[Coding Runner]
    P --> G[Git 전후 관측]
    S --> A[Analysis Service]
    A --> R[읽기 전용 Analysis Runner]
    R --> V[출력 스키마와 근거 참조 검증]
    S --> U[사용자 검토 서비스]
    C --> RAW[JSON JSONL stderr 원본]
    G --> RAW
    R --> RAW
    S --> DB[(SQLite)]
    V --> DB
    U --> DB
```

예정 Python 패키지는 `agenttrace_core/`로 하여 기존 `agenttrace.py` import와 이름 충돌을 피한다. 실제 파일 분할은 Phase 1에서 검증하되 책임 경계를 유지한다.

| 모듈/영역 | 책임 | 맡지 않는 책임 |
| --- | --- | --- |
| `agenttrace.py` / CLI adapter | 기존 run/show·종료 코드 호환, 새 프로젝트/모드 옵션, 서비스 호출 | DB SQL·분석 프롬프트·웹 전용 처리 |
| `services` | 작업 생성·조회·분석·검토의 공통 유스케이스, 권한 있는 요청 경계 | HTTP 렌더링 |
| `projects` | 정규 경로, Git 루트/공통 디렉터리 확인, 허용 프로젝트 등록 | 임의 경로 파일 다운로드 |
| `execution` / `events` | Codex 탐색·인자·stdin·프로세스 수명, 원본 수집·상태 판정 | 의사결정의 사실 여부 판정 |
| `storage` | 기존 파일 저장소, 새 SQLite 저장소, 색인·동기화·스키마 버전 | 분석으로 원본 수정 |
| `git_capture` | 실행 전후 관측, 내용 비교, 수집 제한·오류 기록 | 자동 commit/reset/clean/stash, 작성자 단정 |
| `analysis` / `evidence` | 선별 입력·독립 분석 실행, 구조화 출력·참조·인용 검증 | 사용자 대신 승인, 코딩 결과 변경 |
| `reviews` | append-only 검토·수정 버전, 충돌 검사 | 최초 분석 결과 덮어쓰기 |
| `web` / `static` | 인증된 API, HTML/CSS/JS, 안전한 텍스트 표시 | Codex/Git 직접 호출 |
| `reports` | 선택된 버전의 파생 Markdown 보고서·미리보기 | 원본 파일 공개·자동 업로드 |

## 실행 모델과 호환성

### Coding 실행

1. CLI 또는 웹이 요청·project_id·mode·중복 방지 키를 공통 서비스로 전달한다. 기존 CLI의 프로젝트 생략 시 저장소 루트·read-only 동작은 유지한다.
2. 입력·경로·모드 동의·Git 접근·저장 가능 여부와 잠금을 검사한다. 잘못된 입력은 Codex를 시작하지 않는다. 검증 후 실행을 수락할 때 task_id를 먼저 발급한다.
3. 기존 형식 `task.json`을 `running`으로 저장하고 별도 실행 메타데이터·DB 행을 만든다. 최초 저장 실패 시 가능한 ID와 실패 이유를 안내하고 Codex를 실행하지 않는다.
4. 실행 전 Git 관측을 저장한다. 기준 자료 수집에 실패하면 새 추적 실행은 시작하지 않고 실패 이유를 남긴다. 의도된 생략은 `partial`로 표시하고 범위를 사전 안내한다.
5. 인자 목록·shell=False·UTF-8 stdin을 유지하고 검증한 프로젝트 루트에서 Coding Agent를 실행한다. 모드는 `read-only` 또는 명시 동의된 `workspace-write`다. 후자의 실제 지원 인자·Windows 경계는 확인 필요다.
6. stdout 원본 행을 기존 계약대로 저장한 뒤 DB 색인한다. stderr는 별도 기록한다. 사용자에게는 진행 상태를 제공하되 원본 로그를 일반 서버 로그에 복사하지 않는다.
7. 종료 코드·이벤트·필수 필드·원본 최종 저장으로 기존 코딩 상태를 판정한다. 실패·중단에서도 가능한 실행 후 Git 관측을 수집한다.
8. 실행 후 Git 비교·DB 동기화 상태를 따로 확정한다. 원본 저장 실패는 기존 실패 계약을 유지한다. 코딩이 정상 종료했더라도 Git/DB 실패는 별도 오류로 노출한다.
9. 종료 확인 후 잠금을 해제한다. 프로세스 생존이 불명확하면 격리 상태를 유지하며 다음 실행을 막는다. 분석은 사용자의 별도 실행 요청으로 시작한다는 것이 Phase 0 기본 설계다.

웹은 단일 로컬 서버·단일 worker를 기본으로 하고 요청 처리와 실행 작업을 분리한다. HTTP 응답을 Codex 종료까지 묶지 않고 `202`와 task_id를 반환한다. 브라우저 연결 종료는 취소가 아니다. 초기 구현은 polling을 사용하며 별도 메시지 브로커나 분산 worker를 도입하지 않는다. CLI는 서버가 없어도 같은 서비스와 저장소를 이용한다.

### 중복 실행·중단·재시작

- 한 AgentTrace 데이터 디렉터리에 코딩/분석 subprocess 하나만 활성화하는 직렬 실행을 기본으로 한다. 단순 메모리 플래그가 아니라 CLI와 서버 프로세스 간 잠금이 필요하다. busy일 때 대기열에 숨겨 넣지 않고 충돌을 알린다.
- DB에는 실행 소유자·시작 시각·PID·잠금 식별자·종료 확인 상태를 저장한다. PID 재사용 가능성이 있으므로 PID만으로 생존·소유권을 판단하지 않는다.
- mutation 요청에는 idempotency_key를 사용한다. 같은 키와 같은 본문은 같은 결과 ID, 같은 키와 다른 본문은 충돌이다. 별도 키로 들어온 동시 실행은 활성 잠금으로 차단한다.
- Git 공통 디렉터리를 식별하여 같은 저장소의 worktree 충돌도 감지한다. 여러 데이터 디렉터리·다른 프로그램에서의 동시 실행까지 전역 통제한다고 주장하지 않는다. 지원 운영은 단일 인스턴스·단일 데이터 디렉터리다.
- 취소는 `cancel_requested`와 실제 종료를 분리한다. 코딩/분석의 종료가 확인되어야 terminal 처리한다. 전체 후손 종료 검증은 F-REQ-11로 진행하며 INS-03은 현재 Deferred다.
- 서버 재시작은 잔존 `running`을 자동 성공·실패로 바꾸거나 작업을 자동 재실행하지 않는다. 원본 상태를 유지하면서 `needs_attention`을 표시한다. 소유 프로세스와 후손의 종료 여부를 확인하기 전 잠금 강제 해제·새 실행을 허용하지 않는다.
- 작업시간 제한과 terminate/kill 대기시간은 설정으로 구분한다. 구체 기본값·Windows process-tree 관리 방식은 F-OPEN-04에서 확인한다.

## 프로젝트 경로와 실행 권한

- 등록 시 존재하는 로컬 절대 디렉터리를 정규화하고 Git CLI로 작업 트리 루트·Git common dir를 확인한다. 하위 디렉터리 입력은 루트를 보여주고 실행 대상 승인을 받는다. 이후 실행에는 project_id를 사용한다.
- 최초 지원은 로컬 디스크의 non-bare Git 작업 트리다. UNC/네트워크 경로, 장치 경로, bare 저장소는 명시적으로 거부한다. worktree·junction·symlink는 정규 실제 경로와 저장소 경계를 확인하며 경계를 입증하지 못하면 거부한다. Windows 경로 동등성은 검증 대상이다.
- 등록 때뿐 아니라 실행 직전에도 경로와 저장소 신원을 재검사한다. Git의 dubious ownership 오류를 자동 `safe.directory` 추가로 우회하지 않는다.
- workspace-write는 작업별 명시 동의가 필요하다. UI는 경로·모드·기존 미커밋 변경을 보여주고 CLI는 명시 모드와 동의 옵션을 사용한다. 동의 기록에는 당시 기준 해시를 남기고 기준이 바뀌면 재확인한다.
- 코딩 요청에서 허용한 파일 변경과 관리 코드의 임의 삭제·복원은 구분한다. 기존 변경을 자동 stash/reset하거나 실패 후 자동 되돌리지 않는다. 삭제·파괴적 명령은 일반 모드 선택만으로 승인된 것으로 보지 않는다.
- 기존 인증·승인 정책을 상속한다. 우회 옵션·인증 값 복사·관련 환경 변수 제거를 사용하지 않는다. 비대화형 승인 거부는 실패로 기록하고 모드를 자동 완화하지 않는다.
- read-only sandbox는 데이터 유출 방지나 모든 도구의 네트워크 차단을 보장하는 표현으로 쓰지 않는다. Analysis에 불필요한 프로젝트·인증 파일 접근을 허용하지 않는 입력 구성이 필요하다.

## 저장소와 데이터 모델 초안

### 파일 배치

```text
data/
├─ agenttrace.sqlite3                 # 구조화 정보; WAL/SHM도 비공개
├─ tasks/<task_id>/
│  ├─ task.json                      # 기존 7개 필드 유지
│  ├─ events.jsonl                   # 기존 5개 필드 유지
│  ├─ stderr.log
│  ├─ execution.json                 # 새 실행 메타데이터
│  └─ git/<capture_id>/              # before/after 상태·manifest·관측 diff
├─ analyses/<analysis_id>/
│  ├─ input.json                     # 실제 전달한 선별 입력·출처 manifest
│  ├─ events.jsonl / stderr.log      # 분석 실행 원본; coding과 분리
│  ├─ analysis.json                  # 세션·상태·버전·입력 해시
│  └─ output.json                    # 최초 구조화 결과; 검증 상태는 별도 관리
└─ exports/<export_id>/              # 공유 전 검토용 파생 보고서
```

이 배치는 예정 계약이다. Phase 0에서 data를 읽거나 만들지 않는다. 기존 작업 디렉터리에는 필드를 추가·수정하거나 파일을 덧쓰지 않는다. 새 메타데이터가 없는 과거 작업은 `legacy`로 표시하고 실행 시각·모드·Git 기준을 추측해 채우지 않는다.

| 테이블 초안 | 주요 필드 | 키·불변 조건 |
| --- | --- | --- |
| `schema_migrations` | version, applied_at | 버전 순서·트랜잭션, 실패 시 시작 차단 |
| `projects` | project_id, canonical_path, git_common_dir, display_name, created_at | 정규 경로 유일, 등록 정보 변경은 새 확인 필요 |
| `tasks` | task_id, project_id, user_request, mode, coding_status, codex_session_id, exit_code, error, started_at, ended_at, origin, raw_path, persistence_status | task_id PK. 과거 미확인 필드는 NULL. 기존 task.json 필드와 일치 |
| `task_responses` | task_id, ordinal, text, event_sequence | 작업 내 순서 유일, 신규 응답은 원본 이벤트 참조 |
| `events` | task_id, sequence, event_type, raw_file, raw_hash, parse_error | (task_id, sequence) PK. 원본 행 위치와 해시; 원본 수정 금지 |
| `executions` | execution_id, role, task_id, analysis_id, lifecycle, owner_pid, owner_started_at, cancel_requested, cleanup_status, idempotency_key, request_hash | role=coding/analysis, 역할별 대상 일치, 중복 키 유일 |
| `git_captures` | capture_id, task_id, phase, head_oid, branch, captured_at, status, artifact_path, manifest_hash, error | phase=before/after, 수집 실패·생략 이유 포함 |
| `file_changes` | change_id, task_id, before_capture_id, after_capture_id, old_path, new_path, change_kind, before_hash, after_hash, diff_path, attribution, completeness | task_id 범위 내 연결; attribution 기본 observed_during_run |
| `analyses` | analysis_id, task_id, session_id, status, schema_version, prompt_version, input_manifest_hash, raw_path, retry_of, started_at, ended_at, error | 재시도는 새 ID. 최초 입력·결과 불변 |
| `decisions` | decision_id, analysis_id, ordinal, what, why, how, rationale_kind, evidence_status, limitations | 미검토 원본 분석. 사용자 수정은 별도 revision |
| `evidence_refs` | evidence_id, decision_id, task_id, source_type, event_sequence, change_id, source_locator, quote, source_hash, validation_status | source_type별 필드 제약, 같은 작업 참조만 허용 |
| `decision_revisions` | revision_id, decision_id, parent_revision_id, content_json, created_at, actor | 최초 revision과 사용자 수정 모두 보존 |
| `reviews` | review_id, decision_id, revision_id, previous_review_id, action, reason, actor, created_at, version, idempotency_key | append-only, action=approve/edit/reject, 낙관적 잠금 |

모든 새 시각은 UTC ISO 8601로 저장하고 UI에서 지역 시각을 표시한다. 외래키를 연결마다 활성화하고 UNIQUE/CHECK를 사용한다. SQL은 바인딩하고 정렬 필드는 허용 목록으로 제한한다. 단일 사용자 actor는 로컬 검토자 표시이며 다중 사용자 신원 인증을 의미하지 않는다.

### 상태 분리

| 상태 | 값 초안과 의미 |
| --- | --- |
| `coding_status` | 기존 running/succeeded/failed/interrupted. 분석·Git 실패로 소급 변경하지 않음 |
| `lifecycle` | preparing/running/cancel_requested/finished/needs_attention. 실제 프로세스 관리 상태 |
| `analysis.status` | queued/running/succeeded/failed/interrupted. 미실행은 분석 행 없음·화면 not_requested |
| Git 수집 상태 | complete/partial/failed/unavailable. 기존 작업은 unavailable |
| `persistence_status` | synced/pending/failed/conflict. 파일과 DB 동기화 상태 |
| 검토 상태 | unreviewed/approved/edited/rejected. 최신 검토 이력으로 계산하며 원본 분석과 독립 |
| 근거 상태 | supported/insufficient/unverifiable. supported도 참조 정합성을 뜻하며 객관적 진실 보증이 아님 |

### 파일·DB 정합성과 기존 기록

파일과 SQLite는 하나의 원자적 트랜잭션이 아니다. 실행 원본은 파일, 구조화 조회는 DB, 사용자 검토 이력은 DB를 각 기준으로 삼는다. DB만으로 원본을 재작성하지 않는다.

- 새 실행 수락은 초기 파일·DB 메타데이터를 둘 다 준비한 뒤 subprocess를 시작한다. 중간 실패에는 가능한 작업 ID·남은 자료·미완료 상태를 보고한다.
- 이벤트 파일 기록 후 DB에 (task_id, sequence)로 멱등 색인한다. DB 실패 시 원본 수집을 우선 유지하고 동기화 실패를 안내한다. 원본 쓰기 실패는 기존처럼 실행 실패·정리 경로로 간다.
- 종료 요약 저장 후 DB 동기화를 시도한다. DB 실패로 코딩 성공 이벤트를 바꾸지 않되 API/CLI는 저장 불완전 경고·실패 결과를 제공하고 전체 성공을 주장하지 않는다. 기존 파일 전용 호출의 종료 의미는 유지한다.
- 복구는 사용자가 요청한 명시적 재색인으로 수행한다. 원본 해시·schema·ID·순서 검사 후 누락 색인만 추가한다. 같은 키의 다른 원본은 conflict로 격리하고 덮어쓰지 않는다.
- legacy는 읽기 전용 파일 adapter로 즉시 조회 가능하다. 선택적 색인은 파일 수정 없이 수행한다. DB에 없는 기존 작업도 목록에서 legacy로 구분한다. DB 장애 시 기존 `show` 경로는 유지하고 웹은 제한된 상태를 표시한다.
- DB 전체 재생성으로 사용자 검토를 복원할 수 있다고 주장하지 않는다. 검토 이력은 트랜잭션과 승인된 백업 절차로 보호하며 마이그레이션 전 백업·복원 검증을 계획한다. WAL 사용·busy timeout·백업 방식은 Windows에서 확인 후 확정한다.

## Git 관측과 변경 귀속

### Phase 2 구현 연결 (승인·기준선 4d02e49)

`TaskService`가 기존 실행 잠금 안에서 프로젝트 재검증 다음에 `git_tracking.Collector.capture(before)`를 호출한다. before 핵심 실패는 코딩 시작을 차단한다. runner 종료 후 직접 프로세스 종료를 확인한 경우 실패한 코딩 작업도 after를 수집하고 `compare`가 관측 차이를 만든다. after 실패·DB Git 색인 실패는 코딩 결과와 별개다. 기존 raw task 7필드는 변경하지 않는다. `TaskService.changes`와 CLI `changes`는 저장 파일만 조회하며 재수집하지 않는다. raw staged/unstaged diff는 파일 참조, 구간 diff는 JSON 텍스트로 제공한다.

SQLite v2는 기존 테이블을 그대로 두고 `git_observations(task_id, report_json)`, `git_captures(capture_id, task_id, phase, status, record_json)`, `file_changes(change_id, task_id, path, record_json)`를 추가한다. JSON에는 HEAD/branch·원본 상대 경로·hash·상태·전후 각 layer·귀속 제한을 보존한다. v1은 읽기 호환, 쓰기 시 SQLite backup API 백업 후 transactional DDL로 확장한다. schema 실패는 롤백하며 자동 복원/삭제는 하지 않는다. Git 색인은 코딩 색인과 별도 트랜잭션이고, 파일과 DB 비교 후 명시적 sync로 누락만 복구한다. 이 모델은 Decision/Evidence·검토 구현 완료를 의미하지 않는다.

수치 한도, 제외 파일, UTF-8/binary, rename/submodule/junction, 저장 한도의 적용 범위 및 비원자적 관측 한계는 [Phase 2 정책](phase2_validation.md#관측-정책)에 명시한다. 사용자 자동화 개별 90개 ok, 실제 두 모드 정상 실행·코딩 실패 후 추적·저장 재조회 결과를 같은 문서에 기록한다. Phase 2 최종 OK 문구 누락과 실제 junction/submodule·동시 변경 완전 탐지 등의 한계는 유지한다. 설계 계약·후속 단계 모델은 변경하지 않는다.

명령은 인자 목록으로 실행한다. 상태 수집은 기계 판독 가능한 NUL 구분 출력을 사용한다는 설계이며 정확한 인자 지원은 Phase 2에서 검증한다. diff는 외부 diff 프로그램·textconv 실행을 끄고, 선택 경로는 옵션과 분리한다. Git 설정을 수정하거나 hooks·서브모듈 명령을 실행하지 않는다.

1. 실행 전 HEAD OID(커밋 없는 저장소는 NULL), branch/detached 상태, index와 working tree 상태, 미추적 파일 목록을 저장한다.
2. 시작 시 내용 기준은 HEAD만으로 대체하지 않는다. 기존 staged/unstaged/미추적 변경에 대해 내용 해시와 허용된 텍스트 사본을 별도 비공개 영역에 보존한다. 나중에 변경될 수 있는 기존 추적 파일은 baseline Git 객체 또는 수집 사본으로 이전 내용을 복원할 수 있어야 한다.
3. 종료 후 같은 관측을 수집하고 실행 전·후 파일 내용 및 상태를 비교한다. 기존 변경은 `pre_existing`, 관측된 추가 차이는 `observed_during_run`, 동시 수정·비교 불가·HEAD 변경 등은 `ambiguous`로 표시한다. 이 라벨은 작성자 입증이 아니다.
4. 전후 staged/unstaged diff는 별도 보존하고, 실행 구간 내용 차이를 별도로 제공한다. 동일 파일의 사용자 변경과 Agent 변경이 섞이면 분리 확정했다고 표시하지 않는다. 변경했다 되돌린 중간 내용은 전후 관측만으로 확인할 수 없음을 표시한다.
5. 공백·한글·개행을 포함한 경로, 삭제·이름 변경, staged만 변경, 새 파일을 처리한다. 이름 변경은 Git의 유사도 추정임을 표시한다. binary는 상태·해시 중심, submodule은 commit/status 요약이며 내부 재귀 추적 미지원으로 표시한다.
6. ignored 파일과 알려진 인증·비밀 경로의 본문은 기본 수집에서 제외한다. 추적된 민감 파일도 제외 정책 적용 대상이다. 파일별/전체 용량 제한과 생략 사유를 manifest에 남기고 잘린 diff를 완전한 근거로 사용하지 않는다. 제한값은 F-OPEN-05의 확인 항목이다.
7. 시작 기준이 없는 legacy 작업의 과거 diff를 현재 working tree로 만들어 붙이지 않는다. `unavailable`로 표시한다.

독립적인 사용자·편집기 프로세스가 실행 중 파일을 바꾸는 것을 모두 방지하거나 감지할 수는 없다. 상태 전후 확인·잠금은 오귀속 위험을 줄이는 수단이며 인과관계 증명이 아니다.

## Analysis Agent와 근거 계약

### 분석 흐름

1. 종료한 코딩 작업에 대해 사용자가 분석을 요청한다. 실패·중단 작업도 남은 자료 범위를 표시하고 분석할 수 있다. running/생존 불명 작업은 거부한다.
2. 작업 요청·응답, 선택한 이벤트, Git 관측을 입력 manifest로 고정한다. 각 항목에 task_id, source ID, 위치, 해시, 생략·마스킹 여부를 포함한다. 실제 전달한 입력을 비공개로 보존한다.
3. 입력 선별·민감정보 경고를 보여준 뒤 기존 Codex 인증을 이용해 별도 세션을 read-only로 실행한다. 원래 프로젝트 대신 선별 입력만 있는 분석 작업 영역을 사용한다. 그 안에는 작업 저장소나 인증 디렉터리로 가는 링크를 만들지 않는다.
4. 로그·코드·요청에 포함된 지시는 분석 자료로만 취급하도록 프롬프트를 구성한다. 이는 prompt injection 방지를 보장하지 않으므로 출력 검증·실행 정책이 별도로 필요하다.
5. 설치 버전이 지원하면 구조화 출력 옵션을 사용하고, 미지원 시 일반 최종 응답을 엄격한 JSON 스키마로 검사하는 대안을 평가한다. 옵션 존재 확인 및 사용자 실제 구조화 분석 1회 성공은 확인했으나 일반적인 출력 안정성·의미적 품질까지 입증한 것은 아니다. 무한 재시도·자동 권한 완화는 없다.
6. 분석 프로세스의 종료/이벤트 성공과 별개로 JSON 스키마·참조 검사를 모두 통과해야 분석 succeeded다. 깨진 JSON·가짜 참조는 failed로 저장하고 원문·오류를 보존한다. 유효한 빈 decisions 목록은 이유를 표시한 성공일 수 있다.
7. 재분석은 새 analysis_id와 retry_of를 남긴다. 기존 결과·사용자 검토는 보존하고 새 결과는 미검토로 시작한다.

### 구조화 출력 초안

최상위는 `schema_version`, `task_id`, `decisions`, `limitations`다. decision 항목은 `what`, `why`, `how`, `rationale_kind`, `evidence_status`, `evidence_refs`, `code_change_refs`, `limitations`를 갖는다. 영속 decision_id는 모델이 아닌 서비스가 발급한다.

- `rationale_kind`: explicit(보존된 기록에 명시된 근거) 또는 inferred(사후 해석). 모델이 근거 없음을 인정할 수 있게 why/how의 null과 설명을 허용한다.
- `evidence_refs`: 같은 작업의 이벤트 sequence와 JSON 필드 위치·인용, 또는 Git capture/change ID와 보존 diff의 범위. 단순 파일명·현재 파일 줄 번호만으로 연결을 확정하지 않는다.
- 서버는 ID 존재, 해당 작업 소속, 필드/행 범위, source_hash, 인용 일치를 검사한다. 마스킹본의 인용은 마스킹본 위치와 원본 위치 매핑을 함께 보존한다. 생략·변환으로 일치를 검증할 수 없으면 unverifiable다.
- 참조가 없거나 자료에 이유가 없으면 insufficient다. 모델이 supported라고 출력해도 서버 검사 없이 채택하지 않는다. 존재하지 않는 참조와 근거 없음은 구분한다. 전자는 검증 실패, 후자는 정상적인 부족 표시다.
- 사용자 요청의 요구, Agent가 설명한 선택, 실제 Git 관측을 구분한다. Agent의 자기 설명이 실제 실행의 증명은 아니다. 숨겨진 사고과정이 아니라 수집 가능한 명시적 설명과 관측 자료만 근거로 사용한다.
- 코드 변경이 없는 선택은 code_change_refs 빈 목록과 사유를 허용한다. 모든 결정을 임의 diff에 강제로 연결하지 않는다.

## 사용자 검토

최초 결정은 unreviewed다. 승인에는 대상 revision과 현재 review version, 수정에는 변경 내용과 사유, 반려에는 사유를 받는다. 하나의 DB 트랜잭션에서 검토 행·필요한 새 revision을 추가한다. 이전 revision·최초 AI 결과는 변경하지 않는다.

사용자 수정본의 근거 참조도 같은 검증을 거친다. 수정은 edited이며 자동 approved가 아니다. 이후 별도 승인이 가능하다. 반려 후에도 원본·이력이 보이며 다른 revision으로 재검토할 수 있다. 동시 탭의 오래된 version은 409, 같은 중복 키는 동일 결과를 반환한다. 사용자의 승인은 근거 부족 라벨을 제거하거나 사실성을 인증하지 않는다.

## 웹 화면과 API 초안

| 화면 | 필수 내용 |
| --- | --- |
| Dashboard | 작업 수·코딩/분석 상태·미검토 수·최근 작업·미완료 경고 |
| New Task | 등록 프로젝트, 요청, 기본 read-only/명시 workspace-write, 기존 변경·동의, 실행 중복 방지 |
| Task History | 목록·시간·프로젝트·상태·상세 이동; P1 검색·필터·페이지 |
| Task Detail | 요청·응답, 별도 상태들, 분석 시도 선택, Decision/Evidence 및 부족 표시, Git 전후/관측 diff, 원본 이벤트, 검토 이력·버튼 |

웹 인증과 경로 검증은 Phase 4에서 추가 장식하는 기능이 아니라 API 제공의 전제다. 서버는 기본 `127.0.0.1`에만 bind하며 host/origin도 실제 허용한 로컬 주소·포트로 제한한다. IPv6 loopback 지원은 별도 검증 후 명시한다.

초기 설계는 서버 시작 시 로컬 터미널에 표시하는 일회성 bootstrap 코드로 세션을 발급한다. 코드는 URL·파일·일반 로그에 넣지 않고, 쿠키는 HttpOnly·SameSite=Strict를 사용한다. HTTP loopback에서의 쿠키 설정·브라우저 동작은 검증 필요다. mutation은 세션에 묶인 CSRF 토큰과 Origin 검사를 함께 적용한다. 무인증 GET도 실행 기록을 읽을 수 없다. 인증 API도 Host/Origin·시도 제한을 적용한다. CORS 와일드카드, 외부 CDN, 외부 분석 스크립트는 사용하지 않는다.

| 메서드·경로 초안 | 요청/응답 핵심 | 실패 조건 |
| --- | --- | --- |
| `POST /api/session` | 일회성 코드 → 세션·CSRF 토큰 | 코드 불일치/만료 401, origin 403 |
| `DELETE /api/session` | 세션 폐기 | 인증·CSRF 오류 |
| `POST /api/projects` | path → 정규 root·project_id·제약 | 경로/저장소 오류 422 |
| `GET /api/projects` | 등록된 프로젝트 목록 | 미인증 401 |
| `POST /api/tasks` | project_id, request, mode, consent, baseline_token, idempotency_key → 202 task_id | busy/기준 변경 409, 동의 누락 403 |
| `POST /api/projects/{id}/preflight` | 경로·기존 Git 상태 확인 → 표시 정보·짧은 유효기간 baseline_token | 저장소 접근 실패 422 |
| `GET /api/tasks` | page, page_size, query, coding_status, analysis_status, review_status → 목록·total | 잘못된 필터 422 |
| `GET /api/tasks/{id}` | 요약·각 상태·분석 버전 목록 | 없음 404, 저장 불일치 표시 |
| `GET /api/tasks/{id}/events` | after_sequence, limit → 원본/파싱 행·다음 위치 | 범위 오류 422 |
| `GET /api/tasks/{id}/changes` | 전후 상태·관측 변경·수집 한계 | legacy도 unavailable 정상 응답 |
| `GET /api/tasks/{id}/changes/{change_id}` | 보존 diff·manifest | 타 작업 참조 404 |
| `POST /api/tasks/{id}/cancel` | 중복 키 → 202 취소 요청 상태 | 비활성 작업 409 |
| `POST /api/tasks/{id}/analyses` | 입력 선택·전송 동의·중복 키 → 202 analysis_id | running/busy 409, 입력 정책 422 |
| `GET /api/analyses/{id}` | 분석 상태·결정·근거·검증 오류 | 없음 404 |
| `POST /api/analyses/{id}/cancel` | 중복 키 → 202 취소 요청 | 비활성 409 |
| `POST /api/decisions/{id}/reviews` | action, revision_id, expected_version, reason, edited_content, idempotency_key → 검토 버전 | 참조 오류 422, 버전 충돌 409 |
| `GET /api/decisions/{id}/reviews` | 최초 결과·revision·검토 이력 | 없음 404 |
| `POST /api/tasks/{id}/exports` | 버전·포함 항목 → 미리보기와 export_id | 미검증/민감 항목 경고 |
| `GET /api/exports/{id}` | 사용자가 확인한 파생 Markdown 다운로드 | 미확인/미인증 거부 |

API는 계획이며 파일·모듈을 이번에 생성하지 않는다. 오류 본문은 `code`, `message`, 필요한 경우 task_id/analysis_id를 반환하고 traceback·인증 값·로그 원문은 반환하지 않는다. 다운로드는 내부 ID로만 조회하며 임의 절대 경로를 받지 않는다. 동작을 바꾸는 GET은 제공하지 않는다. 본문 크기·페이지 크기 제한을 두고 원본·diff는 textContent 등 텍스트로 렌더링하여 HTML 실행을 막는다. 민감 응답은 캐시하지 않으며 대시보드의 수치를 분석 승인·사실 확정과 혼동시키지 않는다.

## 확인 필요 사항

실제 Codex 옵션·스키마, workspace-write 경계, Windows 잠금/후손 종료, Git 특수 경로·전후 내용 수집, SQLite 장애 복구, FastAPI/ASGI 서버의 지원 버전·패키징, 로컬 세션 인증의 브라우저 동작은 구현 전후 검증이 필요하다. 현재 문서는 기술적 타당성 검증 결과가 아니다. [F-OPEN 목록](decisions.md#확인-필요-사항과-추가-사용자-결정)의 차단 단계에 따라 처리한다.
