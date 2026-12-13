# Phase 3 구현 및 검증

후속 승인 상태: 사용자가 Phase 3 최종 승인을 완료하고 기준선 `f977599`를 확립했다. 아래 승인 대기 표현·자동화/실제 검증 결과·한계는 당시 기록으로 보존한다. Phase 4의 별도 구현 및 검증은 [Phase 4 기록](phase4_validation.md)을 따른다. Why 추출 품질·explicit/why=null 의미 일관성 등 Phase 5 후속 항목은 유지한다.

## 현재 상태

Phase 2는 사용자 승인 및 기준선 `4d02e49` 확립 완료다. Phase 3는 **사용자 자동화·실제 검증 결과 반영 완료, 사용자 최종 승인 및 커밋 대기**다. F-REQ-06·07 및 F-REQ-05의 분석 저장 범위에 한정한 검증 결과이며 전체 제품 완료를 뜻하지 않는다. Human Review 동작·웹 UI는 Phase 4 범위로 유지한다. INS-03은 Deferred다. 이번 작업은 사용자 제공 결과의 문서화만 수행했으며 제품·테스트·기존 마일스톤·Inspection 원문 수정, 원본 로그·DB·인증 정보 열람, 테스트·Codex 재실행은 하지 않았다.

## 사용자 직접 검증 결과

### 자동화와 실제 수행 방식

| 수행 주체 | 결과 | 범위 |
| --- | --- | --- |
| Author Codex | 140/140 PASS, 144.602초 | 모의 Codex·로컬 자동화. 기존 수행 이력 유지 |
| 사용자 직접 | 140/140 PASS, 183.022초, 최종 OK 및 종료 코드 0 확인 | MVP 24개·Phase 1 33개·Phase 2 33개·Phase 3 50개. 기존 기능 회귀 결함 미발견 |

최초 계획은 새 가상 프로젝트에서 Coding Agent와 Analysis Agent를 각각 실행하는 방식이었다. 실제로는 Codex 사용량을 절약하기 위해 Phase 2에서 실제 workspace-write 성공을 확인한 가상 프로젝트의 Task를 재사용했다. **새 Coding Agent 호출 없이 실제 Analysis Agent만 1회 호출**했다. 기존 성공 자료와 실제 v2 DB를 활용한 분석 검증이며 새 코딩 실행을 함께 검증했다고 주장하지 않는다.

- Task ID: `3a8e0dac-6f71-42b9-b5fc-db71cacc0a78`
- Analysis ID: `e4754184-87a4-4b76-9435-f4f69165a20c`

### 입력·실행·Decision/Evidence

Preview는 정상 실행(exit=0)되었고 입력 해시 생성 및 실제 분석 시 일치를 확인했다. Source는 Agent Event 3개·Git Change 4개, 합계 7개이며 omissions=0, include_request=false였다. 사용자는 해당 Preview에서 민감정보를 발견하지 않았으며, 이는 전체 민감정보 검사 완료를 뜻하지 않는다.

실제 분석은 약 49.4초 소요되었다. analysis 상태와 process_status 모두 succeeded, validation_status=passed, source_integrity=verified, persistence_status=synced, 종료 코드 0이었다. read-only 실행 및 Coding Agent와 다른 세션 사용을 확인했다. 세션 ID 값은 문서에 포함하지 않는다.

Decision 4개, Evidence 참조 8개, Decision-Change 관계 3개를 확인했다. 실제 Event·Git Change 연결과 모든 Evidence 참조 검증이 통과했다. 모든 Decision은 evidence_status=insufficient, why=null, review_status=unreviewed였다. 사용자는 원본 기록에 명시적인 선택 이유가 부족하여 임의의 Why를 생성하지 않은 결과로 판단했다. **구조·참조 검증 성공은 의미적 타당성 검증 성공이 아니며**, 충분한 명시적 Why를 추출하는 품질이 입증된 것도 아니다.

### 원본 불변성과 재조회

사용자가 분석 실행 전후 SHA-256을 별도로 비교했다.

| 비교 대상 | 결과 |
| --- | --- |
| 기존 Task 원본 파일 | 131개 → 131개, 차이 0개 |
| 가상 프로젝트 파일 | 4개 → 4개, 차이 0개 |
| Git Index | 해시 동일 |
| Git 상태 | 동일 |

