---
updated_date: '2026-12-28T04:54:17Z'
id: decision-1
title: 로컬 서버에 PostgreSQL 사용
date: '2026-12-27T13:14:07Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
상태 · 현재 구현

로컬 서버 한 대에서 동기화 도중 오류가 나도 원본과 일별 집계가 일치해야 한다.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
최신 원본과 일별 집계를 원자적으로 반영할 수 있도록 PostgreSQL을 선택한다. [저장과 집계](../../docs/architecture/data.md#저장-범위)
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
서버를 실행하려면 [로컬 PostgreSQL](../../docs/development/setup.md#로컬-서버-실행)이 필요하다.
<!-- SECTION:CONSEQUENCES:END -->

