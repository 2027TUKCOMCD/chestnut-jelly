---
id: TASK-21.1
title: 두 앱의 HTTPS 연결과 토큰 보호 확인
status: Done
assignee:
  - '@ken-jeong'
created_date: '2026-12-23T03:57:56Z'
updated_date: '2026-12-28T04:48:22Z'
field_updated_at:
  status: '2026-12-27T06:57:51.293Z'
  assignee: '2026-12-28T04:44:58.417Z'
  labels: '2026-12-27T13:00:54.112Z'
  content: '2026-12-28T04:48:22.026Z'
labels:
  - PBI
  - SP-3
milestone: m-0
dependencies: []
documentation:
  - docs/features/requirements.md
  - docs/development/setup.md
  - docs/api/README.md
decisions:
  - decision-8
  - decision-7
parent_task_id: TASK-21
priority: high
type: task
ordinal: 48000
workflow_history:
  - at: '2026-12-23T03:57:56Z'
    status: To Do
  - at: '2026-12-27T06:02:34Z'
    from: To Do
    status: In Progress
  - at: '2026-12-27T06:57:51Z'
    from: In Progress
    status: Done
    checked: {ac: [1, 2]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
참여자가 설정에 입력한 인증 정보는 전송과 보관 과정에서 보호되어야 한다. iOS는 Keychain을 사용하며 Android의 저장 범위도 확인한다. (NFR-01)
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 두 앱에서 평문 HTTP 연결을 거절하고 인증서가 유효한 로컬 HTTPS 주소로 연결할 수 있다.
- [x] #2 토큰을 영구 보관할 때는 기기 보안 저장소를 사용하며 초안·로그·추적 스팬에는 토큰과 원본 건강 기록이 남지 않는다.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
iOS의 HTTP 예외를 제거하고 리디렉션을 차단했다. 두 앱의 로컬·LAN 주소 검증 테스트와 임시 CA 기반 HTTPS 통신 시험 통과. Android는 JVM에서 앱 통신 클래스를 실행했고 iOS 26.5 임시 시뮬레이터에서는 앱 통신 코드와 Keychain 저장·조회를 확인했다. 양쪽 모두 307을 따르지 않았다. Android 메모리 토큰과 양쪽 초안 저장 범위, 로그 호출은 코드로 검토했다. 합성 스냅샷 PUT 추적 스팬에 인증 토큰과 기록 식별자가 없음을 확인했다. Android 18개·iOS 16개 테스트와 디버그 빌드, 기본 테스트 59개 및 정적 분석·API·문서 검사 통과. 실기기 CA 설치와 네트워크 시험은 미실시. 기존 HTTP 연결 초안은 업데이트 전 확인해야 한다.
<!-- SECTION:NOTES:END -->
