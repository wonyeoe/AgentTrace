# AgentTrace 개발 지침

## 현재 Phase 5 종료 및 Phase 6 공개 준비

사용자는 독립 정적 Follow-up의 FIN-INS-01·02 Closed 가능 판정과 최종 독립 자동화 197/197(259.852초, OK·exit=0)을 근거로 두 결함 Closed를 승인했다. [종료 기록](docs/final/phase5_followup.md)을 따른다. Inspector는 직접 테스트를 실행하지 않았고 실제 브라우저 지연/장애 재현은 일정상 생략했다. Author 197/197(174.162초)와 구분한다. Phase 5 종료는 두 핵심 결함 수정·검증 범위에 한정한다.

사용자는 공개 준비 커밋 `59b5719`, 실제 이미지·README 커밋 `8029fe7`을 완료하고 저장소 주소를 https://github.com/wonyeoe/AgentTrace 로 확정했다. 기존 Git author/committer 이메일 공개를 허용하고 별도 라이선스 없이 진행하기로 결정했다. 동일 Windows PC의 새 **로컬 clone·Python 3.14 새 가상환경**에서 requirements-web.txt 설치·pip check·CLI/웹 도움말·웹 서버·로그인·빈 Task 대시보드 사용자 검증을 완료했다. F-REQ-13/F-NFR-01의 문서·이미지·로컬 설치/기본 실행 확인과 **미수행인 GitHub 공개 상태·원격 clone·다른 PC 검증**을 구분한다. 실제 Agent 추가 호출은 없다. [공개 준비 기록](docs/final/phase6_release.md)에 최종 읽기 전용 점검 결과와 한계를 보존한다. 요구사항 원문·우선순위는 변경하지 않으며 INS-01·02 Resolved, INS-03 Deferred, F-REQ-11 미완료, F-REQ-12 미구현을 유지한다. 이번에는 문서만 수정하며 제품 코드·사용자 데이터 변경, 전체 테스트 재실행, 실제 Agent 호출, 이력 수정, 라이선스 추가, commit/amend/push/공개를 하지 않는다. 아래 단계별 기록은 당시 범위다.

## Phase 5 Final Inspection Rework 당시 범위

사용자는 독립 Inspector의 `d967902` 정적 검토에서 보고된 Major FIN-INS-01·02 수정과 필수 문서 보완을 승인했다. 이전 Phase 4의 Phase 5 착수 금지는 당시 범위다. 현재는 분석 화면의 비동기 대상 혼동과 최종 분석 DB 실패 후 목록/필터 상태 불일치만 수정한다. [Inspection](docs/final/phase5_inspection.md)과 [Rework](docs/final/phase5_rework.md)를 따른다. Inspector는 직접 테스트를 실행하지 않았으며 Author의 회귀 검사와 구분한다.

- 신규 회귀 검사를 먼저 확인하고 전체 자동화는 한 번 실행한다. 가상 자료·실패 주입만 사용하며 실제 Agent 호출·사용자 기록 변경은 금지한다.
- Author 신규 회귀 Python 6/6·Node 24/24, 전체 한 번 197/197(174.162초, OK·exit=0)을 확인했다. 실제 브라우저와 독립 Follow-up은 대기다. 추가 변경·실패 근거 없이 전체 테스트를 반복하지 않는다.
- 당시 FIN-INS-01·02는 Author Reworked·독립 Follow-up 대기였다. 후속 사용자 승인 Closed는 위 종료 기록을 따른다. 기존 Phase 4 동의 UI Closed, INS-01·02 Resolved와 INS-03 Deferred를 유지한다.
- F-REQ-11 미완료, F-REQ-12는 제출 일정상 핵심 결함 수정·검증 우선으로 미구현, F-REQ-13·전체 공개 이력 감사는 Phase 6 범위다. 요구사항 원문·우선순위는 바꾸지 않는다.
- commit/amend/push/공개·Phase 6 착수·불필요한 리팩토링은 하지 않는다. explicit은 명시적 WHY의 검증 성공을 뜻하지 않으며 why=null의 근거 부족·의미 검토 한계를 보존한다.

