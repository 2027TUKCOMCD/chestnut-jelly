---
updated_date: '2026-12-28T04:54:18Z'
id: decision-8
title: OpenTelemetry 추적과 OpenAPI 계약 검증
date: '2026-12-27T13:14:23Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
상태 · 현재 구현

iOS·Android 앱과 FastAPI 서버가 분리되어 있어 요청 지연을 구간별로 상관 추적하기 어렵고, 앱의 JSON 필드 이름이나 액션 관계가 서버 스키마와 어긋나도 실기기 실행 전까지 발견하기 늦었다.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
앱·서버의 요청을 연관 지어 볼 수 있도록 [OpenTelemetry 추적](../../docs/api/README.md#요청-추적)을 채택한다. [OpenAPI 계약](../../docs/api/README.md)은 앱·서버의 스키마 차이를 빌드 단계에서 확인하는 데 사용한다.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
로컬 개발과 계약 검증을 외부 수집기나 실시간 PostgreSQL 없이 실행할 수 있다. CI에서 서버·모바일 계약이 어긋나는 변경을 검출한다.
<!-- SECTION:CONSEQUENCES:END -->

