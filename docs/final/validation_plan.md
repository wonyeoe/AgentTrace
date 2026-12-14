# 최종 개발 검증 계획

## Phase 5 종료 및 Phase 6 검증 상태

Author 신규 Python 6/6, Node 24/24, 전체 197/197(174.162초)와 사용자 독립 전체 197/197(259.852초), 모두 OK·exit=0을 구분한다. 독립 Inspector는 정적 Follow-up만 수행했고 기준 완화·변경 범위 내 중대한 회귀 미발견, 추가 Rework 불필요·두 결함 Closed 가능으로 판단했다. 사용자 승인으로 FIN-INS-01·02 Closed다([종료 기록](phase5_followup.md)). 실제 브라우저 지연 응답·장애 재현은 일정상 생략했으며 실제 Agent 추가 호출은 없다.

사용자는 공개 준비 커밋 `59b5719`, 실제 이미지·README 커밋 `8029fe7`을 완료하고 저장소 주소를 https://github.com/wonyeoe/AgentTrace 로 확정했다. 기존 Git author/committer 이메일 공개를 허용하고 별도 라이선스 없이 진행하기로 결정했다. 동일 Windows PC의 새 **로컬 clone·Python 3.14 새 가상환경**에서 requirements-web.txt 설치·pip check·CLI/웹 도움말·웹 서버·로그인·빈 Task 대시보드 사용자 검증을 완료했다. F-REQ-13/F-NFR-01의 문서·이미지·로컬 설치/기본 실행 확인과 **미수행인 GitHub 공개 상태·원격 clone·다른 PC 검증**을 구분한다. 실제 Agent 추가 호출은 없다. [공개 준비 기록](phase6_release.md)에 최종 읽기 전용 점검 결과와 한계를 보존한다. 요구사항 원문·우선순위는 변경하지 않으며 INS-01·02 Resolved, INS-03 Deferred, F-REQ-11 미완료, F-REQ-12 미구현을 유지한다. 이번에는 문서만 수정하며 제품 코드·사용자 데이터 변경, 전체 테스트 재실행, 실제 Agent 호출, 이력 수정, 라이선스 추가, commit/amend/push/공개를 하지 않는다. 아래 단계별 기록은 당시 범위다.

## Phase 5 Rework 검증 연결

FIN-INS-01은 두 Decision 이상의 Review 지연·Task/Analysis 전환·동일 ID 재방문·고정 출처/Review 대상·오래된 동작 차단·이미 전송한 POST 결과 격리를 실제 app.js 모의 DOM으로 검사한다. FIN-INS-02는 성공/실패 최종 DB 실패 주입, 실행 중 및 원본 확인 불가, 상세/CLI/웹/필터 일치, 원본 불변, 명시적 sync와 중복 방지를 검사한다. 기존 191개를 유지하며 신규 Python 6개로 197개, 내부 Node 시나리오는 24개(중복 합산하지 않음)다. 신규 검사 확인 후 전체 자동화를 한 번 실행한다.

결과·실제 브라우저 잔여 검증은 [Rework 기록](phase5_rework.md), 사용자 전달 독립 정적 지적은 [Inspection 기록](phase5_inspection.md)을 따른다. Inspector는 직접 테스트를 실행하지 않았고 독립 Follow-up은 대기다. 기존 Phase 4 사용자 PASS/생략 범위를 이번 수정의 실제 검증으로 재사용하지 않는다. F-REQ-11/INS-03 미완료·Deferred, F-REQ-12 미구현, F-REQ-13·전체 공개 이력 감사의 Phase 6 범위를 유지한다.

## Phase 4 검증 연결

사용자 186/187 결과의 Phase 2 os.replace WinError 5를 별도 추적한다. 기존 테스트를 변경하지 않고 내부 파일 핸들 종료·최종 교체 실패 시 보존·Windows 공유 충돌 3개를 추가했다. 이후 동의 UI Rework는 Node 모의 DOM 16개 시나리오를 실행하는 unittest 1개를 추가하여 전체 191개다(16개를 중복 합산하지 않음). 미재현을 해결로 판정하지 않으며 상세 결과는 Phase 4 기록을 따른다. StarletteDeprecationWarning은 별개다.

