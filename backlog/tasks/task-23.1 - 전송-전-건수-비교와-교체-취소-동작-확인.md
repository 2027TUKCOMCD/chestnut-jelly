---
id: TASK-23.1
title: 전송 전 건수 비교와 교체 취소 동작 확인
status: Done
assignee:
  - '@ken-jeong'
created_date: '2026-12-23T03:57:59Z'
updated_date: '2026-12-28T04:48:22Z'
field_updated_at:
  status: '2026-12-27T05:35:26.027Z'
  assignee: '2026-12-28T04:44:58.566Z'
  labels: '2026-12-27T13:00:54.671Z'
  content: '2026-12-28T04:48:22.089Z'
labels:
  - PBI
  - SP-2
milestone: m-0
dependencies: []
documentation:
  - docs/features/requirements.md
  - docs/features/ux.md
  - docs/api/README.md
decisions:
  - decision-6
parent_task_id: TASK-23
priority: high
type: task
ordinal: 53000
workflow_history:
  - at: '2026-12-23T03:57:59Z'
    status: To Do
  - at: '2026-12-27T05:33:56Z'
    from: To Do
    status: In Progress
  - at: '2026-12-27T05:35:26Z'
    from: In Progress
    status: Done
    checked: {ac: [1, 2]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
두 앱의 전송 전 경고 규칙이 전송 확인 화면에서도 실수로 인한 덮어쓰기를 막는지 확인한다. (FR-03, NFR-05)
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 이전 건수와 비교해 전체가 비었거나 한 항목이라도 절반 이하로 줄면 추가 경고가 나타나며 취소하면 기존 자료가 유지된다.
- [x] #2 두 앱 모두 50,000건까지는 건수 한도를 이유로 차단하지 않고 초과하면 전송을 막고 이유를 표시한다.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Android·iOS 모델 테스트에서 0건과 절반 감소 경고를 취소하면 조회 결과가 유지되고 summary 외의 요청이 없음을 확인했다. 두 앱의 추가 확인창과 취소 연결은 화면 코드로 대조했다. 50,000건 허용 및 50,001건 조회 시 전송 준비 해제와 한도 안내를 검증했다. Android 단위 테스트·디버그 빌드, Swift 테스트·iOS 미서명 디버그 빌드, mise run check 통과. 실기기 화면과 건강 앱 연동은 TASK-27.1·27.2에서 확인한다.
<!-- SECTION:NOTES:END -->
