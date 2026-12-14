# Phase 6 공개 준비 기록

## 현재 판정 — 사용자 설치 검증 및 최종 문서 정리

사용자는 Phase 5 종료·공개 준비를 `59b5719`, 실제 스크린샷·README 삽입을 `8029fe7`로 커밋했다. 이번 작업 시작 시 HEAD `8029fe7`과 Clean Working Tree를 확인했다. 저장소 생성 및 주소 https://github.com/wonyeoe/AgentTrace 는 사용자 제공 사실이며 **GitHub 공개 상태나 원격 clone 성공은 확인하지 않았다**. 기존 Git author/committer 이메일 공개는 사용자가 허용했고 별도 라이선스 추가 없이 진행하기로 결정했다. 초기 보류 사유 중 이메일·라이선스 결정 대기는 해소되었다.

### 사용자 설치 검증과 미수행 범위

| 구분 | 결과 |
| --- | --- |
| 동일 Windows PC의 새 로컬 clone | 사용자 성공 확인 |
| Python 3.14 새 가상환경·requirements-web.txt 설치 | 사용자 성공 확인 |
| pip check·CLI 및 웹 도움말 | 사용자 정상 확인 |
| 웹 서버 실행·로그인·빈 Task 대시보드 | 사용자 정상 확인 |
| 실제 Agent 추가 호출 | 미수행; 기존 실제 Coding/Analysis/Human Review 검증과 구분 |
| 다른 PC·다른 OS 호환성 | 미검증 |
| GitHub 공개·원격 clone | 미수행/미확인; 저장소 생성과 구분 |

Author는 사용자 전달 결과를 기록했으며 새 설치·전체 테스트·실제 Agent 호출을 반복하지 않았다. F-REQ-13의 공개용 README, 실제 이미지, 명령 안내 및 공개 후보 점검과 F-NFR-01의 **동일 PC 새 로컬 clone 설치·기본 실행** 범위는 확인했다. 두 요구사항의 최종 공개 준비 완료를 선언하지 않으며 GitHub 공개 상태와 원격 clone 후 설치 확인은 남아 있다. 다른 PC 호환성까지 확장해 해석하지 않는다.

### 최종 이미지·추적 파일 공개 위험 점검

- 추적 파일 **57개**, 미추적 공개 후보 **0개**. 로컬 refs/reflog에서 도달 가능한 **12개 커밋·129개 고유 blob**과 현재 파일을 대표 민감정보 패턴으로 읽기 전용 검사했다. 초기 검사에 후속 두 커밋이 포함된다.
- 토큰·개인키·JWT·리터럴 인증 값·개인 사용자 절대 경로·학번 형태 및 실제 DB/JSONL/log/인증 파일 이름의 새 발견은 없다. 기존 두 파일의 이메일 일치는 예약 예제이고, Git 신원 이메일은 사용자 공개 허용 범위다. 실제 값은 문서에 복사하지 않았다.
- README 이미지 경로 3개와 실제 추적 파일 존재를 확인하고 **각 PNG 화면을 직접 열어 확인**했다: `docs/images/task-history.png`, `docs/images/task-detail.png`, `docs/images/decision-evidence.png`. 검증용 요청·응답·코드 일부·Task/Analysis/Change ID·시각은 포함되며 사용자가 선택한 기존 실제 검증 사례다. 보이는 화면에서 로그인 코드·인증정보·개인 절대 경로·학교/학번을 발견하지 못했다. 원본 로그/DB 파일 공개와는 구분한다.
- PNG 3개 모두 IHDR/IDAT/IEND 청크만 있고 후행 바이트가 없었다. 텍스트/EXIF 청크는 없다. 화면 육안 확인과 대표 패턴 검사이며 모든 민감정보나 숨겨진 정보의 부재를 증명하는 포렌식 검사는 아니다.
- .gitignore의 기존 비공개 데이터·가상환경·테스트 산출물 제외 정책을 유지한다. 임의 경로·모든 DB/JSONL 확장자 자동 보호는 보장하지 않는다. 이미지·원본 기록·제품 코드·의존성·라이선스는 변경하지 않았다.
- **점검 범위 내 새 공개 차단 요소는 발견하지 못했다.** 공개 실행 및 원격 접근 검증이 끝났다는 판정은 아니다. 아래 초기 기록의 결정 대기·이미지 미확보·새 환경 미검증 표현은 당시 이력이며 현재 상태는 이 절을 따른다.
- 문서 6개만 변경했으며 `git diff --check`는 exit=0이다. LF→CRLF 안내는 공백 오류가 아니다. 제품 테스트는 재실행하지 않았다.

