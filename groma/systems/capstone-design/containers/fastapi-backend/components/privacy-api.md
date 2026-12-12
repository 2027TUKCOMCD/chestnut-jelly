---
type: C4 Component
title: Data Deletion
status: stable
groma:
  id: privacy-api
  parent: fastapi-backend
  code:
    - scanner: python
      file: backend/lifelog/presentation/http.py
      symbol: delete_data
---

한 소유자의 센서 기록과 자가 기록을 하나의 트랜잭션에서 삭제한다.

## Relationships

| Source | Target | Description | Technology |
| --- | --- | --- | --- |
| [backend/lifelog/presentation/http.py](../../../../../../backend/lifelog/presentation/http.py) | [backend/lifelog/infrastructure/auth.py](../../../../../../backend/lifelog/infrastructure/auth.py) | 요청의 자료 소유자를 확인한다 | FastAPI dependency |
| [backend/lifelog/presentation/http.py](../../../../../../backend/lifelog/presentation/http.py) | [backend/lifelog/application/use_cases.py](../../../../../../backend/lifelog/application/use_cases.py) | 소유자의 센서·자가 기록을 한 트랜잭션에서 삭제한다 | Python |