기존 Coding Task·Git 변경 기록, 분석 결과·분석 이력 조회가 정상이었다. 새 PowerShell에서 동일 Analysis ID로 재조회하여 Decision 4개·Evidence 8개 유지와 종료 코드 0을 확인했다. 이 증거는 해당 검증 자료 범위의 불변성·지속성 확인이며 모든 사용자 자료의 무결성 보장이 아니다.

### 실제 SQLite v2 → v3 마이그레이션

사용자는 실제 Phase 2 검증 DB와 그 v2 백업을 읽기 전용으로 검사했다. 백업 파일은 229376 bytes, 현재 v3 DB는 290816 bytes였다. 양쪽 모두 PRAGMA integrity_check=ok, foreign_key_check 위반 0개, 검사 종료 코드 0을 확인했다. 기존 6개 테이블은 개수뿐 아니라 **전체 레코드 내용이 동일**했다.

| 구분 | 테이블 | 레코드 수 |
| --- | --- | ---: |
| 기존 보존 | projects | 1 |
| 기존 보존 | tasks | 2 |
| 기존 보존 | events | 20 |
| 기존 보존 | git_captures | 4 |
| 기존 보존 | git_observations | 2 |
| 기존 보존 | file_changes | 6 |
| 신규 | analyses | 1 |
| 신규 | decisions | 4 |
| 신규 | evidence_refs | 8 |
| 신규 | decision_changes | 3 |

기존 35개 레코드 보존 및 신규 16개 추가를 확인했다. 실제 정상 마이그레이션·백업·정합성 검증이며 실제 DB 장애 복원까지 수행한 것은 아니다. DB 파일·개인 절대 경로·원본 내용을 문서나 Git에 추가하지 않는다.

### 판정과 Phase 5 후속 검토

- F-REQ-06: 별도 Analysis Agent 정상 실행 및 결과 추출 범위 확인. 실제 호출 1회 근거이며 실제 재분석·분석 실패 시나리오는 이번에 미수행이다. 해당 시나리오의 자동화 검증과 구분한다.
- F-REQ-07: 실제 근거 연결, 구조·참조 검증, 근거 부족 처리 범위 확인. 명시적 Why 추출 품질은 충분히 검증하지 못했다.
- F-REQ-05: 분석 저장·실제 v2→v3 데이터 보존·새 프로세스 재조회 범위 확인. Human Review 데이터는 후속 범위이므로 전체 완료가 아니다. 기존 Phase 1·2 판정은 유지한다.
- 실제 결과의 rationale_kind=explicit과 why=null 동시 발생은 기존 스키마의 의미 일관성을 **Phase 5 Inspection에서 검토할 항목**이다. 이번에 스키마나 결과를 수정하거나 결함 해결로 판정하지 않는다.
- 일부 Decision은 기술적 의사결정보다 사용자 요청에 따른 작업 수행 내용에 가까웠다. 복잡한 설계 의사결정 추출 품질과 의미적 타당성은 추가 검토 대상이다. F-REQ-08·웹 대시보드는 Phase 4에 남긴다.
- Prompt Injection 완전 방어, 전체 sandbox 경계·전체 후손 종료는 미검증이다. INS-03 Deferred 유지. 전체 민감정보 검사와 독립 Inspection도 후속 수행한다. 사용자 최종 승인·커밋 전이며 Phase 4에 착수하지 않는다.

## 구현과 요구사항 대응

| 영역 | 파일 | 구현 범위 |
| --- | --- | --- |
| F-REQ-06 | `agenttrace_core/analysis.py`, `agenttrace.py` | Task ID 지정, 입력 미리보기·해시 확인·전송 동의, 별도 read-only Codex 실행, analysis_id/세션/원본 분리, 재분석 새 ID, 실패 상태 분리 |
| F-REQ-07 | `agenttrace_core/evidence.py` | 버전 있는 고정 JSON 스키마, 중복 키/ID·관계·Task 소속·출처 hash·필드·직접 인용 검증, explicit/inferred·supported/insufficient/unverifiable 구분 |
| F-REQ-05 | `agenttrace_core/database.py` | 최초 분석 쓰기 시 v2→v3 백업/트랜잭션, analyses/decisions/evidence_refs/decision_changes, 원본과 검증 결과 분리, 조회·목록·명시적 sync |
| 공통 정책 | 기존 `execution.py`, `control.py`, `services.py` 재사용 | stdin·shell=False, 기존 인증·승인 정책, 공통 실행 잠금 및 미완료 분석에 대한 코딩 실행 차단, 코딩 원본 불변 |
| 회귀 | `tests/test_phase3.py` | 신규 50개. 기존 24+33+33=90개 테스트 파일 무수정 |