## Phase 4 완료 기록 (당시 작업 범위)

사용자는 Phase 3 사용자 검증·최종 승인을 완료하고 기준선 `f977599`에서 Phase 4 구현을 요청했다. 착수 시 HEAD와 Clean 작업 트리를 확인했다. 아래 Phase 3·Phase 0의 문서화 전용/Phase 4 착수 금지는 당시 작업 이력이며 현재 요청을 제한하지 않는다.

- 현재 범위는 F-REQ-08 Human Review, F-REQ-09 로컬 웹, F-REQ-05 검토 저장, F-REQ-10 검색/필터다. 사용자 재검증과 완료 요청에 따라 **Phase 4 완료·동의 UI 결함 Closed**로 기록한다. 구현·Author 자동화·사용자 독립 검증을 구분하며 [Phase 4 기록](docs/final/phase4_validation.md)을 따른다. 사용자가 Phase 4 변경 28개를 커밋한 `b63a9f4`를 현재 기준선으로 확인했다. 후속 문서 보완은 별도 미커밋 변경이며 Phase 5는 착수하지 않는다.
- 중단 전 Author 187/187과 사용자 별도 PowerShell 186/187(196.812초·exit=1)을 구분한다. 사용자의 Phase 2 최종 os.replace WinError 5는 원인 미확정이며 샌드박스 setup 오류와 동일시하지 않는다. 재개 후 단독/30회 미재현과 저장 경계 3개 추가는 해결 증거가 아니다. 기존 187개를 유지한 총 190개 검증 및 사용자 재검증 상태는 Phase 4 기록을 따른다.
- 저장 오류 조사 재개 후 Author 자동화 190/190(141.128초, OK·exit=0)을 보존한다. 이후 사용자 실제 Coding/Analysis·Review·새로고침 보존은 통과했다. 서버 재시작과 Rework UI의 사용자 재검증은 별도다. StarletteDeprecationWarning을 별도로 보존하고 의존성 변경·경고 억제를 하지 않는다.
- 동의 UI 결함은 버튼 조건 누락·상단 오류 피드백 한계이며 권한 우회로 판정하지 않는다. Task/Analysis 조건별 버튼 비활성·인라인 오류·복구·중복 방지를 유지한다. 기존 190개에 실제 app.js 모의 DOM 검사 통합 1개를 추가했다. 테스트에는 Node.js 18 이상이 필요하며 외부 npm 패키지는 없다.
- UI Rework 후 Author 전체 191/191(147.753초, OK·exit=0), 내부 Node 시나리오 16/16과 사용자 독립 전체 191/191(167.992초, exit=0, Node.js v24.11.0)을 구분한다. 사용자 신규 UI 검사 PASS·Starlette 경고 발생을 기록한다. 서버 재시작 후 기존 Task/Decision 검토 상태 보존, workspace-write 미동의 비활성·사유, 동의 선택/해제, Analysis 전송 동의별 상태는 실제 브라우저 PASS다. 제출 일정상 5분 만료·Offline 오류·세부 복구의 실제 수동 검증은 생략했고 자동 회귀 범위에서만 확인했다. 이번 완료 문서화에서는 기능 구현·전체 테스트 재실행·실제 Agent 호출을 하지 않는다.
- FastAPI·Uvicorn·Vanilla HTML/CSS/JS를 사용한다. 웹은 기존 TaskService/AnalysisService와 공통 ReviewService/QueryService를 호출한다. 기존 CLI와 140개 테스트를 유지한다. 의존성은 requirements-web.txt/requirements-test.txt 및 로컬 .venv로 관리한다.
- 검토는 최초 AI Decision/Evidence와 독립한 append-only SQLite v4 이력이다. 첫 검토 쓰기 전 v3 백업, DDL·검토 트랜잭션, 버전/중복 키 검사, 사용자가 작성한 Why 표시를 유지한다. 근거 충분성·AI 분류·구조/참조 판정을 승인으로 바꾸지 않는다.
- 서버는 127.0.0.1·단일 worker, 일회성 로그인 코드·세션·Host/Origin·CSRF 검사, 안전한 텍스트 렌더링을 유지한다. 원본·DB 정적 서빙과 임의 파일/셸 API는 금지한다. 웹 실행은 작업별 동의 및 기존 공통 실행 잠금을 거친다.
- 자동화는 가상 자료·모의 Agent만 사용한다. 실제 Coding/Analysis 호출은 사용자 별도 실행 동의 전 수행하지 않는다. 샌드박스 임시 폴더 제한 때문에 승인받은 외부 테스트 실행은 제품 Codex 정책 변경과 구분한다.
- Phase 5 Why 추출 품질·explicit/why=null 의미 일관성·작업 수행과 결정의 구분 검토를 유지한다. INS-03 Deferred, 전체 sandbox/후손 종료/Prompt Injection 완전 방어 미검증을 보존한다.
- 기존 마일스톤·Inspection 원문을 변경하지 않는다. 커밋·push·Phase 5 착수는 하지 않는다. F-REQ-12 내보내기와 웹 취소 API 등 이번 요청 밖 항목은 요구사항을 삭제하지 않고 미구현으로 명시한다.