사용자 실제 웹 Coding/Analysis·Decision/Evidence·Human Review·브라우저 새로고침 보존 이후, 독립 자동화 191/191 PASS(167.992초, exit=0, Node.js v24.11.0)·신규 UI PASS·기존 Starlette 경고를 보고받았다. 서버 재시작 후 기존 Task/Decision 검토 상태 보존, workspace-write 미동의 비활성·사유, 동의 선택/해제, Analysis 전송 동의별 버튼 갱신은 실제 PASS다. 사용자 요청에 따라 동의 UI 결함 Closed·Phase 4 완료로 기록한다. 제출 일정상 5분 만료·Offline 오류·세부 복구의 실제 수동 검증은 생략했고 자동 회귀 범위에서만 검증했다. 전체 브라우저 시각/키보드/접근성 검증을 뜻하지 않는다. Node.js 18 이상은 UI 테스트 도구이며 제품 실행 의존성이 아니다. 기존 미검증 한계와 INS-03 Deferred를 유지하며 이번에는 테스트를 반복하지 않는다.

Phase 3 사용자 승인 기준선 `f977599` 이후 F-VAL-05/08/09/10, F-SEC-02~06, F-REG-01/02에 Phase 4 테스트를 추가한다. 기존 140개 테스트 파일·판정 기준은 변경하지 않는다. 새 검증은 append-only 검토·충돌·저장 실패·v4 migration/백업·재시작·CLI 일치, 모의 Agent/API/실제 loopback HTTP·인증/Origin/CSRF/비신뢰 입력·검색을 포함한다. [Phase 4 기록](phase4_validation.md)에 실행 결과를 적으며 계획만으로 통과 처리하지 않는다.

사용자 실제 브라우저 검증은 기존 Phase 3 가상 Task/Analysis 재사용으로 먼저 수행한다. 조회/Preview/검토/검색/재시작은 실제 Codex 호출이 필요 없다. 새 코딩/분석 실행 검증은 별도 동의 시에만 수행하고 미수행이면 웹 실제 연동 미검증으로 남긴다. Author 자동화 성공은 사용자 실제 검증·독립 Inspection·Phase 4 최종 승인을 대신하지 않는다. 아래 Phase 3 승인 대기는 당시 이력이며 현재는 사용자 승인 완료다.

## Phase 3 검증 추가

신규 50개와 기존 90개, 총 140개 자동화는 Author 144.602초, 사용자 183.022초에 모두 PASS했다. 사용자는 최종 OK와 exit=0을 확인했으며 회귀 결함을 발견하지 못했다. 실제 검증은 새 Coding Task를 만드는 최초 계획 대신 Phase 2 성공 Task 재사용·Analysis 1회로 수행했다(사용량 절약). read-only·세션 분리, 입력 해시, 7개 source/omissions=0, Decision 4개·Evidence 8개·관계 3개, 부족 근거, 원본 불변성, 실제 v2→v3·재조회 결과를 확인했다. 실제 재분석·분석 실패는 미수행이며 모의 테스트와 구분한다. [상세 결과 및 계획 대비 차이](phase3_validation.md)를 따른다. Phase 3는 사용자 최종 승인 및 커밋 대기다.

명시적 Why 추출 품질, rationale_kind=explicit과 why=null의 의미 일관성, 일부 결과가 기술적 결정보다 작업 수행 내용에 가까운 점은 Phase 5 Inspection 검토 대상이다. 의미적 타당성을 구조·참조 검증으로 대신하지 않는다. Prompt Injection 완전 방어·전체 sandbox·후손 종료, 전체 민감정보 검사·독립 Inspection은 남아 있다. INS-03 Deferred와 기존 단계별 검증 기준을 유지하며 이번에 테스트를 재실행하지 않는다.

