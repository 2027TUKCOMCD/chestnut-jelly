---
id: TASK-25
title: 일일 요약과 7일 회고
status: Done
assignee:
  - '@ken-jeong'
created_date: '2026-12-23T03:57:23Z'
updated_date: '2026-12-28T04:48:22Z'
field_updated_at:
  status: '2026-12-27T05:58:56.508Z'
  assignee: '2026-12-28T04:44:58.272Z'
  labels: '2026-12-27T13:00:53.777Z'
  content: '2026-12-28T04:48:22.888Z'
labels:
  - EPIC
dependencies: []
documentation:
  - docs/features/requirements.md
  - docs/features/ux.md
  - docs/architecture/data.md
  - docs/development/testing/plan.md
priority: high
type: feature
ordinal: 45000
workflow_history:
  - at: '2026-12-23T03:57:23Z'
    status: To Do
  - at: '2026-12-27T05:58:56Z'
    from: To Do
    status: In Progress
  - at: '2026-12-27T05:58:56Z'
    from: In Progress
    status: Done
    checked: {ac: [1, 2]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
사용자는 기록이 없는 날과 실제 변화가 있었던 날을 구별하고 이번 주 자가 점수와 생활 기록을 함께 돌아볼 수 있어야 한다. (FR-05, FR-07, NFR-02, NFR-04)
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 일일 요약에서 기간과 단위, 관측 여부를 확인하고 실제 0과 미관측을 구분할 수 있다.
- [x] #2 회고에서 7일 추이와 관측일 수, 앞선 응답 대비 점수 변화와 예측 보류 사유를 구분해 읽을 수 있다.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
TASK-25.1의 일일 요약 기간·단위와 0 및 미관측 구분, TASK-25.2의 7일 관측일 수·자가 점수 변화와 보류 사유, TASK-25.3의 오프라인 회고 복원을 확인했다. 두 앱의 단위 테스트·디버그 빌드와 기본 검사 통과. 실기기 원본 대조는 TASK-27에서 진행한다.
<!-- SECTION:NOTES:END -->