### 유지하는 한계와 이번 변경

INS-01·02 Resolved, INS-03 Deferred, F-REQ-11 미완료, F-REQ-12 미구현을 유지한다. Phase 5 두 결함 Closed와 Author/사용자 자동화 결과는 변경하지 않는다. 실제 브라우저 지연/장애 재현 생략, 전체 후손 종료·sandbox·Prompt Injection 완전 방어 등 기존 한계도 유지한다. README clone 명령을 확정 URL로 바꾸고 AGENTS·요구사항·개발 계획·검증 계획의 현재 상태만 갱신한다. 요구사항 원문·우선순위는 보존한다. commit/amend/push/공개·Git 이력 수정·라이선스 추가는 수행하지 않았다.

## 초기 공개 준비 판정 (d967902 당시, 이하 과거 기록)

README 공개용 정리와 읽기 전용 공개 준비 점검을 수행했다. **F-REQ-13/F-NFR-01 최종 공개 준비 검증은 대기**다. 새 환경 설치·실제 스크린샷·전체 테스트·실제 Coding/Analysis 호출·Git 공개는 수행하지 않았다. 기존 원본 데이터·Git 이력·라이선스는 수정하지 않았다. Phase 5 핵심 두 결함은 [사용자 승인으로 Closed](phase5_followup.md)이며 전 요구사항 검증 완료를 뜻하지 않는다.

## 점검 범위·방법

- 현재 HEAD d967902, 추적 파일 49개와 미추적 공개 후보를 읽었다. 로컬 refs 및 reflog에서 도달 가능한 **10개 커밋, 109개 고유 blob**의 전체 내용을 읽고 커밋 메시지·author/committer 메타데이터도 검사했다. 동일 blob은 중복 검사하지 않았다. 원격에서 가져오지 않은 이력, 도달 불가 객체, 다른 저장소·비공개 데이터 디렉터리는 범위 밖이다.
- 대표 패턴: 공급자 API 토큰·개인키 헤더·JWT·리터럴 인증 값·개인 사용자 절대 경로·이메일·학번 형태, 비공개 산출물 이름(DB/JSONL/log/인증 파일·data 등). 발견값은 출력하지 않고 파일·커밋·유형만 기록했다. 이 검사는 모든 언어·형태의 개인정보/비밀정보 부재를 증명하지 않는다.
- 실제 data/·인증 파일은 열람하지 않았다. 검사 도구는 Git에서 제외되는 .agenttrace-test/ 아래에 두었고 공개 후보가 아니다. 스크린샷·PDF·압축 파일의 OCR/심층 검사를 수행하지 않았으며 검사한 후보에는 비 UTF-8 파일이 없었다.

## 발견 및 공개 전 결정

| 항목 | 결과·필요 조치 |
| --- | --- |
| **Git 신원 메타데이터** | 아래 10개 커밋의 author/committer에 예약 예제·GitHub noreply가 아닌 이메일이 존재한다. 공개 허용 여부 또는 처리 방침을 소유자가 결정하기 전 공개 보류. 실제 이름·주소는 출력하지 않음 |
| 파일 내용의 이메일 일치 | docs/final/phase2_validation.md, tests/test_phase2.py에서 검출. 예약 예제 도메인임을 확인했고 실제 이메일 노출로 판정하지 않음. 이력 검사 위치는 d967902, 문서의 다른 blob은 4d02e49에도 있음(최초 도입 커밋 판정은 아님) |
| 토큰·키·개인 사용자 경로 | 검사 패턴 범위에서 발견 없음 |
| 실제 실행 기록·DB·JSONL·인증 파일 | 추적/공개 후보 및 검사한 역사적 파일 목록에서 해당 산출물 발견 없음. 테스트의 가상 JSON/이벤트 문자열과 구현 코드는 실제 실행 기록 파일과 구분 |
| **라이선스** | 저장소에 LICENSE/COPYING 파일 없음. 배포·재사용 조건 및 라이선스 적용 여부를 소유자가 별도 결정해야 함. 임의 라이선스 추가 없음 |
| 설치·공개 주소 | README clone URL은 사용자가 제공하는 변수 입력으로 처리. 확정 공개 주소·새 환경 설치 검증이 없음. 공개 URL/배포 범위 결정과 새 환경 확인이 필요 |
| 불필요한 파일 | .venv/.agenttrace-test/캐시·실행 산출물은 공개 대상에서 제외. 추적 문서·Inspection 원문은 근거 자료로 보존하며 임의 삭제하지 않음 |