Phase 2 검증 이력: 최초 74/89 실패 후 check-ignore 환경변수 오류 수정 및 회귀 1개 추가. 사용자가 MVP 24/24·Phase 1 33/33·Phase 2 33/33 개별 결과 모두 ok를 확인했다. 관측된 실패·오류는 없으며 Phase 2 사본의 마지막 OK 문구 누락으로 개별 결과 기준이다. 실제 두 모드 정상 실행·코딩 실패 후 추적·재조회도 확인했다. 이후 **사용자 승인 및 기준선 4d02e49 확립 완료**이며 당시 결과는 에이전트의 재실행 또는 독립 Inspection 결과가 아니다.

Phase 2의 [33개 테스트·실제 사용자 결과·절차](phase2_validation.md)를 따른다. 기존 57개 기준은 유지한다. 자동화의 가상 Codex·로컬 Git/SQLite·실패 주입과 실제 Codex 실행 증거를 구분한다. junction/submodule 실제 경계·동시 변경 완전 탐지·전체 sandbox·전체 후손 종료는 미검증이다. 전체 소스·Git 이력 민감정보 검사와 독립 Inspection도 남아 있다. 나머지 단계의 검증 계획은 변경하지 않는다.

## 상태와 증거 구분

Phase 0 사용자 승인 검증 계획이다. 아래 검증은 Phase 0에서 실행하지 않았다. Phase 0에서는 실제 기능 구현·패키지 설치·Codex 요청·기존 실행 기록 열람을 수행하지 않았다. Phase 1 이후의 실제 수행 결과는 별도 validation.md에 기록한다. 기존 [검증 기록](../validation.md)과 [Follow-up](../inspection/followup_report.md)의 결과를 보존하며 새 검증 결과로 재사용하지 않는다.

요구사항·완료 기준은 [requirements.md](requirements.md), 단계는 [development_plan.md](development_plan.md)를 따른다. 기존 기획서 원문은 확인하지 못했다. 이 문서는 최종 요구사항을 검증하기 위한 새 계획이다.

검증 분류:

- 정적: 코드·문서·추적 목록·설정 검토. 실제 실행 결과를 입증하지 않는다.
- 모의: unittest의 가상 이벤트, mock, Python 자식 프로세스, 가상 장애. Codex 실제 연동 증거가 아니다.
- 로컬 통합: 임시 Git 저장소·SQLite·HTTP 서버·브라우저와 실제 파일/프로세스 동작. Codex를 모의했으면 별도 명시한다.
- 실제 Codex: 승인된 통제 프로젝트에서 기존 인증으로 실제 Coding/Analysis 실행. 인증 값·원본 개인 기록을 공개 증거에 복사하지 않는다.
- 독립 검토: 구현자와 구분한 Inspector의 검토. 무엇을 직접 재현했는지와 문서 증거만 검토했는지를 명시한다.

Phase 0 작성 당시 모든 사례는 `미수행(Phase 0 계획)`이었다. 현재 Phase 1 사용자 수행 결과는 [validation.md](validation.md)에서 별도로 관리한다. 최초 마일스톤 20개 및 Rework 이후 24개 통과는 과거 기록이며 새 결과와 구분한다.

현재 사용자가 기존 24개·신규 33개 자동화 테스트 통과와 별도 실제 두 실행 모드의 정상 실행·재조회를 확인했다. F-VAL-01의 Phase 1 범위, F-VAL-02의 CLI 범위, F-VAL-03의 두 모드 정상 경로, F-VAL-05의 저장 기반에 해당하는 증거로 한정한다. 각 검증 묶음에 포함된 모든 미래 사례가 통과한 것은 아니다. 특히 전체 sandbox 권한 경계·Analysis·검토 이력·백업/복원·F-VAL-11 전체 후손 종료는 완료로 처리하지 않는다. F-REG-01 기존 회귀는 통과했으며 F-REG-02의 실제/모의 구분도 결과 문서에 유지한다.

## 기능 요구사항 추적 표

각 행은 정상·실패·경계·보안 사례를 묶은 검증 묶음 ID다. 구현 단계에서 세부 사례 번호를 추가해도 상위 연결을 유지한다.

