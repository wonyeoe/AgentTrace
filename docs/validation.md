# 첫 마일스톤 검증 기록

## 근거와 검증 환경

실제 검증의 근거는 사용자가 별도 Windows PowerShell에서 실행하고 터미널 출력 및 스크린샷으로 확인했다고 제공한 결과다. 이 문서 수정 과정에서 에이전트가 실제 요청을 다시 실행하거나 스크린샷·원본 실행 기록을 직접 검사한 것은 아니다. 아래 실제 결과와 기존 모의 테스트 결과를 구분한다.

- 검증 일자: 2026-12-05 (상세 실행 시각은 제공되지 않음)
- OS: Windows
- Python: 3.14.6
- Codex CLI: 0.174.0
- Git: 2.44.0.windows.1
- 초기 설계 기준 커밋: `0a6e754` (현재 구현의 커밋을 의미하지 않음)

인증 값과 원본 JSON·JSONL·stderr 로그는 문서에 복사하지 않는다. 아래 작업·세션 ID는 사용자가 제공한 검증 결과를 연결하기 위한 메타데이터다.

## 단위 테스트: 모의 검증

사용자가 실행한 명령:

```powershell
python -X utf8 -m unittest discover -s tests -v
```

제공된 결과는 `Ran 20 tests in 1.854s`, `OK`로 **20개 모두 통과**다. 이 테스트는 가상 이벤트와 Python 모의 자식 프로세스를 사용하며 실제 Codex 요청 성공의 증거로 간주하지 않는다.

기존 구현 단계에서도 승인된 환경에서 20개 테스트가 1.741초에 통과했다. 당시 첫 샌드박스 실행은 시스템 임시 디렉터리 접근 거부로 실패했고, 승인 후 재실행했다. 이 과거 환경 문제와 이번 사용자의 별도 PowerShell 검증 결과를 구분한다. 코드에서 권한이나 환경 변수를 바꾸어 우회하지 않았다.

## 실제 Codex 연동 결과: 사용자 제공

### 정상 실행과 재조회

파일 변경 없이 연결 확인 문장으로 답하도록 요청했다.

| 항목 | 첫 번째 작업 결과 |
| --- | --- |
| 작업 ID | `53436168-f859-47df-aacb-efb86bfe7305` |
| Codex 세션 ID | `01a24528-bb25-7102-b25c-e809332979d9` |
| AI 응답 | 요청한 연결 확인 문장과 일치 |
| 상태 | `succeeded` |
| Codex 종료 코드 | `0` |
| 오류 | `null` |

사용자는 프로그램 종료 후 `show`로 같은 정보를 재조회했다. 작업 디렉터리의 `task.json`, `events.jsonl`, `stderr.log` 존재와 내용을 확인했다.

`events.jsonl`에서 다음 이벤트 4개를 순서대로 확인했다.

1. `thread.started`
2. `turn.started`
3. `item.completed`
4. `turn.completed`

모든 이벤트의 `task_id`가 첫 작업 ID와 일치했고, `sequence`는 1~4, `parse_error`는 모두 `null`이었다. 제공되지 않은 추가 이벤트 필드 값이나 전체 스키마 적합성은 확인했다고 주장하지 않는다.

### 서로 다른 작업 ID와 기존 기록 유지

같은 요청을 다시 실행한 두 번째 작업은 `458c962c-8f1e-4dbc-b4aa-9e20fc035c80`이며, `status: succeeded`, `exit_code: 0`이었다. 두 작업 ID가 다르고 첫 작업 디렉터리가 유지되었다.

이 결과는 실제 두 실행의 구분과 기록 유지 확인이다. UUID 충돌 자체를 실제로 발생시킨 검증은 아니며, 충돌 시 재생성 처리는 모의 테스트로 확인했다. 두 번째 작업의 세션 ID와 전체 이벤트 내용은 제공되지 않았다.

### 실제 Ctrl+C 중단과 재조회

파일 변경 없이 소프트웨어공학 개념 30개를 상세히 설명하도록 요청하고 실행 중 Ctrl+C를 입력했다.

| 항목 | 중단 작업 결과 |
| --- | --- |
| 작업 ID | `f0af4469-7f7e-4362-b804-06a5bb46dbee` |
| 상태 | `interrupted` |
| 저장된 Codex 종료 코드 | `1` |
| 오류 | 사용자 중단을 알리는 메시지 |
| AI 응답 목록 | 빈 배열 |

