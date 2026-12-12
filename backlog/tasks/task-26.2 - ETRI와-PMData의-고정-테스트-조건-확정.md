---
id: TASK-26.2
title: ETRI와 PMData의 고정 테스트 조건 확정
status: Done
assignee:
  - '@ken-jeong'
created_date: '2026-12-23T03:58:38Z'
updated_date: '2026-12-28T05:24:43Z'
field_updated_at:
  status: '2026-12-27T11:36:42.962Z'
  assignee: '2026-12-28T04:44:59.070Z'
  labels: '2026-12-27T13:00:55.725Z'
  content: '2026-12-28T05:24:43.114Z'
labels:
  - PBI
  - SP-5
milestone: m-0
dependencies: []
documentation:
  - docs/features/requirements.md
  - docs/research/protocol.md
  - research/README.md
modified_files:
  - backend/lifelog/sync/aggregation.py
  - backend/test_morning.py
  - docs/research/protocol.md
parent_task_id: TASK-26
priority: high
type: spike
ordinal: 62000
workflow_history:
  - at: '2026-12-23T03:58:39Z'
    status: To Do
  - at: '2026-12-27T11:34:19Z'
    from: To Do
    status: In Progress
  - at: '2026-12-27T11:36:42Z'
    from: In Progress
    status: Done
    checked: {ac: [1, 2]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
현재 결과는 개발 검증에서 얻었다. 최종 구간을 열기 전에 두 데이터셋의 정의와 비교 조건을 재현할 수 있어야 한다. (NFR-03, FR-06)
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 각 데이터셋의 버전·입력 해시·시간대·라벨과 코드 버전, D0~D5·제거 실험의 특징, 공통 모델 설정, 혼합 미사용과 보류 규칙을 기록한다.
- [x] #2 개인별 시간순 60/20/20 분할과 과거 응답만 이용하는 조건을 검증한다. 마지막 20%는 방법 확정 전까지 채점하지 않는다.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
신규 오전 입력의 심박 관측 시간대 수에 대해 중복 시간대·자정·지연 동기화 회귀 시험을 통과했다.
[분할 규칙](../../docs/research/protocol.md#분할과-판정)에 따라 개인별 유효 응답 날짜와 과거 이력을 대조했다. 입력 버전과 대조 기록은 [팀 참고자료](../../docs/README.md#외부-참고자료)에 보관한다. 연구 13개 포함 기본 테스트 60개, 정적 분석·OpenAPI·문서 검사 통과. 이 작업에서 팀의 최종 채점 합의 여부는 확인하지 않았고 고정 구간은 TASK-26.3으로 넘겼다. 실기기 시험은 해당 없음.
<!-- SECTION:NOTES:END -->