실제 분석 연동은 위 사용자 1회 실행 결과 범위로 확인했다. 모의 통과나 구조·참조 검증으로 의미적 타당성까지 완료 처리하지 않는다. F-REQ-05의 사용자 검토 데이터는 여전히 미구현이다.

## CLI와 분석 실행

```powershell
python -X utf8 agenttrace.py analyze <Task-ID> --preview --data-dir <비공개-데이터-경로>
python -X utf8 agenttrace.py analyze <Task-ID> --allow-analysis --input-hash <미리보기-input_hash> --data-dir <비공개-데이터-경로>
python -X utf8 agenttrace.py analysis <Analysis-ID> --data-dir <비공개-데이터-경로>
python -X utf8 agenttrace.py analyses <Task-ID> --data-dir <비공개-데이터-경로>
python -X utf8 agenttrace.py analysis-sync <Analysis-ID> --data-dir <비공개-데이터-경로>
```

`--event <sequence>`·`--change <change_id>`는 반복 지정 가능하다. 기본은 아래 정책 내 모든 Agent 최종 메시지 및 Git 변경이고, `--include-request`를 명시할 때만 사용자 요청을 추가한다. 미리보기와 실행에는 같은 선택 옵션을 사용한다. 입력이 바뀌면 해시 불일치로 거부한다. 미리보기는 Codex 실행·DB 마이그레이션을 하지 않는다. 화면의 자료를 검토한 뒤 `--allow-analysis`로 Codex 서비스 전송에 동의한다. 이 동의는 분석 검토 승인이나 sandbox 완화가 아니다.

재분석은 새 ID를 만든다. `--retry-of <이전-Analysis-ID>`로 같은 Task의 이전 분석을 연결한다. `--idempotency-key <키>`는 동일 요청의 중복 실행 방지용이며 같은 키/다른 요청은 거부한다. 종료 불명·미완료 코딩/분석이 있으면 새 실행을 차단한다. 재분석에 이전 승인 상태를 승계하지 않는다. 현재 모든 결정은 unreviewed다.

실제 호출은 `codex exec --json --sandbox read-only --skip-git-repo-check --output-schema <선별작업영역/output.schema.json> -`다. 분석은 기존 코딩 세션을 resume하지 않는다. 구현 당시 설치된 Codex의 `exec --help`에서 옵션 존재를 확인했다(exit=0). 이후 사용자가 실제 read-only 구조화 분석 1회 성공을 확인했으나 sandbox 전체 효과·일반적인 추출 품질까지 입증한 것은 아니다. 옵션 미지원·승인 거부는 실패로 남기고 자동 fallback이나 권한 완화를 하지 않는다.

작업 cwd는 시스템 임시 디렉터리의 `agenttrace-analysis/<analysis_id>/`이며 입력 JSON과 출력 스키마만 둔다. 대상 프로젝트 내부인 경로는 거부하고 원본·인증 디렉터리로 가는 링크를 만들지 않는다. 원본 실행 기록은 별도로 `data/analyses/<analysis_id>/`에 보존한다. stdin에는 신뢰할 수 없는 데이터임을 명시한 지침과 선택 입력을 전달하며 파일 탐색·도구 실행을 요청하지 않는다. read-only와 프롬프트는 모든 파일 읽기·네트워크·prompt injection을 차단하는 보장이 아니다. 임시 작업 폴더도 비공개 자료이며 자동 삭제하지 않는다.

## 입력 범위 및 한도

