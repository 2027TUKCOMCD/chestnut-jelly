---
id: TASK-25.1
title: 걸음 0과 미관측을 구분하는 일일 요약 검증
status: Done
assignee:
  - '@ken-jeong'
created_date: '2026-12-23T03:58:36Z'
updated_date: '2026-12-28T04:48:22Z'
field_updated_at:
  status: '2026-12-27T05:52:32.049Z'
  assignee: '2026-12-28T04:44:58.908Z'
  labels: '2026-12-27T13:00:55.276Z'
  content: '2026-12-28T04:48:22.150Z'
labels:
  - PBI
  - SP-3
milestone: m-1
dependencies: []
documentation:
  - docs/features/requirements.md
  - docs/features/ux.md
  - docs/architecture/data.md
  - docs/development/testing/plan.md
parent_task_id: TASK-25
priority: medium
type: task
ordinal: 58000
workflow_history:
  - at: '2026-12-23T03:58:36Z'
    status: To Do
  - at: '2026-12-27T05:51:28Z'
    from: To Do
    status: In Progress
  - at: '2026-12-27T05:52:32Z'
    from: In Progress
    status: Done
    checked: {ac: [1, 2]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
사용자는 건강 기록이 없었던 날을 활동량이 낮았던 날로 오해하지 않아야 한다. (FR-05, NFR-02)
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 날짜·조회 기간·항목별 단위와 관측 여부를 보여 주고 걸음 0과 미관측을 구분한다. 확인되지 않은 출처를 워치로 표시하지 않는다.
- [x] #2 기기 시간대 기준으로 걸음 합계와 심박 표본 수·평균이 일치하며 자정을 넘는 수면은 날짜별로 나누고 중복 시간을 한 번만 합산한다.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
두 앱의 주간 회고에 실제 조회 기간을 표시하고 캐시된 과거 날짜를 오늘로 오인하지 않도록 일일 건강 기록으로 제목을 바꿨다. 단위·0보·기록 없음·기기 미확인 표시는 화면 코드로 대조했다. 임시 PostgreSQL과 합성 자료로 걸음 0만 있는 날의 관측일 포함, 미관측과의 구분, 서울 자정 전후 심박 표본 수·평균, 기기 미확인을 일일 및 주간 응답에서 검증했다. 기존 자정 수면 분할·중복 제거 시험도 통과했다. 서버 38개 포함 기본 테스트 58개, 정적 분석·API·문서 검사 및 Android·iOS 단위 테스트와 디버그 빌드 통과. 실기기 화면과 원본 대조는 TASK-27.1·27.2에서 진행한다.
<!-- SECTION:NOTES:END -->