신원 메타데이터 확인 대상 커밋: `0a6e754`, `f8a8f8d`, `a13a064`, `f8ed5d0`, `c98d1e0`, `b5d363b`, `4d02e49`, `f977599`, `b63a9f4`, `d967902`. 파일 위치는 `<commit metadata>`, 유형은 author/committer identity email이다. 이력 수정·재작성·삭제는 수행하지 않는다.

## .gitignore와 후보 파일

기본 /data/, /logs/, /runs/, *.log, *.sqlite3 및 sidecar, *.sqlite 및 sidecar, .agenttrace-test/, 가상환경·캐시·빌드, .env 계열, .codex/.aws/.ssh 등, auth.json/credentials.json·키 파일이 제외된다. 이미 추적된 파일에는 소급 적용되지 않는다. 임의 --data-dir 경로, *.db·*.jsonl 전체, 임의 diff/백업 이름·스크린샷은 자동으로 모두 제외되지 않는다. 이는 공개 시 사용자가 확인해야 할 범위이며 이번에는 규칙을 임의 변경하지 않았다.

최종 미추적 공개 후보는 phase5_inspection.md, phase5_rework.md, phase5_followup.md, phase6_release.md, tests/test_phase5.py의 5개다. 기존 README·AGENTS·Core·UI·문서·테스트의 변경까지 포함한 전체 후보 목록은 아래에 둔다. 개인 실행 폴더는 후보에 포함하지 않는다.

## 의존성·명령 확인

