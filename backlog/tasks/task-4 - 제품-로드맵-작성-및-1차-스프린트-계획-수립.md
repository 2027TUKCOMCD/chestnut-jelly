---
id: TASK-4
title: 제품 로드맵 작성 및 1차 스프린트 계획 수립
status: In Progress
assignee:
  - '@ken-jeong'
created_date: '2026-12-19T13:52:08Z'
updated_date: '2027-01-02T10:20:00Z'
field_updated_at:
  status: '2026-12-28T04:30:31.210Z'
  assignee: '2026-12-28T04:41:59.895Z'
  labels: '2026-12-19T14:02:56.072Z'
  content: '2027-01-02T10:20:00.000Z'
due_date: '2027-01-13'
labels:
  - 현장프로젝트
  - 기획
dependencies:
  - TASK-2
documentation:
  - backlog/README.md
decisions:
  - decision-9
  - decision-10
modified_files:
  - backlog/README.md
type: task
ordinal: 22000
workflow_history:
  - at: '2026-12-19T13:52:08Z'
    status: To Do
  - at: '2026-12-28T04:30:31Z'
    from: To Do
    status: In Progress
  - at: '2026-12-28T04:32:39Z'
    checked: {ac: [1, 2]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
제품 로드맵에서 첫 스프린트에 포함할 작업을 고르고 선정 이유를 정리한다.

**일정** 2027-01-07 ~ 2027-01-13
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 제품 로드맵과 1차 스프린트 계획이 있다.
- [x] #2 스프린트 백로그에 포함한 작업의 선정 이유를 설명할 수 있다.
- [ ] #3 m-4 후보를 팀 가용 시간·기기 확보일(특히 Android 검증 기기·호환 워치)과 대조하고 담당자와 확정 범위, 이월 시 조정 순서를 기록한다.
- [ ] #4 Product Owner와 Scrum Master 담당자를 서로 다른 팀원으로 확정하고 backlog/README.md에 반영했다.
- [ ] #5 데일리 스크럼 고정 시각과 비동기 체크인 채널, m-4 Sprint Goal을 팀과 합의했다.
- [ ] #6 팀원 4명 전원이 각자 담당 영역(iOS·Android·서버·연구)을 로컬 환경에서 빌드·테스트 통과해 스택 온보딩 리스크를 확인했다.
- [ ] #7 팀원 전원이 7일 자가 기록·회고 흐름을 직접 점검하고 유사 서비스 대비 핵심 차별화 포인트를 공유했다.
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
계획 회의에서 플랫폼별 담당자와 기기 확보일을 정하고 팀 가용 시간에 맞춰 1차 범위를 확정한다.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
권한별 조회가 정확해야 7일 원본과 회고의 차이를 해석할 수 있어 두 작업을 플랫폼별로 묶었다. 1차는 TASK-22.1 → TASK-27.1(8 SP), TASK-22.2 → TASK-27.2(10 SP)가 후보이다. 기기 확보가 늦은 쪽은 원본 대조부터 이월하고, 권한 시험도 불가능하면 두 건 모두 이월한다. 담당자와 확정 범위는 계획 회의에서 기록한다.

CLI 변경 전후 대조 결과 7개 에픽, 21개 PBI, 요구사항 14개 연결과 PBI별 상태·의존 관계·SP가 유지됐다. 기존 마일스톤 4개의 보관본과 원문이 일치한다. mise run check에서 테스트 65건, 정적 검사, API 계약 및 문서 검사 통과. 실기기 시험은 미실시다. 담당자와 장비 일정 확정 전까지 #3은 열어 둔다.

README에서 중복 점수표를 빼고 미완료 PBI 계획을 정리했다. backlog doctor와 mise run check 통과. 실기기 시험은 진행하지 않았다.

2027-01-02 DEEP 원칙을 backlog/README.md와 미완료 에픽·PBI에 반영했다. 우선순위는 TASK-22·22.1·22.2(high) > TASK-27·27.1·27.2(medium)으로 정렬했고, m-4 PBI 4건의 실행 절차를 구체화했다. 실기기 시험은 미실시.

2027-01-02 Scrum Guide 2020 기준으로 backlog/README.md(역할·산출물/약속·5대 이벤트·DoD·Backlog.md 단일 원본), m-4 Sprint Goal, TASK-4·5·7·8·9·10 수용 기준을 정비했다. PO·SM 담당자와 데일리 스크럼 시각은 본 작업 계획 회의에서 확정한다.

2027-01-02 현재 제품 백로그는 총 76 SP(사전 완료 58 SP, m-4 후보 18 SP, 미완료 PBI 4건)다. 초기 목표 용량은 4인 × 3주(주당 인당 약 6시간 → 팀 총 약 72시간, 1 SP ≈ 4시간 불확실성 포함 작업량) 기준 회당 18 SP로 가정한다. 사전 완료 58 SP는 정식 스프린트 개시(2027-01-13) 전 실적이라 실측 벨로시티에서 제외하고, m-4 완료 실적 기준으로 2·3차와 NFR-08(기존 8 SP 규모, decision-10) 범위를 보정·편성한다.
<!-- SECTION:NOTES:END -->
