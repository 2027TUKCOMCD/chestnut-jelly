---
type: C4 Component
title: HealthKit Reader
status: stable
groma:
  id: ios-data-healthreader
  parent: ios-app
  code:
    - scanner: swift
      file: ios/Data/HealthReader.swift
---

HealthKit의 읽기 권한을 확인하고 수면, 활동 및 심박 기록을 조회한다.

## Relationships

| Source | Target | Description | Technology |
| --- | --- | --- | --- |
| [HealthKit Reader](ios-data-healthreader.md "ios-data-healthreader") | [HealthKit](../../../../../externals/healthkit.md "healthkit") | 건강 기록을 조회한다 | HealthKit SDK |
