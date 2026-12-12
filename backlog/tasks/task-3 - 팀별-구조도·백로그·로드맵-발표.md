---
id: TASK-3
title: 팀별 구조도·백로그·로드맵 발표
status: In Progress
assignee:
  - '@ken-jeong'
created_date: '2026-12-19T13:52:08Z'
updated_date: '2027-01-02T10:35:00Z'
field_updated_at:
  assignee: '2026-12-28T04:41:59.816Z'
  labels: '2026-12-19T14:02:55.604Z'
  content: '2027-01-02T10:35:00.000Z'
  status: '2027-01-02T04:42:56.262Z'
due_date: '2027-01-06'
labels:
  - 현장프로젝트
  - 주요 일정
  - 발표
dependencies:
  - TASK-2
  - TASK-1
references:
  - https://www.figma.com/slides/2GJuI6phvKueUXgSVV0ABU
documentation:
  - backlog/README.md
type: task
ordinal: 20000
workflow_history:
  - at: '2026-12-19T13:52:08Z'
    status: To Do
  - at: '2027-01-02T04:42:56Z'
    from: To Do
    status: In Progress
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
TASK-1과 TASK-2에서 정리한 설계와 일정 산정 근거를 발표한다.

**일정** 2027-01-06 · 5시간

**강사** 책임교수 · 원문 비고 3
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 구조도와 개발·실행·데모 환경을 소개했다.
- [ ] #2 에픽별 제품 백로그와 스토리 포인트 기반 로드맵을 발표했다.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-31 기획 발표용 Figma 슬라이드를 현재 저장소와 대조해 요구사항, 시스템·저장·API 경계, 오프라인 D0–D5 평가, 시연과 스프린트 근거를 갱신했다. 기준 문서: docs/features/requirements.md, docs/architecture/overview.md, docs/api/README.md, docs/research/protocol.md, docs/development/testing/results.md. OpenAPI 스키마 확인, 계약 테스트 5건과 모듈 경계 1건 통과. 전체 서버 시험은 임시 PostgreSQL 공유 메모리 초기화 오류로 완료하지 못했고 실기기 시험은 수행하지 않았다. 발표 자체의 수용 기준은 발표 후 확인한다.

2027-01-02 전체 29장 Figma 슬라이드를 저장소와 대조 점검했다. 목차·페이지 번호, 유사 서비스·3대 전략, D0–D5·부하 수치, 76 SP/20 PBI가 일치하며, 슬라이드 28(참고문헌)에 슬라이드 9 인용 항목 [15]–[19] 카드 스트립과 부제·출처 문구를 보완하고 스크린샷으로 시각 확인했다. mise run check 통과(정적 검사 ruff/ty, 백엔드 43건·baseline 6건·experiments 20건, OpenAPI 일치, 문서 122개). 실기기 시험은 미실시이며 2027-01-06 발표 후 AC #1·#2를 확인한다.

2027-01-02 1/6 체크리스트 항목을 반영해 Figma 발표 자료를 29장에서 32장으로 확장했다. 슬라이드 22의 PostgreSQL 테이블 수를 5개(report_submissions 포함)로 바로잡고, 05장에 슬라이드 25(개발·운용(실행)·데모 3대 환경), 슬라이드 28(7개 EPIC·20개 PBI 핵심 수용 기준 및 FR/NFR 매핑), 슬라이드 30(현장 1~3차·종합설계1·2 로드맵 및 스크럼 운영)을 추가했으며 기존 슬라이드 29를 SP-1/2/3/5/8 산정 척도·분포와 집계 규칙 포함 레이아웃으로 재구성했다. 목차(슬라이드 5)·05장 디바이더(슬라이드 23)·이동된 페이지 번호를 맞추고 본문 27장에 발표자 노트를 작성했으며, 레이아웃 검사(중복·클리핑·경계 초과 0건)와 스크린샷 시각 점검을 마쳤다. NanumSquare Neo 폰트 미지원으로 신규·수정 텍스트에는 기존 덱의 IBM Plex Sans KR을 적용했다. task-27·task-27.4에 NFR-07 태그를 보완하고 docs/README.md의 슬라이드 장수를 32장으로 갱신했다. 발표 자체의 AC #1·#2는 2027-01-06 발표 후 확인한다.

2027-01-02 4대 체크리스트 점검 보완을 마쳤다. ① `docs/architecture/overview.md`·`future.md` Mermaid 구조도와 슬라이드 19의 모든 화살표에 프로토콜·데이터 라벨(BLE·HealthKit/Health Connect SDK, HTTPS JSON, SQL psycopg, 내부 호출, DuckDB·CSV, 로컬 JSON·지표)을 추가했다. ② `mise.toml`에 `demo` 태스크를 추가하고 `docs/operations/README.md`에 개발·운용·데모 비교표와 실행 경로를 통합했으며, `demo.md`(`weekly-demo`·`delete-demo` 준비/실행)·`setup.md`·슬라이드 25에 실행 명령을 반영했다. ③ `TASK-21`에 `NFR-05`, `TASK-27`에 `decision-10`·`NFR-08` 후속 추적과 AC 3건을 보강해 7개 EPIC이 FR 8개·NFR 8개 전부를 연결하도록 맞췄고(EPIC 11/15 · PBI 35/44 AC), 슬라이드 28을 동기화했다. ④ `backlog/README.md`·`TASK-4`·슬라이드 29·30에 초기 목표 용량 가정(4인 × 3주 ≈ 72시간, 1 SP ≈ 4시간 → 회당 18 SP, 사전 완료 58 SP 실측 제외, m-4 이후 실측 보정)과 날짜 정합성(2/10 1차 데모를 현장 2차로 이동)을 반영했다. Python SRS/AC/SP 검증과 `mise run check`(ruff/ty, 백엔드 45건·baseline 6건·experiments 20건, OpenAPI 일치, 문서 123개) 통과. 실기기 시험은 미실시다.
<!-- SECTION:NOTES:END -->