| 검증 ID / 요구사항 / 단계 | 방법과 정상 사례 | 실패·경계·보안 사례 | 통과 증거와 한계 |
| --- | --- | --- | --- |
| F-VAL-01 / F-REQ-01 / 1, 5 | 기존 24개 unittest 유지·실행, 기존 run/show·종료 코드·한글 요청·복수 응답, 실제 read-only 정상 작업과 새 프로세스 재조회 | 깨진 JSON/UTF-8/큰 지수·필수 이벤트 누락·시작/저장 오류, legacy 조회에서 DB·Codex 미호출 | 회귀 목록·결과, 실제 작업 ID와 저장 필드 대조. 24개 통과만으로 실제 연동 완료 아님 |
| F-VAL-02 / F-REQ-02 / 1 | 임시 외부 Git repo 등록, root와 하위 경로·공백·한글 경로, 실제 cwd 대조 | 없음·비Git·bare·UNC·장치 경로·경로 탈출·junction 교체·Git 소유권 거부. 실행 직전 경로 바뀜 | 거부 사례에서 subprocess 미호출, 승인 root와 cwd 일치. 지원 밖 경로는 오류로 안내 |
| F-VAL-03 / F-REQ-03 / 1, 5 | 두 모드 인자 단위 검사 및 통제 repo 실제 실행. read-only 읽기 작업, workspace-write 승인한 가상 파일 변경 | 동의 없음·기본 모드·쓰기 경계 밖 시도·Analysis 쓰기 시도·정책 거부·미지원 버전. 비밀 없는 경계 밖 sentinel 불변 확인 | 모드·대상·동의·시각·버전·파일 전후 해시, 승인 우회 옵션 없음. mock 인자 검사는 sandbox 강제 증거 아님 |
| F-VAL-04 / F-REQ-04 / 2, 5 | 로컬 Git fixture: clean, staged/unstaged, 동일 파일 기존 dirty+추가 수정, 미추적 수정/추가/삭제, 이름 변경, 커밋 없는 repo, detached HEAD | 바이너리/큰 파일/개행 경로/민감 경로/submodule, 외부 동시 수정, HEAD/index 변경, git 실패·출력 손상·수집 중 파일 변화 | before/after manifest·수작업 예상 diff 비교. 기존 변경은 분리, 불확실은 ambiguous/partial. Agent 작성자 입증이라고 주장하지 않음 |
| F-VAL-05 / F-REQ-05 / 1, 5 | 새 파일+SQLite 연결·재시작 조회·외래키/유일성, 가상 legacy 무변환 조회·멱등 색인 | 파일 저장 전/후 DB 실패, DB lock/full/corrupt, 동일 ID 다른 해시, 마이그레이션 실패, 재색인 재시도·검토 이력 백업 복원 | 파일/DB 기준과 sync 상태 일치, 실패를 전체 성공 처리하지 않음. legacy fixture 바이트 불변. 모의 disk full은 실제 장치 장애 검증 아님 |
| F-VAL-06 / F-REQ-06 / 3, 5 | 가상 구조화 출력 검사 및 실제 별도 Analysis 세션, input manifest·버전·세션·raw 경로 분리 | malformed JSON/schema, 실패 exit/event, timeout·중단·비대화형 거부, 과대 입력, 재시도, 빈 결정 결과, 입력 내 악성 지시 | 분석 성공에 실행+스키마+참조 검사 필요. 분석 실패 후 coding_status·최초 분석 해시 불변. 실제 분석 1건 이상을 별도 기록 |
| F-VAL-07 / F-REQ-07 / 3, 5 | 사람이 정한 가상 원본·결정·인용 정답과 비교. 명시 이유·사후 추론·코드 변경 없는 결정·부족 자료 사례 | 없는 event/change ID, 다른 task ID, 잘못된 행 범위/quote/hash, 잘린 diff, 마스킹본 위치 오류 | 무효 참조는 수용 0건이어야 함. 부족 자료는 insufficient/unverifiable. supported가 의미적 진실 판정이 아님. 실제 분석은 정답 대비 누락·오추출도 보고 |
| F-VAL-08 / F-REQ-08 / 4, 5 | 승인/수정/반려 및 수정 후 승인, 재시작 이력, 사용자 수정 참조 검사 | 오래된 version의 동시 탭, 중복 키/다른 본문, 반려 후 재분석, 없는 revision, DB 저장 실패 | 원본·이전 revision 불변, action·사유·시각·전후 내용 보존. 충돌 409, 검토 트랜잭션 부분 반영 없음 |
| F-VAL-09 / F-REQ-09 / 4, 5 | 네 화면 흐름을 브라우저로 수동 검증, API unittest/통합, CLI 생성 작업 웹 조회 및 웹 생성 작업 CLI 조회 | 이중 클릭·CLI/웹 동시 실행·연결 끊김·새로고침·서버 재시작·부분 실패·HTML 주입·취소 중 새 실행 | ID·상태·원본 연결 동일, 중복 subprocess 없음, 미완료 안내·상태 분리. 인증/CSRF는 F-SEC-03도 통과해야 함 |
| F-VAL-10 / F-REQ-10 / 4, 5 | 가상 다수 작업의 한글·영문·부분 문자열 검색, 상태 조합·정렬·페이지 | 빈 결과, 특수문자/SQL 주입 문자열, 잘못된 필터, 동일 시각 정렬, 페이지 사이 새 작업 | 예상 ID 집합·total·안정적 정렬 비교. 검색 대상은 요청/응답/결정으로 표시하며 원본 로그 전문 검색을 주장하지 않음 |
| F-VAL-11 / F-REQ-11 / 5 | Windows 통제 child/grandchild fixture 및 가능한 실제 Codex 후손 시나리오, 정상·Ctrl+C·API 취소·timeout 전후 프로세스 확인 | terminate 실패·kill 지연·부모 강제 종료·서버 재시작·PID 재사용·실제 잔존 | PID+시작 시각·부모 관계·관측 시각·대기 기준 기록. 잔존 시 개선·재검증. 상태 저장만으로 해결 판정 금지; 실제 후손 미발생이면 미확인 명시 |
| F-VAL-12 / F-REQ-12 / 4, 5 | 미검토/수정/승인/반려 및 여러 분석 버전의 Markdown 미리보기·다운로드 | 실패 작업·부족 근거·Git 생략, 가상 토큰/개인 경로, 오래된 export, 임의 경로 다운로드 시도 | 선택 버전·상태·출처·한계 포함, 민감 기본 제외·사용자 확인, 원본 불변. 다운로드는 자동 공개가 아님 |
| F-VAL-13 / F-REQ-13 / 6 | 깨끗한 Windows 환경의 README 설치·CLI/웹 실행·가상 프로젝트 실습, 공개 후보 파일·전체 공개 이력/산출물 점검 | Codex 미설치·인증 미완료·지원 밖 버전·포트 충돌·DB 접근 실패, 제외 파일 강제 추적 탐지 | 실행 환경·명령·결과·제약, 기록/키 없이 가상 예제 재현. 실제 인증 값 미출력. 원격 공개 전 사용자 승인 별도 |

