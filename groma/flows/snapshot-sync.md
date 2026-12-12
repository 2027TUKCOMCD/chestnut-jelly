---
type: Groma Flow
title: Snapshot Sync
groma:
  id: snapshot-sync
---

Android에서 Health Connect 기록을 읽고 사용자가 확인한 스냅샷을 교체한다. iOS도 HealthKit을 통해 같은 서버 액션을 사용한다.

## Steps

| From | To | Action |
| --- | --- | --- |
| [App User](../actors/app-user.md "app-user") | [Android UI and State](../systems/capstone-design/containers/android-app/components/mainactivity.md "mainactivity") | 건강 기록을 읽고 전송을 확인한다. |
| [Android UI and State](../systems/capstone-design/containers/android-app/components/mainactivity.md "mainactivity") | [Health Connect Reader](../systems/capstone-design/containers/android-app/components/lifelog-data-healthreader.md "lifelog-data-healthreader") | 기기에서 허용된 건강 기록을 읽는다. |
| [Health Connect Reader](../systems/capstone-design/containers/android-app/components/lifelog-data-healthreader.md "lifelog-data-healthreader") | [Health Connect](../externals/health-connect.md "health-connect") | 수면, 활동, 심박 기록을 조회한다. |
| [Android UI and State](../systems/capstone-design/containers/android-app/components/mainactivity.md "mainactivity") | [Android API Client](../systems/capstone-design/containers/android-app/components/lifelog-data-lifelogapi.md "lifelog-data-lifelogapi") | 사용자가 확인한 스냅샷을 보낸다. |
| [Android API Client](../systems/capstone-design/containers/android-app/components/lifelog-data-lifelogapi.md "lifelog-data-lifelogapi") | [Snapshot Sync](../systems/capstone-design/containers/fastapi-backend/components/sync-api.md "sync-api") | 서버 액션으로 현재 플랫폼 스냅샷 교체를 요청한다. |
| [Snapshot Sync](../systems/capstone-design/containers/fastapi-backend/components/sync-api.md "sync-api") | [Identity](../systems/capstone-design/containers/fastapi-backend/components/identity-api.md "identity-api") | 인증 토큰에서 소유자와 플랫폼을 확인한다. |
| [Snapshot Sync](../systems/capstone-design/containers/fastapi-backend/components/sync-api.md "sync-api") | [Database Access](../systems/capstone-design/containers/fastapi-backend/components/database.md "database") | 스냅샷 교체와 일별 집계를 한 트랜잭션에서 수행한다. |
| [Database Access](../systems/capstone-design/containers/fastapi-backend/components/database.md "database") | [Lifelog Tables](../systems/capstone-design/containers/postgresql/components/lifelog-tables.md "lifelog-tables") | 변경을 PostgreSQL에 반영한다. |
