---
id: TASK-26.4
title: 앱 척도와 실제 도착 시각에 따른 확률 공개 여부 판정
status: Done
assignee:
  - '@ken-jeong'
created_date: '2026-12-23T03:59:08Z'
updated_date: '2026-12-28T04:58:35Z'
field_updated_at:
  status: '2026-12-27T11:45:40.016Z'
  assignee: '2026-12-28T04:44:59.317Z'
  labels: '2026-12-27T13:00:56.388Z'
  content: '2026-12-28T04:58:35.128Z'
labels:
  - PBI
  - SP-8
dependencies:
  - TASK-26.3
documentation:
  - docs/features/requirements.md
  - docs/research/protocol.md
  - docs/architecture/data.md
decisions:
  - decision-4
  - decision-5
parent_task_id: TASK-26
priority: low
type: spike
ordinal: 68000
workflow_history:
  - at: '2026-12-23T03:59:08Z'
    status: To Do
  - at: '2026-12-27T11:44:53Z'
    from: To Do
    status: In Progress
  - at: '2026-12-27T11:45:40Z'
    from: In Progress
    status: Done
    checked: {ac: [1, 2]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
고정 테스트의 워치 추가 이득과 앱 척도·도착 시각에 대한 검증 근거를 검토한다. 근거가 부족하면 보류 사유와 재검토 조건을 남긴다. 앱 대상 예측 연구는 후속 과제로 둔다. (FR-06, NFR-03, NFR-04)
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 고정 테스트의 워치 추가 이득과 불확실성을 자료별로 검토하고, 앱 척도·입력 도착 시각에 대한 검증 근거 유무를 기록한다.
- [x] #2 근거가 부족하면 보류 사유와 재검토 조건을 남긴다. 공개 가능 판정 시 확률·모델 버전·기준 시각과 자가 점수의 구분 기준을 명시한다.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
로컬에서 서버와 양 플랫폼 표시 코드를 대조하고 mise run check(60개 테스트, 정적 검사, API, 문서)를 통과했다. 재채점과 실기기 시험은 미실시다.
<!-- SECTION:NOTES:END -->
