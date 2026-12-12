---
type: C4 Actor
title: App User
status: stable
groma:
  id: app-user
---

건강 기록을 확인해 동기화하고 자가 점수를 기록한 뒤 일주일을 돌아본다.

## Relationships

| Source | Target | Description | Technology |
| --- | --- | --- | --- |
| [App User](app-user.md "app-user") | [Android UI and State](../systems/capstone-design/containers/android-app/components/mainactivity.md "mainactivity") | 건강 기록을 확인하고 전송한다 | Compose |
| [App User](app-user.md "app-user") | [iOS UI and State](../systems/capstone-design/containers/ios-app/components/lifelogapp.md "lifelogapp") | 자가 기록을 제출하고 회고를 본다 | SwiftUI |
