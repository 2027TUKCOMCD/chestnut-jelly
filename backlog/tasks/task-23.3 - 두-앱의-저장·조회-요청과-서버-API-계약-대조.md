---
id: TASK-23.3
title: 두 앱의 저장·조회 요청과 서버 API 계약 대조
status: Done
assignee:
  - '@ken-jeong'
created_date: '2026-12-23T03:58:00Z'
updated_date: '2026-12-28T04:48:22Z'
field_updated_at:
  status: '2026-12-27T05:29:40.254Z'
  assignee: '2026-12-28T04:44:58.737Z'
  labels: '2026-12-27T13:00:54.909Z'
  content: '2026-12-28T04:48:22.130Z'
labels:
  - PBI
  - SP-1
milestone: m-1
dependencies: []
documentation:
  - docs/features/requirements.md
  - docs/api/README.md
  - docs/development/testing/checks.md
decisions:
  - decision-8
parent_task_id: TASK-23
priority: medium
type: task
ordinal: 55000
workflow_history:
  - at: '2026-12-23T03:58:00Z'
    status: To Do
  - at: '2026-12-27T05:28:57Z'
    from: To Do
    status: In Progress
  - at: '2026-12-27T05:29:40Z'
    from: In Progress
    status: Done
    checked: {ac: [1, 2]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
앱은 서버가 제공한 경로를 따라 별도 세션 없이 저장과 재시도를 구분해야 한다. 현재 OpenAPI 계약을 통합 시점에 점검한다. (NFR-06, FR-03, FR-04)
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 두 앱의 요청 경로·메서드·필드가 서버의 actions 및 OpenAPI와 일치하고 각 보호 요청이 독립적으로 인증된다.
- [x] #2 스냅샷과 날짜별 자가 기록의 최초 저장은 201, 갱신·재전송은 200이며 API 계약 검사가 통과한다.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Android·iOS의 perform 호출과 요청 구성 코드를 서버 actions 및 OpenAPI와 대조했다. backend/test_app.py에서 보호 작업 5종의 인증 성공 직후 같은 요청을 토큰 없이 보내 401과 Bearer 챌린지를 확인했다. 두 저장 작업의 최초 201과 재전송 200도 확인했다. 로컬 임시 PostgreSQL 18.7에서 서버 단위 테스트 36개 통과. mise run check 전체 56개 및 Ruff·ty·OpenAPI·문서 검사 통과. 앱은 소스 기준으로 확인했으며 실기기 연동은 TASK-27.1·27.2에서 확인한다.
<!-- SECTION:NOTES:END -->