## 목적과 현재 단계

AgentTrace는 Codex CLI를 활용한 AI 코딩 과정에서 사용자 요청, AI 작업 기록, 기술적 의사결정과 근거, 코드 변경 이력을 연결하여 추적성을 제공하는 프로젝트다. 이 전체 목표와 첫 마일스톤의 구현 범위를 구분한다.

첫 마일스톤의 구현, 검증, 독립 Inspection, Rework 및 Follow-up은 완료되었다. 기존 완료 기준 4개 충족과 독립 Inspector의 종료 가능 판정에 따라 사용자가 첫 마일스톤의 개발 및 Inspection 종료를 결정했다. AgentTrace 전체 프로젝트가 완료된 것은 아니며 후속 개발 범위는 별도 요청을 따른다.

초기 설계 기준은 `0a6e754`, 최초 구현·Inspection 대상은 `f8a8f8d`, Rework·Follow-up 대상은 `a13a064`다. [독립 Follow-up 보고서](docs/inspection/followup_report.md)에 따라 INS-01·02는 Resolved, INS-03은 Deferred다. 검토한 Rework 범위 내 신규 결함은 0건이며 모든 잠재 결함의 부재를 뜻하지 않는다.

INS-03의 전체 하위 프로세스 종료 확인은 후속 개발 단계의 검증 항목으로 유지한다. Inspector가 전체 unittest와 실제 Codex 요청을 직접 재실행하지 않았고 원본 로그·기존 기록 전체 해시를 대조하지 않았다는 한계를 보존한다. 모의 테스트 통과는 실제 Codex 실행 검증을 대체하지 않는다. 첫 마일스톤 종료 문서화 기준은 `f8ed5d0`이며 당시의 보고서·요구사항·설계 결정·검증 이력은 보존한다.

사용자는 Phase 0 명세(`c98d1e0`) 및 Phase 1 완료를 승인했다. Phase 1 기준선은 `b5d363b`다. 사용자가 기존 24/24(2.228초), 신규 33/33(12.319초), 총 57/57 통과와 WinError 32·unclosed database 경고 재발 없음을 확인했다. 별도 실제 read-only·workspace-write 실행 및 조회도 성공했다. 상세 근거는 [Phase 1 검증 기록](docs/final/validation.md)에 보존한다. Phase 2는 사용자 승인 및 `4d02e49` 기준선 확립 완료다. 현재는 Phase 3 사용자 검증 결과 반영 완료·최종 승인 및 커밋 대기다. [Phase 2 기록](docs/final/phase2_validation.md)에 Rework·사용자 Follow-up 및 검증 한계를 구분하며 완료 승인을 대신하지 않는다.

