---
id: TASK-27
title: 실기기 연동과 통합 성능 검증
status: In Progress
assignee:
  - '@eyes25'
created_date: '2026-12-23T03:57:24Z'
updated_date: '2027-01-02T10:20:00Z'
field_updated_at:
  status: '2026-12-28T04:48:31.861Z'
  assignee: '2026-12-28T04:42:02.338Z'
  labels: '2026-12-27T13:00:54.004Z'
  content: '2027-01-02T10:20:00.000Z'
due_date: '2027-02-03'
labels:
  - EPIC
dependencies: []
documentation:
  - docs/features/requirements.md
  - docs/development/testing/plan.md
  - docs/development/testing/results.md
  - docs/api/README.md
  - docs/development/testing/checks.md
decisions:
  - decision-10
priority: medium
type: task
ordinal: 47000
workflow_history:
  - at: '2026-12-23T03:57:24Z'
    status: To Do
  - at: '2026-12-28T04:48:31Z'
    from: To Do
    status: In Progress
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
사용자가 회고에 표시된 기록을 원본과 대조할 수 있는지 검증한다. TASK-22에서 확인한 권한별 조회 결과를 재사용한다. 이 에픽은 기기부터 서버와 화면까지의 일치 여부와 통합 성능을 담당한다. (FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-07, FR-08, NFR-02, NFR-04, NFR-06, NFR-07; NFR-08은 decision-10에 따라 m-4 실기기 대조 완료 후 하위 PBI로 재편성)
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 두 플랫폼의 7일 원본과 오전 11시 입력 대조 결과를 기록하고 실기기 합격 기준을 판정한다.
- [x] #2 통합 버전의 요약·회고 API 응답시간(p95 2초 이내)과 사용자 격리를 재측정해 판정한다.
- [ ] #3 m-4 실기기 대조 완료 후 NFR-08 시범 사용자 사용성 평가(5~8명)의 후속 PBI 범위와 일정을 확정한다(decision-10).
<!-- AC:END -->
