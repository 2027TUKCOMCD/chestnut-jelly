---
type: C4 Component
title: Identity
status: stable
groma:
  id: identity-api
  parent: fastapi-backend
  code:
    - scanner: python
      file: backend/lifelog/infrastructure/auth.py
---

요청 토큰에서 자료 소유자를 확인하고 플랫폼 입력을 검증한다.