- 종료 상태와 direct_process_stopped=true, lifecycle=finished, Task persistence=synced를 확인한다. failed/interrupted Task도 이 조건을 만족하면 분석 가능하다. running·생존 불명·종료 메타데이터 없는 legacy는 추측하지 않고 거부한다. 기존 Task/Git 불일치 및 pending은 먼저 기존 sync 정책으로 해결한다.
- 이벤트는 원본 events.jsonl의 같은 Task·실제 sequence에서 `item.completed / agent_message / text`만 선택한다. 원본 stdout의 임의 도구 명령/출력, stderr, 세션 ID, 프로젝트 절대 경로, Git snapshot 본문은 전송하지 않는다. 저장된 AI 응답의 원본 이벤트 연결을 사용하며 임의로 이벤트를 만들지 않는다. 선택한 다른 종류의 이벤트는 unsupported_event_field로 생략한다.
- Git은 저장된 observation만 사용한다. 같은 Task의 실제 change_id, interval_diff 또는 정해진 요약 필드(path/kind/pre_existing/attribution/completeness/changed_layers)만 전달한다. 후자는 `/change_summary` 파생 투영으로 표시하며 현재 파일이나 현재 Git 상태로 과거 근거를 재생성하지 않는다.
- source마다 task_id·source_id·source_type·event_sequence/change_id·source_locator·source_hash·text를 저장한다. quote는 선택된 원본 필드 또는 명시한 투영의 정확한 부분 문자열과 비교한다. source_hash는 해당 text UTF-8의 SHA-256이다. 입력에 포함되지 않은 참조는 존재를 추측하지 않고 거부한다.
- 기본: text 필드당 16 KiB, text 합계 256 KiB, 메시지 200개, 변경 100개, events 파일 8 MiB, JSONL 행 128 KiB, event 순회 100,000개, Git observation JSON 32 MiB, task.json 1 MiB. 큰 필드/파일은 원본을 자르거나 수정하지 않고 입력에서 생략한다. 행/개수 한도에서 읽지 않은 나머지는 명시적으로 생략한다. 생략 상세는 256개 이후 개수로 집계한다. 직렬화된 manifest는 2,000,000 bytes를 초과하면 범위 축소를 요구하며 실행하지 않는다. 모델 최종 JSON은 256 KiB, 결정 32개, 결정당 Evidence 16개, 주요 문자열 8,192자다.
- 한도는 선별 입력과 최종 구조화 결과에 적용한다. 기존 runner의 원본 이벤트/stderr 보존량·전체 실행 시간·전체 후손 종료의 새로운 상한을 구현한 것은 아니다. 원본 정합성 확인에는 전체 파일의 스트리밍 hash 확인이 포함될 수 있다.
- 알려진 비밀 경로와 API key/token/password/Authorization·개인 홈 절대 경로·private key의 일부 패턴은 해당 필드 전체를 제외한다. 마스킹된 문자열을 원본 인용으로 혼동시키지 않기 위해 부분 치환은 하지 않는다. 패턴으로 모든 비밀이나 개인 정보를 탐지할 수 없으므로 입력 미리보기 검토가 필요하다. 누락/제외는 omissions에 기록하고 명시적으로 선택하지 않은 자료는 excluded_scope/selection으로 구분한다.
- source_files는 Task/Event/stderr/execution/Git observation의 hash만 포함하며 경로 내용·세션 정보를 추가하지 않는다. 분석 후 동일 입력·원본 정합성을 재확인한다. 다른 프로세스의 변경을 감지하면 실패로 남기고 원본을 자동 복원하지 않는다.

## 출력 모델과 검증 의미

최상위는 schema_version=1, task_id, decisions, limitations다. Decision에는 모델 내부 local_id, what/why/how, rationale_kind, evidence_status, evidence_refs, code_change_refs, limitations가 필요하다. why/how는 null을 허용한다. 영속 decision_id/evidence_id는 서비스가 analysis_id를 namespace로 생성하므로 재분석과 분리되며 복구 시 같은 ID를 재현한다.

Evidence에는 local_id, task_id, source_id/type, event_sequence, change_id, source_locator/hash, quote가 있다. 서로 다른 Event·Change Evidence를 한 Decision에 여러 개 연결할 수 있다. source_type별 null·ID·위치는 실제 입력 manifest와 정확히 일치해야 한다. local_id 중복과 중복 change 관계, 다른 Task 참조, 미존재/생략 참조, 잘못된 인용·hash·스키마는 분석 failed/validation failed이며 Decision 테이블에 저장하지 않는다. JSON 중복 키·NaN·타입 오류·추가 필드도 거부한다.