## Phase 3 종료 문서화 당시 작업 범위 (이력)

사용자는 Phase 2를 승인하고 기준선 `4d02e49`를 확립했다. 현재는 **Phase 3 사용자 검증 결과 반영 완료·최종 승인 및 커밋 대기**다. Author Codex 자동화 140/140(144.602초)와 사용자 자동화 140/140(183.022초, 최종 OK·exit=0)을 구분한다. 사용자는 사용량 절약을 위해 Phase 2 성공 Task를 재사용하여 새 Coding 호출 없이 실제 read-only Analysis를 1회 수행했다. 구조·참조 검증, 근거 부족 처리, 원본 불변성, v2→v3 마이그레이션·재조회를 확인했다. 상세 근거는 [Phase 3 검증 기록](docs/final/phase3_validation.md)을 따른다. 이번 작업은 사용자 제공 결과의 문서화만 수행하며 제품·테스트 코드 수정과 테스트·Agent 재실행은 하지 않는다.

- F-REQ-06·07과 F-REQ-05의 분석 저장 범위만 구현한다. CLI 선별 입력 미리보기·해시 확인·전송 동의 후 별도 read-only 분석을 실행하고 코딩/분석 ID·세션·기록·상태를 분리한다.
- 기존 실행·권한·잠금·Task/Event/Git 원본 계약을 유지한다. 분석 실패나 재분석으로 코딩 결과·최초 분석을 덮어쓰지 않는다. SQLite 분석 테이블은 최초 분석 쓰기 때 v2 백업 후 v3로 확장한다.
- 저장 자료는 신뢰할 수 없는 데이터다. 참조/인용의 정합성 검증과 의미적 타당성을 구분하며 모든 결정은 unreviewed/human_review_required다. Phase 4의 승인·수정·반려·웹 UI는 구현하지 않는다.
- 입력 선택·민감 패턴 제외·용량 제한 및 생략 사유를 명시한다. 실제 실행 기록·DB·diff·개인 절대 경로·인증 값은 Git에 포함하지 않는다. 인증 파일을 직접 읽거나 복사하지 않는다.
- 모의 테스트와 실제 검증 1회 범위를 구분하고 최종 승인을 대신하지 않는다. 실제 재분석·분석 실패는 미수행이다. 명시적 Why 추출 품질, explicit과 why=null의 의미 일관성, 작업 수행 내용과 기술적 결정의 구분은 Phase 5 Inspection 후속 검토 대상이다. 전체 sandbox·후손 종료·Prompt Injection 완전 방어는 미검증이며 INS-03은 Deferred다. 전체 민감정보 검사·독립 Inspection도 후속 범위다.
- 의존성 추가 설치·권한 정책 완화는 하지 않는다. 테스트 임시 폴더 접근 제한으로 승인받아 샌드박스 밖에서 수행한 모의 테스트는 제품의 Codex sandbox 설정 변경과 구분한다.
- 이번 작업에서는 커밋·push·Phase 4 착수를 하지 않는다. 기존 마일스톤·Inspection 원문과 검증 이력을 보존한다. 아래 Phase 0 범위는 과거 단계의 기록이다.

## 최종 개발 Phase 0 범위

사용자는 로컬 웹 대시보드, 별도 Codex CLI Analysis Agent, 웹 UI와 CLI 양쪽 실행, Windows 우선, GitHub Public 공개 방향을 확정했다. 기술 스택은 Python, Codex CLI, SQLite, FastAPI, HTML/CSS/JavaScript, Git CLI, unittest다. 별도 유료 API Key를 요구하지 않고 기존 Codex 인증을 활용하며 인증 값은 읽거나 복사하지 않는다.

이번 단계에서 작성·갱신할 파일은 다음 여섯 개뿐이다.

