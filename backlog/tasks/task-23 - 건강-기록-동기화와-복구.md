---
id: TASK-23
title: 건강 기록 동기화와 복구
status: Done
assignee:
  - '@ken-jeong'
created_date: '2026-12-23T03:57:21Z'
updated_date: '2026-12-28T04:48:22Z'
field_updated_at:
  status: '2026-12-27T05:35:26.919Z'
  assignee: '2026-12-28T04:44:58.124Z'
  labels: '2026-12-27T13:00:53.552Z'
  content: '2026-12-28T04:48:22.828Z'
labels:
  - EPIC
dependencies: []
documentation:
  - docs/features/requirements.md
  - docs/features/ux.md
  - docs/api/README.md
  - docs/architecture/data.md
decisions:
  - decision-6
priority: high
type: feature
ordinal: 43000
workflow_history:
  - at: '2026-12-23T03:57:21Z'
    status: To Do
  - at: '2026-12-27T05:35:26Z'
    from: To Do
    status: In Progress
  - at: '2026-12-27T05:35:26Z'
    from: In Progress
    status: Done
    checked: {ac: [1, 2]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
참여자는 서버 기록이 어떻게 바뀔지 확인한 뒤 전송하고 연결이 끊겨도 안전하게 다시 시도할 수 있어야 한다. (FR-03, NFR-05, NFR-06)
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 두 앱이 같은 기준으로 교체 위험을 안내하고 사용자가 승인한 범위의 수정과 삭제를 반영한다.
- [x] #2 동일한 기록을 재전송해도 집계가 유지되고 실패한 요청은 정상 자료를 훼손하지 않는다.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
TASK-23.1의 양쪽 앱 교체 경고·취소 및 건수 한도, TASK-23.2의 기간별 수정·삭제와 재전송·롤백, TASK-23.3의 API 계약 및 독립 인증을 대조했다. 모바일 단위 테스트와 양쪽 디버그 빌드, 서버 포함 기본 검사 통과. 실기기 원본 대조는 TASK-27.1·27.2에서 별도 진행한다.
<!-- SECTION:NOTES:END -->