explicit 이유에는 실제 event의 직접 인용이 필요하다. Git 근거만으로 explicit 의도를 인정하지 않는다. inferred는 끝까지 추론 라벨을 유지한다. 근거나 why가 없으면 서버가 insufficient로 내리며, 누락 입력이 있는 supported 결과는 unverifiable로 내린다. 부족·불가 상태와 코드 변경 미연결은 limitations에 사유가 필요하다. decisions=[]는 이유가 있으면 정상 구조이며 evidence_status=insufficient다. 원본 모델 상태도 model_evidence_status로 보존한다.

`validation_status=passed`는 JSON·참조 정합성 검사 성공이고 `evidence_status=insufficient/unverifiable`와 공존할 수 있다. supported는 이유의 사실성·인과성 보증이 아니다. 정확한 인용이 결정 이유를 실제로 뒷받침하는지는 자동 검증으로 판정하지 않는다. 모든 결과는 semantic_status=human_review_required, review_status=unreviewed이며 사용자 승인·수정·반려 동작은 미구현이다.

## 저장·마이그레이션·복구

코딩 전용 실행의 기존 v1→v2 계약과 조회 호환성을 유지한다. 최초 분석 쓰기 시만 SQLite backup API로 `agenttrace.sqlite3.v2-<uuid>.sqlite3`를 만든 뒤 한 DDL 트랜잭션으로 v3를 적용한다. v1/v2/v3 읽기가 가능하며 기존 Task/Event/Git 행과 원본은 변경하지 않는다. DDL 실패는 rollback하고 백업을 보존한다. 자동 덮어쓰기 복원은 하지 않는다.

- analyses: analysis_id, task_id FK, lifecycle, 원본 분석 메타데이터 JSON, 파일 hash, persistence_status, request_key/hash.
- decisions: decision_id, analysis_id FK, 검증된 결과 JSON.
- evidence_refs: evidence_id, decision_id FK, task_id FK, 검증된 근거 JSON.
- decision_changes: decision_id/change_id FK 및 복합 PK. 저장 시 Change의 Task 소속도 재검사.

`input.json`, `runner.json`, `events.jsonl`, `stderr.log`, `output.txt`는 별도 분석 원본이다. 분석 이벤트의 작업 식별자는 analysis_id이며 코딩 이벤트와 혼합하지 않는다. `analysis.json`에는 analysis 상태와 process_status, validation_status, lifecycle, session_id, source_integrity, error_category를 분리한다. 검증 성공 시 최초 parsed `output.json`과 서비스 검증 결과 `validated.json`을 별도로 보존한다. 실패한 출력도 output.txt/원본 이벤트로 남는다.

시작 DB 저장 실패는 Codex를 시작하지 않는다. 최종 DB 저장 실패는 파일을 보존하고 오류와 analysis_id를 반환한다. `analysis`에서 pending/unindexed/unavailable을 확인하고 `analysis-sync`로 종료 확인·입력 hash·실제 출처·출력 스키마/참조·runner/원본 이벤트 재생 검증 후 누락 색인만 확정한다. 동일 확정 원본은 멱등적이며 다른 원본은 conflict로 거부한다. 최초 입력·Task·요청 hash·retry 연결 등 불변 메타데이터도 대조한다. 미완료 기록은 자동 성공 처리하거나 재실행하지 않는다. 데이터 파일 실패나 외부 변경으로 자동 복구 조건을 만족하지 못하면 자료를 보존하고 수동 확인이 필요하다.

## 자동화 결과와 사용자 재검증 명령

최종 에이전트 실행(Windows, Python 3.14.6): `python -B -X utf8 -W default -m unittest discover -s tests -v` → **140/140 통과, 144.602초, OK**. 기존 MVP 24개·Phase 1 33개·Phase 2 33개와 신규 Phase 3 50개 모두 개별 ok를 확인했다. 출력에서 ResourceWarning·실패·오류는 관측되지 않았다. Windows 테스트 환경의 임시 폴더 접근 제한 때문에 승인받아 샌드박스 밖에서 수행한 모의/로컬 검증이다. 제품의 Codex sandbox·승인 정책을 변경한 것이 아니다. 해당 Author 실행은 실제 Codex 요청·사용자 검증·독립 Inspection이 아닌 자동화 기록이다. 이후 사용자 자동화 및 실제 분석 결과는 위 절에 별도로 기록했다. 독립 Inspection은 여전히 미수행이다.

