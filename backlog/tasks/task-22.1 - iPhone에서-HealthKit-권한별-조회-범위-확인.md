---
id: TASK-22.1
title: iPhone에서 HealthKit 권한별 조회 범위 확인
status: In Progress
assignee:
  - '@ken-jeong'
created_date: '2026-12-23T03:57:58Z'
updated_date: '2027-01-02T02:39:50Z'
field_updated_at:
  status: '2026-12-27T11:27:30.506Z'
  assignee: '2026-12-28T04:42:00.556Z'
  labels: '2026-12-27T13:00:54.442Z'
  content: '2027-01-02T02:39:50.084Z'
due_date: '2027-01-25'
labels:
  - PBI
  - SP-3
milestone: m-4
dependencies: []
documentation:
  - docs/features/requirements.md
  - docs/features/ux.md
  - docs/development/testing/plan.md
parent_task_id: TASK-22
priority: high
type: feature
ordinal: 51000
workflow_history:
  - at: '2026-12-23T03:57:58Z'
    status: To Do
  - at: '2026-12-27T11:27:30Z'
    from: To Do
    status: In Progress
  - at: '2026-12-27T11:29:42Z'
    checked: {ac: [2]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
iPhone 사용자는 건강 앱에서 일부 항목만 허용하거나 기록이 없을 때에도 조회 결과의 의미를 알아야 한다. (FR-02, NFR-02)
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 걸음·심박·수면의 일부만 허용했을 때 최근 7일 중 읽을 수 있는 항목의 건수만 전송 전에 확인할 수 있다.
- [x] #2 빈 조회를 권한 거부로 단정하지 않고 미기록·동기화 상태·접근 설정을 확인하도록 안내한다. 확인 전에는 원본을 보내지 않는다.
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. 시험용 iPhone 기종·iOS 버전·시간대와 건강 앱 최근 7일 기록 유무를 확인한다.
2. 걸음·심박·수면 중 일부만 허용한 조합으로 조회해 전송 전 항목별 건수를 건강 앱 원본과 대조한다.
3. 확인 결과와 미검증 사유를 작업 메모에 남기고 같은 기기·설정으로 TASK-27.1을 이어간다.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
iPhone에서 서버 비교 전에도 걸음·심박·수면 건수를 표시하고 0건인 항목이 있으면 건강 앱 기록·동기화·읽기 권한 확인을 안내한다. 합성 자료로 0보 일별 집계 1건, 빈 조회, 심박만 있는 조회, 서버 비교 전 요청 없음, 비교 시 본문 없음, 취소 후 전송 차단을 확인했다. iOS 단위 테스트 17개 및 미서명 디버그 빌드, 기본 테스트 59개·정적 분석·OpenAPI·문서 검사 통과. 연결된 iPhone이 없어 #1은 미확인이다. 실기기에서 일부 항목만 허용한 뒤 최근 7일의 원본과 항목별 건수를 대조해야 한다.
<!-- SECTION:NOTES:END -->
