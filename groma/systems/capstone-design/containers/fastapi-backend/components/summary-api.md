---
type: C4 Component
title: Daily and Weekly Summaries
status: stable
groma:
  id: summary-api
  parent: fastapi-backend
  code:
    - scanner: python
      file: backend/lifelog/application/use_cases.py
---

센서 집계와 자가 기록을 한 읽기 트랜잭션에서 조회해 일일 요약과 7일 회고를 구성한다.

## Relationships

| Source | Target | Description | Technology |
| --- | --- | --- | --- |
| [backend/lifelog/application/use_cases.py](../../../../../../backend/lifelog/application/use_cases.py) | [backend/lifelog/domain/policies.py](../../../../../../backend/lifelog/domain/policies.py) | 일별 요약과 7일 회고 규칙을 적용한다 | Python |
| [backend/lifelog/application/use_cases.py](../../../../../../backend/lifelog/application/use_cases.py) | [backend/lifelog/domain/ports.py](../../../../../../backend/lifelog/domain/ports.py) | 저장소·UnitOfWork 포트에 의존한다 | Protocol |