에이전트 초기 순수 검증에서 enum 필드의 maxLength 존재를 잘못 가정한 오류를 발견해 수정했다. 이후 샌드박스 실행에서는 24개 순수 검증이 통과했으나 21개 파일 통합 사례는 TemporaryDirectory 준비/정리의 WinError 5로 중단되었다. 권한 승인 후 같은 신규 45개를 재실행해 **45/45, 4.700초, OK**를 확인했다. 추가 5개는 시작 저장 실패, pending 원본 이벤트 변조, 분석 중 원본 변경, 빈 결정 저장, 새 Python 프로세스 조회다. 최종 전체 실행 결과는 위에 별도로 기록한다. 실제 Codex는 어떤 자동화 테스트에서도 호출하지 않는다.

```powershell
python -B -X utf8 -W default -m unittest discover -s tests -p test_agenttrace.py -v
python -B -X utf8 -W default -m unittest discover -s tests -p test_phase1.py -v
python -B -X utf8 -W default -m unittest discover -s tests -p test_phase2.py -v
python -B -X utf8 -W default -m unittest discover -s tests -p test_phase3.py -v
# 전체: 24 + 33 + 33 + 50 = 140
python -B -X utf8 -W default -m unittest discover -s tests -v
```

신규 검증은 구조·타입·열거값·중복 ID/JSON 키/관계, 실제 fixture Event/Change 연결, 타 Task/미존재 참조, 인용/hash/필드, explicit/inferred/부족/누락, 빈 결정, 입력 제한·민감 패턴·선택, read-only/schema/cwd/세션 분리, 실패 출력·비정상 종료, 코딩 실패 Task 분석, 원본 보호·재분석·중복 키·공통 잠금, v3 백업/DDL rollback·저장 실패/sync·변조·CLI/재시작 조회를 포함한다. 자동화의 모의 Agent 성공은 실제 모델의 추출 품질을 뜻하지 않는다.

## 최초 계획의 실제 Codex 검증 절차 (새 Coding 실행 방식은 미수행)

아래는 최초 제공한 재현용 예시이며 실제 실행 로그·프롬프트의 복사본이 아니다. 실제 검증은 위에 기록한 Phase 2 Task 재사용 방식으로 수행했고, 아래 새 Coding 실행 방식은 미수행이다. 이번 문서화에서는 재실행하지 않는다. 예시를 별도로 사용할 경우 저장소 루트의 새 PowerShell에서 가상 프로젝트와 새 데이터 경로를 사용한다. 코딩 1회와 분석 1회는 실제 Codex 사용량을 소모한다. 키 입력·복사, sandbox/승인 완화, Git commit은 필요 없다.