- [최종 요구사항](docs/final/requirements.md): F-REQ-01~13, F-NFR-01~08, 우선순위·완료 기준 및 기존 M1 연결
- [최종 아키텍처](docs/final/architecture.md): 공통 서비스·데이터 모델·실행/분석 흐름·API 초안
- [최종 설계 결정](docs/final/decisions.md): F-DEC 결정, 대안·한계, F-OPEN 확인·결정 목록
- [개발 계획](docs/final/development_plan.md): Phase 0~6 의존 관계·범위·종료 기준
- [검증 계획](docs/final/validation_plan.md): 요구사항별 정상·실패·보안·회귀·실제 검증 계획
- `AGENTS.md`: 기존 종료 상태와 새 단계 운영 지침

기존 기획서 원문은 저장소에서 확인하지 못했다. 사용자 제공 최종 요구사항을 기존 기획서의 원문처럼 서술하지 않는다. 확인하지 않은 기술 타당성은 가정·확인 필요로 표시한다. 명세의 계획과 현재 소스의 구현 상태를 구분한다.

Phase 0에서는 기능 구현, 기존 소스·테스트 수정, 의존성 설치, 실제 Codex 테스트 요청, 기존 실행 기록·인증 정보 열람/변경, 기존 마일스톤·Inspection 원문 변경, Git 커밋·push, 승인 정책·샌드박스 설정 변경을 하지 않는다. 독립 Inspection과 Analysis Agent는 후속 제품·검증 계획이며 이번 문서 작성을 위해 외부 Agent를 호출하지 않는다.

## 최종 개발 운영 원칙

- 기존 M1-REQ-01~07·DEC-01~10·완료 기준·검증 결과·Inspection 원문·Git 이력을 보존한다. 새 요구사항·설계는 `docs/final/`에 구분하고 우선순위를 임의로 변경하지 않는다.
- CLI와 웹은 공통 서비스 로직을 사용한다. 기존 `agenttrace.py` 호출면, JSON/JSONL 계약, 24개 테스트의 검증 기준을 유지한다. SQLite 도입으로 기존 기록을 강제 변환·삭제하지 않는다.
- Coding Agent와 Analysis Agent의 실행 ID·세션·원본 기록·상태를 구분한다. Analysis는 항상 읽기 전용이며 분석 실패가 코딩 실행 결과를 덮지 않는다.
- 명시적으로 기록된 근거와 사후 추론을 구분하고 실제 존재하는 원본 이벤트·코드 변경에 대한 참조를 검증한다. AI 결과는 사용자 검토 전 확정 사실이 아니다. 사용자 수정 후에도 최초 분석과 검토 이력을 보존한다.
- 외부 프로젝트의 정규 경로·저장소 경계를 검증한다. 기본 read-only를 유지하고 workspace-write는 작업별 대상·모드에 대한 명시 동의가 있어야 한다. 정책 거부를 자동 완화·우회하지 않는다.
- 실행 전 기존 사용자 변경과 실행 구간 관측 차이를 구분한다. 모든 Git 변경을 Agent가 만든 것으로 단정하지 않으며 자동 reset/clean/stash/commit 등으로 기존 변경을 정리하지 않는다.
- 로컬 웹은 localhost 범위, 인증·Host/Origin·CSRF 방어, 입력·출력 검증을 설계·검증한다. CLI/웹의 중복 실행을 공통 잠금과 중복 키로 통제한다. 정확한 설계는 최종 아키텍처를 따른다.
- 원본·DB·diff·분석·보고서 등 개인 실행 산출물은 비공개로 보존한다. Public 공개는 추적 파일·이력·산출물 점검 후 별도 승인 범위에서 수행한다. 민감정보가 발견되면 값을 출력하거나 임의 삭제·이력 재작성하지 않는다.
- F-REQ-11은 INS-03의 후속 검증 항목이다. 실제 전체 후손 종료 증거 없이 Deferred를 Resolved로 바꾸지 않는다. 새 판정은 후속 기록에 남기고 기존 보고서는 보존한다.
- 단계별 구현·검증·승인 상태를 구분한다. 새 요구나 의존성이 필요하면 근거·범위 영향을 먼저 제시하고, 실제/모의 검증과 미수행 한계를 보고한다.