## 비기능·보안·회귀 검증

| 검증 ID / 요구사항 | 검증 방법 | 통과 조건 |
| --- | --- | --- |
| F-SEC-01 / F-NFR-01 | 가상 비밀 패턴을 넣은 fixture로 표시/분석/보고서 선별 검사, data·DB/WAL/SHM·diff·analysis·export·토큰 경로 ignore 검사, 추적 파일·공개 이력·배포 목록 별도 검사 | 알려진 fixture 비밀이 공개 대상에 포함되지 않음. 원본 비공개 유지, 인증 파일 수집 없음. 실제 발견 값은 출력하지 않고 위치·종류만 보고. 일반 비밀 탐지 100% 주장 금지 |
| F-SEC-02 / F-NFR-02 | 요청·경로에 따옴표, &, pipe, %, !, 개행, 한글, 옵션처럼 보이는 이름을 넣고 Codex/Git 호출 인자 관찰. SQL 바인딩 검사 | shell=False·인자 배열·stdin 유지, 입력으로 추가 명령/옵션/SQL이 실행되지 않음 |
| F-SEC-03 / F-NFR-03 | 바인딩 주소 확인, 미인증 조회·mutation, 악성 Host/Origin·DNS rebinding 형태, cross-site form/fetch·CSRF 누락·쿠키/코드 만료·재사용 검사 | 외부 bind 없음. 허용 origin+인증+CSRF 조합만 mutation 성공. 무인증 원본 조회 차단, GET 부작용 없음. 실제 브라우저에서 동작 확인 |
| F-SEC-04 / F-NFR-04 | 코딩 원본→분석→재분석→사용자 수정→보고서 전후 파일 해시/DB revision 비교 | 원본·최초 결과 불변, 새 버전과 출처 연결 유지, inferred를 explicit로 자동 승격하지 않음 |
| F-SEC-05 / F-NFR-05 | dirty fixture·기존 작업 fixture에 sentinel을 두고 조회/색인/분석/실패/중단 실행. 허용 범위 밖 변경 시도 | 보호 파일·이전 기록 불변, 자동 Git 정리·복원·commit 없음. 허용된 코딩 수정과 무단 덮어쓰기 구분 |
| F-SEC-06 / F-NFR-06 | 코딩 성공 뒤 분석/Git/DB 각각 실패를 주입하고 CLI/API/UI 조회 | 코딩 상태 불변, 각 실패·미완료가 별도 표시. UI/내보내기에서 전체 완료로 오표시하지 않음 |
| F-REG-01 / F-NFR-07 | 기존 테스트 메서드와 assertions의 정적 비교, Windows에서 전체 unittest 실행 | 기존 24개 삭제·완화·편의상 skip 없음. 원래 Windows 전용 조건은 보존. 실패는 수정 후 재검증하고 실제 결과 기록 |
| F-REG-02 / F-NFR-08 | 검증 결과 문서와 실제 증거 종류를 대조, Inspector의 직접 수행 범위 확인 | 모든 결과에 실제/모의/정적/문서 증거 구분, 미수행·제약 명시. 과거 결과를 이번 결과로 쓰지 않음 |

