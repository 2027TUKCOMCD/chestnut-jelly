---
type: Groma Flow
title: Weekly Review
groma:
  id: weekly-review
---

iOS에서 주간 회고를 열면 서버가 스냅샷과 자가 기록을 읽어 7일 회고를 구성한다. Android에서도 같은 API를 사용한다.

## Steps

| From | To | Action |
| --- | --- | --- |
| [App User](../actors/app-user.md "app-user") | [iOS UI and State](../systems/capstone-design/containers/ios-app/components/lifelogapp.md "lifelogapp") | 주간 회고를 연다. |
| [iOS UI and State](../systems/capstone-design/containers/ios-app/components/lifelogapp.md "lifelogapp") | [iOS API Client](../systems/capstone-design/containers/ios-app/components/ios-data-lifelogapi.md "ios-data-lifelogapi") | 주간 회고 조회를 시작한다. |
| [iOS API Client](../systems/capstone-design/containers/ios-app/components/ios-data-lifelogapi.md "ios-data-lifelogapi") | [Daily and Weekly Summaries](../systems/capstone-design/containers/fastapi-backend/components/summary-api.md "summary-api") | 인증된 회고 조회 요청을 보낸다. |
| [Daily and Weekly Summaries](../systems/capstone-design/containers/fastapi-backend/components/summary-api.md "summary-api") | [Identity](../systems/capstone-design/containers/fastapi-backend/components/identity-api.md "identity-api") | 인증 토큰에서 자료 소유자를 확인한다. |
| [Daily and Weekly Summaries](../systems/capstone-design/containers/fastapi-backend/components/summary-api.md "summary-api") | [Database Access](../systems/capstone-design/containers/fastapi-backend/components/database.md "database") | 단일 읽기 트랜잭션을 연다. |
| [Daily and Weekly Summaries](../systems/capstone-design/containers/fastapi-backend/components/summary-api.md "summary-api") | [Snapshot Sync](../systems/capstone-design/containers/fastapi-backend/components/sync-api.md "sync-api") | 스냅샷과 센서 집계를 읽는다. |
| [Daily and Weekly Summaries](../systems/capstone-design/containers/fastapi-backend/components/summary-api.md "summary-api") | [Self Reports](../systems/capstone-design/containers/fastapi-backend/components/reports-api.md "reports-api") | 같은 트랜잭션에서 자가 점수를 읽는다. |
