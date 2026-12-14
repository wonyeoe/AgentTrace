# AgentTrace

AI Coding Agent의 요청, 실행 기록, Git 변경, 의사결정과 근거를 연결하고 사람이 검토하는 **로컬 개발 추적성 대시보드**입니다. 웹과 CLI가 같은 Core 서비스와 SQLite 데이터를 사용합니다.

## Why — 왜 만들었나요?

Git은 무엇이 바뀌었는지 보여주지만, AI가 어떤 요청을 받고 어떤 선택을 설명했으며 그 설명이 어느 변경과 연결되는지는 커밋만으로 알기 어렵습니다. AgentTrace는 실행 당시 남은 기록을 보존하고 Decision과 Evidence를 연결해 사람이 판단 근거를 확인하도록 돕습니다. AI의 숨겨진 사고과정을 복원하거나 기록에 없는 이유를 사실로 만들어내는 도구는 아닙니다.

## What — 주요 기능

| 기능 | 내용 |
| --- | --- |
| Coding 기록 | 외부 로컬 Git 프로젝트에서 Codex CLI 실행, 요청·응답·Event·실패 상태 저장 |
| Git 관측 | 실행 전 기존 변경과 실행 구간에서 관측된 변경·diff 구분 |
| 별도 Analysis | 선별 자료 미리보기·전송 동의 후 read-only 분석, What/Why/How와 Event·Git Evidence 연결 |
| Human Review | 승인·수정·거절, 최초 AI 결과와 사용자 수정 분리, 모든 검토 이력·버전 보존 |
| 웹·CLI | Task 목록/상세, 분석 이력, 출처 조회, 검색·상태 필터, 명시적 저장 동기화 |

기술 스택은 Python, Codex CLI, Git CLI, SQLite, FastAPI/Uvicorn, Vanilla HTML/CSS/JavaScript, unittest입니다. 별도 프런트엔드 빌드나 외부 UI 프레임워크는 필요하지 않습니다.

### Task History

작업 기록을 검색하고 코딩·분석·저장·검토 상태를 확인할 수 있습니다.

![Task History](docs/images/task-history.png)

## How — 준비와 설치

Windows PowerShell을 우선 지원합니다. 기존 검증 환경은 **Python 3.14.6**, UI 테스트의 사용자 검증 환경은 **Node.js v24.11.0**입니다. 최소 Python/Git/Codex 버전 조합 전체를 검증한 것은 아니며, 아래 명령은 Python 3.14를 재현 기준으로 사용합니다. 동일 Windows PC의 새 로컬 clone·새 가상환경에서 설치와 기본 웹 실행을 사용자 검증했습니다. 다른 PC·macOS/Linux·Windows ARM64 호환성은 미검증입니다.

필수 프로그램:

- Python 3.14와 venv/pip: CLI 자체는 표준 라이브러리, 웹은 requirements-web.txt의 고정 의존성을 사용합니다.
- Git CLI: PATH에서 실행 가능해야 합니다. 로컬 non-bare Git 작업 트리의 **루트**를 사용합니다. UNC/네트워크 경로는 지원하지 않습니다. `rev-parse --path-format=absolute`, `status --porcelain=v2`, `diff`, `check-ignore` 등 구현이 사용하는 옵션을 지원해야 합니다.
- Codex CLI: 실제 실행에는 인증과 서비스 접근이 필요합니다. `exec --json --sandbox` 및 분석의 `--output-schema`, `--skip-git-repo-check`를 지원해야 합니다. Windows에서는 네이티브 codex.exe 또는 지원하는 npm 설치 구조를 사용합니다. 호환되지 않는 래퍼는 CLI의 `--codex-executable`로 네이티브 실행 파일을 지정할 수 있습니다. 웹에는 이 옵션이 없으므로 PATH/설치를 먼저 확인합니다.
- Node.js 18 이상: **UI 회귀 테스트에 필요**합니다. Python 웹 서버나 기록 조회만 할 때는 불필요합니다. npm으로 Codex를 설치할 때도 Node/npm이 필요합니다.

### 1. Codex 설치·인증

이미 설치·인증했다면 다시 설치할 필요가 없습니다. npm을 사용하는 경우:

```powershell
npm install -g @openai/codex
codex --version
codex login
codex exec --help
```

