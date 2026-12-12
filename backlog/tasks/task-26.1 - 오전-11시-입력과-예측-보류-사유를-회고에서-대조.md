---
id: TASK-26.1
title: 오전 11시 입력과 예측 보류 사유를 회고에서 대조
status: Done
assignee:
  - '@ken-jeong'
created_date: '2026-12-23T03:58:38Z'
updated_date: '2026-12-28T04:48:22Z'
field_updated_at:
  status: '2026-12-26T08:11:14.866Z'
  assignee: '2026-12-27T13:08:17.880Z'
  labels: '2026-12-27T13:00:55.618Z'
  content: '2026-12-28T04:48:22.190Z'
labels:
  - PBI
  - SP-5
dependencies: []
documentation:
  - docs/features/requirements.md
  - docs/architecture/data.md
  - docs/development/testing/plan.md
  - docs/research/protocol.md
decisions:
  - decision-5
modified_files:
  - backend/lifelog/summary/api.py
  - backend/lifelog/sync/store.py
  - backend/test_morning.py
  - docs/api/README.md
parent_task_id: TASK-26
priority: high
type: task
ordinal: 61000
workflow_history:
  - at: '2026-12-23T03:58:38Z'
    status: To Do
  - at: '2026-12-26T08:04:04Z'
    from: To Do
    status: In Progress
  - at: '2026-12-26T08:11:14Z'
    from: In Progress
    status: Done
    checked: {ac: [1, 2]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
참여자는 늦게 동기화한 기록이 회고에 있는데도 아침 예측이 보류된 이유를 이해할 수 있어야 한다. (FR-06, NFR-02, NFR-04)
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 현지 11시까지 저장된 입력만 쓰며 이후 동기화로 회고가 바뀌어도 오전 저장 시각과 판정이 유지된다. 종료가 불명확한 수면은 오전 입력에서 제외한다.
- [x] #2 전날 동기화 누락, 걸음·심박 부족, 최근 6일 중 동시 관측 3일 미만, 모델 검증 대기 사례에서 각각 해당 사유가 표시되고 확률은 보이지 않는다.
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
주간 회고의 오전 입력 조회에 출처 미지정 자료의 우선순위를 적용하고 시험한다.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
자동 시험을 통과했다. 실기기 대조는 미실시다.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
임시 PostgreSQL 통합 시험에서 주간 회고의 오전 입력 복원과 플랫폼 우선순위, 늦은 동기화 및 네 가지 보류 사유를 검증했다.
<!-- SECTION:FINAL_SUMMARY:END -->
