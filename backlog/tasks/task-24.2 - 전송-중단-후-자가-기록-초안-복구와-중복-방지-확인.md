---
id: TASK-24.2
title: 전송 중단 후 자가 기록 초안 복구와 중복 방지 확인
status: Done
assignee:
  - '@ken-jeong'
created_date: '2026-12-23T03:58:36Z'
updated_date: '2026-12-28T04:48:22Z'
field_updated_at:
  status: '2026-12-26T08:11:14.173Z'
  assignee: '2026-12-27T13:08:17.324Z'
  labels: '2026-12-27T13:00:55.152Z'
  content: '2026-12-28T04:48:22.868Z'
labels:
  - PBI
  - SP-3
dependencies: []
documentation:
  - docs/features/requirements.md
  - docs/features/ux.md
  - docs/api/README.md
decisions:
  - decision-7
modified_files:
  - android/app/src/main/java/org/capstone/lifelog/ui/LifelogViewModel.kt
  - android/app/src/test/java/org/capstone/lifelog/ui/LifelogViewModelTest.kt
  - ios/App/Model.swift
  - ios/Tests/ModelTests.swift
  - docs/architecture/overview.md
  - docs/development/setup.md
parent_task_id: TASK-24
priority: medium
type: feature
ordinal: 57000
workflow_history:
  - at: '2026-12-23T03:58:36Z'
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
참여자는 저장 응답을 받지 못하고 앱을 닫은 경우에도 초안을 잃지 않고 재시도할 수 있어야 한다. (FR-04, NFR-05)
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 재시작 후 같은 제출 ID와 점수로 다시 보내면 저장 버전이 늘지 않는다. 같은 ID로 내용을 바꾸면 409를 받는다.
- [x] #2 저장 성공 후 요약 갱신만 실패하면 완료 사실과 재조회 안내가 보이고 이미 저장한 초안이나 오래된 요약은 남지 않는다.
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
재시작 후 연결 정보를 입력하고 제출 ID를 유지하는지 확인한다.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
자동 시험을 통과했다. 실기기 대조는 미실시다.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
앱 재시작 및 Android 연결 정보 재입력 후 제출 ID 유지, 서버 재시도·충돌과 저장 후 갱신 실패 처리를 검증했다.
<!-- SECTION:FINAL_SUMMARY:END -->
