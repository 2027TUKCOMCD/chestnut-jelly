---
type: C4 Component
title: Snapshot Sync
status: stable
groma:
  id: sync-api
  parent: fastapi-backend
  code:
    - scanner: python
      file: backend/lifelog/application/use_cases.py
---

건강 스냅샷을 교체하고 일별 집계와 오전 입력을 보존한다.

## Relationships

| Source | Target | Description | Technology |
| --- | --- | --- | --- |
| [backend/lifelog/application/use_cases.py](../../../../../../backend/lifelog/application/use_cases.py) | [backend/lifelog/domain/policies.py](../../../../../../backend/lifelog/domain/policies.py) | 일별 집계와 오전 입력 보존 규칙을 적용한다 | Python |
| [backend/lifelog/application/use_cases.py](../../../../../../backend/lifelog/application/use_cases.py) | [backend/lifelog/domain/ports.py](../../../../../../backend/lifelog/domain/ports.py) | 저장소·UnitOfWork 포트에 의존한다 | Protocol |
