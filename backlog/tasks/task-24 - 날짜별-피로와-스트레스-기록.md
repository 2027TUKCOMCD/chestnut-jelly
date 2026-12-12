---
id: TASK-24
title: 날짜별 피로와 스트레스 기록
status: Done
assignee:
  - '@ken-jeong'
created_date: '2026-12-23T03:57:22Z'
updated_date: '2026-12-28T04:48:22Z'
field_updated_at:
  status: '2026-12-27T06:01:41.618Z'
  assignee: '2026-12-28T04:44:58.197Z'
  labels: '2026-12-27T13:00:53.667Z'
  content: '2026-12-28T04:48:22.848Z'
labels:
  - EPIC
dependencies: []
documentation:
  - docs/features/requirements.md
  - docs/features/ux.md
  - docs/api/README.md
decisions:
  - decision-7
priority: high
type: feature
ordinal: 44000
workflow_history:
  - at: '2026-12-23T03:57:22Z'
    status: To Do
  - at: '2026-12-27T06:01:41Z'
    from: To Do
    status: In Progress
  - at: '2026-12-27T06:01:41Z'
    from: In Progress
    status: Done
    checked: {ac: [1, 2]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
참여자는 하루의 상태를 직접 기록하고 잘못 적은 점수나 저장 도중 끊긴 응답을 바로잡을 수 있어야 한다. (FR-04, NFR-05)
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 두 앱에서 날짜별 1~5점 응답을 입력·수정하면 회고에 최신 점수가 반영된다.
- [x] #2 앱을 다시 열어 전송을 재시도해도 같은 제출이 중복 저장되지 않는다.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
TASK-24.1 날짜별 점수 입력·수정과 양 플랫폼 회고 응답, TASK-24.2 재시작 후 초안 복구 및 동일 제출 중복 방지를 대조했다. 모바일 단위 테스트와 디버그 빌드, 서버 포함 기본 검사 통과. 실기기 화면과 원본 대조는 TASK-27에서 진행한다.
<!-- SECTION:NOTES:END -->
