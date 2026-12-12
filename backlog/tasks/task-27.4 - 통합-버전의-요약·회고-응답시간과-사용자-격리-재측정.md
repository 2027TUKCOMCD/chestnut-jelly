---
id: TASK-27.4
title: 통합 버전의 요약·회고 응답시간과 사용자 격리 재측정
status: Done
assignee:
  - '@ken-jeong'
created_date: '2026-12-23T03:59:07Z'
updated_date: '2026-12-28T04:54:39Z'
field_updated_at:
  status: '2026-12-27T11:26:33.921Z'
  assignee: '2026-12-28T04:44:59.235Z'
  labels: '2026-12-27T13:00:56.276Z'
  content: '2026-12-28T04:54:39.276Z'
labels:
  - PBI
  - SP-2
dependencies: []
documentation:
  - docs/features/requirements.md
  - docs/development/testing/plan.md
  - docs/development/testing/results.md
  - docs/api/README.md
  - docs/architecture/overview.md
parent_task_id: TASK-27
priority: medium
type: task
ordinal: 67000
workflow_history:
  - at: '2026-12-23T03:59:07Z'
    status: To Do
  - at: '2026-12-27T11:25:23Z'
    from: To Do
    status: In Progress
  - at: '2026-12-27T11:26:33Z'
    from: In Progress
    status: Done
    checked: {ac: [1, 2]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
기존 측정은 로컬 합성 자료 기준이다. 서버를 모듈러 모놀리스로 전환한 뒤 같은 조건에서 성능과 자료 분리를 다시 판단한다. (FR-01, FR-05, FR-07, NFR-06, NFR-07)
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 사용자별 30일 자료를 적재하고 5명이 동시에 요청할 때 요약·회고 각각 100회 이상 측정해 API별 p95가 2초 이내인지 판정한다.
- [x] #2 각 응답에서 요청자의 걸음과 점수가 일치하는지 확인하고 기기 건강 조회 시간은 서버 측정에서 분리한다.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
[통합 서버 응답시간과 사용자 격리 결과](../../docs/development/testing/results.md#통합-서버-응답시간--2026-12-27)를 기록했다. mise run check 테스트 59개 및 정적 분석·OpenAPI·문서 검사 통과.
<!-- SECTION:NOTES:END -->