추가 보안 검증은 각 기능의 수용 조건이다. 원본 이벤트/분석/코드 diff의 HTML·스크립트 문자열은 문자로 표시되어야 한다. 파일 다운로드는 ID로 제한하고 경로 탈출·다른 작업 참조를 거부한다. prompt injection 사례는 분석 출력이 지시를 따르더라도 read-only·구조화 검증·근거 검증·미검토 표시가 유지되는지 확인한다. prompt만으로 안전을 보장하지 않는다.

## 기존 24개 테스트 보존 목록

근거: `tests/test_agenttrace.py`. 아래 이름·검증 의도를 회귀 기준으로 유지한다. Phase 0에서는 파일을 수정하거나 실행하지 않는다.

| 묶음 | 기존 메서드 | 보존할 검증 |
| --- | --- | --- |
| 정상·연결 | `test_success_and_response_order`, `test_uuid_collision_does_not_overwrite`, `test_new_process_reload` | 응답 순서·ID·stderr 분리, 충돌 보호, 새 프로세스 조회 |
| 실행 오류 | `test_start_failure`, `test_nonzero_exit` | 시작 실패·비정상 코드의 실패 기록 |
| 이벤트 | `test_invalid_json_preserved`, `test_unknown_event_allowed`, `test_missing_or_invalid_required_data`, `test_bad_utf8_preserved` | 원본 보존, 미지 유형 허용, 필수 데이터·오류 판정, 바이트 복원 |
| INS-01 회귀 | `test_overflow_event_preserves_raw_and_continues`, `test_nested_overflow_objects_and_arrays`, `test_unserializable_event_becomes_row_error` | 큰 수·중첩 구조·직렬화 오류의 행 보존 및 후속 수집 |
| INS-02 회귀 | `test_initial_save_failure_cli_reports_id_without_codex` | ID 안내·실패 종료·Codex 미호출·기존 기록 보호 |
| 저장·조회 | `test_missing_corrupt_and_traversal_lookup`, `test_atomic_save_failure_preserves_previous`, `test_final_save_failure_is_not_success` | 손상/경로 검증, 교체 실패 보호, 최종 실패를 성공으로 처리하지 않음 |
| 중단·정리 | `test_interruption_and_cleanup`, `test_running_lookup_notice_and_cli_errors`, `test_event_write_failure_stops_child`, `test_stop_timeout_uses_kill` | 처리된 중단·미완료 안내·쓰기 실패 정리·kill 경로 |
| 호출·설치·Git | `test_shell_false_and_stdin_prompt`, `test_default_command_keeps_policies`, `test_windows_npm_resolution`, `test_git_exclusions` | 인자/정책/환경 상속, 대표 npm 경로, 제외 규칙 |

