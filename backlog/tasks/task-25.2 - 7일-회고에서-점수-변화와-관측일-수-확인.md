---
id: TASK-25.2
title: 7일 회고에서 점수 변화와 관측일 수 확인
status: Done
assignee:
  - '@ken-jeong'
created_date: '2026-12-23T03:58:37Z'
updated_date: '2026-12-28T04:55:38Z'
field_updated_at:
  status: '2026-12-27T05:58:56.066Z'
  assignee: '2026-12-28T04:44:58.991Z'
  labels: '2026-12-27T13:00:55.389Z'
  content: '2026-12-28T04:55:38.033Z'
labels:
  - PBI
  - SP-3
milestone: m-1
dependencies: []
documentation:
  - docs/features/requirements.md
  - docs/features/ux.md
  - docs/api/README.md
  - docs/development/testing/plan.md
parent_task_id: TASK-25
priority: medium
type: task
ordinal: 59000
workflow_history:
  - at: '2026-12-23T03:58:37Z'
    status: To Do
  - at: '2026-12-27T05:57:47Z'
    from: To Do
    status: In Progress
  - at: '2026-12-27T05:58:56Z'
    from: In Progress
    status: Done
    checked: {ac: [1, 2]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
참여자는 이전 응답과 비교해 스트레스가 변한 날을 찾고 그날의 생활 기록을 함께 읽을 수 있어야 한다. (FR-07, NFR-04)
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 종료일을 포함해 7일의 피로·스트레스, 걸음·심박·수면과 건강 기록 관측일 수를 표시하고 미응답은 비워 둔다.
- [x] #2 합성 시연 자료에서 종료일 이틀 전의 스트레스가 앞선 세 응답 평균보다 2.7점 높다. 자가 점수와 예측 보류 사유를 구별하고 인과관계로 설명하지 않는다.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
두 앱의 자가 점수와 앞선 응답 횟수, 예측 보류 문구 구분 및 미응답 막대를 화면 코드로 확인했다. 수면을 추가한 합성 자료와 임시 PostgreSQL로 두 플랫폼 요청의 7일 응답 일치, 건강 기록 4일·자가 기록 6일과 미응답 제외를 확인했다. 점수 변화와 보류 사유는 [합성 회고의 채점 기준](../../docs/development/testing/plan.md#7일-회고-시험)과 일치했다. Android 17개·iOS 15개 테스트와 양쪽 디버그 빌드, 기본 테스트 58개·정적 분석·API·문서 검사 통과. 실기기 대조는 TASK-27.1~27.2에서 별도 진행한다.
<!-- SECTION:NOTES:END -->
