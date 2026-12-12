---
id: TASK-1
title: 소프트웨어 구조도와 에픽별 백로그 초안 작성
status: Done
assignee:
  - '@ken-jeong'
created_date: '2026-12-19T13:52:08Z'
updated_date: '2027-01-02T04:42:43Z'
field_updated_at:
  status: '2027-01-02T04:42:43.160Z'
  assignee: '2026-12-27T13:08:16.485Z'
  labels: '2026-12-19T14:02:54.154Z'
  content: '2027-01-02T04:42:43.160Z'
due_date: '2026-12-28'
labels:
  - 현장프로젝트
  - 설계
dependencies: []
documentation:
  - docs/features/requirements.md
  - docs/architecture/overview.md
  - docs/development/testing/plan.md
  - backlog/README.md
modified_files:
  - backlog/README.md
type: docs
ordinal: 14000
workflow_history:
  - at: '2026-12-19T13:52:08Z'
    status: To Do
  - at: '2026-12-19T14:12:46Z'
    from: To Do
    status: In Progress
  - at: '2026-12-23T04:00:16Z'
    checked: {ac: [2]}
  - at: '2027-01-02T04:42:43Z'
    from: In Progress
    status: Done
    checked: {ac: [1]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
요구사항을 기능별 모듈로 나눠 구조를 그리고 각 에픽에 필요한 작업을 정리한다.

**일정** 2026-12-28 · 5시간

**강사** 책임교수 · 원문 비고 1
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 구조도에 모듈 간 관계가 드러나고 개발·운용·데모 환경이 정해졌다.
- [x] #2 제품 백로그의 각 작업이 에픽별로 분류됐다.
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
요구사항과 검증 계획을 대조해 에픽과 하위 제품 작업을 등록한다. 작업별 우선순위, 수용 기준, 원문과 선행 작업을 확인하고 CLI로 분류 누락을 검사한다.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
구조도와 모듈 관계는 docs/architecture/overview.md에, 로컬 실행과 합성 시연 환경은 docs/development/setup.md와 docs/development/testing/demo.md에 정리되어 있다. Android 검증 장비와 서버 배포 사양은 docs/features/requirements.md의 미결 사항으로 남아 있어 환경 확정 여부는 별도로 확인한다.

backlog/README.md에서 TASK-21~27의 에픽 7개와 하위 제품 작업 21개를 연결했다. CLI 목록과 의존 관계를 대조해 FR 8개와 NFR 6개 전체, 하위 작업의 완료 기준 42개, 관련 문서 경로와 상위 에픽을 확인했다. 선행 작업이 없는 항목은 16개다. 작업 규모와 개발 기간은 TASK-2에서 산정한다.

mise run check에서 서버 32건, ML 7건, 연구 8건과 API 계약 검사가 통과했다. uvx rumdl@0.4.2 check . 결과 문서 104개에 오류가 없다. 이번에는 실기기 대조를 진행하지 않았다.

2027-01-02 개발·로컬 Wi-Fi 운용(상용·외부 서버 배포 제외)·합성 데모 환경이 docs/architecture/overview.md, docs/development/setup.md, docs/development/testing/demo.md, docs/features/requirements.md에 확정됐다. 활성 백로그는 7개 에픽·20개 PBI(76 SP), FR 8개·NFR 8개 반영(decision-10)이며, 미결인 Android 실기기 검증 장비·호환 워치 확보일은 TASK-4 AC #3과 TASK-22.2 AC #1에서 추적한다. mise run check 통과(정적 검사 ruff/ty, 백엔드 43건·baseline 6건·experiments 20건, OpenAPI 일치, 문서 122개). 실기기 시험은 미실시다.
<!-- SECTION:NOTES:END -->
