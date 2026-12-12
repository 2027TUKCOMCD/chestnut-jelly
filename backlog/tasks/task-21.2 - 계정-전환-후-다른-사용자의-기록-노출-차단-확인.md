---
id: TASK-21.2
title: 계정 전환 후 다른 사용자의 기록 노출 차단 확인
status: Done
assignee:
  - '@ken-jeong'
created_date: '2026-12-23T03:57:57Z'
updated_date: '2026-12-28T04:48:22Z'
field_updated_at:
  status: '2026-12-26T08:11:13.849Z'
  assignee: '2026-12-27T13:08:17.045Z'
  labels: '2026-12-27T13:00:54.219Z'
  content: '2026-12-28T04:48:22.046Z'
labels:
  - PBI
  - SP-3
dependencies: []
documentation:
  - docs/features/requirements.md
  - docs/api/README.md
  - docs/features/ux.md
decisions:
  - decision-7
modified_files:
  - ios/App/LifelogApp.swift
  - ios/Data/TokenStore.swift
  - ios/Data/LifelogAPI.swift
  - ios/Data/LocalDraftStore.swift
  - ios/App/Model.swift
  - ios/Package.swift
  - ios/Tests/ModelTests.swift
  - android/app/src/main/java/org/capstone/lifelog/data/LifelogApi.kt
  - android/app/src/main/java/org/capstone/lifelog/ui/LifelogViewModel.kt
  - android/app/src/test/java/org/capstone/lifelog/ui/LifelogViewModelTest.kt
  - backlog/decisions/모바일-자가-기록-초안과-주간-회고-로컬-보존.md
parent_task_id: TASK-21
priority: high
type: task
ordinal: 49000
workflow_history:
  - at: '2026-12-23T03:57:57Z'
    status: To Do
  - at: '2026-12-26T08:04:04Z'
    from: To Do
    status: In Progress
  - at: '2026-12-26T08:11:13Z'
    from: In Progress
    status: Done
    checked: {ac: [1, 2]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
공용 시험 기기에서는 이전 사용자의 초안과 캐시도 서버 자료처럼 분리해야 한다. (FR-01, NFR-01)
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 인증 없는 보호 요청은 거절되고 서로 다른 두 토큰으로 각자 저장한 자료만 조회·수정할 수 있다.
- [x] #2 두 앱에서 서버나 토큰을 바꾸고 다시 열었을 때 이전 사용자의 초안과 회고가 표시되지 않는다.
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
연결 정보와 초안의 소유자가 일치할 때만 복원하고 계정 전환을 시험한다.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
자동 시험을 통과했다. 실기기 대조는 미실시다.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
계정이 다른 재실행과 소유자 정보가 없는 구버전 캐시를 양쪽 앱에서 검증했다. 서버의 인증·사용자 격리 검사도 통과했다.
<!-- SECTION:FINAL_SUMMARY:END -->