`show`에서 동일한 중단 기록을 재조회했다. 저장 필드 `exit_code: 1`은 Codex 자식 프로세스의 결과이며 AgentTrace CLI 자체의 종료 코드와 구분한다. 이 실행의 AgentTrace CLI 종료 코드는 제공되지 않았다.

실제 프로세스 목록으로 하위 프로세스 전체의 종료 여부를 확인하지 않았으므로 완전한 종료를 입증하지는 않는다.

### Git 추적 제외 및 표준 오류

사용자는 `git check-ignore -v`로 실제 작업 기록에 `.gitignore`의 `/data/` 규칙이 적용됨을 확인했다. `git status --short --ignored`에는 `data/`, `__pycache__/`, `tests/__pycache__/`가 제외 대상으로 표시되었다.

`stderr.log`에는 비대화형 실행과 사람의 승인 요청 처리에 관한 경고가 기록되었다. 확인한 정상 실행에는 영향을 주지 않았지만, 사용자 승인이 필요한 작업은 비대화형 모드에서 거부될 수 있다. 승인 필요 작업을 별도로 실행해 거부 동작까지 확인한 것은 아니다. 기존 승인 정책과 샌드박스 설정은 변경하지 않는다.

## M1-VAL-01~09 판정

아래 통과 판정은 명세에서 정한 검증 방법의 범위에 한정한다. M1-VAL-05~07은 명세가 허용한 모의 장애 검증이며 실제 서비스 장애를 시험했다는 뜻이 아니다.

| 검증 ID | 검증 방법 | 실제 결과 및 모의 결과 | 판정 | 검증 한계 |
| --- | --- | --- | --- | --- |
| M1-VAL-01 | 별도 PowerShell에서 실제 요청 실행 후 응답·상태·이벤트 확인 | 실제 정상 작업 2건, 각각 성공 및 종료 코드 0. 첫 작업의 응답과 이벤트 4개 확인 | 통과 — 실제 | 사용자 제공 결과 기준. 다른 작업 유형의 성공까지 보장하지 않음 |
| M1-VAL-02 | 동일 요청을 두 번 실행하고 ID·기존 디렉터리·이벤트 ID 비교. 모의 UUID 충돌 재현 | 실제 작업 ID 2개가 다르고 첫 디렉터리 유지. 첫 작업 이벤트 ID 모두 일치. 모의 충돌 재생성 통과 | 통과 — 실제 및 모의 | 실제 UUID 충돌이나 모든 가능한 중복 상황을 시험한 것은 아님 |
| M1-VAL-03 | 저장 요청·세션·응답·상태와 원본 이벤트 대조 | 첫 작업의 요청, 실제 세션, 응답, 성공 상태 저장 확인. 이벤트 순서 1~4 및 파싱 오류 없음. 모의 응답 순서·필수 필드 처리 통과 | 통과 — 실제 및 모의 | 두 번째 작업의 전체 필드와 이벤트는 미제공. 실제 다중 응답은 별도 검증하지 않음 |
| M1-VAL-04 | 실행 종료 후 별도 `show` 프로세스로 조회 | 실제 정상 작업과 중단 작업 모두 동일한 저장 정보 재조회. 모의 별도 프로세스 재조회도 통과 | 통과 — 실제 및 모의 | 강제 종료·전원 차단 후 복구를 검증한 것은 아님 |
| M1-VAL-05 | 없는 실행 경로와 비정상 종료 모의 프로세스 사용 | 단위 테스트에서 시작 실패·비정상 종료 및 실패 기록 처리 통과. 실제 장애 실행 결과는 제공되지 않음 | 통과 — 모의 | 실제 인증·네트워크 장애별 검증은 미수행 |
| M1-VAL-06 | 깨진 JSON·알 수 없는 유형·잘못된 UTF-8·종료 이벤트 누락 입력 | 모의 비정상 이벤트 보존과 실패 판정 통과. 실제 첫 정상 작업은 4개 이벤트 모두 파싱 오류 없음 | 통과 — 모의, 정상 실제 출력 보조 확인 | 실제 Codex의 비정상 이벤트 발생 상황은 미수행 |
| M1-VAL-07 | 없는/손상된 기록 조회, 쓰기·파일 교체 실패 재현 | 모의 조회 오류·저장 오류 처리 및 기존 파일 보존 통과. 실제 정상 기록 조회는 성공 | 통과 — 모의 | 실제 디스크 고장·공간 부족·권한 오류를 별도로 유발하지 않음 |
| M1-VAL-08 | 모의 중단·running 조회와 실제 Ctrl+C 후 재조회 | 모의 중단·종료 지연·미완료 안내 통과. 실제 `interrupted`, Codex 종료 코드 1, 빈 응답 목록 저장·재조회 | 통과 — 실제 및 모의 | 프로세스 목록에 의한 하위 프로세스 전체 종료 확인 없음. 실제 `running` 잔존 조회는 모의 검증만 수행 |
| M1-VAL-09 | 대표 제외 경로 테스트, 기존 추적 파일 확인, 실제 기록에 `git check-ignore -v` 및 ignored 상태 확인 | 모의 경로 제외 테스트 통과. 기존 구현 단계 추적 목록은 초기 문서 5개. 사용자 실제 `data/`·캐시 제외 확인 | 통과 — Git 검사 | 제외 규칙은 이미 추적된 파일 제거·암호화·향후 강제 추가 방지를 보장하지 않음 |

