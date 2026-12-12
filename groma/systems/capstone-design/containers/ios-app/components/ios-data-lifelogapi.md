---
type: C4 Component
title: iOS API Client
status: stable
groma:
  id: ios-data-lifelogapi
  parent: ios-app
  code:
    - scanner: swift
      file: ios/Data/LifelogAPI.swift
    - scanner: swift
      file: ios/Data/TraceContext.swift
    - scanner: swift
      file: ios/Domain/Models.swift
---

서버 엔드포인트에 인증 요청을 직접 보내고 응답 모델과 traceparent를 처리한다.

## Relationships

| Source | Target | Description | Technology |
| --- | --- | --- | --- |
| [ios/Data/LifelogAPI.swift](../../../../../../ios/Data/LifelogAPI.swift) | [backend/lifelog/presentation/http.py](../../../../../../backend/lifelog/presentation/http.py) | 센서 스냅샷을 교체한다 | HTTPS PUT /snapshot |
| [ios/Data/LifelogAPI.swift](../../../../../../ios/Data/LifelogAPI.swift) | [backend/lifelog/presentation/http.py](../../../../../../backend/lifelog/presentation/http.py) | 자가 기록을 저장한다 | HTTPS PUT /reports/{day} |
| [ios/Data/LifelogAPI.swift](../../../../../../ios/Data/LifelogAPI.swift) | [backend/lifelog/presentation/http.py](../../../../../../backend/lifelog/presentation/http.py) | 주간 회고를 조회한다 | HTTPS GET /weekly-report |
| [ios/Data/LifelogAPI.swift](../../../../../../ios/Data/LifelogAPI.swift) | [backend/lifelog/presentation/http.py](../../../../../../backend/lifelog/presentation/http.py) | 내 기록을 삭제한다 | HTTPS DELETE /data |