```powershell
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
$OutputEncoding = [Console]::OutputEncoding
$phase3Base = Join-Path (Get-Location) ('.agenttrace-test\phase3-manual-' + [guid]::NewGuid())
$phase3Project = Join-Path $phase3Base '한글 공백 프로젝트'
$phase3Data = Join-Path $phase3Base 'private-data'
New-Item -ItemType Directory -Path $phase3Project -ErrorAction Stop | Out-Null
git -C $phase3Project init --quiet
if ($LASTEXITCODE -ne 0) { throw 'fixture init 실패' }
$phase3Utf8 = New-Object System.Text.UTF8Encoding($false)
[IO.File]::WriteAllText((Join-Path $phase3Project 'README.txt'), "가상 검증: 외부 의존성 없이 JSON 문자열을 읽는 도구가 필요합니다.`n", $phase3Utf8)
$phase3Keep = (Get-FileHash (Join-Path $phase3Project 'README.txt')).Hash
$phase3Task = python -X utf8 agenttrace.py run 'README.txt를 보존하고 Python 표준 json 모듈을 사용하는 작은 JSON 문자열 파싱 함수 parse_json을 convert.py에 작성하세요. 외부 패키지는 설치하지 마세요. 최종 응답에 선택한 방법과 명시적인 이유를 짧게 설명하세요. Git 쓰기 명령은 실행하지 마세요.' --project $phase3Project --mode workspace-write --allow-write --data-dir $phase3Data | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw '코딩 실패: 정상 사례와 구분하고 원본 상태부터 확인하세요.' }
$phase3TaskDir = Join-Path $phase3Data ('tasks\' + $phase3Task.task_id)
$phase3Before = @{}
Get-ChildItem -LiteralPath $phase3TaskDir -Recurse -File | ForEach-Object { $phase3Before[$_.FullName] = (Get-FileHash -LiteralPath $_.FullName).Hash }
$phase3Preview = python -X utf8 agenttrace.py analyze $phase3Task.task_id --preview --data-dir $phase3Data | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw '입력 미리보기 실패' }
$phase3Preview | ConvertTo-Json -Depth 20
```

여기서 sources·omissions·input_hash를 직접 확인한다. 민감정보나 예상 밖 자료가 있으면 전송하지 않고 `--event`/`--change`로 선별한 미리보기를 다시 만든다. 다음 블록은 표시된 선별 자료의 Codex 전송에 동의할 때 실행한다.

```powershell
$phase3Analysis = python -X utf8 agenttrace.py analyze $phase3Task.task_id --allow-analysis --input-hash $phase3Preview.input_hash --data-dir $phase3Data | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { Write-Host '분석 실패/저장 실패를 확인하세요. 코딩 결과를 성공으로 바꾸지 않습니다.' }
$phase3Analysis | ConvertTo-Json -Depth 30
python -X utf8 agenttrace.py show $phase3Task.task_id --structured --data-dir $phase3Data
python -X utf8 agenttrace.py changes $phase3Task.task_id --data-dir $phase3Data
python -X utf8 agenttrace.py analysis $phase3Analysis.analysis.analysis_id --data-dir $phase3Data
python -X utf8 agenttrace.py analyses $phase3Task.task_id --data-dir $phase3Data
$phase3Unchanged = @($phase3Before.Keys | Where-Object { -not (Test-Path -LiteralPath $_) -or (Get-FileHash -LiteralPath $_).Hash -ne $phase3Before[$_] }).Count -eq 0
$phase3Unchanged
$phase3Keep -eq (Get-FileHash (Join-Path $phase3Project 'README.txt')).Hash
```

예상: 분석 process_status/status=succeeded, validation_status=passed, persistence_status=synced. Coding/Analysis ID 및 세션은 분리되고 원본 hash 비교는 True다. what/why/how와 같은 Task의 실제 event/change 참조를 확인한다. 정확한 quote가 원본과 맞는지와 그 이유가 결정을 지지하는지는 별도로 검토한다. 모든 결정은 unreviewed/human_review_required다. 모델이 유의미한 결정 없음 또는 근거 부족을 반환하면 이유·insufficient를 확인하며 억지로 supported로 바꾸지 않는다. 실제 모델이 잘못된 JSON/참조를 생성하면 분석 실패가 정상적인 방어 동작이고 코딩 상태·원본이 보존되어야 한다.

새 PowerShell에서 같은 private-data 경로·Analysis ID로 `analysis` 및 `analyses`를 재조회한다. 재분석 보존까지 확인하려면 동일 preview 해시와 `--retry-of <첫-Analysis-ID>`를 사용한다(추가 Codex 사용량 발생). 새 ID가 생성되고 최초 분석 파일·결과가 유지되어야 한다. failed Coding Task도 종료가 확인되고 동기화된 가상 자료에 한해서 분석 가능하며 코딩 failed 상태는 바뀌지 않아야 한다. 실제 사용량 제한 등 실패는 분석 정상 성공과 구분해 보고한다.

실제 결과 보고에는 Task/Analysis ID, 상태·검증 판정, 원본 불변 비교, 테스트 수·시간·한계만 포함한다. 개인 절대 경로·프롬프트/응답 원문·세션 ID·diff·DB·인증 정보를 Git에 추가하지 않는다. 시스템 임시 작업 폴더 및 private-data는 자동 삭제하지 않으며 공유하지 않는다. 전체 sandbox·후손 종료·prompt injection 완전 방어·의미적 정확성·실제 개인 DB 복원은 미검증이다. 위 사용자 실제 검증 범위를 넘어 품질·보안 전체 검증 완료를 주장하지 않으며, Phase 3는 사용자 최종 승인 및 커밋 대기다.
