---
id: TASK-2
title: 에픽별 백로그 보완 및 개발 기간 산정
status: Done
assignee:
  - '@ken-jeong'
created_date: '2026-12-19T13:52:08Z'
updated_date: '2026-12-28T04:48:22Z'
field_updated_at:
  status: '2026-12-27T05:13:37.408Z'
  assignee: '2026-12-27T13:08:16.764Z'
  labels: '2026-12-19T14:02:54.877Z'
  content: '2026-12-28T04:48:22.535Z'
due_date: '2026-12-31'
labels:
  - 현장프로젝트
  - 설계
dependencies: []
documentation:
  - backlog/README.md
  - docs/development/testing/plan.md
  - docs/research/protocol.md
modified_files:
  - backlog/README.md
type: docs
ordinal: 17000
workflow_history:
  - at: '2026-12-19T13:52:08Z'
    status: To Do
  - at: '2026-12-23T04:02:51Z'
    from: To Do
    status: In Progress
  - at: '2026-12-23T04:03:41Z'
    checked: {ac: [1]}
  - at: '2026-12-27T05:13:37Z'
    from: In Progress
    status: Done
    checked: {ac: [2]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
TASK-1의 초안에서 빠진 작업을 보완하고 스토리 포인트로 개발 기간을 추정한다.

**일정** 2026-12-31 · 5시간

**강사** 책임교수 · 원문 비고 3
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 에픽별 제품 백로그에 작업 규모가 반영됐다.
- [x] #2 추정 기간을 바탕으로 종합설계 로드맵을 작성했다.
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
제품 백로그 21개 항목의 남은 작업량과 불확실성을 비교해 상대 크기를 추정한다. 하위 작업에만 SP 라벨을 붙이고 에픽별 합계와 누락·중복 여부를 확인한다.

현재 잔여량과 학사 일정을 맞춰 스프린트별 후보와 선행 조건을 정리하고, 공통 완료 정의와 검증 기준을 작업에 반영한다.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-23 최초 추정은 에픽 7개 아래 21개 PBI의 합계 84 SP다. 에픽에는 점수를 부여하지 않았다. 2026-12-27 기준 완료 13 SP를 뺀 71 SP를 회당 18 SP로 가정하면 약 4회가 필요하다. 팀 실측 전의 기간 추정이며 이후 회차별 배정은 직전 실적을 보고 정한다.

초기 기본 검사와 문서 검사를 통과했다. 앱·서버 변경 후 기본 검사(서버 36, ML 8, 연구 12, 정적 검사·OpenAPI·문서 109개), Android 15건·iOS 13건 단위 시험과 두 디버그 빌드가 통과했다. 실기기·고정 테스트는 미실시다.

계획을 단순화한 뒤 CLI로 작업 68개와 PBI 21개의 의존 관계, 요구사항 14개, 에픽 연결과 점수 합계를 검증했다. 후반 회차의 사전 배정과 앱 연구 표본 하한을 제거했다.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
제품 작업과 추정치는 보드에, 산정 방법과 로드맵은 backlog/README.md에 정리했다. 1차 계획은 TASK-4에서 팀이 확정하고 2차는 후보로 유지한다. 3·4차에는 목표만 두었다.
<!-- SECTION:FINAL_SUMMARY:END -->
