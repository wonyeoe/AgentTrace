# Phase 5 최종 Inspection 기록

## 출처·기준선·범위

독립 Inspector가 검토한 기준선은 `d967902`다. 이 문서는 사용자가 전달한 Inspection 결과를 기록한 것이며 Author의 독립 재검사 보고서가 아니다. 전달된 범위는 분석 화면의 비동기 조회·검토 대상 연결과 분석 종료/DB 저장 실패 후 상세·목록·필터의 상태 전달에 대한 **정적 코드 검토**다. 별도 전체 보고서 원문이나 그 밖의 구체 검토 범위는 제공되지 않았으므로 추정하지 않는다.

Inspector는 직접 테스트를 실행하지 않았다. Major 결함 2건이 보고되었고, **검토 범위에서 Critical은 발견되지 않았다**. 전체 제품에 Critical 또는 다른 결함이 없다는 보장은 아니다. 이후 Author가 수행한 재현·회귀 검사는 [Rework 기록](phase5_rework.md)에 별도 기재한다.

## 확정 지적 사항

| ID | 심각도·요구사항 | 기준선 근거 | 영향 |
| --- | --- | --- | --- |
| FIN-INS-01 | Major · F-REQ-07/08/09 | app.js의 openAnalysis는 첫 분석 응답 후 analysisId만 검사하고 각 renderDecision await 후 검사하지 않음. renderDecision은 Review GET 후 화면 유효성을 검사하지 않음. Review 주소는 이전 Analysis를 캡처하지만 Event/Change 조회는 전역 taskId 사용 | Decision 2개 이상인 A의 Review 응답 지연 중 B로 이동하면 A 카드가 B 화면에 추가될 수 있음. 사용자가 B로 오인하고 A에 검토 저장하거나 잘못된 Task 출처 조회 가능 |
| FIN-INS-02 | Major · F-REQ-05/09/10, F-NFR-06 | AnalysisService는 최종 analysis.json 후 finish_analysis를 호출함. DB 실패 시 원본은 최종 상태, DB는 running/pending. show는 원본을 읽지만 QueryService.tasks는 DB record_json만 읽고 분석 저장 상태를 별도 제공하지 않음 | 상세 succeeded/failed+pending과 목록 running+코딩 synced 불일치. 분석 필터도 과거 DB 상태를 사용하며 저장 실패가 가려짐 |

FIN-INS-01은 화면 대상의 오인 및 잘못된 의미적 검토 위험이며 백엔드 ID 검증 우회와 동일하지 않다. FIN-INS-02는 원본 삭제나 분석 재실행 결함이 아니라 조회·표시·필터의 상태 일관성 결함이다. 기존 원본과 명시적 analysis-sync 계약은 보존 대상이다.

두 지적은 이후 독립 정적 Follow-up의 Closed 가능 판정과 사용자 최종 197/197 회귀·종료 승인에 따라 **Closed**다. [Follow-up 기록](phase5_followup.md)에 근거와 생략한 실제 검증을 구분한다. 아래 원래 지적·검토 한계는 보존하며 Author 자동화만으로 종료한 것이 아니다.

## 관찰·후속 범위와 기존 판정

- `rationale_kind=explicit`과 `why=null`의 공존은 명시적 WHY 검증 성공을 의미하지 않는다. 현재 구현은 why가 없으면 근거 부족으로 처리한다. why가 있는 explicit에는 Event 인용을 요구하지만 인용의 의미적 뒷받침까지 검증하지 않는다. 선택/작업 내용과 기술적 결정의 구분, 명시적 Why 추출 품질은 의미적 품질 관찰·후속 검토 항목이며 이번 두 Major와 별도다. 값이나 과거 원본을 재분류하지 않는다.
- 기존 INS-01·02는 Resolved, INS-03은 **Deferred**다. F-REQ-11의 전체 후손 프로세스 종료 검증은 미완료다. 기존 Phase 4 동의 UI 결함은 사용자 재검증으로 Closed이며 FIN-INS-01과 혼동하지 않는다.
- 사용자 결정에 따라 제출 일정·비용상 이번 범위는 FIN-INS-01·02 수정·회귀 검증과 필수 문서뿐이다. F-REQ-12는 미구현으로 유지한다. 요구사항 원문·우선순위는 바꾸지 않는다.
- F-REQ-13 및 전체 공개 이력 민감정보 감사는 Phase 6 범위다. 전체 sandbox·Prompt Injection 완전 방어, 실제 장애 복원, 전체 브라우저/새 환경 검증의 기존 한계는 유지한다.
- Phase 4의 5분 만료·Offline 오류·세부 복구는 자동 회귀 범위에서만 검증했고 사용자 수동 검증은 생략했다. 이번 Inspection이 이를 직접 실행한 것으로 서술하지 않는다.

## 독립 Follow-up 요청 범위 (당시 계획)

Inspector는 최종 변경 diff와 새 회귀 근거를 대조하여 두 원인이 제거되었는지, 기존 계약과 원본 보존에 회귀가 없는지 독립 판정해야 한다. 직접 실행한 검증과 정적 확인만 한 범위를 구분하고, 실제 브라우저 미수행 범위를 보존한다. Author는 Follow-up을 대신 수행하거나 종료 판정을 내리지 않는다.