## 단위 테스트 대응 목록

파일: `tests/test_agenttrace.py`, 클래스: `TraceTests`.

| 검증 ID | 대응 테스트 |
| --- | --- |
| M1-VAL-01 | 모의 테스트로 대체하지 않음 |
| M1-VAL-02 | `test_uuid_collision_does_not_overwrite`, `test_success_and_response_order` |
| M1-VAL-03 | `test_success_and_response_order`, `test_shell_false_and_stdin_prompt`, `test_default_command_keeps_policies` |
| M1-VAL-04 | `test_new_process_reload`, `test_success_and_response_order` |
| M1-VAL-05 | `test_start_failure`, `test_nonzero_exit` |
| M1-VAL-06 | `test_invalid_json_preserved`, `test_unknown_event_allowed`, `test_missing_or_invalid_required_data`, `test_bad_utf8_preserved` |
| M1-VAL-07 | `test_missing_corrupt_and_traversal_lookup`, `test_atomic_save_failure_preserves_previous`, `test_final_save_failure_is_not_success`, `test_event_write_failure_stops_child`, `test_running_lookup_notice_and_cli_errors` |
| M1-VAL-08 | `test_interruption_and_cleanup`, `test_running_lookup_notice_and_cli_errors`, `test_stop_timeout_uses_kill` |
| M1-VAL-09 | `test_git_exclusions` |

추가 테스트 `test_windows_npm_resolution`은 가상 Windows npm 설치 구조의 실행 파일 선택과 미지원 래퍼 거부를 검증한다. 테스트의 `synthetic-session`은 가상 세션으로 실제 검증에 사용하지 않았다.

## 마일스톤 달성 판단과 남은 한계

사용자가 제공한 실제 검증 결과를 기준으로 **첫 마일스톤의 기존 완료 기준 4개를 모두 충족했다.**

| 기존 완료 기준 | 근거 |
| --- | --- |
| 테스트 요청 1건 이상 실제 실행 | 정상 실행 2건 |
| 고유한 작업 ID 생성 | 두 정상 실행의 서로 다른 UUID 및 기존 디렉터리 유지 |
| 사용자 요청, Codex 세션 ID, AI 응답 및 작업 완료 상태 저장 | 첫 작업의 저장 파일·필드·이벤트 확인 |
| 프로그램 종료 후 저장된 데이터 재조회 성공 | 정상 실행 종료 후 `show` 재조회 |

남은 한계는 하위 프로세스의 완전한 종료 미확인, 비대화형 승인 필요 작업의 거부 가능성, 모의로만 재현한 장애 조건이다. 이는 기존 완료 기준을 추가하거나 변경하는 사유로 사용하지 않는다. 향후 Codex 버전·npm 설치 구조가 바뀌면 별도 호환성 확인이 필요하다.

이번 반영은 문서 수정에 한정한다. 소스코드, 요구사항, 완료 기준, DEC-01~10, 승인 정책 및 샌드박스 설정을 변경하지 않았다. 원본 실행 기록을 Git 추적 대상으로 추가하지 않았으며 Git 커밋과 Inspection은 수행하지 않았다.
