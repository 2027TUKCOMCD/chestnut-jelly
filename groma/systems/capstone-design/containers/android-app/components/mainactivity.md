---
type: C4 Component
title: Android UI and State
status: stable
groma:
  id: mainactivity
  parent: android-app
  code:
    - scanner: kotlin
      file: android/app/src/main/java/org/capstone/lifelog/MainActivity.kt
      symbol: MainActivity
    - scanner: kotlin
      file: android/app/src/main/java/org/capstone/lifelog/ui/LifelogScreen.kt
    - scanner: kotlin
      file: android/app/src/main/java/org/capstone/lifelog/ui/LifelogViewModel.kt
---

Compose 화면과 ViewModel이 기록 확인, 전송, 자가 기록 제출, 회고 조회의 화면 상태와 순서를 관리한다.

## Relationships

| Source | Target | Description | Technology |
| --- | --- | --- | --- |
| [android/app/src/main/java/org/capstone/lifelog/ui/LifelogViewModel.kt](../../../../../../android/app/src/main/java/org/capstone/lifelog/ui/LifelogViewModel.kt) | [android/app/src/main/java/org/capstone/lifelog/data/HealthReader.kt](../../../../../../android/app/src/main/java/org/capstone/lifelog/data/HealthReader.kt) | 허용된 건강 기록을 읽는다 | Kotlin |
| [android/app/src/main/java/org/capstone/lifelog/ui/LifelogViewModel.kt](../../../../../../android/app/src/main/java/org/capstone/lifelog/ui/LifelogViewModel.kt) | [android/app/src/main/java/org/capstone/lifelog/data/LifelogApi.kt](../../../../../../android/app/src/main/java/org/capstone/lifelog/data/LifelogApi.kt) | 확인한 기록을 전송한다 | Kotlin |
| [android/app/src/main/java/org/capstone/lifelog/ui/LifelogViewModel.kt](../../../../../../android/app/src/main/java/org/capstone/lifelog/ui/LifelogViewModel.kt) | [android/app/src/main/java/org/capstone/lifelog/data/LocalDraftStore.kt](../../../../../../android/app/src/main/java/org/capstone/lifelog/data/LocalDraftStore.kt) | 초안과 회고를 보존한다 | SharedPreferences |