`codex login`의 브라우저 인증에서 사용할 계정으로 로그인합니다. AgentTrace는 기존 Codex 인증을 사용하며 **별도 OpenAI API Key를 요구하지 않습니다**. 계정의 Codex 사용 권한·사용량 제한은 적용됩니다. 인증 파일을 AgentTrace에 복사하거나 내용을 입력하지 마세요. 설치·인증 선택지는 [공식 CLI 설치 안내](https://learn.chatgpt.com/docs/codex/cli)와 [공식 인증 안내](https://learn.chatgpt.com/docs/auth)를 참고하세요.

### 2. Clone·가상환경·의존성 설치

저장소 주소는 https://github.com/wonyeoe/AgentTrace 입니다. 아래 원격 clone 명령은 저장소에 접근할 수 있을 때 사용합니다. GitHub 공개 상태와 원격 clone 성공은 아직 확인하지 않았습니다. 이미 clone했다면 해당 폴더에서 venv 단계부터 진행합니다. 실행 정책 변경이나 venv 활성화는 필요하지 않습니다.

```powershell
git clone https://github.com/wonyeoe/AgentTrace.git AgentTrace
Set-Location AgentTrace
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-web.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -B -X utf8 agenttrace.py --help
.\.venv\Scripts\python.exe -B -X utf8 agenttrace_web.py --help
```

Python launcher가 없다면 Python 3.14를 가리키는 `python`으로 `py -3.14`를 대체합니다. 사용자는 동일 Windows PC의 새 로컬 clone·Python 3.14 새 가상환경에서 requirements-web.txt 설치, pip check, CLI·웹 도움말, 서버 실행·로그인·빈 Task 대시보드를 확인했습니다. GitHub 원격 clone·다른 PC 호환성 검증·실제 Agent 추가 호출은 수행하지 않았습니다.

### 3. 로컬 웹 시작

```powershell
.\.venv\Scripts\python.exe -B -X utf8 agenttrace_web.py --port 8765
```

`http://127.0.0.1:8765`를 열고 서버 터미널의 **일회성 로그인 코드**를 입력합니다. 이 코드는 Codex 계정 인증과 별개입니다. 10분·1회·최대 5회 시도이며 세션은 8시간입니다. 서버 재시작·로그아웃 후에는 새 코드로 로그인합니다. 코드를 URL·스크린샷·문서에 넣지 마세요.

기본 저장 위치는 저장소의 `data/`입니다. 다른 비공개 위치를 사용하려면 다음처럼 실행하고 CLI에도 같은 `--data-dir`을 지정합니다.

```powershell
$traceData = Read-Host '비공개 데이터 폴더 경로'
.\.venv\Scripts\python.exe -B -X utf8 agenttrace_web.py --data-dir $traceData --port 8765
```

### 4. Coding → Analysis → Human Review

1. **New Task**에서 외부 Git 프로젝트 루트 경로를 입력하고 **프로젝트와 기존 변경 확인**을 누릅니다. 별도 프로젝트 등록 화면은 없으며 정상 실행 과정에서 프로젝트가 등록됩니다.
2. 요청을 입력합니다. 기본값은 read-only입니다. workspace-write는 표시된 프로젝트·기존 변경을 확인하고 코드 변경 동의를 선택해야 실행할 수 있습니다. 사전 확인은 5분간 유효합니다.
3. **Task 실행**은 실제 Coding Agent를 호출합니다. 완료 후 Task Detail에서 응답·Event·Git 변경과 코딩 실행/저장 상태를 각각 확인합니다. 기존 변경을 자동 정리하거나 커밋하지 않습니다.
4. **새 분석 / 재분석 입력 준비**에서 입력 미리보기를 생성하고 전송/제외 자료를 읽습니다. 요청 포함은 선택 사항입니다. 전송 동의 후 **분석 실행**을 누르면 별도 read-only Analysis Agent가 호출됩니다. 선별 입력이 바뀌면 다시 확인·동의해야 합니다.
5. Decision의 What/Why/How, 근거 충분성, 구조·참조 검증, Evidence 출처를 확인합니다. 승인·수정·거절은 Human Review로 별도 저장됩니다. 수정/거절은 의견이 필요하며 수정은 자동 승인되지 않습니다.
6. 현재 내용과 최초 AI 결과·전체 검토 이력을 비교합니다. 근거 부족이나 원본 AI 분류는 승인만으로 바뀌지 않습니다. 다른 탭이 먼저 검토한 경우 버전 충돌 후 다시 조회해야 합니다.

목록은 코딩 실행/저장과 분석 실행/저장을 분리합니다. 원본 분석이 끝났지만 DB 저장이 실패하면 최종 상태와 pending이 함께 표시됩니다. 원본을 확인할 수 없으면 unknown입니다. 조회는 자동 복구·재실행하지 않습니다. 브라우저 종료는 실행 취소가 아니며, 실행 중 서버 강제 종료를 피하세요.

### 5. 실제 실행 화면

다음은 할 일 관리 모듈(todo.py)을 개발하는 과정에서 실제 Coding Agent, Analysis Agent 및 Human Review를 수행한 검증 사례입니다.

#### Coding Agent 및 Git 변경 추적

Coding Agent의 기술적 선택과 실행 구간에서 관측된 소스코드 변경 내용을 확인할 수 있습니다.

![Task Detail](docs/images/task-detail.png)

#### Decision / Evidence 및 Human Review

기술적 의사결정을 What/Why/How로 구조화하고 원본 Event 및 Git Change와 연결합니다. 최초 AI 생성 결과와 현재 인간 검토 내용을 비교할 수 있습니다.

![Decision and Evidence](docs/images/decision-evidence.png)

## CLI 예시

저장소 루트에서 실행합니다. 아래 ID·해시 입력은 본인의 검증용 기록에서 확인합니다. 기본 data/ 대신 다른 저장 위치를 쓰면 **모든 명령에 동일 `--data-dir`**을 추가하세요.

```powershell
# 실제 Coding 호출: 작은 검증용 프로젝트에서만 실행
$project = Read-Host '외부 Git 프로젝트 루트'
.\.venv\Scripts\python.exe -X utf8 agenttrace.py run '프로젝트 구조를 설명하고 파일을 변경하지 마세요.' --project $project --mode read-only
# 코드 변경을 명시적으로 승인할 때만 --mode workspace-write --allow-write 사용

# 아래 조회·미리보기는 실제 Agent를 호출하지 않음
$taskId = Read-Host 'Task ID'
.\.venv\Scripts\python.exe -X utf8 agenttrace.py show $taskId --structured
.\.venv\Scripts\python.exe -X utf8 agenttrace.py changes $taskId
.\.venv\Scripts\python.exe -X utf8 agenttrace.py tasks --query 'SQLite' --analysis-status succeeded
.\.venv\Scripts\python.exe -X utf8 agenttrace.py analyses $taskId
.\.venv\Scripts\python.exe -X utf8 agenttrace.py analyze $taskId --preview

# 자료 전송에 동의한 경우만 실행: 실제 Analysis 호출
$inputHash = Read-Host '확인한 input_hash'
.\.venv\Scripts\python.exe -X utf8 agenttrace.py analyze $taskId --allow-analysis --input-hash $inputHash

$analysisId = Read-Host 'Analysis ID'
.\.venv\Scripts\python.exe -X utf8 agenttrace.py analysis $analysisId
$decisionId = Read-Host 'Decision ID'
.\.venv\Scripts\python.exe -X utf8 agenttrace.py reviews $analysisId $decisionId

# 현재 버전·revision을 확인하고 검토 저장에 동의한 경우
$version = Read-Host '현재 검토 version'
$revisionId = Read-Host '현재 revision_id'
$reviewKey = [guid]::NewGuid().ToString()
.\.venv\Scripts\python.exe -X utf8 agenttrace.py review $analysisId $decisionId --action approve --expected-version $version --revision-id $revisionId --idempotency-key $reviewKey --reason '근거를 확인했습니다.'
```

`review --action edit --edited-content`는 what/why/how 수정 JSON을 받으며, `--action reject`는 거절입니다. 두 동작 모두 `--reason`이 필요합니다. PowerShell JSON 인용 실수를 피하려면 웹 편집 UI를 사용할 수 있습니다. 선택 Event/Change/요청 포함 옵션은 분석 Preview와 실행에 동일하게 전달해야 합니다.

원본과 오류를 확인한 뒤 필요한 경우에만 `sync <Task-ID>` 또는 `analysis-sync <Analysis-ID>`로 명시적 DB 동기화를 수행합니다. 두 명령은 Agent를 호출하지 않지만 DB를 갱신하며, 종료 미확인·원본 불일치에는 복구를 거부할 수 있습니다.

## 테스트

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
node --version
node --test tests/phase4_ui.test.cjs
.\.venv\Scripts\python.exe -B -X utf8 -W default -m unittest discover -s tests -v
```

테스트는 가상 자료·모의 프로세스·실패 주입을 사용하며 실제 Codex를 호출하지 않습니다. UI 검사는 Node.js 18 이상이 필요하고 별도 npm 테스트 패키지는 없습니다. Node 24개 시나리오는 Python 통합 검사 1개에 포함되므로 총수에 다시 더하지 않습니다.

Phase 5 최종 자동화: Author **197/197, 174.162초**, 사용자 독립 **197/197, 259.852초**, 모두 OK·exit=0. 기존 Starlette TestClient의 HTTPX deprecation 경고는 별도로 기록합니다. 독립 Inspector는 정적 검토만 했으며 FIN-INS-01·02는 사용자 승인으로 Closed입니다. 실제 브라우저 지연 응답·장애 재현은 제출 일정상 생략했습니다. [검증·Follow-up 기록](docs/final/phase5_followup.md)을 참고하세요.

## 데이터와 공개 주의

`data/tasks/`에는 원본 Task·Event·Git 기록, `data/analyses/`에는 분석 기록, `data/agenttrace.sqlite3`에는 구조화 데이터·검토 이력이 저장됩니다. `AGENTTRACE_DATA_DIR` 또는 `--data-dir`로 위치를 바꿀 수 있습니다. 분석 선별 작업 영역은 기본 시스템 임시 폴더의 `agenttrace-analysis` 아래에 보존됩니다.

원본 요청·응답·diff·DB·백업·오류 로그에는 민감정보가 포함될 수 있습니다. 기본 data/와 테스트 폴더는 Git에서 제외하지만 임의 저장 경로나 모든 JSONL/DB 확장자를 자동 보호하지는 않습니다. 공개 전 추적 파일·미추적 후보·Git 이력을 확인하세요. `.gitignore`는 이미 커밋한 자료를 제거하지 않습니다. 검토 이력은 DB에 있으므로 원본 로그만으로 복원할 수 없습니다.

서버는 127.0.0.1·단일 사용자용입니다. 세션·Host/Origin·CSRF·CSP와 안전한 텍스트 렌더링을 사용하지만 같은 OS 계정의 악성 프로그램이나 디스크 직접 변조까지 막지는 못합니다. 다른 실행 명령으로 외부 네트워크에 공개하지 마세요. 로컬 대시보드라도 Coding/Analysis 호출은 Codex 서비스에 자료를 전송할 수 있습니다.

## Agent / Harness

[AGENTS.md](AGENTS.md)는 이 저장소를 개발하는 Agent가 따라야 할 작업 범위, 원본 보호, 검증·승인 기록의 구분을 정합니다. 운영체제 보안 경계를 대신하는 설정은 아닙니다.

- **개발 Author Agent:** 구현·Rework와 가상 자료 자동화 검증을 수행합니다.
- **독립 Inspector Agent:** 별도 시점의 코드·변경을 검토하고 지적·Follow-up 판정을 제공합니다. 이번 최종 검토는 정적 검토였습니다.
- **제품 Coding Agent:** 사용자가 지정한 프로젝트에서 실제 개발 요청을 실행합니다.
- **제품 Analysis Agent:** 별도 실행 ID·세션에서 선별된 기록만 받아 read-only 분석을 수행합니다. 독립 Inspector와 역할이 다릅니다.

Harness인 AgentTrace가 실행·수집·잠금·저장·참조 연결을 관리하고, 사람은 코드 변경/자료 전송에 동의하며 결과를 검토합니다. 기존 Codex 승인·sandbox 정책을 자동 완화하지 않습니다. 비대화형 호출에서 추가 승인이 필요한 동작은 실패할 수 있습니다.

## Limitations

- AI 분석은 초안입니다. 구조·참조 passed는 의미적 정확성 보장이 아닙니다. `explicit`도 명시적 WHY의 검증 성공을 뜻하지 않으며 `why=null`이면 근거 부족을 유지합니다.
- Git 변화는 실행 구간의 관측입니다. 다른 사용자·프로세스의 변경일 수 있어 AI의 행위로 단정할 수 없습니다. 바이너리·민감 패턴·용량 제한 등으로 수집이 불완전할 수 있습니다.
- 전체 후손 프로세스 종료는 미검증입니다(F-REQ-11 미완료, INS-03 Deferred). 웹 취소 API와 보고서 내보내기(F-REQ-12)는 미구현입니다.
- 전체 sandbox·Prompt Injection 완전 방어, 실제 개인 DB 장애 복원, 모든 동시성·브라우저 접근성, 대규모 성능을 검증하지 않았습니다.
- Phase 5 종료는 두 핵심 결함의 수정·검증 범위 종료입니다. Phase 6의 문서·이미지 점검과 동일 PC 새 로컬 clone 설치·기본 실행 검증은 완료했습니다. F-REQ-13/F-NFR-01의 GitHub 공개 상태·원격 clone 확인은 남아 있습니다.

## 프로젝트 문서

- [요구사항](docs/final/requirements.md)
- [아키텍처](docs/final/architecture.md)
- [설계 결정](docs/final/decisions.md)
- [Phase 4 검증](docs/final/phase4_validation.md)
- [Phase 5 Inspection](docs/final/phase5_inspection.md)
- [Phase 5 Rework](docs/final/phase5_rework.md)
- [Phase 5 Follow-up](docs/final/phase5_followup.md)
- [Phase 6 공개 준비](docs/final/phase6_release.md)

## 라이선스

소유자 결정에 따라 별도 라이선스 파일을 추가하지 않습니다. 특정 오픈소스 라이선스가 부여된 것으로 간주하지 마세요.
