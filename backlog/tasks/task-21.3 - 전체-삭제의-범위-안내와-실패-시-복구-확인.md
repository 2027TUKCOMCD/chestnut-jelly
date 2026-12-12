---
id: TASK-21.3
title: 전체 삭제의 범위 안내와 실패 시 복구 확인
status: Done
assignee:
  - '@ken-jeong'
created_date: '2026-12-23T03:57:57Z'
updated_date: '2026-12-28T04:48:22Z'
field_updated_at:
  status: '2026-12-27T05:48:48.222Z'
  assignee: '2026-12-28T04:44:58.492Z'
  labels: '2026-12-27T13:00:54.328Z'
  content: '2026-12-28T04:48:22.068Z'
labels:
  - PBI
  - SP-5
milestone: m-0
dependencies: []
documentation:
  - docs/features/requirements.md
  - docs/api/README.md
  - docs/features/ux.md
  - docs/architecture/data.md
decisions:
  - decision-7
parent_task_id: TASK-21
priority: high
type: task
ordinal: 50000
workflow_history:
  - at: '2026-12-23T03:57:57Z'
    status: To Do
  - at: '2026-12-27T05:47:05Z'
    from: To Do
    status: In Progress
  - at: '2026-12-27T05:48:48Z'
    from: In Progress
    status: Done
    checked: {ac: [1, 2]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
참여자는 서버에서 지워질 내용과 건강 앱에 남을 원본을 구별하고 삭제를 취소할 수 있어야 한다. (FR-08, NFR-05)
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 확인 화면에서 모든 플랫폼의 본인 서버 기록과 기기 원본의 차이를 안내하며 취소하면 자료가 유지된다.
- [x] #2 승인하면 본인의 센서·자가 기록·오전 입력·집계와 요청 앱의 캐시가 사라진다. 다른 사용자의 자료는 유지되고 서버 삭제 실패 시 변경 전체가 취소된다.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
두 앱 확인창에 본인 서버 기록·분석 결과와 이 앱의 미전송 초안·회고 삭제, 건강 앱 원본 유지를 명시했다. 취소 시 요청하지 않는 경로는 화면 코드로 확인했다. 합성 자료로 Android 17개·iOS 15개 테스트와 양쪽 디버그 빌드 통과. 앱 요청 실패 시 초안·회고 유지와 성공 후 초기화를 확인했다. 임시 PostgreSQL에서 삭제 직후 커밋 전 예외를 주입해 양 플랫폼의 원본 건수·자가 기록·오전 입력·집계 복구를 확인했다. 성공 시 두 플랫폼 기록이 비었고 다른 계정 회고는 유지됐다. 서버 37개 포함 기본 테스트 57개와 정적 분석·API·문서 검사 통과. 실기기 조작과 원본 보존 대조는 TASK-27.1·27.2에서 확인한다.
<!-- SECTION:NOTES:END -->
