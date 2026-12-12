---
type: C4 Component
title: API Entry and Telemetry
status: stable
groma:
  id: main
  parent: fastapi-backend
  code:
    - scanner: python
      file: backend/lifelog/main.py
    - scanner: python
      file: backend/lifelog/infrastructure/telemetry.py
---

FastAPI 라우터와 `DELETE /data`를 등록하고 요청 제한, 오류 변환, 선택적 OpenTelemetry 추적을 구성한다.
