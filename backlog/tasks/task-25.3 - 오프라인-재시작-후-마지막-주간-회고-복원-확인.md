---
id: TASK-25.3
title: 오프라인 재시작 후 마지막 주간 회고 복원 확인
status: Done
assignee:
  - '@ken-jeong'
created_date: '2026-12-23T03:58:37Z'
updated_date: '2026-12-28T04:48:22Z'
field_updated_at:
  status: '2026-12-26T08:11:14.552Z'
  assignee: '2026-12-27T13:08:17.607Z'
  labels: '2026-12-27T13:00:55.504Z'
  content: '2026-12-28T04:48:22.908Z'
labels:
  - PBI
  - SP-2
dependencies: []
documentation:
  - docs/features/requirements.md
  - docs/features/ux.md
decisions:
  - decision-7
modified_files:
  - android/app/src/main/java/org/capstone/lifelog/data/LocalDraftStore.kt
  - android/app/src/main/java/org/capstone/lifelog/ui/LifelogScreen.kt
  - android/app/src/test/java/org/capstone/lifelog/ui/LifelogViewModelTest.kt
  - ios/Tests/ModelTests.swift
  - docs/features/ux.md
parent_task_id: TASK-25
priority: medium
type: feature
ordinal: 60000
workflow_history:
  - at: '2026-12-23T03:58:37Z'
    status: To Do
  - at: '2026-12-26T08:04:04Z'
    from: To Do
    status: In Progress
  - at: '2026-12-26T08:11:14Z'
    from: In Progress
    status: Done
    checked: {ac: [1, 2]}
  - at: '2026-12-27T04:54:43Z'
    checked: {ac: [1]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
두 앱은 마지막 회고를 보관한다. 사용자는 네트워크가 끊겨도 마지막으로 불러온 주간 기록을 이어서 볼 수 있어야 한다. (FR-07, NFR-05)
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 정상 조회 후 오프라인으로 다시 열면 iOS는 저장된 주소와 Keychain 토큰이 일치할 때, Android는 같은 주소와 토큰을 다시 입력한 뒤 직전 회고의 기간과 값을 표시한다. 연결 확인 전에는 이전 계정 자료를 숨긴다.
- [x] #2 손상된 캐시는 앱이 종료되지 않고 폐기되며 연결이 회복된 뒤 다시 조회하면 최신 회고가 표시된다.
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
주간 응답과 캐시 검증을 공유하고 손상 및 오프라인 복원을 시험한다.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
자동 시험을 통과했다. 실기기 대조는 미실시다.

두 앱의 오프라인 복원·계정 전환 단위 시험을 재실행해 플랫폼별 복원 전제 조건을 명시했다.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Android에서 불완전한 응답과 손상된 캐시를 거부하고 두 앱에서 같은 연결의 오프라인 회고 복원과 재조회를 검증했다.
<!-- SECTION:FINAL_SUMMARY:END -->
