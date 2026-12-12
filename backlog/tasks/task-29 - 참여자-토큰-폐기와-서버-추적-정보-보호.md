---
id: TASK-29
title: 참여자 토큰 폐기와 서버 추적 정보 보호
status: Done
assignee: []
created_date: '2026-12-29T03:36:50Z'
updated_date: '2026-12-29T03:39:23Z'
field_updated_at:
  status: '2026-12-29T03:39:23.858Z'
  content: '2026-12-29T03:39:23.858Z'
labels: []
dependencies: []
ordinal: 70000
workflow_history:
  - at: '2026-12-29T03:36:50Z'
    status: In Progress
  - at: '2026-12-29T03:39:23Z'
    from: In Progress
    status: Done
    checked: {ac: [1, 2]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
docs/features/requirements.md NFR-01, docs/api/README.md 요청 추적. 임시 파일과 메모리 스팬으로 검증.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 참여자 토큰 교체·삭제 후 이전 토큰을 거부한다
- [x] #2 원본 URL, 헤더와 예외 내용이 서버 스팬에 포함되지 않는다
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
참여자 파일을 인증 시 다시 읽고 HTTP 스팬 속성을 제한했다. 임시 PostgreSQL과 메모리 스팬으로 회귀 검증. mise run check 67건 및 정적 분석·계약·문서 통과. API 문서 활성화 시 서버 41건 통과. 실기기·운영 수집기·외부 의존성 감사 제외.
<!-- SECTION:NOTES:END -->
