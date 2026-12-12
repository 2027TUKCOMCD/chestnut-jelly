---
id: TASK-23.2
title: 재전송과 원본 수정·삭제 후 집계 일치 확인
status: Done
assignee:
  - '@ken-jeong'
created_date: '2026-12-23T03:57:59Z'
updated_date: '2026-12-28T04:48:22Z'
field_updated_at:
  status: '2026-12-27T05:33:01.319Z'
  assignee: '2026-12-28T04:44:58.642Z'
  labels: '2026-12-27T13:00:54.791Z'
  content: '2026-12-28T04:48:22.110Z'
labels:
  - PBI
  - SP-3
milestone: m-0
dependencies: []
documentation:
  - docs/features/requirements.md
  - docs/api/README.md
  - docs/architecture/data.md
parent_task_id: TASK-23
priority: high
type: task
ordinal: 54000
workflow_history:
  - at: '2026-12-23T03:57:59Z'
    status: To Do
  - at: '2026-12-27T05:32:50Z'
    from: To Do
    status: In Progress
  - at: '2026-12-27T05:33:01Z'
    from: In Progress
    status: Done
    checked: {ac: [1, 2]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
전송 응답이 끊겨도 사용자가 같은 기록을 다시 보내거나 기기 원본 변경을 반영할 수 있어야 한다. (FR-03, NFR-02, NFR-05)
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 동일 스냅샷을 재전송해도 건수·합계·저장 시각이 유지되고 승인한 교체는 해당 기간만 수정·삭제한다.
- [x] #2 이전보다 종료 시각이 이른 스냅샷은 409로 거절되며 저장 도중 오류가 나도 이전 원본과 일별 집계가 함께 보존된다.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
로컬 임시 PostgreSQL 18.7과 합성 자료로 backend/test_app.py에서 재전송 시 건수·집계·저장 시각 유지, 이전 종료 시각 409를 확인했다. 기간 내 걸음 수정과 심박·수면 제거, 기간 밖 수면 집계 유지, 빈 교체를 검증했다. 원본과 일별 집계 저장 직후 예외를 발생시켜 일일 요약과 주간 회고가 이전과 일치함을 확인했다. 서버 테스트 37개 및 mise run check 전체 57개, Ruff·ty·OpenAPI·문서 검사 통과. 실기기 원본 대조는 TASK-27.1·27.2에서 진행한다.
<!-- SECTION:NOTES:END -->
