---
id: TASK-26.3
title: 고정 테스트에서 워치 추가 이득과 제공률 산출
status: Done
assignee:
  - '@ken-jeong'
created_date: '2026-12-23T03:58:39Z'
updated_date: '2026-12-28T05:24:43Z'
field_updated_at:
  status: '2026-12-27T11:43:16.193Z'
  assignee: '2026-12-28T04:44:59.152Z'
  labels: '2026-12-27T13:00:55.834Z'
  content: '2026-12-28T05:24:43.315Z'
labels:
  - PBI
  - SP-8
dependencies:
  - TASK-26.2
documentation:
  - docs/features/requirements.md
  - docs/research/protocol.md
  - research/README.md
decisions:
  - decision-4
parent_task_id: TASK-26
priority: medium
type: spike
ordinal: 63000
workflow_history:
  - at: '2026-12-23T03:58:39Z'
    status: To Do
  - at: '2026-12-27T11:40:19Z'
    from: To Do
    status: In Progress
  - at: '2026-12-27T11:43:16Z'
    from: In Progress
    status: Done
    checked: {ac: [1, 2]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
데이터 구성에 따른 손실 변화와 자가 기록 대비 워치 사용 이득을 구분해 판단한다. 개선되지 않은 결과도 같은 기준으로 보고한다. (NFR-03, FR-06)
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 두 데이터셋의 마지막 20%를 각각 한 번 평가한다. 같은 사람·날짜의 D1 대비 D4 손실 감소량, 사용자 단위 95% 구간, 개선 사용자 수와 두 주 비교의 Holm 보정 결과를 보고한다.
- [x] #2 관측 조건별 평가일 수, 결측률, 단계별 Log-Loss·Brier 점수와 제거 실험 결과를 집계한다. D5의 워치 적용률, D0 대비 D5 이득과 D4 대비 보류 효과를 구분한다. 개인별 결과는 Git에서 제외한다.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
사용자 승인으로 TASK-26.2 조건과 코드를 확정하고 개인별 마지막 20%를 자료별 한 번씩 평가했다. 집계를 재검산하고 [팀 참고자료](../../docs/README.md#외부-참고자료)에 보관했다. 연구 테스트 13개와 mise run check(전체 60개, 정적 검사, API, 문서) 통과. 앱 변경과 실기기 시험은 없으며 앱의 예측 확률 공개 여부는 TASK-26.4에서 판단한다.
<!-- SECTION:NOTES:END -->
