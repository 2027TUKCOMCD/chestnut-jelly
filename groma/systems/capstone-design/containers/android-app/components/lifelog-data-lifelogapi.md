---
type: C4 Component
title: Android API Client
status: stable
groma:
  id: lifelog-data-lifelogapi
  parent: android-app
  code:
    - scanner: kotlin
      file: android/app/src/main/java/org/capstone/lifelog/data/LifelogApi.kt
      symbol: LifelogApi
    - scanner: kotlin
      file: android/app/src/main/java/org/capstone/lifelog/data/TraceContext.kt
      symbol: TraceContext
---

서버 엔드포인트에 인증 요청을 직접 보내고 traceparent를 전달한다.

## Relationships

| Source | Target | Description | Technology |
| --- | --- | --- | --- |
| [android/app/src/main/java/org/capstone/lifelog/data/LifelogApi.kt](../../../../../../android/app/src/main/java/org/capstone/lifelog/data/LifelogApi.kt) | [backend/lifelog/presentation/http.py](../../../../../../backend/lifelog/presentation/http.py) | 센서 스냅샷을 교체한다 | HTTPS PUT /snapshot |
| [android/app/src/main/java/org/capstone/lifelog/data/LifelogApi.kt](../../../../../../android/app/src/main/java/org/capstone/lifelog/data/LifelogApi.kt) | [backend/lifelog/presentation/http.py](../../../../../../backend/lifelog/presentation/http.py) | 자가 기록을 저장한다 | HTTPS PUT /reports/{day} |
| [android/app/src/main/java/org/capstone/lifelog/data/LifelogApi.kt](../../../../../../android/app/src/main/java/org/capstone/lifelog/data/LifelogApi.kt) | [backend/lifelog/presentation/http.py](../../../../../../backend/lifelog/presentation/http.py) | 주간 회고를 조회한다 | HTTPS GET /weekly-report |
| [android/app/src/main/java/org/capstone/lifelog/data/LifelogApi.kt](../../../../../../android/app/src/main/java/org/capstone/lifelog/data/LifelogApi.kt) | [backend/lifelog/presentation/http.py](../../../../../../backend/lifelog/presentation/http.py) | 내 기록을 삭제한다 | HTTPS DELETE /data |
