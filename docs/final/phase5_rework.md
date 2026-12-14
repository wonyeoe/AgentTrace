# Phase 5 Final Inspection Rework

## 범위와 상태

기준선 `d967902`에서 사용자 지정 FIN-INS-01·02를 수정했다. [Inspection 기록](phase5_inspection.md)의 사용자 전달 독립 지적과 아래 Author 검증을 구분한다. 이후 독립 정적 Follow-up과 사용자 197/197 PASS(259.852초, OK·exit=0) 및 종료 승인에 따라 **FIN-INS-01·02 Closed, Phase 5 핵심 Rework 범위 종료**다. [Follow-up 기록](phase5_followup.md)을 따른다. 실제 브라우저 지연 응답·장애 재현은 일정상 생략했다. 기존 Phase 4 완료·동의 UI Closed는 유지한다. Rework에서는 실제 Agent 호출·사용자 원본 변경·commit/amend/push/공개를 하지 않았으며 후속 Phase 6 문서·공개 준비 점검은 별도 범위다.

## FIN-INS-01 — 화면 맥락 고정

원인 확인: 기준선 코드를 읽고 Decision 2개인 A의 첫 Review GET을 지연시킨 모의 DOM에서 다른 Task/Analysis로 이동한 뒤 A 카드가 추가됨을 재현했다. 같은 ID로 돌아오는 경우 단순 ID 비교도 충분하지 않다.

수정 파일: `agenttrace_static/app.js`, 회귀 `tests/phase4_ui.test.cjs`.

- Task 전환/재조회, Analysis 전환/재조회, 목록·새 작업 이동 및 로그아웃에 요청 세대를 적용한다. 고정 Task ID·Analysis ID·세대 맥락을 각 Decision에 전달한다.
- Task 상세·Git·Event·분석 시도·분석 결과·Review·출처 응답 이후와 DOM 변경 전에 현재 세대를 확인한다. 오래된 성공/오류는 새 화면을 덮지 않는다. 카드별 Review 조회 세대도 적용하여 새 검토 화면으로 교체된 이전 폼을 무효화한다.
- 출처 API는 고정 Task ID, Review API는 고정 Analysis/Decision ID를 사용한다. 오래된 폼의 저장·재조회·출처/Change 이동은 요청 전에 차단한다. 조회를 이어서 여는 호출도 Task 조회 완료 후 맥락을 재확인한다.
- **이미 전송한 Review POST는 취소했다고 주장하지 않는다.** 원래 고정 대상에 서버가 정상 접수·저장할 수 있으며 화면 전환 후 결과가 새 화면을 변경하지 않을 뿐이다. 해당 분석을 다시 열어 이력을 확인한다. 전환 후 오래된 폼에서 새로 발생한 동작은 POST 자체를 보내지 않는다.
- 승인·수정·거절, 의견·버전·revision·중복 키, append-only 저장 계약 및 백엔드 권한 검사는 변경하지 않았다.

## FIN-INS-02 — 실행과 저장 상태 분리

원인 확인: 최종 finish_analysis에 SQLite 실패를 주입하면 원본 succeeded/failed와 DB running/pending이 공존하고, 기준선 목록은 running으로 표시함을 성공/실패 각각 재현했다.

수정 파일: `agenttrace_core/analysis.py`, `agenttrace_core/queries.py`, `agenttrace_static/app.js`, `agenttrace_static/index.html`. CLI/API는 기존 공통 서비스를 호출하므로 별도 상태 계산이나 저장 로직을 추가하지 않는다.

| 상태 | 공통 조회·필터 정책 |
| --- | --- |
| 원본 running, DB pending | 원본 running · 분석 저장 pending. 조회 시점 원본 기준이며 실제 OS 프로세스 생존 증명은 아님 |
| 원본 succeeded/failed/interrupted, DB pending | 원본 최종 실행 상태 · 분석 저장 pending · 명시적 analysis-sync 안내. 해당 최종 상태 필터에 포함하고 running에서 제외 |
| pending 원본 읽기/형식/ID·Task 참조 확인 실패 | 실행 unknown, 분석 저장 pending, status_source=unavailable, 이전 database_status 별도 표시. 이전 DB running을 확정 상태로 사용하지 않음 |
| synced 정상 | 기존 원본/DB 해시·내용 비교 유지. status_source=verified는 저장 정합성을 뜻하며 의미적 정확성 보장이 아님 |
| synced 원본 손상/불일치 | 상세는 기존 엄격한 오류 계약 유지. 목록은 unknown/unavailable과 상세 오류 확인 안내로 격리. 자동 덮어쓰기 없음 |
| 분석 없음 | 실행/저장 not_requested |