- requirements-web.txt 14개, requirements-test.txt의 추가 3개, 총 **17개 고정 패키지**가 기존 .venv의 설치 메타데이터와 일치했다. 패키지 설치·업데이트·새 환경 다운로드는 하지 않았다. 설치된 버전의 존재가 새 환경에서의 설치 성공을 보장하지 않는다.
- agenttrace.py/agenttrace_web.py의 argparse·Core 호출을 읽고 `--help`를 각각 실행하여 명령·옵션을 확인했다. help 실행은 Agent·서버를 시작하지 않는다. CLI는 표준 라이브러리, 웹은 고정 의존성, 전체 검사는 Node.js 18 이상이 필요하다. 검증된 Python은 3.14.6, 사용자 Node는 24.11.0이며 최소 Python/Git/Codex 지원 버전 전체는 미확정이다.
- Codex npm 설치·codex login 및 ChatGPT 인증 방식은 [공식 CLI 안내](https://learn.chatgpt.com/docs/codex/cli), [인증 안내](https://learn.chatgpt.com/docs/auth)를 확인했다. 실제 Codex 설치/인증 명령은 실행하지 않았다. AgentTrace는 기존 인증을 사용하고 별도 API Key를 요구하지 않는다.
- README에는 기존 실제 검증과 이번 미수행 새 환경 검증을 구분했다. 기존 Starlette 경고를 숨기거나 의존성을 바꾸지 않았다.
- 최종 `git diff --check`는 exit=0이며 LF→CRLF 안내는 공백 오류가 아니다. README와 신규 Follow-up/공개 준비 문서의 내부 파일 링크는 모두 존재하며 깨진 이미지 링크를 만들지 않았다. 신규 문서·현재 후보에도 대표 패턴 검사를 적용했다. 전체 자동 테스트는 재실행하지 않았다.

## 사용자 새 환경 설치 확인 절차 (아직 미수행)

Python 3.14, Git, 필요한 경우 Node/npm·Codex를 사용자가 먼저 설치한다. 접근 가능한 저장소의 **Phase 5/6 변경이 포함된 버전**에서 수행해야 한다. 현재 미커밋 변경은 원격 clone에 포함되지 않으므로 사용자가 추후 승인한 커밋 또는 제공한 검토용 사본이 필요하다. 아래는 사용자가 실행할 명령이며 이번 작업에서 실행하지 않았다.

```powershell
$repoUrl = Read-Host '검토할 버전이 포함된 접근 가능한 저장소 URL'
git clone $repoUrl AgentTrace-release-check
Set-Location AgentTrace-release-check
py -3.14 --version
git --version
node --version
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -B -X utf8 agenttrace.py --help
.\.venv\Scripts\python.exe -B -X utf8 agenttrace_web.py --help
.\.venv\Scripts\python.exe -B -X utf8 agenttrace_web.py --port 8765
```

기대: 설치·pip check·help 정상 종료, 127.0.0.1 대시보드 로그인과 빈 목록 정상 표시. Codex를 호출하지 않아도 설치/기본 UI 확인은 가능하다. 실제 Agent 연동은 별도 사용자 동의 범위다. 전체 회귀를 추가로 실행할지는 사용자가 결정하며 이번에는 재실행하지 않았다. 성공/오류·Python/Git/Node/Codex 버전·사용한 커밋을 보고하고 민감한 화면은 첨부하지 않는다.

## 사용자 스크린샷 확보 절차

1. 기존 서버에서 실제 Agent가 실행 중이 아닌지 확인한다. 개인정보 없는 **기존 검증용** 데이터 경로로 서버를 실행하고 브라우저에서 로그인한다. 새 Task/Analysis 실행이나 검토 저장 없이 조회만으로 촬영 가능하다.
2. Task History에서 검증용 Task만 검색한다. 코딩/분석 실행·저장 상태가 보이는 영역을 캡처해 `docs/images/task-history.png`로 저장한다.
3. 해당 Task Detail에서 응답과 Git 구간 diff를 보여주는 영역만 캡처해 `task-detail.png`로 저장한다. 개인 프로젝트 절대 경로는 화면에서 제외한다.
4. 기존 Analysis를 선택하고 What/Why/How·근거 상태·Evidence를 펼쳐 `decision-evidence.png`를 저장한다.
5. 기존 검토 이력과 최초 AI/현재 사용자 내용을 펼쳐 `human-review.png`를 저장한다. 검토 기록이 없으면 이 사진은 미확보로 남기고 이력을 만들어낸 것처럼 표현하지 않는다.
6. Windows 캡처 도구로 앱 내용 영역만 선택한다. 로그인 코드·터미널·브라우저 계정·개인 경로·실제 비공개 요청/응답이 들어가지 않았는지 확인한다. 부득이한 가림은 비공개 값에만 적용하고 상태·결과를 변경하지 않는다.
7. 사용자가 파일을 검토한 뒤 README의 안내된 위치에 실제 이미지 링크를 추가한다. 현재 이미지는 생성/첨부하지 않았고 존재하지 않는 이미지 링크도 없다. 신규 이미지의 별도 공개 점검은 이후 필요하다.

## 전체 변경과 커밋 분리 제안 (실행하지 않음)

HEAD d967902 대비 **16개: 수정 11개·추가 5개**다. 기존 Rework의 제품·테스트 변경을 그대로 유지했고 이번에는 문서만 수정/추가했다.

Phase 5 커밋 후보(14개):

```text
AGENTS.md                         # Phase 5 종료 부분만
agenttrace_core/analysis.py
agenttrace_core/queries.py
agenttrace_static/app.js
agenttrace_static/index.html
docs/final/architecture.md
docs/final/development_plan.md     # Phase 5 종료 부분만
docs/final/requirements.md         # Phase 5 종료 부분만
docs/final/validation_plan.md      # Phase 5 종료 부분만
docs/final/phase5_inspection.md
docs/final/phase5_rework.md
docs/final/phase5_followup.md
tests/phase4_ui.test.cjs
tests/test_phase5.py
```

권장 메시지: `fix: resolve final inspection findings and close Phase 5`

Phase 6 커밋 후보(6개):

```text
README.md
docs/final/phase6_release.md
AGENTS.md                         # Phase 6 공개 준비 부분
docs/final/development_plan.md     # Phase 6 공개 준비 부분
docs/final/requirements.md         # F-REQ-13/F-NFR-01 공개 준비 대기 부분
docs/final/validation_plan.md      # Phase 6 점검·미검증 부분
```

권장 메시지: `docs: prepare public README and record release readiness checks`

중복 파일은 AGENTS.md, development_plan.md, requirements.md, validation_plan.md의 4개다. 사용자가 커밋을 별도로 승인한 뒤 `git add -p`로 Phase 5 종료 부분만 먼저 선택하고, 같은 hunk에 섞인 경우 s/e로 나누어 index 내용을 검토한다. Phase 5 시점 문서가 아직 커밋하지 않은 phase6_release.md에 링크하지 않도록 Phase 6 문장/링크도 두 번째 커밋으로 둔다. README는 전체 공개용 재작성인 만큼 Phase 6에 전부 포함하는 구성을 권한다. 두 단계마다 `git diff --cached --check`와 `git diff --cached`로 검토한다. 지금은 staging·commit·amend·push를 수행하지 않는다.

신규 실제 스크린샷 및 라이선스는 이번 후보에 없으며 사용자 결정/검토 후 별도 포함해야 한다. 신원 메타데이터 공개 결정·라이선스/공개 범위·새 환경 설치 확인이 남아 있으므로 공개 준비 완료나 공개 승인을 선언하지 않는다.