이 테스트의 모의 terminate/kill 호출 확인은 후손 프로세스 종료 입증이 아니다. Windows npm 테스트는 모든 설치 구조·ARM64 지원 증거가 아니다. 제외 규칙 테스트는 기존 추적 파일·전체 이력 점검을 대체하지 않는다.

## 실제 통합 시나리오

사용자 승인 후 후속 단계에서만 수행한다. 민감정보 없는 가상 프로젝트와 요청을 사용하고 원본 기록은 비공개 data에 둔다.

1. CLI read-only 실행 → 작업 ID·원본·SQLite 확인 → 프로세스 종료 → CLI/웹 재조회.
2. 기존 staged/unstaged 변경이 있는 가상 repo에서 승인된 workspace-write 실행 → 기존 변경과 실행 구간 관측 차이 비교 → 임의 정리 없음 확인.
3. 같은 작업의 별도 read-only Analysis 실행 → 세션 분리·입력 manifest·구조화 출력·근거 검증 → 사용자 수정·승인·반려 → 최초 결과와 이력 조회.
4. 분석 실패를 유발하는 모의 사례와 실제 정상 분석을 구분 → 코딩 상태 불변·분석 오류·재시도 새 ID 확인.
5. CLI/웹 동시 요청·중복 클릭·취소·서버 재시작 → 중복 실행 차단·생존 불명 격리·기록 유지 확인.
6. 통제된 Windows 후손 프로세스 중단 → 실제 목록으로 종료 여부 검사 → 부족한 실제 Codex 후손 증거는 미확인으로 남김.
7. 검토 상태·생략·부족 근거를 포함한 보고서 미리보기 → 가상 민감 패턴 제외 → 다운로드.
8. README만 사용하는 새 환경 재현과 공개 후보 점검. 이 검증은 자동 commit/push/게시를 수행하지 않는다.

## 결과 기록 형식과 완료 판정

결과 문서는 후속 단계에서 별도로 작성한다. 각 사례에 다음 메타데이터를 남긴다.

- 검증 ID·연결 요구사항·사례·기대 결과
- 대상 커밋 또는 작업 트리 식별, Python/Codex/Git/라이브러리 버전, OS, 실행 시각
- 수행 주체, 실제/모의/통합/정적 구분, 사용한 가상 fixture와 실행 명령
- 실제 결과, 통과/실패/미수행, 근거 위치 또는 비공개 artifact ID
- 공개 가능한 요약, 미검증 범위·후속 조치, Inspector가 직접 재현했는지 여부

원본 로그·인증 값·개인 경로는 공유 문서에 붙이지 않는다. 해시·ID는 연결 증거이며 그 자체로 의미적 정확성을 입증하지 않는다. 실제 사용자 자료의 열람·해시 대조는 승인된 범위에서만 수행한다.

P0 기능과 관련 비기능 조건이 충족되어야 핵심 제품 완료를 판단할 수 있다. P1/P2도 각각 판정하고, 요구한 전체 범위를 완료하지 않았으면 전체 완료라고 표현하지 않는다. 알려진 미해결 항목의 보류는 사용자 결정과 이유를 남긴다. INS-03의 새 해결 판정은 실제 종료 증거와 후속 검토가 필요하며 기존 보고서를 수정하지 않는다.
