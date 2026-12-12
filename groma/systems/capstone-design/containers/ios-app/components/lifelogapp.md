---
type: C4 Component
title: iOS UI and State
status: stable
groma:
  id: lifelogapp
  parent: ios-app
  code:
    - scanner: swift
      file: ios/App/LifelogApp.swift
    - scanner: swift
      file: ios/App/ContentView.swift
    - scanner: swift
      file: ios/App/Model.swift
---

SwiftUI 화면과 모델이 기록 확인, 자가 기록과 스냅샷 제출, 주간 회고 조회를 조율한다.

## Relationships

| Source | Target | Description | Technology |
| --- | --- | --- | --- |
| [ios/App/Model.swift](../../../../../../ios/App/Model.swift) | [ios/Data/HealthReader.swift](../../../../../../ios/Data/HealthReader.swift) | 허용된 건강 기록을 읽는다 | Swift |
| [ios/App/Model.swift](../../../../../../ios/App/Model.swift) | [ios/Data/LifelogAPI.swift](../../../../../../ios/Data/LifelogAPI.swift) | 기록을 전송하고 회고를 조회한다 | Swift |
| [ios/App/Model.swift](../../../../../../ios/App/Model.swift) | [ios/Data/LocalDraftStore.swift](../../../../../../ios/Data/LocalDraftStore.swift) | 초안과 회고를 보존한다 | UserDefaults |
| [ios/App/Model.swift](../../../../../../ios/App/Model.swift) | [ios/Data/TokenStore.swift](../../../../../../ios/Data/TokenStore.swift) | 인증 토큰을 보존한다 | Keychain |
