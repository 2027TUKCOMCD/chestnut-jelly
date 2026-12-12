---
id: TASK-28
title: Data-centric AI 연구 설계와 데이터 구성별 개발 검증
status: Done
assignee:
  - '@ken-jeong'
created_date: '2026-12-23T05:10:46Z'
updated_date: '2026-12-28T05:24:43Z'
field_updated_at:
  status: '2026-12-23T05:17:24.717Z'
  assignee: '2026-12-27T13:08:18.168Z'
  content: '2026-12-28T05:24:43.525Z'
labels:
  - research
dependencies: []
documentation:
  - docs/research/protocol.md
  - research/README.md
  - docs/features/requirements.md
decisions:
  - decision-3
modified_files:
  - README.md
  - docs/README.md
  - docs/architecture/overview.md
  - docs/research/paper/README.md
  - docs/research/protocol.md
  - docs/development/testing/plan.md
  - docs/features/requirements.md
  - research/baseline/README.md
  - research/README.md
  - research/experiments/data_centric.py
  - research/experiments/compare_stress.py
  - research/experiments/plot_gains.py
  - research/experiments/run_log.py
  - research/experiments/test_data_centric.py
  - research/experiments/test_pmdata.py
  - research/experiments/test_stress.py
  - backlog/decisions/데이터-구성별-스트레스-예측-평가.md
type: spike
ordinal: 69000
workflow_history:
  - at: '2026-12-23T05:10:46Z'
    status: To Do
  - at: '2026-12-23T05:11:02Z'
    from: To Do
    status: In Progress
  - at: '2026-12-23T05:17:24Z'
    checked: {ac: [1, 2, 3]}
  - at: '2026-12-23T05:17:24Z'
    from: In Progress
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
워치의 추가 가치가 데이터 품질과 표현 방식에 따라 달라지는지 평가한다. 고정 테스트는 TASK-26.2와 TASK-26.3에서 별도로 진행한다.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 연구 질문과 데이터 버전, 고정 비교 조건을 요구사항과 평가 프로토콜에 반영한다.
- [x] #2 같은 사용자·날짜에서 단계별 비교와 제거 실험을 실행하고 품질 지표와 손실을 함께 기록한다.
- [x] #3 누수와 보류 처리를 테스트하고 두 데이터셋의 개발 검증 결과를 집계해 문서화한다.
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
[평가 프로토콜](../../docs/research/protocol.md#주-비교)에 따라 두 자료에서 데이터 구성별 개발 검증을 수행하고 기존 혼합 모델의 재현 결과와 후속 평가 항목을 확인한다.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
두 데이터셋의 기존 사용자 및 사용자 제외 개발 검증과 기존 혼합 모델을 재현했다. 집계와 해석은 [팀 참고자료](../../docs/README.md#외부-참고자료)에 보관한다. mise run check(서버 32건, ML 7건, 연구 12건, OpenAPI, 문서), ruff check research, ty check research 통과. TASK-26.2와 TASK-26.3의 기준을 갱신했다.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
데이터 구성별 평가와 제거 실험을 구현하고 개발 검증을 완료했다. 이 작업에서 고정 테스트와 실기기 검증은 미실시이며 앱의 확률 공개 조건은 유지한다.
<!-- SECTION:FINAL_SUMMARY:END -->
