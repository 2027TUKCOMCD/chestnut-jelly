---
id: TASK-22
title: 동의한 건강 기록 조회
status: In Progress
assignee:
  - '@hyungunoh321'
created_date: '2026-12-23T03:57:20Z'
updated_date: '2026-12-28T04:48:31Z'
field_updated_at:
  assignee: '2026-12-28T04:42:01.750Z'
  labels: '2026-12-27T13:00:53.439Z'
  content: '2026-12-28T04:48:22.786Z'
  status: '2026-12-28T04:48:31.839Z'
due_date: '2027-01-25'
labels:
  - EPIC
dependencies: []
documentation:
  - docs/features/requirements.md
  - docs/features/ux.md
  - docs/development/testing/plan.md
priority: high
type: feature
ordinal: 42000
workflow_history:
  - at: '2026-12-23T03:57:20Z'
    status: To Do
  - at: '2026-12-28T04:48:31Z'
    from: To Do
    status: In Progress
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
사용자는 읽기 권한을 정하고 워치나 폰에서 수집한 기록의 범위를 확인해야 한다. (FR-02, NFR-02)
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 HealthKit과 Health Connect에서 허용한 항목만 최근 7일 범위로 조회한다.
- [ ] #2 두 플랫폼에서 항목별 건수를 전송 전에 확인할 수 있고 빈 결과를 권한 거부로 단정하지 않는다.
<!-- AC:END -->
