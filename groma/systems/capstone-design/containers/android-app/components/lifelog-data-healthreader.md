---
type: C4 Component
title: Health Connect Reader
status: stable
groma:
  id: lifelog-data-healthreader
  parent: android-app
  code:
    - scanner: kotlin
      file: android/app/src/main/java/org/capstone/lifelog/data/HealthReader.kt
    - scanner: kotlin
      file: android/app/src/main/java/org/capstone/lifelog/PermissionsActivity.kt
      symbol: PermissionsActivity
---

읽기 권한을 요청하고 Health Connect의 수면, 활동 및 심박 기록을 조회한다.

## Relationships

| Source | Target | Description | Technology |
| --- | --- | --- | --- |
| [Health Connect Reader](lifelog-data-healthreader.md "lifelog-data-healthreader") | [Health Connect](../../../../../externals/health-connect.md "health-connect") | 건강 기록을 조회한다 | Health Connect SDK |
