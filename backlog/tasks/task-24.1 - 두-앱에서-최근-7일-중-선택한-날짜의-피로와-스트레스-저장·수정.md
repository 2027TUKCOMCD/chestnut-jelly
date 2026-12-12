---
id: TASK-24.1
title: 두 앱에서 최근 7일 중 선택한 날짜의 피로와 스트레스 저장·수정
status: Done
assignee:
  - '@ken-jeong'
created_date: '2026-12-23T03:58:35Z'
updated_date: '2026-12-28T04:44:58Z'
field_updated_at:
  status: '2026-12-27T06:01:41.167Z'
  labels: '2026-12-27T13:00:55.031Z'
  content: '2026-12-27T12:26:21.899Z'
  assignee: '2026-12-28T04:44:58.823Z'
labels:
  - PBI
  - SP-2
milestone: m-1
dependencies: []
documentation:
  - docs/features/requirements.md
  - docs/features/ux.md
  - docs/api/README.md
  - docs/architecture/data.md
modified_files:
  - ios/App/ContentView.swift
  - ios/App/Model.swift
  - ios/Tests/ModelTests.swift
  - android/app/src/main/java/org/capstone/lifelog/ui/LifelogScreen.kt
  - android/app/src/main/java/org/capstone/lifelog/ui/LifelogViewModel.kt
  - android/app/src/test/java/org/capstone/lifelog/ui/LifelogViewModelTest.kt
  - backend/test_morning.py
parent_task_id: TASK-24
priority: medium
type: feature
ordinal: 56000
workflow_history:
  - at: '2026-12-23T03:58:35Z'
    status: To Do
  - at: '2026-12-27T05:13:36Z'
    checked: {ac: [3]}
  - at: '2026-12-27T06:00:15Z'
    from: To Do
    status: In Progress
  - at: '2026-12-27T06:01:41Z'
    from: In Progress
    status: Done
    checked: {ac: [1, 2]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
사용자는 같은 날의 점수를 고쳐도 다른 날짜의 기록을 유지하고 두 기기에서 최신 응답을 볼 수 있어야 한다. (FR-04)
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 두 앱에서 피로와 스트레스 각각 1점과 5점을 저장할 수 있고 서버가 0점과 6점을 거부한다.
- [x] #2 날짜별 수정 후 두 플랫폼의 회고에 최신 점수가 표시되고 이전 버전과 접수 시각은 보존된다.
- [x] #3 현지 오늘과 직전 6일 중 하루를 선택해도 다른 날짜는 바뀌지 않는다. 재시도는 선택 날짜와 제출 ID를 유지한다. 늦게 작성한 과거 점수는 해당 날짜의 연구 정답에 포함하지 않는다.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
두 앱에 이전 날짜 저장을 추가했다. 선택 날짜와 ID의 재시도 시험 및 양쪽 빌드 통과. 두 플랫폼의 회고 대조가 남았다.

두 앱의 지정 날짜·제출 ID 재시도 시험과 서버의 과거 날짜 수정 시험 통과. 서버에서 두 플랫폼 응답의 수정값, 다른 날짜 보존, 늦은 응답의 연구 정답 제외를 대조했다.

두 앱 모델에서 날짜별 피로·스트레스 1점과 5점 전송, 재시도 시 값·날짜·제출 ID 유지와 수정 시 새 ID를 확인했다. 임시 PostgreSQL과 합성 자료로 두 항목의 0·6점 거절(422), iOS 요청으로 저장 후 Android 요청으로 수정 시 양쪽 회고 API의 최신 점수, 다른 날짜 유지, 두 버전의 점수·접수 시각 보존과 늦은 응답의 연구 정답 제외를 검증했다. Android 테스트 17개·iOS 15개와 디버그 빌드 및 기본 테스트 59개·정적 분석·API·문서 검사 통과. 실기기 화면 대조는 미실시.
<!-- SECTION:NOTES:END -->
