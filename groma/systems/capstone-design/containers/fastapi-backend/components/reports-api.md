---
type: C4 Component
title: Self Reports
status: stable
groma:
  id: reports-api
  parent: fastapi-backend
  code:
    - scanner: python
      file: backend/lifelog/application/use_cases.py
---

일별 자가 기록을 저장하고 제출 중복과 수정 이력을 관리한다.

## Relationships

| Source | Target | Description | Technology |
| --- | --- | --- | --- |
| [backend/lifelog/application/use_cases.py](../../../../../../backend/lifelog/application/use_cases.py) | [backend/lifelog/domain/policies.py](../../../../../../backend/lifelog/domain/policies.py) | 버전 생성·라벨 창 규칙을 적용한다 | Python |
| [backend/lifelog/application/use_cases.py](../../../../../../backend/lifelog/application/use_cases.py) | [backend/lifelog/domain/ports.py](../../../../../../backend/lifelog/domain/ports.py) | 저장소·UnitOfWork 포트에 의존한다 | Protocol |
