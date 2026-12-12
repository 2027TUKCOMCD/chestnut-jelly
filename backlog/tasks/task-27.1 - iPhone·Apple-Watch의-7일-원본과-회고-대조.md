---
id: TASK-27.1
title: iPhone·Apple Watch의 7일 원본과 회고 대조
status: To Do
assignee:
  - '@ken-jeong'
created_date: '2026-12-23T03:59:05Z'
updated_date: '2027-01-02T02:39:50Z'
field_updated_at:
  assignee: '2026-12-28T04:42:00.637Z'
  labels: '2026-12-27T13:00:55.944Z'
  content: '2027-01-02T02:39:50.303Z'
due_date: '2027-02-03'
labels:
  - PBI
  - SP-5
milestone: m-4
dependencies:
  - TASK-22.1
documentation:
  - docs/features/requirements.md
  - docs/development/testing/plan.md
  - docs/architecture/data.md
  - docs/development/testing/results.md
parent_task_id: TASK-27
priority: medium
type: task
ordinal: 64000
workflow_history:
  - at: '2026-12-23T03:59:05Z'
    status: To Do
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
iPhone 사용자가 7일 회고를 신뢰할 수 있도록 HealthKit 원본과 서버·화면의 값을 같은 출처와 날짜 경계로 비교한다. (FR-02, FR-03, FR-05, FR-06, FR-07, FR-08, NFR-02)
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 iPhone·Apple Watch 조합으로 [7일 실기기 대조](../../docs/development/testing/plan.md#실기기-대조)를 수행하고 항목별 결과를 기록한다.
- [ ] #2 [오전 11시 입력 대조](../../docs/development/testing/plan.md#오전-11시-입력-대조)와 서버 삭제 후 기기 원본 보존을 확인한다.
- [ ] #3 [실기기 합격 기준](../../docs/development/testing/plan.md#실기기-합격-기준)에 따라 판정하고 설명되지 않는 차이는 수정 후 재시험한다.
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. TASK-22.1에서 확인한 iPhone·Apple Watch 조합(수면 추적 활성화)과 기기 시간대로 최근 7일 원본을 준비한다.
2. 걸음·심박·수면 7일 원본 대조표를 작성해 docs/development/testing/plan.md 합격 기준으로 판정하고 설명되지 않는 차이는 수정 후 재시험한다.
3. 오전 11시 직전·이후 동기화 후 .local/device.csv로 `uv run --locked python backend/pilot_check.py device .local/device.csv`를 실행해 대조한다.
4. 시험 계정에서 서버 전체 삭제 후 건강 앱 원본 보존을 확인하고 비식별 집계만 docs/development/testing/results.md와 작업 메모에 기록한다.
<!-- SECTION:PLAN:END -->