목록은 최신 시도에 `AnalysisService.show`를 사용하고 이 동일한 상태로 검색 결과와 분석 필터를 계산한다. `coding_persistence_status`, `analysis_persistence_status`, `analysis_status_source`, `analysis_database_status`, `analysis_warning`을 추가한다. 기존 `persistence_status`는 호환성을 위해 코딩 저장 상태로 유지한다. 웹은 코딩 실행/저장과 분석 실행/저장을 각각 표시하고 unknown 필터를 제공한다. CLI `tasks` JSON에도 동일 필드가 나온다.

분석 상세/시도 목록의 `status_source`, `database_status`, `source_warning`은 상태 근거를 구분한다. 원본 조회는 제한된 JSON 크기·분석 ID/버전·Task 참조·상태 열거값을 확인한다. pending 원본에 synced와 같은 저장 정합성을 주장하지 않는다. Decision 검색은 기존 DB 색인 범위이며 최종 DB 실패로 미색인된 Decision까지 새로 색인하거나 검색한다고 주장하지 않는다. 검색 대상·페이지 이동·정렬·SQL 바인딩 계약은 유지한다.

읽기는 migration/DB 복구/Agent 실행을 하지 않는다. `analysis-sync`의 원본 재검증과 명시적 복구 및 미완료/중복 실행 차단을 그대로 사용한다. 조회 시점 사이 파일·DB가 변할 수 있으므로 원본과 DB 전체의 원자적 스냅샷이나 대규모 성능 보장은 아니다. synced 조회에는 기존 해시 검증 비용이 따른다.

## 회귀 검증

실제 Codex 대신 가상 Task/Analysis/Review와 모의 프로세스·fetch·DOM, SQLite 최종 저장 실패 주입을 사용했다. 기존 Python 191개 기준을 유지하고 신규 6개로 전체 197개다. 기존 UI 통합 검사 1개 안의 Node 시나리오는 16개에서 24개로 늘었으며 Python 총수에 중복 합산하지 않는다.

| 검사 | 범위·결과 |
| --- | --- |
| 수정 전 재현 | 신규 Node 6개 실패(기존 16개 통과), 신규 Python 최초 5개에서 상태 불일치·누락 필드·원본 오류 확인(4 failures, 2 errors; subtest 포함). 이후 경계 검증을 추가 |
| FIN-INS-01 Node 신규 7개 | 두 Decision의 Review 지연 중 다른 Task/같은 Task의 다른 Analysis/같은 Analysis 재방문, 고정 Event·Change·Review 주소와 오래된 동작 차단, 접수된 POST의 늦은 응답, 출처 지연, Task 재방문 응답 폐기 |
| FIN-INS-02 Node 신규 1개 | 코딩 synced와 분석 failed/pending의 독립 라벨·경고 |
| Node 최종 개별 검사 | 24/24 PASS, 126.5237ms, exit=0 |
| FIN-INS-02 Python 신규 6개 | 성공·실패 최종 DB 실패, 상세/CLI/웹/검색·필터 일치, 조회 전후 원본·DB 바이트 불변, analysis-sync 및 중복 방지, 실행 중, 읽기 불가, 잘못된 Task/상태, synced 변조 엄격 거부 |
| Python 신규 개별 검사 | 6/6 PASS, 2.935초, OK·exit=0 |
| 전체 자동화 | 신규 검사 통과 후 **한 번 실행, 197/197 PASS, 174.162초, OK·exit=0**. 기존 191개와 신규 6개 모두 통과 |

```powershell
node --test tests/phase4_ui.test.cjs
.\.venv\Scripts\python.exe -B -X utf8 -W default -m unittest discover -s tests -p test_phase5.py -v
.\.venv\Scripts\python.exe -B -X utf8 -W default -m unittest discover -s tests -v
```

