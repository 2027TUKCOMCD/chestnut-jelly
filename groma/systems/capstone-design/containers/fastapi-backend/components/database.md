---
type: C4 Component
title: Database Access
status: stable
groma:
  id: database
  parent: fastapi-backend
  code:
    - scanner: python
      file: backend/lifelog/infrastructure/postgres.py
---

PostgreSQL 스키마를 초기화하고 기능 모듈이 공유하는 연결과 트랜잭션 규칙, 저장소·UnitOfWork 구현체를 관리한다.

## Relationships

| Source | Target | Description | Technology |
| --- | --- | --- | --- |
| [backend/lifelog/infrastructure/postgres.py](../../../../../../backend/lifelog/infrastructure/postgres.py) | [Lifelog Tables](../../postgresql/components/lifelog-tables.md "lifelog-tables") | 건강 기록과 자가 기록을 저장하고 읽는다 | Psycopg / SQL |