## 첫 마일스톤 범위

- Codex CLI 실행 이벤트를 수집·저장하고 하나의 작업 ID에 연결하는 최소 데이터 경로를 검증한다.
- Windows에서 Python `subprocess`로 `codex exec --json`을 실행한다.
- Python 표준 라이브러리를 우선 사용하고, JSON과 JSONL 파일로 로컬에 저장한다.
- CLI를 통해 작업 실행과 저장 기록 조회 기능을 제공한다.
- 사용자 요청, Codex 세션 ID, AI 응답, 작업 완료 상태를 작업 ID에 연결한다.
- 실행 실패와 비정상 이벤트를 기본적으로 처리한다.
- 요구사항과 검증 방법은 [첫 마일스톤 명세](docs/milestone1.md)를 따른다. 기존 완료 기준을 임의로 변경하지 않는다.

## 구현 원칙

- 문서, 설명, 사용자 대상 안내는 한국어로 작성한다. 소스코드의 변수, 함수, 클래스, 모듈 및 저장 데이터 필드 식별자는 영어를 사용한다.
- 사용자 입력을 셸 명령 문자열에 직접 결합하지 않는다. 인자 목록 전달을 우선하고 Windows의 실제 Codex 실행 파일 또는 래퍼 형태를 확인한 뒤 호출 방식을 결정한다.
- 작업 ID는 AgentTrace가 실행 전에 생성한다. Codex 세션 ID와 구분하며, 실행 실패 시에도 작업 ID를 유지한다.
- 표준 출력의 JSONL 이벤트와 표준 오류를 구분한다. 원본 이벤트를 보존하고 파싱 오류 또는 알 수 없는 이벤트를 성공으로 오인하지 않는다.
- 종료 코드와 실제 이벤트를 함께 확인하여 완료 상태를 판정한다. 실패한 실행이나 중단된 실행을 성공으로 저장하지 않는다.
- 저장 데이터는 프로그램 재시작 후에도 조회할 수 있어야 한다. 세부 저장 계약과 실패 처리 기준은 명세를 따른다.
- 의미 있는 변경에는 범위에 맞는 검증을 수행하고, 실행한 검증과 수행하지 못한 검증을 구분하여 보고한다. 실제 Codex 실행 없이 마일스톤 완료를 주장하지 않는다.

## 제외 범위 및 기록 보호

첫 마일스톤에는 Git diff 및 커밋 자동 연동, LLM 기반 의사결정 분석, SQLite, 웹 UI, 다중 AI 에이전트 지원을 추가하지 않았다. 이 제외 범위는 과거 마일스톤의 기준으로 보존한다. 최종 개발에는 사용자가 요청한 Git 변경 추적·SQLite·Analysis Agent·웹 UI를 새 범위로 계획하되 Phase 0에서 구현하지 않는다. 자동 커밋·push와 범용 다중 Agent 병렬 실행은 이번 최종 요구사항에 포함되지 않는다. 새로운 요구사항이나 의존성이 필요하면 근거와 범위 영향을 먼저 제시한다.

실행 기록은 저장소 루트의 `data/` 아래에 보관한다. 사용자 요청, 응답, 이벤트, 오류 출력에는 민감정보가 포함될 수 있으므로 Git에 포함하지 않는다. 인증 정보는 문서, 예제, 테스트 데이터에 복사하지 않는다. 문서 예제에는 가상 값만 사용한다.

`.gitignore`는 이미 추적 중인 파일을 제거하지 않는다. 커밋이 별도로 요청되면 추적 파일과 변경 내용을 확인한다. 인증 정보나 기존 사용자 파일을 임의로 삭제하지 않는다.
