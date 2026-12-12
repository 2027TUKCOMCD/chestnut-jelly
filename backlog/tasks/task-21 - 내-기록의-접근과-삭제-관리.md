---
id: TASK-21
title: 내 기록의 접근과 삭제 관리
status: Done
assignee:
  - '@ken-jeong'
created_date: '2026-12-23T03:57:20Z'
updated_date: '2027-01-02T10:20:00Z'
field_updated_at:
  status: '2026-12-27T06:57:51.747Z'
  assignee: '2026-12-28T04:44:58.049Z'
  labels: '2026-12-27T13:00:53.322Z'
  content: '2027-01-02T10:20:00.000Z'
labels:
  - EPIC
dependencies: []
documentation:
  - docs/features/requirements.md
  - docs/api/README.md
  - docs/architecture/overview.md
  - docs/features/ux.md
  - docs/architecture/data.md
priority: high
type: feature
ordinal: 41000
workflow_history:
  - at: '2026-12-23T03:57:20Z'
    status: To Do
  - at: '2026-12-27T06:57:51Z'
    from: To Do
    status: In Progress
  - at: '2026-12-27T06:57:51Z'
    from: In Progress
    status: Done
    checked: {ac: [1, 2]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
참여자는 여러 기기에서 자신의 기록만 확인하고 참여를 중단할 때 서버 자료를 직접 지울 수 있어야 한다. (FR-01, FR-08, NFR-01, NFR-05)
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 두 앱에서 인증한 사용자만 본인 기록에 접근하며 계정을 전환해도 이전 자료가 노출되지 않는다.
- [x] #2 삭제 후 모든 플랫폼의 본인 서버 자료와 요청한 앱의 캐시가 사라지고 기기 원본과 다른 사용자의 자료는 유지된다.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
TASK-21.1의 HTTPS와 토큰 보호, TASK-21.2의 사용자 격리 및 연결 변경, TASK-21.3의 전체 삭제와 실패 복구 결과를 대조했다. 두 앱 단위 테스트·디버그 빌드와 기본 검사 통과. 실기기 연동과 기기 원본 대조는 TASK-27.1·27.2에서 확인한다.
<!-- SECTION:NOTES:END -->