샌드박스의 기존 임시 폴더/자식 프로세스 제한 때문에 승인된 외부 모의 테스트 실행을 사용했다. 제품 Codex sandbox·권한 정책은 변경하지 않았다. 기존 StarletteDeprecationWarning은 별개로 유지하며 의존성을 변경하거나 경고를 숨기지 않았다.

JavaScript 구문 검사와 `git diff --check`도 통과했다. Git의 LF→CRLF 안내는 공백 오류가 아니다. 이는 Author 검증 결과이며 사용자 실제 브라우저 재검증·독립 Follow-up 성공을 의미하지 않는다.

## 남은 사용자·Inspector 확인

자동 모의 DOM은 브라우저 레이아웃·네이티브 이벤트·키보드·쿠키를 재현하지 않는다. 독립 정적 Follow-up은 완료했고 실제 브라우저 지연 응답·장애 재현은 일정상 **생략**했다. 아래 절차는 수행 완료 증거가 아닌 남은 검증 방법으로 보존한다. 추가 실제 Agent 호출 없이 기존 검증용 자료를 이용할 수 있다.

1. Decision이 둘 이상인 검증용 Analysis A를 열고 개발자 도구/통제 프록시로 Review 응답을 지연시킨다. 다른 Task B, 같은 Task의 Analysis C, 다시 A로 이동하여 이전 카드가 섞이지 않는지 확인한다. 출처 조회도 지연시켜 새 화면에 추가되지 않는지 확인한다.
2. 네트워크 요청에서 Event/Change는 해당 Decision의 Task, Review POST는 해당 Analysis/Decision으로 고정됨을 확인한다. 전환 전 이미 접수한 검토는 원래 대상 이력에 남을 수 있으나 새 화면의 성공 알림/내용을 바꾸면 안 된다. 오래된 폼의 새 저장은 요청되지 않아야 한다. 검토는 검증용 자료에만 수행하며 실제 사용자 기록을 수정하지 않는다.
3. FIN-INS-02는 신규 자동 테스트의 가상 DB 실패 자료를 사용한다. 실제 개인 DB 접근권을 깨거나 파일을 훼손하여 재현하지 않는다. 성공/실패+pending, 실행 중+pending, 원본 미확인 unknown, 명시적 sync 후 synced가 상세/CLI/웹 목록·필터에서 일치하는지 독립 확인한다.
4. Inspector는 수정 diff·원인 제거·원본/버전/잠금 보존을 검토하고 직접 실행한 검증 범위를 명시하여 Follow-up 판정을 별도로 남긴다. Author의 통과 결과는 독립 종료 판정을 대신하지 않는다.

## 유지하는 제한과 문서 범위

explicit은 기록에 표현된 선택/설명을 모델이 분류한 값이며 명시적 WHY 검증 성공을 뜻하지 않는다. why=null이면 원본 근거 부족을 유지하고, why가 있더라도 인용 정합성과 의미적 설명의 충분성을 구분한다. 이 설명은 기존 스키마/요구사항·과거 분석을 변경하지 않는다.

INS-01·02 Resolved, INS-03 Deferred 및 F-REQ-11 미완료를 유지한다. F-REQ-12는 제출 일정상 핵심 결함 수정·검증 우선이라는 사용자 결정에 따라 미구현이다. F-REQ-13과 전체 공개 이력 민감정보 감사는 Phase 6 범위로 남긴다. 전체 sandbox·Prompt Injection 방어, 실제 실패/DB 복원, Why 추출 품질, Phase 4에서 생략한 수동 만료/Offline/복구 검증 등의 기존 한계를 해소했다고 주장하지 않는다.

## 변경 파일

기준선 d967902 대비 수정 10개·추가 3개, 총 13개다. 요구사항 원문·기존 마일스톤·Inspection 원문·기존 Python 테스트 파일은 변경하지 않았다. 기존 Node 검증 기준을 유지하고 시나리오만 확장했다.

```text
수정
AGENTS.md
README.md
agenttrace_core/analysis.py
agenttrace_core/queries.py
agenttrace_static/app.js
agenttrace_static/index.html
docs/final/architecture.md
docs/final/development_plan.md
docs/final/validation_plan.md
tests/phase4_ui.test.cjs

추가
docs/final/phase5_inspection.md
docs/final/phase5_rework.md
tests/test_phase5.py
```
