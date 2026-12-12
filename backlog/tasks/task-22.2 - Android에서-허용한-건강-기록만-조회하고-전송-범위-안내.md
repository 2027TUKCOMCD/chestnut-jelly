---
id: TASK-22.2
title: Android에서 허용한 건강 기록만 조회하고 전송 범위 안내
status: In Progress
assignee:
  - '@Rustica0411'
  - '@ken-jeong'
created_date: '2026-12-23T03:57:58Z'
updated_date: '2027-01-02T02:39:50Z'
field_updated_at:
  status: '2026-12-27T11:30:35.973Z'
  assignee: '2026-12-28T04:45:05.352Z'
  labels: '2026-12-27T13:00:54.558Z'
  content: '2027-01-02T02:39:50.187Z'
due_date: '2027-01-25'
labels:
  - PBI
  - SP-5
milestone: m-4
dependencies: []
documentation:
  - docs/features/requirements.md
  - docs/features/ux.md
  - docs/development/setup.md
  - docs/development/testing/plan.md
modified_files:
  - android/app/src/main/java/org/capstone/lifelog/data/HealthReader.kt
  - android/app/src/main/java/org/capstone/lifelog/ui/LifelogScreen.kt
  - android/app/src/main/java/org/capstone/lifelog/ui/LifelogViewModel.kt
  - android/app/src/test/java/org/capstone/lifelog/ui/LifelogViewModelTest.kt
parent_task_id: TASK-22
priority: high
type: feature
ordinal: 52000
workflow_history:
  - at: '2026-12-23T03:57:58Z'
    status: To Do
  - at: '2026-12-27T11:30:35Z'
    from: To Do
    status: In Progress
  - at: '2026-12-27T11:32:33Z'
    checked: {ac: [2]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Android 사용자는 Health Connect 지원 여부와 허용한 항목을 확인하고, 이전 기록이 빠질 수 있는 전송을 취소할 수 있어야 한다. (FR-02, NFR-02)
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 시험할 폰·OS·호환 워치 조합을 기록하고 Health Connect를 사용할 수 없거나 권한이 부족할 때 안내를 확인한다.
- [x] #2 허용된 최근 7일 기록의 항목별 건수를 전송 전에 확인한다. 빈 결과를 권한 거부로 단정하지 않으며 승인 전에는 전송하지 않는다.
- [ ] #3 걸음만 허용하거나 심박·수면만 허용하면 해당 항목만 읽는다. 전부 거절하면 조회와 전송을 중단한다. 부분 허용으로 이전 항목이 빠지면 교체 경고를 취소할 수 있다.
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. 시험할 Android 폰·OS·호환 워치 조합을 확정해 기록하고 Health Connect 미지원 또는 권한 부족 안내를 확인한다.
2. 걸음만 허용, 심박·수면만 허용, 전체 거절과 부분 허용에 따른 교체 경고 취소를 순서대로 시험한다.
3. 조회 후 권한 변경 시 전송 차단을 확인하고 같은 기기·설정으로 TASK-27.2를 이어간다.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
허용 목록으로 조회를 제한하고 권한 없음·빈 결과 안내를 추가했다. 권한 조합 단위 시험과 빌드 통과. 실제 기기와 권한별 화면 대조가 남았다.

조회 이후 허용 항목이 달라지면 전송을 중단한다. 권한 변경 후 전송 차단은 실기기 대조 때 확인한다.

서버 비교 전 기기 조회 직후에 항목별 건수를 표시한다. 허용한 항목의 0건과 권한이 없는 조회 제외를 구분한다. 합성 자료로 걸음만 허용, 심박·수면 허용, 전체 거절 시 이전 조회 결과 제거, 비교 전 요청 없음, 취소·권한 변경 시 전송 차단, 승인한 스냅샷 전송을 확인했다. Android 단위 테스트 21개와 디버그 빌드 및 mise run check 테스트 59개·정적 분석·API·문서 검사 통과. ADB 연결 기기가 없어 #1 폰·OS·워치 조합과 Health Connect 미지원 안내, #3 실제 권한 조합별 원본 조회 및 화면 대조는 미확인이다.
<!-- SECTION:NOTES:END -->
